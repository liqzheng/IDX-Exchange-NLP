import json
import os
import sys

import pandas as pd
import pytest
from fastapi.testclient import TestClient

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from api import main  # noqa: E402
from api.cache import RateLimiter, TTLCache  # noqa: E402
from api.services import Services, get_services  # noqa: E402
from intent_classifier import QueryIntentClassifier  # noqa: E402  (path added by api.services)

TAXONOMY = {"categories": ["exterior_features", "kitchen_features", "condition_quality",
                           "financial_terms", "location_neighborhood"],
            "terms": [{"id": "T1", "term": "pool", "category": "exterior_features"},
                      {"id": "T2", "term": "granite countertops", "category": "kitchen_features"},
                      {"id": "T3", "term": "move-in ready", "category": "condition_quality"},
                      {"id": "T4", "term": "seller financing", "category": "financial_terms"},
                      {"id": "T5", "term": "quiet neighborhood", "category": "location_neighborhood"}]}
LISTINGS = [
    (1, "Irvine", 3, 2, 650000, "Move-in ready home with a pool and granite countertops."),
    (2, "Irvine", 3, 2, 900000, "Large home with a pool near parks."),
    (3, "Irvine", 2, 1, 500000, "Cozy condo in a quiet neighborhood, no pool."),
    (4, "Fremont", 3, 2, 600000, "Updated home with a pool and big yard."),
    (5, "Irvine", 4, 3, 690000, "Family home with granite countertops and a big kitchen."),
]
QUERIES = ["homes in Irvine", "condos in Fremont", "houses with a view",
           "best schools in Irvine", "average price in Fremont", "property taxes in Irvine",
           "pre-approved 3 bed under 700k", "open house this weekend", "ready to buy under 900k"]
LABELS = ["browsing"] * 3 + ["researching"] * 3 + ["high_intent_inquiry"] * 3


@pytest.fixture(scope="module")
def services(tmp_path_factory):
    d = tmp_path_factory.mktemp("data")
    (d / "taxonomy.json").write_text(json.dumps(TAXONOMY))
    pd.DataFrame(LISTINGS, columns=["L_ListingID", "L_City", "beds", "baths", "price", "remarks"]
                 ).to_csv(d / "listings.csv", index=False)
    QueryIntentClassifier().train(QUERIES, LABELS).save(d / "intent.joblib")
    return Services(taxonomy_path=str(d / "taxonomy.json"),
                    schema_path=os.path.join(ROOT, "data", "schema.json"),
                    listings_path=str(d / "listings.csv"),
                    intent_model_path=str(d / "intent.joblib"),
                    search_mode="bm25")   # BM25 in tests: no model download


@pytest.fixture
def client(services):
    main.app.dependency_overrides[get_services] = lambda: services
    main.cache.clear()
    main.limiter = RateLimiter(max_requests=1000)   # tests send many requests quickly
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_parse_query(client):
    r = client.post("/parse-query", json={"query": "3 bed under 700k in Irvine with a pool"})
    body = r.json()
    assert r.status_code == 200
    assert body["filters"] == {"price_max": 700000, "bedrooms": 3, "city": "Irvine",
                               "amenities": ["pool"]}
    assert body["valid"] is True
    assert "%s" in body["sql"] and 700000 in body["params"]


def test_sql_injection_stays_in_params(client):
    bad = "homes in Irvine'; DROP TABLE rets_property; --"
    body = client.post("/parse-query", json={"query": bad}).json()
    assert "DROP" not in body["sql"]


def test_validation_rejects_bad_requests(client):
    assert client.post("/parse-query", json={"query": ""}).status_code == 422
    assert client.post("/search", json={"query": "homes", "top_k": 500}).status_code == 422
    assert client.post("/search", json={"top_k": 5}).status_code == 422


def test_classify_intent(client):
    body = client.post("/classify-intent", json={"query": "best schools in Irvine"}).json()
    assert body["intent"] in {"browsing", "researching", "high_intent_inquiry", "uncertain"}
    assert abs(sum(body["probabilities"].values()) - 1) < 0.01


def test_understand_query(client):
    body = client.post("/understand-query",
                       json={"query": "3 bed homes in Irvine near good schools"}).json()
    assert body["answerable"] is True
    assert "school ratings" in body["not_supported"]
    assert body["filters"]["city"] == "Irvine"


def test_search_applies_filters(client):
    body = client.post("/search", json={"query": "3 bed under 700k in Irvine with a pool",
                                        "top_k": 5}).json()
    assert body["count"] == 1
    hit = body["results"][0]
    assert hit["listing_id"] == "1" and hit["price"] <= 700000
    assert "Irvine" in hit["summary"]


def test_search_no_results_gives_tips(client):
    body = client.post("/search", json={"query": "3 bed under 100k in Irvine"}).json()
    assert body["count"] == 0
    assert "raise the maximum price" in body["message"]


def test_extract_entities(client):
    text = "Move-in ready 3br/2ba w/ pool, 1,850 sqft. Seller financing available."
    body = client.post("/extract-entities", json={"text": text}).json()
    assert body["entities"]["bedrooms"] == 3 and body["entities"]["sqft"] == 1850
    assert "pool" in body["amenities"]
    assert "move-in ready" in body["condition_keywords"]
    assert "seller financing" in body["financing_terms"]


def test_summarize(client):
    body = client.post("/summarize", json={"remarks": "Bright home with a pool and granite "
                                           "countertops. Close to parks and shops.",
                                           "city": "Irvine", "beds": 3, "baths": 2,
                                           "price": 899000}).json()
    assert body["summary"].startswith("3 bed, 2 bath home in Irvine listed at $899,000.")


def test_check_compliance(client):
    body = client.post("/check-compliance", json={"text": "Perfect for singles! Adults only."}).json()
    assert body["compliant"] is False
    assert body["counts"]["error"] == 2


def test_cache_hit(client):
    payload = {"text": "Quiet condo near the park."}
    client.post("/check-compliance", json=payload)
    client.post("/check-compliance", json=payload)
    assert main.cache.hits >= 1


def test_rate_limit(client):
    main.limiter = RateLimiter(max_requests=10, window=1.0)
    codes = [client.get("/health").status_code for _ in range(12)]
    assert codes.count(429) >= 1
    assert codes[:10] == [200] * 10


def test_stats(client):
    client.get("/health")
    body = client.get("/stats").json()
    assert body["requests"] >= 1 and "cache" in body


def test_openapi_docs(client):
    paths = client.get("/openapi.json").json()["paths"]
    for p in ["/search", "/parse-query", "/extract-entities", "/summarize", "/check-compliance",
              "/classify-intent", "/understand-query", "/stats", "/health"]:
        assert p in paths


# ---------- cache and limiter on their own ----------
def test_ttl_cache_expires():
    c = TTLCache(ttl=0)
    c.set("a", 1)
    assert c.get("a") is None


def test_ttl_cache_evicts_oldest():
    c = TTLCache(ttl=60, max_size=2)
    c.set("a", 1); c.set("b", 2); c.set("c", 3)
    assert c.get("a") is None and c.get("c") == 3


def test_rate_limiter_window():
    r = RateLimiter(max_requests=2, window=1.0)
    assert r.allow("ip", now=0.0) and r.allow("ip", now=0.1)
    assert not r.allow("ip", now=0.2)
    assert r.allow("ip", now=1.05)     # the first request left the window
