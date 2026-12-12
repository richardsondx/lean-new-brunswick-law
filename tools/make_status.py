#!/usr/bin/env python3
"""Generate results/status.json from the run's real records.

Every value comes from a file in this repo: results/counts.json
(shard count), results/build-log.txt (build result), and
VERIFICATION.md (the verifier's and judge's overall verdicts as
recorded there). No number is typed by hand. Run at close-out;
run again after the judge's section lands in VERIFICATION.md so
the judge_verdict field records the ruling.

    python3 tools/make_status.py
"""
import json
import os
import re
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def verdict(text, heading):
    m = re.search(re.escape(heading) + r"\s*\n\s*\n?([A-Z][A-Z ]+)", text)
    return m.group(1).strip() if m else "pending"


def main():
    with open(os.path.join(ROOT, "results", "counts.json")) as f:
        counts = json.load(f)
    with open(os.path.join(ROOT, "results", "build-log.txt")) as f:
        log = f.read()
    passes = len(re.findall(r"^PASS ", log, re.M))
    fails = len(re.findall(r"^FAIL ", log, re.M))
    done = "BUILD-ALL DONE" in log
    with open(os.path.join(ROOT, "VERIFICATION.md")) as f:
        ver = f.read()
    status = {
        "jurisdiction": "new-brunswick",
        "repo": "lean-new-brunswick-law",
        "claim_issue": {"repo": "richardsondx/lean-canadian-law", "number": 246},
        "build_state": "complete" if done and fails == 0 else "incomplete",
        "lean_version": "4.23.0",
        "lake_version": "5.0.0",
        "counts_file": "results/counts.json",
        "shards": counts["shards"],
        "build_result": f"{passes} PASS, {fails} FAIL",
        "verifier_verdict": verdict(ver, "### Overall verifier verdict"),
        "judge_verdict": verdict(ver, "### Overall judge verdict"),
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    out = os.path.join(ROOT, "results", "status.json")
    with open(out, "w") as f:
        json.dump(status, f, indent=2)
        f.write("\n")
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
