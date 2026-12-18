import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "week8"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "week4"))
from answerability import AnswerabilityChecker  # noqa: E402
from query_parser import QueryParser  # noqa: E402
from rouge import lcs_length, rouge_l  # noqa: E402
from summarizer import ListingSummarizer, lead_baseline, split_sentences  # noqa: E402

FEATURES = ["pool", "granite countertops", "hardwood floors", "fireplace"]
REMARKS = ("Welcome home! This updated home has hardwood floors and granite countertops. "
           "The backyard has a sparkling pool and a covered patio. Call the agent for a showing.")
LISTING = {"L_City": "Irvine", "beds": 3.0, "baths": 2.5, "price": 899000.0, "remarks": REMARKS}


# ---------- ROUGE-L ----------
def test_lcs():
    assert lcs_length("a b c d".split(), "a c d e".split()) == 3


def test_rouge_identical_and_empty():
    assert rouge_l("three bed home", "three bed home")["f1"] == pytest.approx(1.0)
    assert rouge_l("", "three bed home")["f1"] == 0.0


def test_rouge_partial():
    # LCS("the cat sat", "the cat ran") = 2 -> P = R = 2/3
    assert rouge_l("the cat sat", "the cat ran")["f1"] == pytest.approx(2 / 3)


# ---------- summarizer ----------
@pytest.fixture
def summarizer():
    return ListingSummarizer(FEATURES)


def test_split_sentences():
    # "Welcome home!" has fewer than 4 words, so it is dropped
    assert len(split_sentences(REMARKS)) == 3


def test_summary_has_required_parts(summarizer):
    s = summarizer.summarize(LISTING)
    assert "3 bed" in s and "2.5 bath" in s
    assert "Irvine" in s and "$899,000" in s
    assert "Highlights: hardwood floors and granite countertops." in s


def test_fluff_sentences_are_skipped(summarizer):
    s = summarizer.extractive_summary(REMARKS)
    assert "Call the agent" not in s and "Welcome" not in s


def test_missing_fields(summarizer):
    s = summarizer.summarize({"L_City": None, "beds": None, "baths": None, "price": None,
                              "remarks": "Nice place with a pool in a quiet area."})
    assert s.startswith("Home.")
    assert "$" not in s
def test_long_remarks_without_periods_are_cut(summarizer):
    remarks = " ".join(["great home with a pool and a big yard near the park"] * 30)
    s = summarizer.summarize({"L_City": "Fresno", "beds": 3, "baths": 2, "price": 500000,
                              "remarks": remarks})
    assert len(s.split()) < 50
    assert s.endswith("...")


def test_lead_baseline():
    assert lead_baseline(REMARKS, n=1).startswith("This updated home")


# ---------- answerability ----------
class FakeValidator:
    def validate_query(self, filters):
        if filters.get("city") == "Atlantis":
            return False, ["City 'Atlantis' not found in database"]
        return True, []


@pytest.fixture
def checker():
    return AnswerabilityChecker(QueryParser(["Irvine", "Atlantis"]), FakeValidator(), FEATURES)


def test_not_real_estate(checker):
    assert checker.check_pre_query("what is the weather today")["answerable"] is False


def test_invalid_city(checker):
    res = checker.check_pre_query("homes in Atlantis")
    assert res["answerable"] is False and "Atlantis" in res["reason"]


def test_partly_supported(checker):
    res = checker.check_pre_query("3 bed homes in Irvine near good schools with low HOA")
    assert res["answerable"] is True
    assert set(res["not_supported"]) == {"school ratings", "HOA fees"}


def test_post_query_empty_gives_tips(checker):
    ok, msg = checker.check_post_query({"price_max": 100000, "city": "Irvine"}, pd.DataFrame())
    assert ok is False and "raise the maximum price" in msg


def test_post_query_found(checker):
    ok, _ = checker.check_post_query({}, pd.DataFrame({"price": [1]}))
    assert ok is True