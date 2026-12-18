"""Summarize the 1,000 sample listings and show examples."""
import json
import sys

import pandas as pd

for p in ("scripts/week2", "scripts/week3", "scripts/week8"):
    sys.path.insert(0, p)
from entity_extractor import EntityExtractor  # noqa: E402
from summarizer import ListingSummarizer, lead_baseline  # noqa: E402
from text_cleaning import TextCleaner  # noqa: E402

FEATURE_CATEGORIES = ("exterior_features", "kitchen_features", "interior_features")

taxonomy = json.load(open("data/processed/taxonomy.json"))
features = [t["term"] for t in taxonomy["terms"] if t["category"] in FEATURE_CATEGORIES]
summarizer = ListingSummarizer(features, EntityExtractor(), TextCleaner())

df = pd.read_csv("data/processed/listing_sample.csv")
listings = df.to_dict("records")
df["summary"] = [summarizer.summarize(r) for r in listings]
df["lead2"] = [lead_baseline(r.get("remarks") or "") for r in listings]
df[["L_ListingID", "summary", "lead2"]].to_csv("data/processed/summaries.csv", index=False)

words = df["summary"].str.split().str.len()
print(f"summarized {len(df)} listings -> data/processed/summaries.csv")
print(f"summary length: mean {words.mean():.0f} words, max {words.max()}")
print(f"with a price: {df['summary'].str.contains(r'listed at').sum()} / {len(df)}")
print(f"with highlights: {df['summary'].str.contains('Highlights:').sum()} / {len(df)}")
for _, row in df.head(3).iterrows():
    print("\n---", row["L_ListingID"])
    print(row["summary"])