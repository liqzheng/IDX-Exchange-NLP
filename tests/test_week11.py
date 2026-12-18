"""Week 11 tests: run the Streamlit demo with a fake API (no server needed)."""
import os
from unittest.mock import patch

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = os.path.join(os.path.dirname(__file__), "..", "demo", "app.py")

FAKE = {
    "/health": {"status": "ok"},
    "/understand-query": {"query": "q", "filters": {}, "intent": "browsing", "confidence": 0.8,
                          "answerable": True, "reason": "", "not_supported": ["school ratings"]},
    "/search": {"query": "q", "filters": {"bedrooms": 3}, "count": 1, "message": "1 listings found.",
                "results": [{"listing_id": "7", "city": "Irvine", "beds": 3.0, "baths": 2.0,
                             "price": 650000.0, "score": 0.61,
                             "summary": "3 bed, 2 bath home in Irvine listed at $650,000."}]},
    "/summarize": {"summary": "3 bed, 2 bath home in Irvine listed at $899,000."},
    "/extract-entities": {"entities": {"bedrooms": 3}, "amenities": ["pool"],
                          "condition_keywords": [], "financing_terms": [], "location_features": []},
    "/check-compliance": {"compliant": False, "needs_review": False,
                          "counts": {"error": 1, "warning": 0, "info": 0},
                          "violations": [{"category": "familial_status", "severity": "error",
                                          "phrase": "Adults only", "start": 0, "end": 11,
                                          "message": "Limits housing to adults.",
                                          "suggestion": "Remove."}]},
    "/stats": {"uptime_seconds": 5, "requests": 4, "avg_latency_ms": 12.5,
               "by_endpoint": {"/search": 2, "/health": 2}, "rate_limited": 0,
               "cache": {"hits": 1, "misses": 1, "size": 1}},
}


class FakeResponse:
    def __init__(self, url):
        path = "/" + url.split("/", 3)[3]
        self.status_code = 200
        self._json = FAKE[path]
        self.text = ""

    def json(self):
        return self._json


def fake_get(url, **kwargs):
    return FakeResponse(url)


def fake_post(url, json=None, **kwargs):
    return FakeResponse(url)


@pytest.fixture
def app():
    with patch("requests.get", fake_get), patch("requests.post", fake_post):
        yield AppTest.from_file(APP, default_timeout=30).run()


def test_page_loads(app):
    assert not app.exception
    assert any("API is running" in s.value for s in app.success)


def test_search_shows_results(app):
    with patch("requests.get", fake_get), patch("requests.post", fake_post):
        next(t for t in app.text_input if t.label == "Search").set_value("3 bed in Irvine").run()
        next(b for b in app.button if b.label == "Search").click().run()
    assert not app.exception
    assert any("$650,000" in m.value for m in app.markdown)
    assert any("school ratings" in i.value for i in app.info)


def test_analyze_marks_problem_phrase(app):
    with patch("requests.get", fake_get), patch("requests.post", fake_post):
        next(b for b in app.button if b.label == "Analyze").click().run()
    assert not app.exception
    assert any("<mark" in m.value for m in app.markdown)
    assert any("1 error(s)" in e.value for e in app.error)


def test_metrics_tab(app):
    labels = {m.label: m.value for m in app.metric}
    assert labels["Cache hit rate"] == "50%"
    assert labels["Requests"] == "4"
