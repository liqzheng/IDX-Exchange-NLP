import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "week9"))
from compliance_cases import CASES  # noqa: E402
from compliance_checker import ComplianceChecker  # noqa: E402

checker = ComplianceChecker()


@pytest.mark.parametrize("text", [t for t, v in CASES if v])
def test_every_known_violation_is_an_error(text):
    # Recall must be 100%: no violation may pass
    assert checker.check_listing(text)["compliant"] is False


@pytest.mark.parametrize("text", [t for t, v in CASES if not v])
def test_clean_text_has_no_error(text):
    assert checker.check_listing(text)["compliant"] is True


def test_severity_levels():
    res = checker.check_listing("Exclusive neighborhood. Master bedroom upstairs.")
    sev = {f["severity"] for f in res["violations"]}
    assert sev == {"warning", "info"}
    assert res["compliant"] is True and res["needs_review"] is True


def test_finding_has_position_and_suggestion():
    text = "Lovely home, adults only."
    f = checker.check_listing(text)["violations"][0]
    assert text[f["start"]:f["end"]].lower() == "adults only"
    assert f["suggestion"]


def test_empty_text():
    assert checker.check_listing(None)["compliant"] is True