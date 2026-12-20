# Analysis script: checks before any test output (2026-12-21)

Scripts: `code/analyze.py` (tables and H1–H3 rules), `code/check_statistics.py` (checks below), `src/stats.py`.

| Check | Result |
|---|---|
| McNemar against scipy | identical |
| Tango CI against a numeric maximum-likelihood version | within 4e-9 |
| Bootstrap CI against scipy (100,000 resamples) | identical limits on 7 test tables |
| Pairing | the bootstrap resamples per-question differences C − other, so each pair stays together |
| Dev v4 counts against a separate recount | identical (stale and correct, C vs B5 and B6) |
| Probe and PersonaMem paths | synthetic data with known counts, all recovered |
| Missing answers, verdicts or questions | the script stops with an error |

## The interval for H2 (decision 24: Tango decides, bootstrap is a sensitivity analysis)
Exact false-claim rates of the H2 rule with n = 38, computed from the probability of every possible outcome (no sampling of outcomes). C is truly 10 points worse; the target is 2.5%, one-sided.

| Discordant questions | C alone right / B5 alone right | Tango | bootstrap |
|---|---|---|---|
| 10% | 0% / 10% | 1.82% | 9.53% |
| 15% | 2.5% / 12.5% | 1.77% | 4.81% |
| 20% | 5% / 15% | 2.00% | 3.78% |
| 30% | 10% / 20% | 2.08% | 3.16% |
| 40% | 15% / 25% | 2.32% | 2.67% |
| 60% | 25% / 35% | 2.57% | 2.57% |
| 80% | 35% / 45% | 2.47% | 2.46% |
| 100% | 45% / 55% | 1.86% | 1.86% |

- **Whole range**, every split in steps of 0.1 points: Tango 1.56% to 2.75%. It is above 2.5% only where C alone is right on 19.5% to 43.6% of questions, that is, where C and B5 differ on about half the questions or more. If C is more than 10 points worse (11, 12, 15, 20 and 30 points checked), the maximum is 2.37%.
- So Tango does **not** guarantee 2.5% in every case; the excess is at most 0.25 points. The thesis reports the maximum of 2.75%, not only the favourable rows.
- The Tango rule gives the same decision as the one-sided 2.5% score test at the margin for all 780 possible outcomes.
- Cost: if C and B5 are equally good and each alone is right on 2.5% of questions, H2 is met in 48% of cases (bootstrap 77%); at 5%, 34% (52%). If C is better (20% vs 2.5%), 97% (98%).
- H1 is unchanged: no possible outcome with n = 39 gets another verdict if Tango replaces the bootstrap.

## To state in the thesis with H3
C saves generator tokens, but labelling costs about 2,406 input tokens and 42 s per question on dev. Including labelling, C uses 2,813 input tokens against 4,419 for B5 and B6, and 1,783 for B3, which needs no labels. C is cheaper than the other labelled conditions, not cheaper than B3 overall.
