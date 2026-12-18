"""Listing summaries (Week 8): a facts sentence + the most informative sentence from the remarks."""
import re

MAX_WORDS = 40   # a key sentence longer than this is cut
# Sentences that sell but say little about the home, or are about the agent
FLUFF = re.compile(r"\b(welcome|don't miss|do not miss|won't last|must see|call|text|agent|"
                   r"showing|appointment|buyer to verify|information deemed)\b", re.I)


def split_sentences(text):
    # Split after . ! ? when the next word starts with a capital letter or a digit
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", str(text).strip())
    return [p.strip() for p in parts if len(p.split()) >= 4]


def fmt_number(x):
    # 3.0 -> "3", 2.5 -> "2.5"
    return str(int(x)) if float(x).is_integer() else str(x)


def is_missing(x):
    return x is None or (isinstance(x, float) and x != x)


class ListingSummarizer:
    def __init__(self, feature_terms, entity_extractor=None, cleaner=None):
        # feature_terms: amenity words from the Week 1 taxonomy, e.g. ["pool", "granite countertops"]
        self.feature_terms = sorted(feature_terms, key=len, reverse=True)
        self.entity_extractor = entity_extractor
        self.cleaner = cleaner

    # ---------- helpers ----------
    def find_features(self, text):
        # Features in the order they appear in the text; longer terms first, no overlaps
        found, taken = [], []
        lower = text.lower()
        for term in self.feature_terms:
            for m in re.finditer(r"(?<![a-z])" + re.escape(term.lower()) + r"(?![a-z])", lower):
                if not any(s < m.end() and m.start() < e for s, e in taken):
                    found.append((m.start(), term))
                    taken.append((m.start(), m.end()))
                break
        return [t for _, t in sorted(found)]

    def get_facts(self, listing):
        # Database columns first; if missing, use what Week 3 extracts from the text
        facts = {k: listing.get(k) for k in ("beds", "baths", "price", "L_City")}
        if self.entity_extractor and any(is_missing(facts[k]) for k in ("beds", "baths", "price")):
            text = listing.get("remarks") or ""
            text = self.cleaner.clean_text(text) if self.cleaner else text
            ent = self.entity_extractor.extract_all(text)
            for col, key in (("beds", "bedrooms"), ("baths", "bathrooms"), ("price", "price")):
                if is_missing(facts[col]) and ent.get(key) is not None:
                    facts[col] = ent[key]
        return facts

    def facts_sentence(self, facts):
        parts = []
        if not is_missing(facts["beds"]):
            parts.append(f"{fmt_number(facts['beds'])} bed")
        if not is_missing(facts["baths"]):
            parts.append(f"{fmt_number(facts['baths'])} bath")
        home = ", ".join(parts) + " home" if parts else "Home"
        if not is_missing(facts["L_City"]):
            home += f" in {facts['L_City']}"
        if not is_missing(facts["price"]) and float(facts["price"]) > 0:
            home += f" listed at ${float(facts['price']):,.0f}"
        return home + "."

    def score_sentence(self, sentence, index, already=()):
        score = 0.0
        if index == 0:
            score += 1.0                               # first sentences often describe the home
        feats = self.find_features(sentence)
        new = [f for f in feats if f not in already]
        score += 1.5 * len(new)                        # features are what buyers want
        score -= 0.5 * (len(feats) - len(new))         # already listed in the highlights
        if re.search(r"\d", sentence):
            score += 0.5                               # numbers are usually concrete facts
        if FLUFF.search(sentence):
            score -= 2.0                               # sales talk or agent instructions
        n_words = len(sentence.split())
        if n_words > 40:
            score -= 1.0                               # too long for a 2-3 sentence summary
        return score

    # ---------- main methods ----------
    def extractive_summary(self, remarks, num_sentences=1, already=()):
        # The highest-scoring sentences, kept in their original order
        sentences = split_sentences(remarks)
        if not sentences:
            return ""
        # Remarks without punctuation become one huge "sentence"; keep sentences short
        short = [s for s in sentences if len(s.split()) <= MAX_WORDS]
        if not short:
            return " ".join(sentences[0].split()[:25]) + "..."
        sentences = short
        scored = [(self.score_sentence(s, i, already), i, s) for i, s in enumerate(sentences)]
        best = sorted(scored, key=lambda x: (-x[0], x[1]))[:num_sentences]
        return " ".join(s for _, _, s in sorted(best, key=lambda x: x[1]))
            

    def summarize(self, listing):
        """2-3 sentences: beds/baths, price, location, top 2 features, one key sentence."""
        remarks = listing.get("remarks") or ""
        sentences = [self.facts_sentence(self.get_facts(listing))]
        features = self.find_features(remarks)[:2]
        if features:
            sentences.append("Highlights: " + " and ".join(features) + ".")
        key = self.extractive_summary(remarks, num_sentences=1, already=features)
        if key:
            sentences.append(key)
        return " ".join(sentences)


def lead_baseline(remarks, n=2):
    # Simple baseline for comparison: the first n sentences of the remarks
    return " ".join(split_sentences(remarks)[:n])