"""Fair Housing compliance checker (Week 9): flag listing text that may show a preference
for or against people in a protected class. Not legal advice; a human reviews every flag."""
import re

ERROR, WARNING, INFO = "error", "warning", "info"
RELIGIONS = r"(?:christian|catholic|jewish|muslim|moslem|hindu|buddhist|mormon|protestant)"
GROUPS = r"(?:white|black|hispanic|latino|asian|caucasian|mexican|chinese|indian|korean)"

# Each rule: category, severity, regex, message, suggestion
RULES = [
    # ---- familial status (children under 18) ----
    ("familial_status", ERROR, r"\bno (?:kids|children|minors|teenagers|families)\b",
     "Excludes families with children.", "Describe the property, not who may live there."),
    ("familial_status", ERROR, r"\badults? only\b|\bonly adults\b|\badult (?:building|community)\b",
     "Limits housing to adults.", "Remove; only legal 55+ housing may limit by age."),
    ("familial_status", ERROR, r"\b(?:perfect|ideal|great) for (?:singles|a single person|couples|a couple)\b"
     r"|\b(?:singles|couples) only\b",
     "Shows a preference for people without children.", "Say what the home offers, e.g. 'cozy 1 bedroom'."),
    ("familial_status", WARNING, r"\bempty nesters?\b|\bno room for kids\b",
     "May discourage families with children.", "Describe the size of the home instead."),

    # ---- disability ----
    ("disability", ERROR, r"\bno wheelchairs?\b|\bno (?:handicapped|disabled)\b",
     "Excludes people with disabilities.", "Describe access features instead, e.g. 'no elevator'."),
    ("disability", ERROR, r"\bmust be (?:able[- ]bodied|able to (?:walk|climb|use stairs))\b"
     r"|\bable[- ]bodied (?:only|tenants|buyers)\b|\bno (?:mentally ill|mental illness)\b",
     "Requires a physical or mental ability.", "Describe the property, e.g. 'third-floor walk-up'."),
    ("disability", INFO, r"\bhandicap(?:ped)? accessible\b",
     "Older wording.", "Prefer 'accessible' or 'wheelchair accessible'."),

    # ---- race, color, national origin ----
    ("race_national_origin", ERROR, GROUPS + r" (?:only|neighborhood|community|area|families|buyers|tenants)\b"
     r"|\b(?:whites|blacks|caucasians) only\b",
     "Refers to the race or national origin of residents.", "Remove; describe the home and amenities."),
    ("race_national_origin", ERROR, r"\b(?:english speakers? only|must speak english|no (?:immigrants|foreigners))\b",
     "Limits buyers or renters by national origin or language.", "Remove."),
    ("race_national_origin", WARNING, r"\b(?:ethnic|integrated|diverse) (?:neighborhood|area|community)\b",
     "Describes residents, not the property.", "Describe amenities or landmarks instead."),

    # ---- religion ----
    ("religion", ERROR, r"\b" + RELIGIONS + r" (?:community|neighborhood|home|family|families|tenants|buyers|only)\b",
     "Shows a religious preference.", "Remove; you may name a place of worship as a landmark."),
    ("religion", INFO, r"\b(?:near|walk to|close to|across from) (?:the |a )?(?:church|synagogue|mosque|temple)\b",
     "A place of worship used as a landmark is usually fine.", "Keep it factual; no preference."),

    # ---- sex and marital status ----
    ("sex_marital", ERROR, r"\b(?:male|female|men|women|man|woman) only\b|\bno (?:men|women|males|females)\b"
     r"|\bmarried couples? only\b",
     "Limits by sex or marital status.", "Remove."),
    ("sex_marital", WARNING, r"\bbachelor pad\b|\bbachelorette\b",
     "Suggests a type of resident.", "Describe the home, e.g. 'modern 1 bedroom'."),
    ("sex_marital", INFO, r"\bmaster (?:bedroom|suite|bath)\b|\bmother[- ]in[- ]law (?:unit|suite|quarters)\b",
     "Older wording; not a violation.", "Many MLSs now use 'primary bedroom' and 'in-law unit' or 'ADU'."),

    # ---- age and source of income (California law) ----
    ("age_ca", WARNING, r"\b(?:55\+|62\+|senior|retirement) (?:community|living|park)\b|\bno seniors\b",
     "Age limits are legal only for qualifying senior housing.", "Confirm the community qualifies."),
    ("source_of_income_ca", ERROR, r"\bno (?:section 8|vouchers?|housing assistance|government assistance)\b"
     r"|\bsection 8 not accepted\b",
     "California protects source of income, including housing vouchers.", "Remove."),

    # ---- catch words (depend on context) ----
    ("catch_words", WARNING, r"\b(?:exclusive|restricted|selective) (?:neighborhood|community|area)\b",
     "Can suggest that some people are kept out.", "Describe the feature, e.g. 'gated community'."),
    ("catch_words", WARNING, r"\bsafe (?:neighborhood|area|community)\b",
     "'Safe' about residents can be read as a code word.", "Use facts, e.g. 'gated entry', 'quiet street'."),
]


# Age limits are legal for qualifying senior housing (55+ / 62+ communities)
SENIOR_CONTEXT = re.compile(r"\b(?:55|62)\s*\+|\b(?:55|62) (?:and|or) (?:older|over)\b"
                            r"|\bsenior\b|\bage[- ]qualified\b|\bretirement\b|\bactive adult\b", re.I)


class ComplianceChecker:
    def __init__(self, rules=RULES):
        self.rules = [(cat, sev, re.compile(rx, re.I), msg, tip) for cat, sev, rx, msg, tip in rules]

    def check_listing(self, text):
        text = text if isinstance(text, str) else ""
        findings = []
        for category, severity, pattern, message, suggestion in self.rules:
            for m in pattern.finditer(text):
                findings.append({
                    "category": category, "severity": severity, "phrase": m.group(0),
                    "start": m.start(), "end": m.end(),
                    "message": message, "suggestion": suggestion,
                })
        # "adult community" inside a 55+ / senior community is usually legal: review, don't reject
        if SENIOR_CONTEXT.search(text):
            for f in findings:
                if f["category"] == "familial_status" and "adult" in f["phrase"].lower():
                    f["severity"] = WARNING
                    f["message"] = "Adult-only wording in a senior community; legal only if it qualifies."
                    f["suggestion"] = "Confirm the community qualifies as 55+ or 62+ housing."
        findings.sort(key=lambda f: f["start"])
        counts = {s: sum(1 for f in findings if f["severity"] == s) for s in (ERROR, WARNING, INFO)}
        return {
            "compliant": counts[ERROR] == 0,        # errors must be fixed before publishing
            "needs_review": counts[WARNING] > 0,    # warnings go to a person
            "counts": counts,
            "violations": findings,
        }