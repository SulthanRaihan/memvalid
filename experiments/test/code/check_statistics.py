"""Independent checks of src/stats.py and exact error rates of the H1 and H2 rules. Uses no model output.

  python experiments/test/code/check_statistics.py        # needs numpy and scipy
"""
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.stats import binomtest, bootstrap, multinomial

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.stats import mcnemar_exact, paired_bootstrap_ci, tango_ci  # noqa: E402

Z = 1.959963984540054


def pairs(x, y, n):
    """x questions only a gets right, y only b, the rest equal."""
    a = {i: int(i < x) for i in range(n)}
    return a, {i: int(x <= i < x + y) for i in range(n)}


def tango_numeric(x, y, n):
    """Same interval with the constrained maximum likelihood found numerically instead of by formula."""
    def stat(d):
        lo, hi = max(0.0, -d), (1 - d) / 2

        def nll(p21):
            p = [p21 + d, p21, 1 - 2 * p21 - d]
            return -sum(k * np.log(max(q, 1e-300)) for k, q in zip((x, y, n - x - y), p) if k)
        p21 = minimize_scalar(nll, bounds=(lo, hi), method="bounded", options={"xatol": 1e-13}).x
        return (x - y - n * d) / np.sqrt(n * (2 * p21 + d - d * d))
    d = (x - y) / n
    return brentq(lambda t: stat(t) - Z, -0.95, d - 1e-6), brentq(lambda t: stat(t) + Z, d + 1e-6, 0.95)


print("1. Independent implementations")
worst = {"mcnemar": 0.0, "tango": 0.0, "bootstrap": 0.0}
for n, x, y in [(38, 3, 1), (38, 1, 4), (39, 0, 7), (39, 2, 9), (12, 1, 1), (52, 5, 5), (38, 10, 3)]:
    a, b = pairs(x, y, n)
    worst["mcnemar"] = max(worst["mcnemar"], abs(mcnemar_exact(a, b)["p"] - binomtest(x, x + y, 0.5).pvalue))
    worst["tango"] = max(worst["tango"], *(abs(u - v) for u, v in zip(tango_ci(x, y, n), tango_numeric(x, y, n))))
    ours = paired_bootstrap_ci(a, b)
    d = np.array([a[i] - b[i] for i in range(n)], float)
    ref = bootstrap((d,), np.mean, n_resamples=100_000, method="percentile", random_state=1).confidence_interval
    worst["bootstrap"] = max(worst["bootstrap"], abs(ours["ci_low"] - ref.low), abs(ours["ci_high"] - ref.high))
print("   largest difference:", {k: f"{v:.2e}" for k, v in worst.items()}, "(one question =", f"{1 / 39:.3f})")
assert worst["mcnemar"] < 1e-9 and worst["tango"] < 1e-4 and worst["bootstrap"] <= 1 / 12 + 1e-9


def grid(n):
    """Every possible (a_only, b_only) outcome with both intervals and McNemar."""
    rng, out = np.random.default_rng(0), []
    for x in range(n + 1):
        for y in range(n + 1 - x):
            m = rng.multinomial(n, [x / n, y / n, (n - x - y) / n], 10_000)
            s = np.sort((m[:, 0] - m[:, 1]) / n)
            p = binomtest(x, x + y, 0.5).pvalue if x + y else 1.0
            out.append((x, y, s[250], s[9749], *tango_ci(x, y, n), p))
    return np.array(out)


def prob(g, n, p10, p01, met):
    """Exact probability that a rule is met when a alone is right with p10 and b alone with p01."""
    return multinomial.pmf(np.c_[g[:, 0], g[:, 1], n - g[:, 0] - g[:, 1]], n, [p10, p01, max(0.0, 1 - p10 - p01)])[met].sum()


g = grid(38)
boot, tango = g[:, 2] > -0.10, g[:, 4] > -0.10
print("\n2. H2 rule, n = 38: how often it is met (exact)")
print("   truth: C is 10 points WORSE, so every 'met' is a false claim; 2.5% is the nominal limit")
for p10 in (0.0, 0.025, 0.05, 0.10):
    print(f"   C only {p10:.3f}, B5 only {p10 + 0.1:.3f}: bootstrap {prob(g, 38, p10, p10 + 0.1, boot):6.1%}   Tango {prob(g, 38, p10, p10 + 0.1, tango):6.1%}")
print("   truth: C and B5 equally good")
for q in (0.01, 0.025, 0.05, 0.10):
    print(f"   each alone {q:.3f}: bootstrap {prob(g, 38, q, q, boot):6.1%}   Tango {prob(g, 38, q, q, tango):6.1%}")
print("   truth: C better")
for p10, p01 in ((0.10, 0.025), (0.20, 0.025), (0.30, 0.05)):
    print(f"   C only {p10:.3f}, B5 only {p01:.3f}: bootstrap {prob(g, 38, p10, p01, boot):6.1%}   Tango {prob(g, 38, p10, p01, tango):6.1%}")
print("   met with few differing questions (C only, B5 only):")
for x, y in ((0, 0), (0, 1), (1, 1), (0, 2), (2, 1), (4, 1)):
    r = g[(g[:, 0] == x) & (g[:, 1] == y)][0]
    print(f"   ({x}, {y}): bootstrap lower {r[2]:+.3f} {'met' if r[2] > -0.1 else 'no'}; Tango lower {r[4]:+.3f} {'met' if r[4] > -0.1 else 'no'}")

g = grid(39)
ci_only, full, full_t = g[:, 3] < 0, (g[:, 3] < 0) & (g[:, 6] < 0.05), (g[:, 5] < 0) & (g[:, 6] < 0.05)
print("\n3. H1 rule, n = 39 (stale rates; CI below 0 and McNemar p < 0.05)")
print("   truth: no difference, so every 'met' is a false claim")
for q in (0.025, 0.05, 0.10, 0.20):
    print(f"   each alone {q:.3f}: CI alone {prob(g, 39, q, q, ci_only):6.1%}   full rule {prob(g, 39, q, q, full):6.1%}")
print("   truth: C has fewer stale answers (chance to demonstrate it)")
for p10, p01 in ((0.0, 0.10), (0.025, 0.15), (0.025, 0.20), (0.025, 0.25)):
    print(f"   C only {p10:.3f}, B5 only {p01:.3f}: {prob(g, 39, p10, p01, full):6.1%}")
print("   outcomes where using Tango instead of the bootstrap changes H1:", int((full != full_t).sum()))

print("\n4. H2 calibration over the whole null region, n = 38 (exact; C worse by 10 points or more)")
g = grid(38)
rules = {"Tango": g[:, 4] > -0.10, "bootstrap": g[:, 2] > -0.10}


def null_curve(met, loss, step=0.001):
    """False-claim rate for every discordant split with B5 alone = C alone + loss."""
    q = np.arange(0, (1 - loss) / 2 - 1e-9, step)
    return q, np.array([prob(g, 38, p, p + loss, met) for p in q])


for name, met in rules.items():
    q, r = null_curve(met, 0.10)
    print(f"   {name}, C exactly 10 points worse, C alone right from 0% up to 45% in steps of 0.1%: max {r.max():.2%} at C only {q[r.argmax()]:.1%}, "
          f"min {r.min():.2%}; above 2.5% in {np.mean(r > 0.025):.0%} of the patterns")
    if name == "Tango":
        over = q[r > 0.025]
        if len(over):
            print(f"      patterns above 2.5%: C only {over.min():.1%} to {over.max():.1%}")
    worst = max((null_curve(met, d, 0.005)[1].max(), d) for d in (0.11, 0.12, 0.15, 0.20, 0.30))
    print(f"      C worse by 11 to 30 points: max {worst[0]:.2%} (at {worst[1]:.0%})")
for disc in (0.10, 0.12, 0.15, 0.20, 0.30, 0.40, 0.60, 0.80, 1.00):
    p = (disc - 0.10) / 2
    print(f"   discordant {disc:4.0%} (C only {p:5.1%}, B5 only {p + 0.1:5.1%}): Tango {prob(g, 38, p, p + 0.1, rules['Tango']):.2%}   bootstrap {prob(g, 38, p, p + 0.1, rules['bootstrap']):.2%}")

# The lower end of the two-sided 95% CI is the one-sided 2.5% score test at the margin
same = 0
for x, y, *_ in g:
    n, d = 38, -0.10
    qb, qc = -x - y + (2 * n - x + y) * d, -y * d * (1 - d)
    p21 = (np.sqrt(qb * qb - 8 * n * qc) - qb) / (4 * n)
    z = (x - y - n * d) / np.sqrt(n * (2 * p21 + d - d * d))
    same += (z > Z) == (tango_ci(x, y, n)[0] > d)
print(f"   CI rule and one-sided 2.5% score test agree on {same}/{len(g)} possible outcomes")
assert same == len(g)
