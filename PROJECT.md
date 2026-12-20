# PROJECT.md — what we are researching

**MemVALID: Validity-Aware Labeling for Intent-Driven Memory Selection in Conversational Agents.**
Master's thesis, Sulthan Syafiq Raihan, Nanjing Xiaozhuang University. Supervisor: 倪震. Nov 2026 – May 2027.

## Question
When the same validity labels (relevance R, temporal role T) are already shown to the generator, does **removing** invalid memories with intent-driven rules improve answers beyond the labels alone (C vs B5, primary) or beyond re-ranking (C vs B6)?

- **RQ1 (removal).** C vs B5, C vs B6; label-error cost C vs D; supporting C vs B3.
- **RQ2 (intent).** Does the effect hold for historical and evolution questions?
- **RQ3 (cost).** Tokens, latency and API cost of the selection layer.

**Hypotheses**
- **H1.** On current-state questions, C has a lower stale-memory rate than B5 and B6, with equal or higher correctness.
- **H2.** On historical questions, C is not worse than B5.
- **H3.** C uses fewer generator input tokens than B3, B5 and B6; the labelling calls add latency.

**Not claimed:** lower total token use (H3 covers generator tokens only; with labelling, C used more input than B3 on dev: 2,813 vs 1,783 per question), improving the LLM, being the first validity-aware system, or beating TEM, TSM, Chronos or RaMem. A null result is acceptable.

## Method (training-free)
Retrieve the top-20 user turns (bge-small-en-v1.5) → label intent, R and T with frozen Qwen3-8B → select at most 5 memories with Algorithm 1 (deterministic) → generate. Details: `README.md`, `paper/ch3_research_design.md`.

## Fixed rules
| What | Where | Fixed since |
|---|---|---|
| Dev/test split (dev 15, test_v2 52, original test 39) | `data/processed/ku_split.json` | 2026-11-16, A1 2026-11-17 |
| Design deviations from the proposal | `experiments/design-v2/protocol.md` | 2026-11-17 |
| Prompts v4, parser, Algorithm 1, conditions, serving config | tag `prompts-v4-frozen` (addendum A2) | 2026-11-17 |
| Test lock | `src/run.py` refuses test splits until `data/processed/FREEZE` exists | — |
| Judge prompts (LongMemEval, verbatim) | `src/judge.py` | — |

## Data
| Set | Role | Size | State |
|---|---|---|---|
| LongMemEval-S knowledge-update | current / historical / evolution | dev 15, test_v2 52 | split frozen |
| Historical probe | past state, derived from test records | 38 | verified by author and 2nd annotator (2026-12-20); locked until FREEZE |
| PersonaMem 32k subset | evolution / transfer, test only | 80 | built |

Raw datasets are not in git. `data/processed/ku_records.jsonl` and `personamem_records.jsonl` are rebuilt from the original sources (`src/data.py`, `src/personamem.py`).

## Metrics
Judge correctness (blind LLM judge, 30% audited by hand), stale-memory rate (current questions), wrong-period rate (historical), evidence retention and Recall@5/nDCG@5, tokens, latency, API cost. Paired bootstrap 95% CI and McNemar exact.

## Research artifacts by stage
| Stage | Saved artifacts |
|---|---|
| 01 Question and literature | proposal (outside repo), `literature/survey.md`, this file |
| 02 Protocol and implementation | `experiments/*/protocol.md`, `src/`, `annotations/` (guideline, sheets), `colab/` |
| 03 Observed results | `data/runs/`, `data/labels/`, `experiments/*/analysis.md`, ledger in `STATUS.md` |
| 04 Supported manuscript claims | `findings.md` (each claim with its evidence path), `paper/` |

## Decision record
Approved decisions only. Proposed ones wait in `STATUS.md` until the weekly review.

| # | Date | Decision | Reason | Approved by |
|---|---|---|---|---|
| 1 | 2026-11-17 | Design-v2: C-pad, C-noIntent, NR, test 53, shuffled seeds, McNemar, B4 to cut list | Confounds and power | author |
| 2 | 2026-11-17 | A1: exclude 618f13b2 (test_v2 = 52) | LongMemEval timestamp label noise | author |
| 3 | 2026-11-17 | A2: method freeze, prompts v4, no C-fb | Stop tuning on 15 dev items | author |
| 4 | 2026-11-17 | Generation on Kaggle 2×T4, fp16 | Available compute; report as deviation | author |
| 5 | 2026-12-01 (recorded) | Supervisor delegated design decisions to the author, with weekly recording and review | Supervision note | supervisor |
| 6 | 2026-12-01 | Supervision: no objections to the current design (design-v2, A1, A2); continue as planned | Supervision outcome | supervisor |
| 7 | 2026-12-01 | P1: split rule as implemented (records sharing any `answer_session_id` excluded from both splits) | Split already frozen and used by every run | author (on recommendation) |
| 8 | 2026-12-01 | P3: B2 = newest session first among the top-20, ties by retrieval rank, keep 5 | Simplest recency rule; used in the dev pilots | author (on recommendation) |
| 9 | 2026-12-01 | P4: three runs = seed 0 (retrieval order, primary) + seeds 1, 2 (shuffled presentation); addendum A3 | Resolves d2 vs A2; matches the code and dev v4 | author (on recommendation) |
| 11 | 2026-12-01 | P2: B6 = all 20 labelled candidates, valid ones first (rule-3 order), nothing removed. The proposal's Table 2 entry "≤5" for B6 is an erratum, corrected in the thesis | Keeps C vs B6 a clean test of removal vs re-ranking (RQ1); matches the Algorithm 1 note and the frozen code | author |
| 12 | 2026-12-01 | P6: PersonaMem keeps ordinal pseudo-dates and `provide_preference_aligned_recommendations` as the proxy for "acknowledge the latest preference"; both reported as limitations | Keeps the 80-item subset and the RQ2 evidence as planned | author |
| 13 | 2026-12-01 | P7: the judge `deepseek-v4-pro` (DeepSeek-V4-Pro-0813) runs in non-thinking mode, temperature 0, max 10 tokens | The proposal names the judge model and the LongMemEval prompt but not the mode; DeepSeek's default thinking mode would empty the 10-token verdicts. A specification within the proposal, not a deviation | author |
| 14 | 2026-12-01 | R/T annotation guideline v0.2 approved as written (all 20 candidates oldest→newest, intent given, T vocabulary per intent, evolution/cumulative/conflict rules) | Makes T judgeable and gold comparable with the labeller's label space (fair C vs D) | author |
| 15 | 2026-12-01 | Labelling help = option A: the author labels blind; afterwards the agent labels independently (without seeing the author's or the model's labels) and a rule checker runs; the author settles every difference. Gold stays human. | Catches slips without anchoring the author; keeps C vs D a test of human labels | author |
| 16 | 2026-12-05 | Guideline v0.3: `supportive` = same topic or activity, no value (the frozen labeller prompt's wording); the author's first 100 labels kept as gold | Gold and labeller share one definition, so C vs D measures label errors, not a definitional gap. Cost: a vaguer boundary, possibly lower κ for R | author |
| 17 | 2026-12-05 | Round 2 adjudication: 7e974930 `answer_c9f5693c_1#2` becomes required/out-of-period (it states older Downtown Farmers Market earnings). The 40 domain-level rows are re-checked by the author against v0.3 and its brisket example (option 2); guideline stays v0.3, questions 1–5 are the reference | One `supportive` boundary across all 15 questions; D no longer sees the stale $220/$350 as filler | author |
| 18 | 2026-12-05 | Three label sets, kept apart and reported separately: (1) blind author labels `annotations/dev_candidates_blind_pass.csv` → agreement only (κ with the second annotator, author vs agent); (2) adjudicated gold `annotations/dev_candidates_for_annotation.csv` → oracle D and the labeller's accuracy; (3) oracle D results → label error cost (C vs D). No commit without an explicit instruction | Agreement measured on labels nobody adjusted after seeing another label; D uses the best available labels | author |
| 19 | 2026-12-20 | Gold R/T for oracle D = the author's blind labels plus one correction (7e974930 `answer_c9f5693c_1#2`, decision 17). The 39 rows changed to `supportive` in the round 2 re-check go back to `irrelevant`; this replaces option 2 of decision 17. Decided before oracle D was run | The re-check was recommended by the agent and showed its labels; the second annotator agrees with the blind labels (R κ 0.910), not with the re-checked gold (R κ 0.519). Cost: `supportive` is broader in questions 1–5 than in 6–15, reported as a limitation. All `required` rows and T labels are the same either way | author |
| 20 | 2026-12-21 | H2 margin: on the probe, "C is not worse than B5" holds if the lower end of the 95% CI of C − B5 (correctness) is above −10 percentage points | Gives H2 a yes/no rule fixed before any test output | author (on recommendation) |
| 21 | 2026-12-21 | PersonaMem format check before FREEZE: 3 questions outside the 80-question subset, format only, never scored or reported as results | The multiple-choice format was never tried with a real model; a broken format can still be fixed | author (on recommendation) |
| 22 | 2026-12-21 | Sensitivity run (DeepSeek generator; B5, B6, C on test_v2) uses seed 0 only | 156 answers for the full manual check instead of 468 | author (on recommendation) |
| 23 | 2026-12-21 | FREEZE when the gaps in `experiments/freeze/checklist.md` are closed (expected January 2027, earlier than the proposal's March), after the supervisor is told and the author approves it | Leaves slack for failed runs; February is a light month | author (on recommendation) |
| 24 | 2026-12-21 | The H2 rule is decided by the Tango 95% CI for paired proportions (one-sided 2.5%); the bootstrap CI is reported as a sensitivity analysis. Margin stays 10 points; H1 and H3 unchanged | With n = 38 the bootstrap rule claims non-inferiority falsely in up to 9.5% of cases; Tango in at most 2.8% over all discordant patterns. Cost: H2 is harder to demonstrate | author |
| 10 | 2026-12-01 | P5: the historical probe uses the test_v2 records (38 feasible drafts) | Probe must come from test records; close to the proposal's ~40 | author (on recommendation) |
