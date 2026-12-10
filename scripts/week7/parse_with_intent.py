"""Combine the Week 4 query parser with the Week 7 intent classifier."""
import json
import sys

sys.path.insert(0, "scripts/week4")
sys.path.insert(0, "scripts/week7")
from intent_classifier import QueryIntentClassifier  # noqa: E402
from query_parser import QueryParser  # noqa: E402

MODEL_PATH = "data/models/intent_classifier.joblib"


class QueryUnderstanding:
    def __init__(self, cities, model_path=MODEL_PATH):
        self.parser = QueryParser(cities)
        self.intent = QueryIntentClassifier.load(model_path)

    def understand(self, query):
        intent, confidence = self.intent.predict(query)
        return {
            "query": query,
            "filters": self.parser.parse(query),
            "intent": intent,
            "confidence": round(confidence, 2),
        }


if __name__ == "__main__":
    cities = json.load(open("data/schema.json"))["valid_cities"]
    qu = QueryUnderstanding(cities)
    for q in ["homes in Irvine",
              "best school districts in Irvine",
              "move-in ready 3 bed under 900k in Irvine",
              "homes in Irvine with a pool"]:
        print(json.dumps(qu.understand(q)))