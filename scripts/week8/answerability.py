"""Answerability layer (Week 8): explain when a query cannot be answered, and why."""
import re

REAL_ESTATE_WORDS = ["house", "houses", "home", "homes", "condo", "condos", "townhouse",
                     "townhome", "apartment", "property", "properties", "listing", "listings",
                     "bed", "beds", "bedroom", "bedrooms", "bath", "baths", "bathroom",
                     "br", "ba", "sqft", "price", "pool", "garage", "yard", "rent", "buy", "sale"]

# Things buyers ask about that the database has no column for
UNSUPPORTED = {
    r"\bschools?\b|\bschool districts?\b": "school ratings",
    r"\bhoa\b": "HOA fees",
    r"\bcommute\b": "commute times",
    r"\bsafe(st)?\b|\bcrime\b": "crime data",
    r"\bproperty tax(es)?\b|\btaxes\b": "property taxes",
    r"\bsolar\b": "solar panels",
    r"\brv\b": "RV parking",
    r"\bseller financing\b": "financing terms",
}


class AnswerabilityChecker:
    def __init__(self, parser, validator, taxonomy_terms=()):
        self.parser = parser          # Week 4 QueryParser
        self.validator = validator    # Week 4 SchemaValidator
        self.terms = [t.lower() for t in taxonomy_terms]

    def _is_real_estate(self, query, filters):
        q = query.lower()
        if filters:
            return True
        words = set(re.findall(r"[a-z]+", q))
        if words & set(REAL_ESTATE_WORDS):
            return True
        return any(t in q for t in self.terms)

    def check_pre_query(self, query):
        """Before running SQL: is this a real-estate question, and is the data valid?"""
        filters = self.parser.parse(query)
        result = {"answerable": True, "reason": "Query is answerable",
                  "filters": filters, "not_supported": []}

        if not self._is_real_estate(query, filters):
            result.update(answerable=False,
                          reason="This doesn't appear to be a real estate question.")
            return result

        valid, errors = self.validator.validate_query(filters)
        if not valid:
            result.update(answerable=False,
                          reason="Query references invalid data: " + "; ".join(errors))
            return result

        # Partly answerable: some wishes have no database column
        for pattern, name in UNSUPPORTED.items():
            if re.search(pattern, query, re.I):
                result["not_supported"].append(name)
        if result["not_supported"]:
            result["reason"] = ("Answerable, but these cannot be filtered: "
                                + ", ".join(result["not_supported"]) + ".")
        return result

    def check_post_query(self, filters, results_df):
        """After running SQL: did we get anything useful back?"""
        if len(results_df) == 0:
            tips = []
            if "price_max" in filters:
                tips.append("raise the maximum price")
            if any(k in filters for k in ("bedrooms", "bedrooms_min", "bathrooms", "bathrooms_min")):
                tips.append("allow fewer bedrooms or bathrooms")
            if "city" in filters:
                tips.append("try a nearby city")
            if filters.get("amenities"):
                tips.append("drop an amenity")
            msg = "No listings match your criteria."
            if tips:
                msg += " Try to " + ", or ".join(tips) + "."
            return False, msg
        if results_df.isnull().all().all():
            return False, "Query returned no meaningful data."
        return True, f"{len(results_df)} listings found."