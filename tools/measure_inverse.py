#!/usr/bin/env python3
"""Inverse-problem re-check on the current extraction.

Repeats the Dec 9, 2026 reader-feedback review's method: from
the internal citations that RESOLVE (their target pair is
found in the citing instrument, cross-context fallback
included), take those whose recorded context snippet attaches
the cited number to an instrument name inside the snippet
itself (a «Name» form, or "of the <Capitalized> Act/Code"
form). That pool is sampled (seeded) and each sampled row is
judged from its snippet: misresolved (the citation in its
text names another instrument), fine, or unclear. The floor
is the pool size scaled by the misresolved share; the share
of misresolved rows with no external record at the same site
for the same number is reported too.

Usage:
  python3 tools/measure_inverse.py sheet
  python3 tools/measure_inverse.py score
"""
import csv, importlib.util, json, os, random, re, sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEED = 20261224
N = 100
SHEET = os.path.join(ROOT, "results", "inverse-sample.csv")
VERDICTS = os.path.join(ROOT, "results", "inverse-verdicts.json")

spec = importlib.util.spec_from_file_location(
    "generate", os.path.join(ROOT, "tools", "generate.py"))
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

NAME_ATTACH = re.compile(
    r"of\s+the\s+«[^»]{3,140}»|of\s+the\s+[A-Z][A-Za-zÀ-ÿ'’\- ]{2,60}?"
    r"(?:Act|Code|Charter)\b|de\s+la\s+«[^»]{3,140}»|du\s+«[^»]{3,140}»")


def pool():
    with open(os.path.join(ROOT, "src-data", "cache.json")) as f:
        cache = json.load(f)["groups"]
    with open(os.path.join(ROOT, "src-data", "citations.json")) as f:
        cites = json.load(f)
    sections = {}
    for gname, recs in cache.items():
        for r in recs:
            sections[(gname, r["chapter"])] = r["sections"]
    ext_at = {(c["group"], c["chapter"], c["site"], c["target"])
              for c in cites if c["kind"] == "external"}
    out = []
    for c in cites:
        if c["kind"] != "internal":
            continue
        secs = sections.get((c["group"], c["chapter"])) or []
        if gen.resolve_pair(secs, c["site"], c["target"]) is None:
            continue
        if not NAME_ATTACH.search(c["context"]):
            continue
        c = dict(c)
        c["hasExternalTwin"] = (c["group"], c["chapter"], c["site"],
                                c["target"]) in ext_at
        out.append(c)
    return out


def sheet():
    p = pool()
    rng = random.Random(SEED)
    rng.shuffle(p)
    sample = p[:N]
    with open(SHEET, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "group", "chapter", "site", "target",
                    "hasExternalTwin", "context"])
        for i, c in enumerate(sample):
            w.writerow([i, c["group"], c["chapter"], c["site"], c["target"],
                        c["hasExternalTwin"], c["context"]])
    print(f"pool {len(p)} name-attached resolved internal citations; "
          f"sampled {len(sample)} (seed {SEED})")


def score():
    p = pool()
    with open(VERDICTS) as f:
        verdicts = json.load(f)
    with open(SHEET) as f:
        sample = list(csv.DictReader(f))
    counts = Counter(verdicts.values())
    total = sum(counts.values())
    mis = counts.get("misresolved", 0)
    twins = sum(1 for i, r in enumerate(sample)
                if verdicts.get(str(i)) == "misresolved"
                and r["hasExternalTwin"] == "True")
    print(f"pool {len(p)}; judged {total} (seed {SEED})")
    print(f"  misresolved: {mis}, fine: {counts.get('fine', 0)}, "
          f"unclear: {counts.get('unclear', 0)}")
    if total:
        print(f"  floor estimate: {round(len(p) * mis / total)} "
              f"misresolved of {len(p)} pool rows")
        if mis:
            print(f"  of the misresolved, {twins} have an external twin "
                  f"record; {mis - twins} do not")


if __name__ == "__main__":
    (sheet if sys.argv[1] == "sheet" else score)()
