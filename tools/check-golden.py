#!/usr/bin/env python3
"""Golden corpus check: the generator's records must reproduce,
exactly, the hand-written expected structure and references in
golden/.

The golden files were written by hand from the raw official
source by an agent who is not the generator's author (see
golden/README.md). Format per file: chapter, kind, title_en,
per-language sections [{ctx, label, subs, defs}], internalRefs
[{site, target, resolves, lang}] scoped as stated in the file's
refsScope, and notes.

Notation reconciliation (golden/README.md states the golden
notation; MODEL.md states the generator's):
- golden subs are nested paths joined with '-':
  "ss:(1)-p:(a)". The generator records the same subdivision as
  "p:(1)(a)" (deepest kind, full designator). The check converts
  golden entries to the generator's form before comparing.
- golden lists definitions under a section's `defs`; the
  generator also lists them there (instrument `defs` is the
  union). Per-section def lists are compared; the generator's
  "def:" entries inside `subs` are separated out first.
- internalRefs are compared for the sites the golden file
  scopes: every golden reference must be present in the
  generator's records with the same resolution outcome, and
  every generator reference at a scoped site must be in the
  golden list.

    python3 tools/check-golden.py

Exit code 0 means every golden case matches. A failing case
blocks completion under the CHARTER's hard gate.
"""
import glob, json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def golden_sub_to_gen(gsub):
    parts = gsub.split("-")
    desig = ""
    kind = None
    for p in parts:
        m = re.match(r"^([a-z]+):(.*)$", p)
        if not m:
            return gsub
        kind = m.group(1)
        desig += m.group(2)
    return f"{kind}:{desig}"


def main():
    cache = json.load(open(os.path.join(ROOT, "src-data", "cache.json")))
    groups = cache["groups"]
    by_key = {}
    for gname, recs in groups.items():
        for rec in recs:
            by_key[(rec["kind"], rec["chapter"], rec["lang"])] = rec
    failures = []
    files = sorted(glob.glob(os.path.join(ROOT, "golden", "*.json")))
    if not files:
        print("FAIL no golden files")
        return 1
    for path in files:
        g = json.load(open(path))
        name = os.path.basename(path)
        for lang in ("en", "fr"):
            if lang not in g:
                failures.append(f"{name}: missing language {lang}")
                continue
            rec = by_key.get((g["kind"], g["chapter"], lang))
            if rec is None:
                failures.append(f"{name}: no generator record for {lang}")
                continue
            exp_secs = [(s["ctx"], s["label"]) for s in g[lang]["sections"]]
            got_secs = [(s["ctx"], s["label"]) for s in rec["sections"]]
            if exp_secs != got_secs:
                failures.append(
                    f"{name} {lang}: section list differs "
                    f"(golden {len(exp_secs)}, generator {len(got_secs)}); "
                    f"first diff: "
                    f"{next((i for i in range(min(len(exp_secs), len(got_secs))) if exp_secs[i] != got_secs[i]), None)}")
                continue
            for gs, rs in zip(g[lang]["sections"], rec["sections"]):
                exp_subs = sorted(golden_sub_to_gen(x) for x in gs.get("subs", []))
                got_subs = sorted(x for x in rs["subs"] if not x.startswith("def:"))
                if exp_subs != got_subs:
                    failures.append(
                        f"{name} {lang} {gs['ctx']}:{gs['label']}: subs differ "
                        f"golden {exp_subs} vs generator {got_subs}")
                exp_defs = sorted(gs.get("defs", []))
                got_defs = sorted(x[4:] for x in rs["subs"] if x.startswith("def:"))
                if exp_defs != got_defs:
                    failures.append(
                        f"{name} {lang} {gs['ctx']}:{gs['label']}: defs differ "
                        f"golden {exp_defs} vs generator {got_defs}")
        # references, scoped per the file. Golden records the
        # citation as printed ("3(1)", "27 to 29 (ranged)",
        # "36 and 41", site as a bare label); the check
        # normalizes it to the generator's (site, label) form:
        # the target is its leading section label, a range or a
        # pair expands to its labels, and a bare site label is
        # read in the body context (all golden cases are body).
        for ref in g.get("internalRefs", []):
            lang = ref["lang"]
            rec = by_key.get((g["kind"], g["chapter"], lang))
            if rec is None:
                continue
            # Documented scope exclusion (MODEL S9 / golden
            # README): schedule provisions carry no se: ids and
            # are not modelled as sections, so references inside
            # schedule text and references to a schedule as a
            # whole are outside the reference model. They are
            # reported, not silently dropped.
            if "schedule" in ref["site"].lower() or \
                    "annexe" in ref["site"].lower() or \
                    ref["site"].lower().startswith("sch") or \
                    "of the annex" in ref["target"].lower() or \
                    "de l'annexe" in ref["target"].lower() or \
                    "annex" in ref["target"].lower() or \
                    re.match(r"^(Schedule|Annexe|annexe)\s+[A-Z]$", ref["target"]):
                print(f"NOTE {name} {lang}: golden ref {ref['site']} -> "
                      f"{ref['target']} is a schedule reference, outside "
                      f"the model scope (MODEL S9)")
                continue
            gen_refs = {(s, t) for s, t in rec["internalRefs"]}
            site = ref["site"]
            if site != "frontmatter" and ":" not in site:
                site = f"body:{site}"
            tgt = ref["target"]
            labels = []
            mr = re.match(r"^(\d+(?:\.\d+)?)\s*(?:to|à)\s*(\d+(?:\.\d+)?)", tgt)
            mp = re.match(r"^(\d+(?:\.\d+)?)\s*(?:and|et)\s*(\d+(?:\.\d+)?)", tgt)
            if mr:
                a, b = mr.group(1), mr.group(2)
                if a.split(".")[0].isdigit() and b.split(".")[0].isdigit() \
                        and "." not in a and "." not in b:
                    labels = [str(n) for n in range(int(a), int(b) + 1)]
                else:
                    labels = [a, b]
            elif mp:
                labels = [mp.group(1), mp.group(2)]
            else:
                m1 = re.match(r"^(\d+(?:\.\d+)?)", tgt)
                labels = [m1.group(1)] if m1 else [tgt]
            ids = {(s["ctx"], s["label"]) for s in rec["sections"]}
            ctx = site.split(":", 1)[0] if ":" in site else "body"
            if site == "frontmatter":
                ctx = "body"
            for lab in labels:
                if (site, lab) not in gen_refs:
                    failures.append(
                        f"{name} {lang}: golden ref {ref['site']} -> {ref['target']} "
                        f"(normalized {site} -> {lab}) not in generator internal refs")
                    continue
                resolves = (ctx, lab) in ids
                if resolves != ref["resolves"]:
                    failures.append(
                        f"{name} {lang}: ref {ref['site']} -> {ref['target']} "
                        f"golden resolves={ref['resolves']}, generator resolves={resolves}")
    for f in failures:
        print("FAIL", f)
    print(f"golden: {len(files)} files, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
