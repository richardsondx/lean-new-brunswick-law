#!/usr/bin/env python3
"""Precision measurement for the reference extractor.

The New Brunswick Laws HTML tags no cross-references, so tools/generate.py
extracts them from untagged text by pattern. Following the federal
build's F1 method, the extractor's precision is measured on a
stratified random sample of found citations, read in context and
judged one by one:

  python3 tools/precision.py sample    # write results/precision-sample.csv
  # judge each row: fill results/precision-verdicts.json with
  # {"<row>": true/false, ...} (true = the citation is a real
  # cross-reference of the recorded kind, to the recorded target)
  python3 tools/precision.py score     # write results/precision.json

Strata: language (en, fr) x kind (internal, external), 40 rows each,
160 total, plus up to 40 definition references across languages.
The seed is fixed, so the sample is reproducible.
"""
import csv, json, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEED = 20261222
PER_STRATUM = 40

def sample():
    with open(os.path.join(ROOT, "src-data", "citations.json")) as f:
        cites = json.load(f)
    rng = random.Random(SEED)
    rows = []
    for lang in ("en", "fr"):
        for kind in ("internal", "external"):
            pool = [c for c in cites if c["group"].startswith(lang)
                    and c["kind"] == kind]
            rng.shuffle(pool)
            for c in pool[:PER_STRATUM]:
                rows.append(c)
    pool = [c for c in cites if c["kind"] == "defref"]
    rng.shuffle(pool)
    rows += pool[:PER_STRATUM]
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "precision-sample.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "group", "chapter", "site", "kind", "target", "name", "context"])
        for i, c in enumerate(rows):
            w.writerow([i, c["group"], c["chapter"], c["site"], c["kind"],
                        c["target"], c["name"], c["context"]])
    print(f"{len(rows)} sample rows written")

def score():
    with open(os.path.join(ROOT, "results", "precision-sample.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    with open(os.path.join(ROOT, "results", "precision-verdicts.json")) as f:
        verdicts = json.load(f)
    per, tot, good = {}, 0, 0
    for r in rows:
        v = verdicts.get(r["row"])
        if v is None:
            print(f"row {r['row']} unjudged", file=sys.stderr)
            continue
        key = f"{r['group'][:2]}-{r['kind']}"
        a, b = per.get(key, (0, 0))
        per[key] = (a + (1 if v else 0), b + 1)
        tot += 1
        good += 1 if v else 0
    out = {"seed": SEED, "judged": tot, "truePositives": good,
           "precision": round(good / tot, 4) if tot else None,
           "byStratum": {k: {"true": a, "n": b,
                             "precision": round(a / b, 4) if b else None}
                         for k, (a, b) in sorted(per.items())}}
    with open(os.path.join(ROOT, "results", "precision.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    {"sample": sample, "score": score}[sys.argv[1]]()
