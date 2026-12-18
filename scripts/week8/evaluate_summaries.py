"""ROUGE-L against hand-written references, plus a sheet for human ratings."""
import json
import os
import sys

import pandas as pd

for p in ("scripts/week2", "scripts/week3", "scripts/week8"):
    sys.path.insert(0, p)
from entity_extractor import EntityExtractor  # noqa: E402
from rouge import rouge_l  # noqa: E402
from summarizer import ListingSummarizer, lead_baseline  # noqa: E402
from text_cleaning import TextCleaner  # noqa: E402

REF_PATH = "data/processed/summary_references.csv"
HUMAN_PATH = "data/processed/human_eval.csv"
FEATURE_CATEGORIES = ("exterior_features", "kitchen_features", "interior_features")


def main(split="test"):
    taxonomy = json.load(open("data/processed/taxonomy.json"))
    features = [t["term"] for t in taxonomy["terms"] if t["category"] in FEATURE_CATEGORIES]
    summarizer = ListingSummarizer(features, EntityExtractor(), TextCleaner())

    refs = pd.read_csv(REF_PATH)
    refs = refs[(refs["split"] == split) & refs["reference"].fillna("").str.strip().ne("")]
    if refs.empty:
        raise SystemExit(f"no references for split '{split}' yet; fill {REF_PATH} first")

    rows = []
    for r in refs.to_dict("records"):
        ours = summarizer.summarize(r)
        lead = lead_baseline(r["remarks"])
        rows.append({"id": r["L_ListingID"], "summary": ours,
                     "ours_f1": rouge_l(ours, r["reference"])["f1"],
                     "lead2_f1": rouge_l(lead, r["reference"])["f1"]})
    res = pd.DataFrame(rows)

    print(f"split = {split}, {len(res)} listings")
    print(f"ROUGE-L F1  ours: {res['ours_f1'].mean():.3f}   lead-2 baseline: {res['lead2_f1'].mean():.3f}")
    print("\nlowest 3 (read these by hand):")
    for _, row in res.nsmallest(3, "ours_f1").iterrows():
        print(f"  {row['id']}  F1={row['ours_f1']:.2f}  {row['summary'][:120]}")

    # Human evaluation sheet: rate each test summary 1-5
    if split == "test":
        if not os.path.exists(HUMAN_PATH):
            sheet = res[["id", "summary"]].copy()
            for col in ("accurate", "readable", "useful"):
                sheet[col] = ""
            sheet.to_csv(HUMAN_PATH, index=False)
            print(f"\nwrote {HUMAN_PATH}: rate accurate / readable / useful from 1 to 5")
        else:
            sheet = pd.read_csv(HUMAN_PATH)
            print("\nhuman ratings (mean of 1-5):")
            for col in ("accurate", "readable", "useful"):
                print(f"  {col}: {pd.to_numeric(sheet[col], errors='coerce').mean():.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")