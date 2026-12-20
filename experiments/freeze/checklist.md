# FREEZE checklist

**Prepared:** 2026-12-20 by the agent, for the author's decision. `data/processed/FREEZE` does not exist, and no test output exists. Decisions A–D were approved on 2026-12-21 (decisions 20–23 in `PROJECT.md`). Creating FREEZE still needs the author's explicit approval.

## Ready
| Item | Evidence |
|---|---|
| Method, prompts v4, selector, conditions, retrieval, split | identical to tag `prompts-v4-frozen` (`git diff`, 2026-12-20) |
| Dev validation | gold R/T, second annotator (R κ 0.910), judge audit, oracle D |
| test_v2 | 52 questions: 43 current, 5 historical, 4 evolution; top-20 cached; intent and old value verified by the author. The stale rate applies to 39 current questions |
| Historical probe | 38 questions, verified by the author and the second annotator |
| PersonaMem | 80 questions, top-20 cached |
| Judge | `deepseek-v4-pro`, prompts j1 |

## Must be fixed before FREEZE
**State 2026-12-21:** 3, 4 and 5 fixed and tested (4 is addendum A4, approved). 7 is no longer needed for judging: the newer values now come from `annotations/old_value_sheet.csv`. 1 is approved (`experiments/test/protocol.md`). 2 is written and checked (`experiments/test/code_review.md`); H2 uses the Tango interval (decision 24). Open: 6, the PersonaMem format check.

| # | Gap | Consequence if left | Who |
|---|---|---|---|
| 1 | No test protocol with a written analysis plan | Choices made after seeing test results | agent drafts, author approves |
| 2 | No script from verdicts to the H1–H3 tables (only the functions in `src/stats.py`); `analyze_pilot.py` does not handle probe ids | Analysis written after seeing results | agent |
| 3 | `make_judge_audit.py` leaves the outdated value blank for probe answers (ids end in `_hist`) | Wrong-period verdicts cannot be audited | agent |
| 4 | `score_mc.py` misreads replies that start with a word: "I think (b)" → (i), "A good choice is (c)" → (a) | Right PersonaMem answers counted as wrong | agent; scoring change, so an addendum before any output |
| 5 | `src/llm.py` cannot turn thinking off when DeepSeek is the generator | The sensitivity run would use another mode than the main run | agent |
| 6 | No Kaggle notebooks for the test runs; the probe also needs the retriever, PersonaMem its raw files | Runs cannot start | agent |
| 7 | `ku_records.jsonl` is not on the author's Mac | Judging the probe fails there (it reads the newer values from this file) | agent, after the author allows the 277 MB download |

## Decisions for the author (all approved 2026-12-21 as recommended)
| # | Decision | Recommendation | If applied | If not applied |
|---|---|---|---|---|
| A | What "not worse" means in H2 (C vs B5, probe, n = 38) | Margin of 10 percentage points: H2 holds if the lower end of the 95% CI of C − B5 is above −10 | H2 can be answered yes or no, with a rule fixed in advance | "Not worse" stays a matter of wording; an examiner can question it |
| B | PersonaMem format check on 3 questions outside the 80, format only, never scored | Do it before FREEZE | A broken multiple-choice format is found while it can still be fixed | The format is first tried in the real run |
| C | Sensitivity run: number of seeds | Seed 0 only | 156 answers to check by hand | 468 answers to check by hand |
| D | When to create FREEZE | When items 1–7 are done, expected in January 2027, after telling the supervisor | Two months of slack before the March deadline; February is a light month | March as in the proposal, with little time if a run fails |

Already fixed, only to be written into the protocol: seed 0 is the primary result (decision 9); the stale rate is H1's primary metric; comparisons are C vs B5 (primary) and C vs B6.

## What the numbers can show
With 39 eligible questions, exact McNemar reaches p < 0.05 only if at least 6 questions differ and all in the same direction. A null result is likely enough to plan for; the effect size and the CI are reported either way.

## Run size
Estimated from dev v4 (42 s of labelling per question, 1.3–3.9 s per answer). Setup of 10–25 min per session comes on top. PersonaMem may be slower: its texts were never run.

| Run | Conditions | Answers | GPU time | Judge calls |
|---|---|---|---|---|
| test_v2 | B1, B2, B3, B5, B6, C, C-pad, NR | 1,248 | ~1.5 h | 2,304 |
| Probe | B5, B6, C, C-noIntent, NR | 570 | ~1.3 h | 1,140 |
| PersonaMem | B1, B3, B5, B6, C | 1,200 | ~1.9 h | 0 (exact match) |
| Sensitivity (seed 0) | B5, B6, C | 156 | none (API) | 300 |

- Judge cost for test_v2 and the probe: about US$0.75, scaled from dev (940 calls ≈ US$0.2). The sensitivity generator's cost is not estimated.
- Author's manual work: the 30% audit is about 375 answers for test_v2 and 170 for the probe, plus all 156 sensitivity answers: about 700 in total (the dev audit was 112).

## Order
1. Author decides A–D. 2. Agent fixes items 1–7 and tests on dev or mock data. 3. Author tells the supervisor and approves FREEZE. 4. FREEZE file (commit, date, approver) and a git tag. 5. Runs: test_v2, probe, PersonaMem, sensitivity. 6. Judge, audit, analysis.

After FREEZE, the method, test data, metrics and analysis plan do not change. A failed run is kept and repeated with the same configuration.
