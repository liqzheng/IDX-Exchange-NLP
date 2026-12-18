"""Example: run the compliance check when an agent submits a listing."""
import sys

sys.path.insert(0, "scripts/week9")
from compliance_checker import ComplianceChecker  # noqa: E402

checker = ComplianceChecker()


def submit_listing(listing_id, remarks):
    result = checker.check_listing(remarks)
    if not result["compliant"]:
        status = "rejected"                       # errors: the agent must edit the text
    elif result["needs_review"]:
        status = "pending_review"                 # warnings: a compliance person decides
    else:
        status = "published"                      # clean, or info notes only
    return {"listing_id": listing_id, "status": status,
            "issues": [{"severity": f["severity"], "phrase": f["phrase"],
                        "message": f["message"], "suggestion": f["suggestion"]}
                       for f in result["violations"]]}


if __name__ == "__main__":
    examples = [
        ("A1", "Bright 3 bedroom home with a primary suite and a big yard. Near the park."),
        ("A2", "Cozy condo in an exclusive neighborhood, close to the church."),
        ("A3", "Perfect for singles! Adults only, no Section 8."),
    ]
    for lid, text in examples:
        out = submit_listing(lid, text)
        print(f"\n{lid}: {out['status']}")
        for issue in out["issues"]:
            print(f"  [{issue['severity']}] '{issue['phrase']}': {issue['message']} -> {issue['suggestion']}")