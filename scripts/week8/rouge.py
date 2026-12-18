"""ROUGE-L: overlap between a summary and a reference, based on the longest common subsequence."""
import re


def tokenize(text):
    return re.findall(r"[a-z0-9]+", str(text).lower())


def lcs_length(a, b):
    # Dynamic programming: dp[i][j] = LCS length of a[:i] and b[:j]
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[len(a)][len(b)]


def rouge_l(candidate, reference):
    """Return precision, recall, and F1 of ROUGE-L."""
    c, r = tokenize(candidate), tokenize(reference)
    if not c or not r:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    lcs = lcs_length(c, r)
    precision = lcs / len(c)
    recall = lcs / len(r)
    f1 = 0.0 if lcs == 0 else 2 * precision * recall / (precision + recall)
    return {"precision": precision, "recall": recall, "f1": f1}