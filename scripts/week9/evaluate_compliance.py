"""Evaluate the compliance checker: recall and precision on labeled cases, then scan real listings."""
import os
import sys
from collections import Counter

import pandas as pd

sys.path.insert(0, "scripts/week9")
from compliance_cases import CASES  # noqa: E402
from compliance_checker import ComplianceChecker  # noqa: E402

LISTINGS = "data/processed/listing_sample.csv"
REVIEW_OUT = "data/processed/compliance_review.csv"


def evaluate_cases(checker):
    tp = fp = fn = tn = 0
    for text, is_violation in CASES:
        flagged = not checker.check_listing(text)["compliant"]
        if flagged and is_violation:
            tp += 1
        elif flagged and not is_violation:
            fp += 1
            print(f"  false alarm: {text}")
        elif not flagged and is_violation:
            fn += 1
            print(f"  MISSED: {text}")
        else:
            tn += 1
    recall = tp / (tp + fn) if tp + fn else 0
    precision = tp / (tp + fp) if tp + fp else 0
    print(f"labeled cases: {len(CASES)} ({tp + fn} violations, {fp + tn} clean)")
    print(f"recall    {recall:.0%}  (target 100%)  tp={tp} fn={fn}")
    print(f"precision {precision:.0%}  (target > 80%) fp={fp}")


def scan_listings(checker):
    if not os.path.exists(LISTINGS):
        print(f"\n{LISTINGS} not found; skipping the real-listing scan")
        return
    df = pd.read_csv(LISTINGS)
    rows, severity, category = [], Counter(), Counter()
    for r in df.to_dict("records"):
        for f in checker.check_listing(r.get("remarks"))["violations"]:
            severity[f["severity"]] += 1
            category[f["category"]] += 1
            text = str(r.get("remarks"))
            rows.append({"L_ListingID": r.get("L_ListingID"), "severity": f["severity"],
                         "category": f["category"], "phrase": f["phrase"],
                         "context": text[max(0, f["start"] - 60): f["end"] + 60],
                         "correct_flag": ""})   # fill by hand: yes / no
    print(f"\nscanned {len(df)} listings: {dict(severity)}")
    print("by category:", dict(category))
    pd.DataFrame(rows).to_csv(REVIEW_OUT, index=False)
    print(f"flags saved -> {REVIEW_OUT} (mark 'correct_flag' by hand to measure real precision)")


if __name__ == "__main__":
    checker = ComplianceChecker()
    evaluate_cases(checker)
    scan_listings(checker)