#!/usr/bin/env python3
"""Direct composition measurement of the internal fault list.

Draws a seeded random sample of rows from
results/faults-internal.csv, joins each row to its citing text
(the context recorded for the extracted citation in
src-data/citations.json), and writes a judging sheet. Each row
is then classified by hand into one of:

  genuine     a genuine dangling reference: the cited section
              is not in the citing instrument in any context
  misread     still a misread: the citation names another
              instrument or a cited document in its text
  missed      the target exists in the same instrument but
              was missed (another context the fallback does not
              cover, a level the index does not carry, or a
              section present in text but not indexed)
  unclear     the recorded context does not settle the class

Usage:
  python3 tools/measure_faults.py sheet   # write the sheet
  python3 tools/measure_faults.py score   # read verdicts, print shares

Seed and sample size are fixed here so the draw repeats.
"""
import csv, json, os, random, sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEED = 20261223
N = 200
SHEET = os.path.join(ROOT, "results", "fault-sample.csv")
VERDICTS = os.path.join(ROOT, "results", "fault-verdicts.json")


def sheet():
    with open(os.path.join(ROOT, "results", "faults-internal.csv")) as f:
        rows = list(csv.DictReader(f))
    with open(os.path.join(ROOT, "src-data", "citations.json")) as f:
        cites = json.load(f)
    ctx = {}
    for c in cites:
        if c["kind"] == "internal":
            ctx.setdefault((c["group"], c["chapter"], c["site"],
                            c["target"]), c["context"])
    rng = random.Random(SEED)
    rng.shuffle(rows)
    sample = rows[:N] if len(rows) > N else rows
    with open(SHEET, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "group", "chapter", "site", "target", "context"])
        for i, r in enumerate(sample):
            w.writerow([i, r["group"], r["chapter"], r["site"], r["target"],
                        ctx.get((r["group"], r["chapter"], r["site"],
                                 r["target"]), "")])
    print(f"{len(sample)} fault rows sampled (seed {SEED}) of {len(rows)}")


def score():
    with open(VERDICTS) as f:
        verdicts = json.load(f)
    counts = Counter(verdicts.values())
    total = sum(counts.values())
    print(f"judged {total} rows (seed {SEED})")
    for k in ("genuine", "misread", "missed", "unclear"):
        print(f"  {k}: {counts.get(k, 0)} ({100.0 * counts.get(k, 0) / total:.1f}%)")


if __name__ == "__main__":
    (sheet if sys.argv[1] == "sheet" else score)()
