"""Query intent classifier (Week 7): TF-IDF + logistic regression."""
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

UNCERTAIN = "uncertain"


class QueryIntentClassifier:
    def __init__(self, threshold=0.5, C=10):
        # Below this confidence, the prediction is reported as "uncertain"
        self.threshold = threshold
        self.pipeline = Pipeline([
            # Words and two-word phrases, e.g. "open house", "move in"
            # C=10: weaker regularization; with ~200 queries, C=1 gave very flat
            # probabilities (half the queries fell under the 0.5 threshold)
            ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=1)),
            ("clf", LogisticRegression(C=C, max_iter=1000, class_weight="balanced")),
        ])

    def train(self, queries, labels):
        self.pipeline.fit(list(queries), list(labels))
        return self

    @property
    def classes(self):
        # sklearn sorts class names; always read them from the model
        return list(self.pipeline.named_steps["clf"].classes_)

    def predict_proba(self, query):
        probs = self.pipeline.predict_proba([query])[0]
        return {label: float(p) for label, p in zip(self.classes, probs)}

    def predict(self, query):
        probs = self.predict_proba(query)
        intent = max(probs, key=probs.get)
        confidence = probs[intent]
        if confidence < self.threshold:
            return UNCERTAIN, confidence
        return intent, confidence

    def top_words(self, n=10):
        # The words that push each class up the most (to check what the model learned)
        vocab = self.pipeline.named_steps["tfidf"].get_feature_names_out()
        coefs = self.pipeline.named_steps["clf"].coef_
        result = {}
        for label, row in zip(self.classes, coefs):
            best = row.argsort()[::-1][:n]
            result[label] = [vocab[i] for i in best]
        return result

    def save(self, path):
        joblib.dump({"pipeline": self.pipeline, "threshold": self.threshold}, path)

    @classmethod
    def load(cls, path):
        data = joblib.load(path)
        obj = cls(threshold=data["threshold"])
        obj.pipeline = data["pipeline"]
        return obj