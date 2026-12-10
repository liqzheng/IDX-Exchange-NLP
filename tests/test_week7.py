import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "week7"))
from intent_classifier import UNCERTAIN, QueryIntentClassifier  # noqa: E402

# Tiny training set so the tests do not depend on data/ (not in the repo)
QUERIES = [
    "show me homes in San Diego", "condos in Los Angeles", "homes with a view",
    "townhouses in Sacramento", "houses with pools near San Francisco",
    "best school districts in Orange County", "average home price in Sacramento",
    "areas with low property taxes", "compare HOA fees in Irvine", "is Pasadena a good place to live",
    "pre-approved for 850k ready to buy", "move-in ready homes under 1.2m",
    "open house this weekend under 900k", "need to close by March",
    "first-time buyer ready to close under 500k",
]
LABELS = ["browsing"] * 5 + ["researching"] * 5 + ["high_intent_inquiry"] * 5


@pytest.fixture(scope="module")
def clf():
    return QueryIntentClassifier().train(QUERIES, LABELS)


def test_classes_come_from_model(clf):
    # sklearn sorts classes; the template's fixed label order would be wrong
    assert clf.classes == sorted(set(LABELS))


def test_probabilities_sum_to_one(clf):
    probs = clf.predict_proba("homes in Irvine")
    assert set(probs) == set(LABELS)
    assert abs(sum(probs.values()) - 1) < 1e-6


def test_predict_returns_label_and_confidence(clf):
    intent, conf = clf.predict("pre-approved and ready to close under 700k")
    assert intent in LABELS + [UNCERTAIN]
    assert 0 <= conf <= 1


def test_clear_examples(clf):
    assert clf.predict("best school districts in Irvine")[0] == "researching"
    assert clf.predict("move-in ready homes under 900k, ready to close")[0] == "high_intent_inquiry"


def test_threshold_gives_uncertain():
    strict = QueryIntentClassifier(threshold=0.99).train(QUERIES, LABELS)
    assert strict.predict("homes")[0] == UNCERTAIN


def test_save_and_load(clf, tmp_path):
    path = tmp_path / "model.joblib"
    clf.save(path)
    loaded = QueryIntentClassifier.load(path)
    assert loaded.predict_proba("homes in Irvine") == pytest.approx(clf.predict_proba("homes in Irvine"))