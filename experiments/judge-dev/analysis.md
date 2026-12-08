# Judge on the dev pilots — analysis (EXPLORATORY, dev only)

Protocol: `protocol.md` (commit e939360, before any judge call). Judge code at commit 3d03e16, `src` clean.
Judge `deepseek-v4-pro` (the API reported this model for every call), non-thinking, temperature 0. Verdicts: `data/judged/<run>/judged_j1.jsonl`; provenance in `manifest.json` next to them.

## Run
| Run | Answers | Calls | Input tokens | Empty replies |
|---|---|---|---|---|
| v4-mini (smoke test) | 6 | 12 | 1,580 | 0 |
| v4 | 360 | 696 | 93,095 | 0 |
| v3 | 120 | 232 | 31,071 | 0 |

The smoke test passed (every verdict was "yes" or "no", model `deepseek-v4-pro`). Total about 126k input and 940 output tokens, roughly US$0.2 (under ¥2), well inside the ¥10 cap.

## Judge results, dev pilot v4 (counts over 15 questions × 3 seeds)
| Condition | Current correct /36 | Stale | Historical correct /6 | Wrong-period | Evolution correct /3 |
|---|---|---|---|---|---|
| B1 top-5 | 22 | 9 | 0 | 6 | 3 |
| B2 recency top-5 | 30 | 0 | 0 | 6 | 0 |
| B3 dates + instruction | 29 | 7 | 0 | 6 | 3 |
| B5 labels, no removal | 27 | 9 | 1 | 5 | 3 |
| B6 re-ranking | 30 | 3 | 0 | 6 | 3 |
| **C MemVALID** | **30** | **3** | **6** | **0** | **3** |
| C-pad | 27 | 6 | 6 | 0 | 3 |
| NR newest-required | 36 | 0 | 0 | 3 | 0 |

v3 (seed 0 only) gives the same picture as before: every condition fails both historical questions, and C is 11/12 on current questions.

## Agreement with the dev keyword scorer
- **Correctness:** 357/360 on v4 and 120/120 on v3.
- **Stale / wrong-period:** 323/336 on v4 and 107/112 on v3.
- **Every disagreement is on one question, `10e09553` (historical).** The gold answer is 7, and the answers mention the date "7/22". The keyword pattern for 7 matched that date. So the keyword scorer:
  - missed the wrong-period answers ("You caught 9 … before the 7/22 trip") in B1, B2, B3, B5 and B6. The judge marks them wrong-period, which is right;
  - counted NR's "the answer is unknown … before the 7/22 trip" as correct. The judge marks it wrong, which is right.

  The judge is correct in all 21 disagreements (checked by reading the answers). The keyword scorer stays as it was (dev-only diagnostic, preserved); this note records its defect.

## What changes against `experiments/dev-pilot-v4/analysis.md`
- **NR on historical questions is 0/6, not 3/6.** The 3 runs counted correct were the date artefact above. NR therefore fails both historical dev questions.
- B1–B6 on `10e09553` are wrong-period answers (they give the newer value 9), not "other wrong".
- Everything else is unchanged: C 30/36 current with 3 stale runs, C 6/6 historical with 0 wrong-period, B5 27/36 with 9 stale runs, NR 36/36 current.
- B2 was not in the v4 table; the judge adds it: 30/36 current, 0 stale, 0/6 historical (6 wrong-period), 0/3 evolution. It behaves like NR, a newest-wins rule.

## Reading (dev, n = 15, prompts tuned on these items)
1. The judge reproduces the keyword reading where that scorer was right, so it is usable as the official metric for the test runs.
2. On the two historical dev questions, only the conditions that remove by intent (C, C-pad) answer correctly. Every newest-wins or labels-only condition gives the newer value. This is the case RQ2 and H2 are about, and it is still only 2 questions.
3. On current-state questions, NR and B2 (newest wins) have no stale answers; C and B6 have 3, B5 has 9. Removal beats showing labels (C vs B5), but a newest-wins rule is enough for "now" questions.

## Human audit (author, 2026-12-07)
The author judged the 112 sampled answers (14 per condition) without seeing the judge's verdict or the condition (`annotations/judge_audit_ku_dev_env_qwen3-8b-v4.csv`; key in `…__KEY.json`).

| Verdict | Rows compared | Agree, as first entered | Agree, after one correction | Cohen's κ (first / corrected) |
|---|---|---|---|---|
| Correct | 112 | 111 | 112 | 0.979 / 1.000 |
| Stale or wrong period | 103 | 102 | 103 | 0.973 / 1.000 |

- The single mismatch was audit row 99 (answer "27 minutes and 45 seconds", equal to the gold answer), first entered as 0/1. The author confirmed an entry slip after the comparison and corrected it to 1/0; identical answers in rows 2 and 40 were entered 1/0. The first-entry figures are the blind ones.
- 9 rows are evolution answers with no outdated value, so the judge gives no stale verdict there. The author marked 2 of them (rows 37, 63: the current value 5 given for both periods) as wrong period.
- Rules the author applied: an invented wrong number is not stale; an older value or a value in the wrong period is stale; a partly answered multi-value question is not correct.
- Sample totals after the correction: 79 correct, 26 stale or wrong period.
- Reading: on dev the judge agrees with a human on every sampled answer. One auditor, 15 questions, repeated answers across conditions; the test audit repeats this check.

## Still open
- The test-set judge runs use exactly this configuration.
