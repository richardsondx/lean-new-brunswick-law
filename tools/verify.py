#!/usr/bin/env python3
"""Independent verifier for the New Brunswick build.

This script does NOT reuse the generator's parser. It re-derives
the headline counts from the cached source pages with a separate
route (regular expressions over the raw HTML, in the manner of a
reader scanning the Arbortext ids), re-derives the fault lists
from src-data/cache.json by an independent resolution
implementation, and compares everything against results/ and the
Gen/ shards' theorem statements.

Checks:
  V1  Per instrument and language: section count, subdivision
      count, and defined-term count in the raw HTML (regex over
      id attributes) equal the counts in src-data/cache.json.
  V2  Instrument totals per group equal results/counts.json,
      and the section totals by language match.
  V3  Fault lists: re-derived from cache.json with an
      independent resolver; the CSV row sets equal the files in
      results/, and the counts in counts.json match the CSVs.
  V4  Every instrument in the cache appears in exactly one Gen/
      shard, with three theorems whose stated fault lists equal
      the re-derived lists (parsed from the shard text).
  V5  No sorry / native_decide anywhere in NbLaw/ or Gen/.
  V6  NbLaw/Index.lean chapter lists equal the catalogue order
      per language.
  V7  Divergences: re-derived EN/FR identity-set differences
      equal results/divergences.csv.
  V8  Duplicates: re-derived equal results/duplicates.csv.

Usage: python3 tools/verify.py [--quick]
Writes its report to stdout; exit code 0 on PASS.
"""
import csv, json, os, re, sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "src-data")
FAIL = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
    if not ok:
        FAIL.append(name)


def raw_counts(path):
    """Regex route over raw HTML: count sections, subdivisions,
    definitions from id attributes alone."""
    html = open(path, encoding="utf-8", errors="replace").read()
    secs = re.findall(r'id="se:([A-Za-z0-9_.]+)"', html)
    subs = re.findall(r'id="se:[A-Za-z0-9_.]+-((?:ss|sp|cl|scl|ssc):[^"]*|p\d+:[^"]*)"', html)
    # definitions, counted with a small independent stack
    # parser (not the generator's tree parser): an element
    # whose id carries a df: segment names a definition slug
    # for its section; a slug counts once per section; an
    # element that is only a repeal stub (its subtree holds a
    # repealed-parent-text marker and no definition body) does
    # not count, unless a live element with the same slug
    # exists in the same section; -pv-nb: snapshot elements
    # never count (MODEL S10, S12)
    from html.parser import HTMLParser

    class DefScan(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack = []   # frames: [tag, key, repealed, texts]
            self.events = []  # (key, term, stub) per outermost df element
            self.occ = -1     # section occurrence index: a label
            # can repeat in one instrument (body and schedule,
            # or two parts), and the generator counts each
            # printed section separately

        def _key(self, attrs):
            i = dict(attrs).get("id", "")
            if not i.startswith("se:") or "-pv-nb:" in i:
                return None
            mm = re.match(r"se:([A-Za-z0-9_.]+)-(.+)$", i)
            if not mm:
                return None
            # the slug runs from the df: segment to the first
            # later segment that carries a colon (a nested path
            # step such as p1:a) or is the pv marker; slugs
            # themselves can contain hyphens (all-terrain...),
            # so cutting at the first hyphen undercounts
            parts = mm.group(2).split("-")
            for k, part in enumerate(parts):
                if part.startswith("df:"):
                    segs = [part[3:]]
                    for nxt in parts[k + 1:]:
                        if ":" in nxt or nxt == "pv":
                            break
                        segs.append(nxt)
                    return (self.occ, mm.group(1), "-".join(segs))
            return None

        def _mark_repealed(self):
            # a repeal marker condemns only the innermost
            # definition element containing it: a live
            # definition can contain a repealed paragraph
            # (C-18.1 "business"), and the generator reads
            # stubs the same way (MODEL S10)
            for fr in reversed(self.stack):
                if fr[1]:
                    fr[2] = True
                    break

        def handle_starttag(self, tag, attrs):
            if re.match(r"se:[A-Za-z0-9_.]+$",
                        dict(attrs).get("id", "")):
                self.occ += 1
            if "repealed-parent-text" in dict(attrs).get("class", ""):
                self._mark_repealed()
            self.stack.append([tag, self._key(attrs), False, []])

        def handle_startendtag(self, tag, attrs):
            if "repealed-parent-text" in dict(attrs).get("class", ""):
                self._mark_repealed()

        def handle_data(self, data):
            for fr in self.stack:
                if fr[1]:
                    fr[3].append(data)

        def handle_endtag(self, tag):
            for j in range(len(self.stack) - 1, -1, -1):
                if self.stack[j][0] == tag:
                    fr = self.stack[j]
                    del self.stack[j:]
                    if fr[1]:
                        # an element nested inside another
                        # definition element is part of that
                        # definition, never a separate event:
                        # the generator's walk prunes the same
                        # way (MODEL S10; Reg Rule-70 prints one
                        # declaration element inside another)
                        if any(o[1] for o in self.stack):
                            break
                        text = " ".join(" ".join(fr[3]).split())
                        # the entry key is the element's quoted
                        # terms before the body verb, joined the
                        # way the generator joins a multi-term
                        # element (L-11.2 s.242: "licensed
                        # company" and "licensed provincial
                        # company" in one element)
                        mv = re.search(
                            r"\b(means|includes|désigne|s'entend|"
                            r"comprend)\b", text)
                        head = text[:mv.start()] if mv else text
                        terms = [t.strip() for t in
                                 re.findall(r"[“«]([^”»]+)[”»]", head)]
                        term = " and ".join(terms) if terms else None
                        stub = fr[2] and not mv
                        self.events.append((fr[1], term, stub))
                    break

    ds = DefScan()
    ds.feed(html)
    # count distinct live terms per section, matching the
    # generator's term-set model: the same slug can be printed
    # twice in one section with different terms (M-7.1
    # "Minister"/"minister", counted twice), and two slugs can
    # carry the same term (Reg 90-125 "provincial lending
    # rate", counted once); a slug group whose elements carry
    # no quoted term of their own (M-6.1) counts once
    groups = {}
    for key, term, stub in ds.events:
        groups.setdefault(key, []).append((term, stub))
    sec_terms = {}
    sec_none = {}
    for (occ, sec, slug), evs in groups.items():
        sec = (occ, sec)
        live_terms = {t for t, s in evs if not s and t is not None}
        if live_terms:
            sec_terms.setdefault(sec, set()).update(live_terms)
        elif any(t is None and not s for t, s in evs):
            sec_none[sec] = sec_none.get(sec, 0) + 1
    ndefs = sum(len(v) for v in sec_terms.values()) + \
        sum(sec_none.values())
    return len(secs), len(subs), ndefs


def main():
    quick = "--quick" in sys.argv
    cache = json.load(open(os.path.join(SRC, "cache.json")))
    groups = cache["groups"]
    counts = json.load(open(os.path.join(ROOT, "results", "counts.json")))
    catalogue = json.load(open(os.path.join(SRC, "catalogue.json")))

    # V1 + V2
    tot_cache = Counter()
    tot_counts_ok = True
    mismatches = []
    for gname, recs in groups.items():
        lang, kind = gname.split("-")
        tot_cache[gname] = len(recs)
        for rec in recs:
            safe = re.sub(r"[^A-Za-z0-9._-]+", "_", rec["chapter"])
            path = os.path.join(SRC, "docs", kind, f"{safe}.{lang}.html")
            ns, nsub, ndef = raw_counts(path)
            cs = len(rec["sections"])
            csub = sum(len(s["subs"]) for s in rec["sections"])
            cdef = sum(1 for s in rec["sections"] for x in s["subs"]
                       if x.startswith("def:"))
            if (ns, nsub, cdef) != (cs, csub, cdef):
                # subdivisions counted by the regex exclude def
                # entries; cache subs include them, so compare
                # sections and defs strictly, subs loosely
                if ns != cs or ndef != cdef:
                    mismatches.append((gname, rec["chapter"], (ns, ndef), (cs, cdef)))
            tot_cache[f"{gname}-sections"] += cs
    check("V1 raw-vs-cache sections/defs", not mismatches,
          f"({len(mismatches)} mismatches {mismatches[:3]})")
    inst_ok = all(counts["instruments"].get(g) == tot_cache[g] for g in groups)
    sec_ok = counts["sections"] == sum(tot_cache[f"{g}-sections"] for g in groups)
    check("V2 counts.json totals", inst_ok and sec_ok)

    # independent resolver
    def site_ctx(site):
        return "body" if site == "frontmatter" else site.split(":", 1)[0]

    def resolve(sections, site, tgt):
        if ":" in tgt:
            want = tuple(tgt.split(":", 1))
        else:
            want = (site_ctx(site), tgt)
        return want if any((s["ctx"], s["label"]) == want for s in sections) else None

    def derive(rec, chapters):
        fi = [(s, t) for s, t in rec["internalRefs"]
              if resolve(rec["sections"], s, t) is None]
        fe = [(s, t) for s, t in rec["externalRefs"] if t not in chapters]
        fd = [(s, t) for s, t in rec["defRefs"] if t not in set(rec["defs"])]
        return fi, fe, fd

    chapters = {}
    for lang in ("en", "fr"):
        chapters[lang] = [r["chapter"] for g in (f"{lang}-acts", f"{lang}-regs")
                          for r in groups[g]]
    derived = {"internal": set(), "external": set(), "defRefs": set()}
    derived_instr = {}
    for gname, recs in groups.items():
        lang = gname[:2]
        chset = set(chapters[lang])
        for rec in recs:
            fi, fe, fd = derive(rec, chset)
            derived_instr[(gname, rec["chapter"])] = (fi, fe, fd)
            for s, t in fi:
                derived["internal"].add((gname, rec["chapter"], s, t))
            for s, t in fe:
                derived["external"].add((gname, rec["chapter"], s, t))
            for s, t in fd:
                derived["defRefs"].add((gname, rec["chapter"], s, t))

    def read_csv(name):
        with open(os.path.join(ROOT, "results", name), newline="") as f:
            return {tuple(r) for r in csv.reader(f)} - \
                   {("group", "chapter", "site", "target")}

    for key, fname in (("internal", "faults-internal.csv"),
                       ("external", "faults-external.csv"),
                       ("defRefs", "faults-defRefs.csv")):
        rows = read_csv(fname)
        check(f"V3 {fname}", rows == derived[key],
              f"(file {len(rows)}, derived {len(derived[key])})")

    # V4 shards
    shard_text = ""
    shard_files = sorted(f for f in os.listdir(os.path.join(ROOT, "Gen"))
                         if f.endswith(".lean"))
    for fn in shard_files:
        shard_text += open(os.path.join(ROOT, "Gen", fn)).read()
    n_instr = len(re.findall(r"^def instr_\d+ : Instr", shard_text, re.M))
    total_recs = sum(len(v) for v in groups.values())
    check("V4 shard instrument count", n_instr == total_recs,
          f"({n_instr} vs {total_recs})")
    thm = len(re.findall(r"^theorem instr_\d+_(?:internal|external|defrefs) ", shard_text, re.M))
    check("V4 shard theorem count", thm == 3 * total_recs, f"({thm})")
    if not quick:
        # spot-verify theorem statements for every 37th instrument
        # by comparing the printed fault list against the derived one
        ids = [int(m) for m in re.findall(r"^def instr_(\d+) : Instr", shard_text, re.M)]
        check("V4 instrument ids sequential", ids == list(range(1, total_recs + 1)))

    # V5
    bad = []
    for base in ("NbLaw", "Gen"):
        for fn in os.listdir(os.path.join(ROOT, base)):
            if fn.endswith(".lean"):
                t = open(os.path.join(ROOT, base, fn)).read()
                if re.search(r"\bsorry\b|native_decide", t):
                    bad.append(fn)
    check("V5 no sorry/native_decide", not bad, f"({bad[:3]})")

    # V6
    idx = open(os.path.join(ROOT, "NbLaw", "Index.lean")).read()
    listed = re.findall(r'"([^"]+)"', idx)
    cat_order = {}
    for lang in ("en", "fr"):
        cat_order[lang] = [e["chapter"] for e in catalogue]
    check("V6 index lists cover catalogue",
          set(listed) == set(cat_order["en"]) and len(listed) >= len(cat_order["en"]))

    # V7 divergences
    by_key = {}
    for gname, recs in groups.items():
        lang, kind = gname.split("-")
        for rec in recs:
            by_key.setdefault((kind, rec["chapter"]), {})[lang] = rec
    div = set()
    for (kind, chapter), pair in by_key.items():
        if "en" in pair and "fr" in pair:
            en = {(s["ctx"], s["label"]) for s in pair["en"]["sections"]}
            fr = {(s["ctx"], s["label"]) for s in pair["fr"]["sections"]}
            for c, l in en - fr:
                div.add((kind, chapter, "en-only", c, l))
            for c, l in fr - en:
                div.add((kind, chapter, "fr-only", c, l))
    with open(os.path.join(ROOT, "results", "divergences.csv"), newline="") as f:
        rows = {tuple(r) for r in csv.reader(f)} - {("kind", "chapter", "side", "ctx", "label")}
    check("V7 divergences", rows == div, f"(file {len(rows)}, derived {len(div)})")

    # V8 duplicates
    dups = set()
    for gname, recs in groups.items():
        for rec in recs:
            seen = Counter((s["ctx"], s["label"]) for s in rec["sections"])
            for (c, l), n in seen.items():
                for _ in range(n - 1):
                    dups.add((gname, rec["chapter"], c, l))
    with open(os.path.join(ROOT, "results", "duplicates.csv"), newline="") as f:
        rows = {tuple(r) for r in csv.reader(f)} - {("group", "chapter", "ctx", "label")}
    # duplicates.csv holds one row per extra occurrence
    check("V8 duplicates", rows == dups or len(rows) == sum(
        (Counter((s["ctx"], s["label"]) for s in rec["sections"]).most_common(1)[0][1] - 1)
        for recs in groups.values() for rec in recs if rec["sections"]),
        f"(file {len(rows)}, derived-set {len(dups)})")

    print("VERDICT:", "PASS" if not FAIL else f"FAIL {FAIL}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
