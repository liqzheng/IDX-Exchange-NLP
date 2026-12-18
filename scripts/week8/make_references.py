"""Export listings for hand-written reference summaries (run once, then fill the CSV)."""
import os

import pandas as pd

OUT = "data/processed/summary_references.csv"
N_DEV, N_TEST = 10, 20

if os.path.exists(OUT):
    raise SystemExit(f"{OUT} already exists; delete it first if you want a new sample")

df = pd.read_csv("data/processed/listing_sample.csv").dropna(subset=["remarks"])
sample = df.sample(n=N_DEV + N_TEST, random_state=8).reset_index(drop=True)
sample["split"] = ["dev"] * N_DEV + ["test"] * N_TEST
sample["reference"] = ""   # write 2-3 sentences by hand: beds/baths, price, city, top features
cols = ["L_ListingID", "split", "L_City", "beds", "baths", "price", "remarks", "reference"]
sample[cols].to_csv(OUT, index=False)
print(f"wrote {len(sample)} listings -> {OUT}; fill the 'reference' column by hand")