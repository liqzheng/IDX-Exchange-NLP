"""Train and evaluate the Week 7 intent classifier."""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

sys.path.insert(0, "scripts/week7")
from intent_classifier import UNCERTAIN, QueryIntentClassifier  # noqa: E402

DATA_PATH = "data/processed/intent_queries.csv"
MODEL_PATH = "data/models/intent_classifier.joblib"
SEED = 42


def cross_validate(X, y, k=5):
    # Train k times, each time testing on a different fifth of the data
    scores = []
    folds = StratifiedKFold(n_splits=k, shuffle=True, random_state=SEED)
    for train_idx, test_idx in folds.split(X, y):
        clf = QueryIntentClassifier().train(X[train_idx], y[train_idx])
        preds = clf.pipeline.predict(list(X[test_idx]))
        scores.append(accuracy_score(y[test_idx], preds))
    return np.mean(scores), np.std(scores)


def main():
    df = pd.read_csv(DATA_PATH)
    # Plain numpy string arrays, so index lists work with any pandas version
    X = df["query"].to_numpy(dtype=str)
    y = df["intent"].to_numpy(dtype=str)
    counts = {k: int(v) for k, v in df["intent"].value_counts().items()}
    print(f"{len(df)} queries:", counts)

    # 1. Held-out test set: 20%, same label mix as the full data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED)
    clf = QueryIntentClassifier().train(X_train, y_train)

    preds = clf.pipeline.predict(list(X_test))
    print(f"\nheld-out accuracy: {accuracy_score(y_test, preds):.2f} ({len(y_test)} queries)")
    print(classification_report(y_test, preds, zero_division=0))
    print("confusion matrix (rows = true, columns = predicted):")
    print(pd.DataFrame(confusion_matrix(y_test, preds, labels=clf.classes),
                       index=clf.classes, columns=clf.classes))

    # 2. Uncertain predictions on the test set
    results = [(q, t, *clf.predict(q)) for q, t in zip(X_test, y_test)]
    n_unc = sum(1 for _, _, p, _ in results if p == UNCERTAIN)
    print(f"\nuncertain (confidence < {clf.threshold}): {n_unc} / {len(results)}")

    # 3. Errors (wrong top label), to read by hand
    print("\nerrors (query | true | predicted | confidence):")
    for q, t, p in zip(X_test, y_test, preds):
        if p != t:
            print(f"  {q} | {t} | {p} | {clf.predict_proba(q)[p]:.2f}")

    # 4. What the model learned
    print("\ntop words per class:")
    for label, words in clf.top_words(8).items():
        print(f"  {label}: {', '.join(words)}")

    # 5. 5-fold cross-validation: a more stable number than one small test set
    mean, std = cross_validate(X, y)
    print(f"\n5-fold cross-validation accuracy: {mean:.2f} +/- {std:.2f}")

    # 5b. Threshold trade-off: higher threshold = fewer answers, but more of them right
    probs = cross_val_predict(QueryIntentClassifier().pipeline, X, y, method="predict_proba",
                              cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED))
    labels = np.array(sorted(set(y)))
    top, conf = labels[probs.argmax(axis=1)], probs.max(axis=1)
    print("\nthreshold | uncertain | accuracy on the rest")
    for t in (0.4, 0.5, 0.6):
        keep = conf >= t
        print(f"  {t:.1f}     | {1 - keep.mean():.0%}       | {np.mean(top[keep] == y[keep]):.0%}")

    # 6. Train on all data and save for later weeks
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    QueryIntentClassifier().train(X, y).save(MODEL_PATH)
    print(f"saved model -> {MODEL_PATH}")


if __name__ == "__main__":
    main()