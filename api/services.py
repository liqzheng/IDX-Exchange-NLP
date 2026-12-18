"""Loads every NLP component from Weeks 2-9 once and offers the functions the API needs."""
import json
import os
import re
import sys
from functools import lru_cache

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for week in ("week2", "week3", "week4", "week5", "week6", "week7", "week8", "week9"):
    sys.path.insert(0, os.path.join(ROOT, "scripts", week))

from answerability import AnswerabilityChecker  # noqa: E402
from compliance_checker import ComplianceChecker  # noqa: E402
from entity_extractor import EntityExtractor  # noqa: E402
from intent_classifier import QueryIntentClassifier  # noqa: E402
from query_parser import QueryParser  # noqa: E402
from schema_validator import SchemaValidator  # noqa: E402
from signal_extractor import SignalExtractor  # noqa: E402
from summarizer import ListingSummarizer  # noqa: E402
from text_cleaning import TextCleaner  # noqa: E402

FEATURE_CATEGORIES = ("exterior_features", "kitchen_features", "interior_features")


def tokenize(text):
    return re.findall(r"[a-z0-9]+", str(text).lower())


def missing(x):
    return x is None or (isinstance(x, float) and x != x)


class Services:
    def __init__(self, taxonomy_path, schema_path, listings_path, intent_model_path,
                 search_mode="semantic"):
        with open(taxonomy_path) as f:
            taxonomy = json.load(f)
        terms = [t["term"] for t in taxonomy["terms"]]
        features = [t["term"] for t in taxonomy["terms"] if t["category"] in FEATURE_CATEGORIES]

        self.cleaner = TextCleaner()
        self.entities = EntityExtractor(taxonomy_path)
        self.signals = SignalExtractor(taxonomy, self.entities, self.cleaner)
        self.validator = SchemaValidator(schema_path)
        self.parser = QueryParser(self.validator.schema["valid_cities"])
        self.summarizer = ListingSummarizer(features, self.entities, self.cleaner)
        self.compliance = ComplianceChecker()
        self.answerability = AnswerabilityChecker(self.parser, self.validator, terms)
        self.intent = (QueryIntentClassifier.load(intent_model_path)
                       if os.path.exists(intent_model_path) else None)

        # Listings to search (the 1,000-listing sample from Week 1)
        self.listings = (pd.read_csv(listings_path) if os.path.exists(listings_path)
                         else pd.DataFrame(columns=["L_ListingID", "L_City", "beds", "baths",
                                                    "price", "remarks"]))
        self.listings["remarks"] = self.listings["remarks"].fillna("")
        self.search_mode = search_mode
        self._build_index()

    # ---------- search index ----------
    def _build_index(self):
        remarks = self.listings["remarks"].tolist()
        self.semantic, self.bm25 = None, None
        if not remarks:
            return
        if self.search_mode == "semantic":
            from semantic_search import SemanticSearcher   # Week 5 (loads the embedding model)
            self.semantic = SemanticSearcher()
            self.semantic.build_index(remarks)
        else:
            from rank_bm25 import BM25Okapi
            self.bm25 = BM25Okapi([tokenize(r) for r in remarks])

    def _rank(self, query):
        """Return (row index, score) for every listing, best first."""
        n = len(self.listings)
        if self.semantic is not None:
            return self.semantic.search(query, top_k=n)
        scores = self.bm25.get_scores(tokenize(query))
        order = scores.argsort()[::-1]
        return [(int(i), float(scores[i])) for i in order]

    def _filter_mask(self, filters):
        """Week 4 filters applied to the listing table (True = keep)."""
        df = self.listings
        mask = pd.Series(True, index=df.index)
        if "price_max" in filters:
            mask &= df["price"] <= filters["price_max"]
        if "price_min" in filters:
            mask &= df["price"] >= filters["price_min"]
        if "bedrooms" in filters:
            mask &= df["beds"] == filters["bedrooms"]
        if "bedrooms_min" in filters:
            mask &= df["beds"] >= filters["bedrooms_min"]
        if "bedrooms_max" in filters:
            mask &= df["beds"] <= filters["bedrooms_max"]
        if "bathrooms" in filters:
            mask &= df["baths"] == filters["bathrooms"]
        if "bathrooms_min" in filters:
            mask &= df["baths"] >= filters["bathrooms_min"]
        if "city" in filters:
            mask &= df["L_City"].astype(str).str.lower() == filters["city"].lower()
        text = df["remarks"].str.lower()
        for name in filters.get("amenities", []):
            mask &= text.str.contains(name, regex=False)
        for name in filters.get("no_amenities", []):
            mask &= ~text.str.contains(name, regex=False)
        return mask

    # ---------- functions used by the endpoints ----------
    def search(self, query, top_k):
        filters = self.parser.parse(query)
        if self.listings.empty:
            return filters, [], "No listings are loaded."
        mask = self._filter_mask(filters)
        results = []
        for i, score in self._rank(query):
            if not mask.iloc[i]:
                continue
            row = self.listings.iloc[i]
            record = row.to_dict()
            results.append({
                "listing_id": str(row["L_ListingID"]),
                "city": None if missing(row.get("L_City")) else str(row["L_City"]),
                "beds": None if missing(row.get("beds")) else float(row["beds"]),
                "baths": None if missing(row.get("baths")) else float(row["baths"]),
                "price": None if missing(row.get("price")) else float(row["price"]),
                "score": round(float(score), 4),
                "summary": self.summarizer.summarize(record),
            })
            if len(results) == top_k:
                break
        if results:
            message = f"{len(results)} listings found."
        else:
            _, message = self.answerability.check_post_query(filters, pd.DataFrame())
        return filters, results, message

    def classify(self, query):
        intent, confidence = self.intent.predict(query)
        return intent, confidence, self.intent.predict_proba(query)


@lru_cache(maxsize=1)
def get_services():
    """Built once per server process; every request reuses the same objects."""
    data = os.path.join(ROOT, "data")
    return Services(
        taxonomy_path=os.getenv("TAXONOMY_PATH", os.path.join(data, "processed", "taxonomy.json")),
        schema_path=os.getenv("SCHEMA_PATH", os.path.join(data, "schema.json")),
        listings_path=os.getenv("LISTINGS_PATH", os.path.join(data, "processed", "listing_sample.csv")),
        intent_model_path=os.getenv("INTENT_MODEL_PATH", os.path.join(data, "models", "intent_classifier.joblib")),
        search_mode=os.getenv("SEARCH_MODE", "semantic"),
    )
