"""Build the Week 7 intent dataset: Week 1 queries + new labeled queries."""
import json
import os

import pandas as pd

WEEK1_PATH = "data/processed/sample_queries.json"
OUT_PATH = "data/processed/intent_queries.csv"
LABELS = ["browsing", "researching", "high_intent_inquiry"]

# Labeling rules (also in the Week 7 report):
# browsing            - a place, a home type, or one feature; no price limit and no time/action
# researching         - asks about the area or the market: schools, taxes, HOA, prices,
#                       trends, safety, commute, comparisons
# high_intent_inquiry - a price limit plus details, or time/action words
#                       (this weekend, move-in ready, pre-approved, open house, tour, offer, close by)
# Queries marked "# hard" were difficult to label; they are discussed in the report.
NEW_QUERIES = [
    # ---- browsing ----
    ("homes in Torrance", "browsing"),
    ("houses with a big yard in Ontario", "browsing"),
    ("condos near the water in Oceanside", "browsing"),
    ("show me townhomes in Chino Hills", "browsing"),
    ("what's for sale in Fremont", "browsing"),
    ("single-story homes in Santa Ana", "browsing"),
    ("craftsman style houses in Pasadena", "browsing"),
    ("homes with a guest house", "browsing"),
    ("anything nice in Huntington Beach", "browsing"),
    ("just looking around Chula Vista", "browsing"),
    ("modern homes with big windows", "browsing"),
    ("houses with a wraparound porch", "browsing"),
    ("lofts in downtown Los Angeles", "browsing"),
    ("homes on a hill in Walnut Creek", "browsing"),
    ("spanish style homes in Santa Barbara", "browsing"),
    ("condos in Mountain View", "browsing"),
    ("homes with a three car garage in Corona", "browsing"),
    ("ranch homes in Temecula", "browsing"),
    ("houses near the park in Sunnyvale", "browsing"),
    ("beach cottages in Laguna Beach", "browsing"),
    ("homes with a home gym", "browsing"),
    ("what do houses in Escondido look like", "browsing"),
    ("mid-century homes in Palm Springs", "browsing"),
    ("duplexes in Long Beach", "browsing"),
    ("homes with an ADU in San Jose", "browsing"),
    ("houses with a basement", "browsing"),
    ("show me listings in Milpitas", "browsing"),
    ("homes with lots of natural light in Berkeley", "browsing"),
    ("waterfront homes in Newport Beach", "browsing"),
    ("houses in Hayward", "browsing"),
    ("homes with solar in Riverside", "browsing"),
    ("cool homes in Santa Cruz", "browsing"),
    ("townhouses in Union City", "browsing"),
    ("3 bed homes in Irvine", "browsing"),  # hard: has details but no price or time
    ("2 bedroom condos in Glendale", "browsing"),  # hard
    ("houses with a pool in Fresno", "browsing"),
    ("victorian houses in San Francisco", "browsing"),
    ("homes near the golf course in Rancho Cucamonga", "browsing"),

    # ---- researching ----
    ("average HOA fees for condos in Irvine", "researching"),
    ("which neighborhoods in Pasadena have the best schools", "researching"),
    ("how have home prices changed in Fremont this year", "researching"),
    ("compare property taxes in Orange County and LA County", "researching"),
    ("best elementary schools in Torrance", "researching"),
    ("is Chula Vista a safe place to live", "researching"),
    ("median home price in Santa Ana", "researching"),
    ("are home prices going up in Riverside", "researching"),
    ("is it a buyer's market in San Francisco right now", "researching"),
    ("Sunnyvale vs Santa Clara for families", "researching"),
    ("how long is the commute from Tracy to San Jose", "researching"),
    ("what are Mello-Roos taxes in Irvine", "researching"),
    ("price per square foot in Huntington Beach", "researching"),
    ("which Bay Area cities have the lowest crime", "researching"),
    ("how much are closing costs in California", "researching"),
    ("what is the average HOA in Chino Hills", "researching"),
    ("is Temecula a good place to raise kids", "researching"),
    ("home value trends in Long Beach over 5 years", "researching"),
    ("how competitive is the Fremont housing market", "researching"),
    ("best neighborhoods in San Diego for young professionals", "researching"),
    ("which school district is better, Cupertino or Saratoga", "researching"),
    ("how much does flood insurance cost in Newport Beach", "researching"),
    ("average days on market for condos in Glendale", "researching"),
    ("what is the property tax rate in Santa Clara County", "researching"),
    ("is Escondido cheaper than Oceanside", "researching"),
    ("how far is Ontario from downtown LA by train", "researching"),
    ("rent vs buy in Mountain View", "researching"),
    ("which neighborhoods in Oakland are up and coming", "researching"),
    ("how much have prices dropped in Palm Springs", "researching"),
    ("walk score of neighborhoods in Berkeley", "researching"),
    ("average lot size in Walnut Creek", "researching"),
    ("are there many fixer uppers in Hayward", "researching"),
    ("what is the wildfire risk in Santa Barbara", "researching"),
    ("how do HOA fees in Laguna Beach compare to Newport", "researching"),
    ("which cities near Sacramento have the best schools", "researching"),
    ("cost of living in Rancho Cucamonga", "researching"),
    ("homes near good schools in Milpitas", "researching"),  # hard: could be browsing
    ("what do 3 bedroom homes cost in Corona", "researching"),  # hard: has details

    # ---- high_intent_inquiry ----
    ("pre-approved for 750k looking for a 3 bed in Corona", "high_intent_inquiry"),
    ("open houses this Saturday in Tustin under 1m", "high_intent_inquiry"),
    ("move-in ready 4 bed in Temecula under 800k", "high_intent_inquiry"),
    ("need to close by March on a condo in Long Beach", "high_intent_inquiry"),
    ("3br 2ba under 900k in Fremont", "high_intent_inquiry"),
    ("schedule a tour of 2 bed condos in Glendale under 650k", "high_intent_inquiry"),
    ("I want to make an offer on a house in Torrance this week", "high_intent_inquiry"),
    ("FHA loan approved, homes under 550k in Riverside", "high_intent_inquiry"),
    ("VA loan homes under 700k in Chula Vista", "high_intent_inquiry"),
    ("4 bedroom house under 1.5m in Sunnyvale ready to move in", "high_intent_inquiry"),
    ("open house tomorrow in Huntington Beach", "high_intent_inquiry"),
    ("need a 2 bedroom in Santa Ana by next month", "high_intent_inquiry"),
    ("townhouse under 800k in Union City with 2 car garage", "high_intent_inquiry"),
    ("cash buyer looking for a condo under 400k in Fresno", "high_intent_inquiry"),
    ("can I tour this home in Milpitas on Sunday", "high_intent_inquiry"),
    ("relocating in 30 days, 3 bed homes in Hayward under 1m", "high_intent_inquiry"),
    ("homes under 600k in Escondido with no HOA", "high_intent_inquiry"),
    ("pre-approved buyer, single family home in Ontario under 750k", "high_intent_inquiry"),
    ("new listings today in Mountain View under 2m", "high_intent_inquiry"),
    ("2 bed condo in Oceanside under 700k move-in ready", "high_intent_inquiry"),
    ("ready to buy a starter home in Rancho Cucamonga under 650k", "high_intent_inquiry"),
    ("book a showing for 5 bed homes in Irvine under 2m", "high_intent_inquiry"),
    ("which homes in Walnut Creek can close in 2 weeks", "high_intent_inquiry"),
    ("3 bed under 1.2m in Berkeley with a yard", "high_intent_inquiry"),
    ("my lease ends in January, condos in Pasadena under 800k", "high_intent_inquiry"),
    ("homes accepting backup offers in Santa Clara", "high_intent_inquiry"),
    ("contact an agent about homes under 900k in San Jose", "high_intent_inquiry"),
    ("price reduced homes in Long Beach under 850k", "high_intent_inquiry"),
    ("open house this weekend in Palm Springs", "high_intent_inquiry"),
    ("2 bed 2 bath condo under 500k in Sacramento available now", "high_intent_inquiry"),
    ("first time buyer pre-approved for 600k in Riverside", "high_intent_inquiry"),
    ("house with ADU under 1.3m in San Jose, want to tour this week", "high_intent_inquiry"),
    ("4br under 1m in Corona with pool", "high_intent_inquiry"),
    ("homes I can see today in Santa Barbara", "high_intent_inquiry"),
    ("buying before the school year starts, 3 bed in Cupertino under 2.5m", "high_intent_inquiry"),
    ("homes under 700k in Laguna Niguel", "high_intent_inquiry"),  # hard: price only
    ("condo in Oakland under 600k", "high_intent_inquiry"),  # hard: price only
    ("seller financing homes in Fresno", "high_intent_inquiry"),
]


def load_week1():
    with open(WEEK1_PATH) as f:
        items = json.load(f)["queries"]
    return pd.DataFrame(items)[["query", "intent"]]


def main():
    week1 = load_week1()
    new = pd.DataFrame(NEW_QUERIES, columns=["query", "intent"])
    df = pd.concat([week1, new], ignore_index=True)

    # Clean up: strip spaces, drop exact duplicates, check labels
    df["query"] = df["query"].str.strip()
    df = df.drop_duplicates(subset="query").reset_index(drop=True)
    bad = df[~df["intent"].isin(LABELS)]
    if len(bad):
        raise ValueError(f"Unknown labels:\n{bad}")

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    df.to_csv(OUT_PATH, index=False)

    print(f"saved {len(df)} queries -> {OUT_PATH}")
    print(df["intent"].value_counts())


if __name__ == "__main__":
    main()