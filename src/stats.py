"""Paired statistics for small-n condition comparisons (design-v2 d3).

Inputs are per-question binary outcomes (1 = correct, or 1 = stale answer), already averaged over seeds where needed.
"""
import random
from math import comb


def paired_bootstrap_ci(a, b, n_boot=10000, alpha=0.05, seed=0):
    """Mean of (a - b) over paired questions with percentile bootstrap CI. a, b: dict qid -> value in [0,1]."""
    q = sorted(set(a) & set(b))
    d = [a[k] - b[k] for k in q]
    n = len(d)
    rng = random.Random(seed)
    boots = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    lo, hi = boots[int(alpha / 2 * n_boot)], boots[int((1 - alpha / 2) * n_boot) - 1]
    return {"n": n, "mean_diff": sum(d) / n, "ci_low": lo, "ci_high": hi}


def mcnemar_exact(a, b):
    """Exact two-sided McNemar on binary paired outcomes. Returns discordant counts and p-value."""
    q = sorted(set(a) & set(b))
    n10 = sum(1 for k in q if a[k] == 1 and b[k] == 0)   # a right, b wrong
    n01 = sum(1 for k in q if a[k] == 0 and b[k] == 1)
    n = n10 + n01
    if n == 0:
        return {"n": len(q), "a_only": 0, "b_only": 0, "p": 1.0}
    k = min(n10, n01)
    p = min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)
    return {"n": len(q), "a_only": n10, "b_only": n01, "p": p}


if __name__ == "__main__":
    # self-check on synthetic data
    a = {i: 1 for i in range(40)}
    b = {i: (0 if i < 8 else 1) for i in range(40)}
    m = mcnemar_exact(a, b)
    assert (m["a_only"], m["b_only"]) == (8, 0) and abs(m["p"] - 2 / 2 ** 8) < 1e-12, m
    ci = paired_bootstrap_ci(a, b)
    assert abs(ci["mean_diff"] - 0.2) < 1e-12 and 0 < ci["ci_low"] <= 0.2 <= ci["ci_high"], ci
    assert mcnemar_exact(a, a)["p"] == 1.0
    print("stats ok", m, {k: round(v, 3) for k, v in ci.items()})
