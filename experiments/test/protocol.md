# Test runs: protocol and analysis plan

**Status:** approved by the author on 2026-12-21, before any test output. The H2 margin is not changed after test results are seen.

## Runs
Method, prompts and serving as frozen (tag `prompts-v4-frozen`, `experiments/design-v2/protocol.md` A2). Every run starts from the commit named in `data/processed/FREEZE`.

| Run | Set | Conditions | Seeds |
|---|---|---|---|
| T1 | test_v2, 52 questions | B1, B2, B3, B5, B6, C, C-pad, NR | 0, 1, 2 |
| T2 | historical probe, 38 questions | B5, B6, C, C-noIntent, NR | 0, 1, 2 |
| T3 | PersonaMem, 80 questions | B1, B3, B5, B6, C | 0, 1, 2 |
| T4 | test_v2, sensitivity: DeepSeek generator, thinking off, T1's cached Qwen3-8B labels | B5, B6, C | 0 (decision 22) |

## Scoring
- T1, T2, T4: blind judge `deepseek-v4-pro`, prompts j1. T3: exact match of the option letter under addendum A4; unreadable replies earn no credit and are counted separately.
- An empty answer counts as wrong. A failed API or server call is repeated with the same configuration.
- Human audit: 30% of T1 and T2 verdicts, stratified by condition, blind to verdict and condition; all T4 answers. Reported as agreement and κ. Main results use the judge's verdicts; if judge and author disagree on more than 5% of the audited answers, the results are also given on the audited subset with the author's verdicts.

## Analysis
**Unit:** the question. **Seed 0 is the primary result** (decision 9). Seeds 1–2 only measure sensitivity to presentation order (B1, B3, B5, C-pad) and enter no test.
**Statistics:** paired difference, percentile bootstrap 95% CI over per-question differences (10,000 resamples, seed 0), Tango 95% CI, exact McNemar (`src/stats.py`). The bootstrap decides H1; for H2 it is a sensitivity analysis that never changes the verdict.

| Hypothesis | Data | Measure | Supported if |
|---|---|---|---|
| **H1** (primary: C vs B5) | T1, current questions with an outdated value (n = 39) | stale rate, C − B5 | the CI lies below 0, McNemar p < 0.05, and correctness of C on the 43 current questions is not lower than B5's (point estimate) |
| H1, second part (C vs B6) | same | stale rate, C − B6 | same rule, reported separately |
| **H2** (C vs B5) | T2 (n = 38) | correctness, C − B5 | the lower end of the **Tango** 95% CI for paired proportions is above −10 percentage points (decisions 20 and 24); equivalent to a one-sided score test at 2.5% |
| **H3** | T1 | generator input tokens of C vs B3, B5, B6; labelling tokens and latency | descriptive: means and paired differences. The claim covers **generator** input tokens only; the total with labelling is always reported next to it |

- If H1's rule is not met, the result is reported as "not demonstrated", with the effect size and CI. It is not reported as "no effect". The same holds for H2: a rule that is not met does not show that C is worse.
- For every comparison the script reports: the number correct (or stale) for both conditions, the discordant pairs in each direction, the paired difference with its 95% CI, McNemar, the H2 verdict on the probe, and the tokens of each condition.
- C vs B5 is the only primary comparison. Everything else is supporting: no correction for multiple tests, and no claim rests on it alone.
- Supporting comparisons: C vs B1, B2, B3 and NR; C-pad vs B5 and C vs C-pad (length); C vs C-noIntent and the wrong-period rate (T2); accuracy per question type (T3); C vs B5 and B6 with the second generator (T4).
- Descriptive only: the 5 historical and 4 evolution questions of test_v2; the original 39-question test subset.
- The probe is built from test_v2 records, so T1 and T2 are never pooled.
- Evidence retention: share of the dataset's evidence turns that reach the generator. Label errors against answer correctness are read from C's failures.
- No question is removed after FREEZE. A data error found later is reported, with results with and without the question.

## Known limits, stated in advance
- With 39 questions, H1 needs at least 6 differing questions, all in one direction, to reach p < 0.05. A null result is an accepted outcome.
- The margin of 10 points equals about 4 of 38 questions; the rule can fail even when C and B5 are equally good. If the two are equally good, it is met in 48% of cases when they differ on 5% of questions, 34% at 10% and 23% at 20% (exact, `code/check_statistics.py`). Not meeting it therefore means "not shown", not "C is worse".
- The probe's questions were drafted by an LLM and verified by two people who saw the proposed answers.
