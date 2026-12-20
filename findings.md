# Research Findings — MemVALID

## Research Question
When the same validity labels are already shown to the generator, does removing invalid memories add value beyond the labels themselves (C vs B5) or beyond re-ranking (C vs B6), and does this hold for historical and evolution intents?

## Current Understanding
The retrieval audit has been reproduced exactly (M1). With bge-small-en-v1.5 and user turns as units, the top-20 always contains every evidence turn. The top-5 misses at least one in 24% of KU questions. Almost every KU question (68/72) has exactly two evidence turns, the old value and the new value. So in the current-state setting, stale evidence is present in the candidate pool for nearly every question. The open question is whether removing it beats labelling it.

## Key Results
- **M1 (confirmatory):** all@20 = 72/72, all@10 = 70/72, all@5 = 55/72, any@5 = 70/72. These match the proposal. See `experiments/m1-retrieval-audit/`.
- Frozen KU split: dev 15 / test 40 / reserve 13; 4 records with a shared history are excluded.

## Patterns and Insights
_None yet._

## Lessons and Constraints
- The local GPU is a GTX 1650 (4 GB), so only retrieval and embedding run locally. Qwen3-8B generation must run on Colab (vLLM) or through an API.
- Some tasks are for humans only: gold R/T labels, second-annotator checks, historical-probe gold answers, and the 30% audit of the judge. The agent may only produce drafts that are clearly marked as unverified. Drafts never feed oracle D or the judge.
- CPU embedding of all 72 haystacks takes about 15 minutes. Cache the top-20 (`data/processed/ku_top20.json`) and never re-embed per condition.
- Shuffled-order runs (design-v2 d2) only change *presentation order*, and only for retrieval-ordered conditions (B1, B3, B5, C-pad). Conditions whose order is defined by the design (B2, B6, C, D, C-noIntent, NR) give identical seeded runs at temperature 0. Report this asymmetry; across-seed variance is only defined for the shuffled conditions.
- **Smoke test (Qwen3-0.6B, CPU, 2 dev questions; debugging only, not results):**
  - The labeler returned a bare JSON array in a ```json fence instead of `{"labels": [...]}`. The old parser silently sent all 20 candidates to the fallback, which turned C into "top-5 by retrieval" without any visible sign. Fixed: the parser now accepts arrays and fences, and each answer's trace stores `label_errors`. **Always report the label parse-error rate per condition.**
  - Prompt sizes are much smaller than estimated: B5 with 20 memories ≈ 1.9–2.1k tokens, and the R/T labelling call ≈ 1.8–2.0k in plus ~420 out. A 16k context is ample, and the API/judge cost will be low.
  - The tiny model labels almost everything required/current-fit, so it is useless as a labeler, as expected. In one dev question every condition answered with the old value, which is exactly the stale-evidence leakage the thesis targets.
- Labels are computed once per question on retrieval order and reused by every condition and seed, so B5/B6/C/C-pad/NR always see identical labels.
- B1 (top-5) carries a retrieval handicap (17/72 lose evidence), so C vs B1 is not a pure selection comparison.
- Prompts and rules may only be tuned on DEV. Do not look at TEST outputs before the freeze.

## Design Review (outer loop 0, pre-experiment)
Weaknesses found when reviewing the proposal design:
- **Missing annotation.** The stale-memory rate needs the old value for each KU question.
- **Confound.** C differs from B5 in what it removes, but also in context length (5 vs 20) and ordering. A C-pad control would separate these.
- **Intent barely tested.** The intent component goes almost untested on KU, where every question is `current`. A C-noIntent ablation on the historical probe would test it.
- **Low power.** n=40, and three runs at temperature 0 are nearly identical, so they add almost no information.
- **Asymmetric risk.** Removal cannot recover from label errors, whereas B5 still shows the memory. Report a 2×2 table of label correctness × answer correctness.

The author approved them on 2026-11-17 as **design-v2** (`experiments/design-v2/protocol.md`, committed before any run): C-pad, C-noIntent, NR baseline, test n=53, shuffled-order runs, McNemar, and B4 moved to the cut list. Only 51 of the 53 test records can support a historical probe; the other 2 have a single evidence turn.

## Literature notes (2026-11-17)
- All 18 arXiv refs from the proposal are verified (literature/survey.md).
- Ceiling: Chronos reports 92.6-95.6% on LongMemEval-S, which supports the stale-memory rate as the primary metric.
- Qwen-3.5-9B already appears in StateMem, so the choice of Qwen3-8B needs an explicit justification (RaMem comparability, fixed weights).
- TSM (Findings ACL 2026) already retrieves by query temporal intent. Our novelty claim must be intent-conditioned REMOVAL under identical labels, not intent per se.
- Proposal citation typo: THEANINE DOI should read 2025.naacl-long.435. HiCoMER is still unverified.
- ConvMemory v3 "demote" is close to B6. Check whether it already compares demote with drop.

## PersonaMem notes (M9)
- The PersonaMem 32k turns have **no timestamps**, so pseudo-dates ("Session k, turn j") are used. The temporal signal is relative order only, which is weaker than in LongMemEval, so expect smaller differences between T labels there.
- No CSV type matches "acknowledge latest preference". `provide_preference_aligned_recommendations` is used as the proxy (confirmation pending).
- Checked 2026-11-17 (metadata only, nothing downloaded). **PersonaMem-v2** (arXiv 2512.06688): implicit personas, no timestamps mentioned, so it brings no benefit. **PersonaMem-v3** (arXiv 2608.21381, CC-BY-NC): has timestamps (Unix / datetime), but the task is entirely different (omni-platform social media, 31 agentic and rubric task types), so it does not fit a knowledge-update study. Decision: stay with v1 and pseudo-dates.
- The format is multiple choice, with a user *message* (not a question) and long candidate responses. It is scored by exact letter match, so no judge cost.

## KU question mix (found while preparing the old-value sheet)
- Not every LongMemEval-KU question is current-state. Some ask for BOTH the old and the new value, e.g. `031748ae` "How many engineers when I started … and now?". These are effectively *evolution* intent. Mentioning the old value is correct there, so they are excluded from the stale-memory rate (annotators write `asks both old and new` in notes). The pilot should check whether the labeller predicts `evolution` for them.

## KU intent mix (old-value sheet review, 2026-11-17; agent suggestions, UNVERIFIED)
- LongMemEval-KU is NOT purely current-state. Suggested intents: dev = 12 current / 2 historical / 1 evolution; test_v2 = 44 current / 5 historical / 4 evolution. 7 questions have no usable outdated value.
- Consequences:
  1. **H1 (stale rate) is computed on current-state questions only.** For historical KU questions, the "wrong value" is the NEWER one, which links them to H2.
  2. **KU tests the intent component as well** (partly answering design-review weakness 5). Report results per intent.
  3. **D now uses the human-verified intent_gold** (it was hard-coded to 'current', a latent bug).
- The `old_value_gold` column means "the outdated value that is wrong for this question".

## Old-value annotation status
- At the author's request the LLM filled `old_value_gold` and `intent_gold` (59 values; 5 evolution rows are blank by design; 4 rows have no value). The annotator is recorded as "LLM (Claude); LLM (Claude), author-verified 2026-11-17". The author accepted all 11 flagged suggestions. The thesis must report this procedure.
- **Data-quality issue `618f13b2` (test):** the LongMemEval timestamps order the evidence turns opposite to the gold answer. Any date-based method (B2, NR, C) is misled here. **Excluded** (design-v2 addendum A1), so test_v2 now has n = 52.

## Historical probe drafts (UNVERIFIED)
- There are 38 probe drafts, one per current-intent test question with a usable old value. The form is "Back on <date of the earlier evidence turn>, …?", the gold is the author-verified old value, and the wrong-period answer is the later value.
- 14 test rows have no probe: 9 are already historical or evolution KU questions, 4 have no old value, and in 1 the old and new values share a date. The proposal targeted about 40.
- The probe anchors are explicit dates, so intent classification will likely be easy on the probe. Note this as a construct-validity limit; the 5 natural historical KU questions complement it.

## Dev mini-pilot #1 (Qwen3-8B, Kaggle 2xT4, prompts v0, 2 dev questions)
- The labeller JSON parsed cleanly (errors []). R was sensible (2 required / 1 supportive / 17 irrelevant).
- **Stale-evidence leakage is visible in B1.** Both answers used the OLD value (27:12 instead of 25:50; "twice a week" instead of three times).
- **Intent error.** "What *was* my personal best time…?" was classified *historical* because of the past tense, which makes T 19/20 out-of-period and 1 historical-fit, so C would keep the stale value. This is a concrete instance of the label-error risk. Fixed in prompts v1 (past tense alone ≠ historical; an explicit past-period cue is required).
- The HTTP 500 came from a vLLM crash (expandable_segments + CUDA graphs). Fixed with --enforce-eager.

## Dev mini-pilot #2 (prompts v1, same 2 dev questions)
- The v1 intent fix works: both questions are now `current`.
- 945e3d21 (yoga): B1 stale (twice), B5 correct, C correct with 5 memories.
- 6a1eabeb (5K PB): B1 stale (27:12), **B5 stale even though the labels were shown** (stale-evidence leakage confirmed), and **C empty**. T labels were 19/20 out-of-period, so rule 2 removed everything ("selection failure") and the generator abstained.
- **Lesson.** T labelling under `current` intent is too aggressive on this item, and removal makes the error unrecoverable (the asymmetric risk). Inspect the per-memory labels before changing the RT prompt (v2). A fallback for an empty selection would be a design change (Alg. 1 only logs it), so if one is considered, decide it on dev and pre-register it.

## Dev mini-pilot #3 (prompts v2)
- Irrelevant memories are now time-irrelevant, and R stays correct. Yoga: C correct.
- 5K PB: BOTH evidence turns were labelled historical-fit under `current` intent (past-tense question), so C kept 1 supportive memory and answered "not provided".
- Fix v3: the T vocabulary is constrained by intent (no historical-fit for current, no current-fit for historical), the example matches the intent, and out-of-set T values are rejected and logged. This is a principled change (labels that are meaningless for the intent are not offered), not a per-item patch. **Still only 2 dev items**, so run all 15 dev before drawing conclusions.

## Dev mini-pilot #4 (prompts v3)
- The T vocabulary is now always valid for the intent; irrelevant memories are time-irrelevant; yoga: C correct (B1 stale).
- 5K PB: the T labels of the two evidence turns are INVERTED (23 May 27:12 → current-fit; 30 May 25:50 → out-of-period), so C keeps both and answers 27:12.
- **Decision:** stop tuning on this single item (three iterations on one example is an overfitting risk). Measure v3 on all 15 dev questions first. Candidate fixes to weigh with that data: (1) date-sorted candidate list for the labeller; (2) rule-derived T from R + dates (a design change, author decision); (3) thinking mode for the labeller (deviates from the proposal).

## Dev pilot v3, all 15 dev questions (EXPLORATORY, manual scoring; see experiments/dev-pilot-v3/analysis.md)
- Current-state questions (12): C 11, B5 11, B6 9, B1 8, C-pad 9, **NR 12**. Historical (2): all conditions 0. Evolution (1): all except NR correct.
- C uses about 73% fewer generator input tokens than B5 (544 vs 2013).
- Intent classification is 15/15 correct. The newest evidence turn is current-fit in 11/12 current questions. Older cumulative-count values are often mislabelled current-fit (4/12) but the generator usually still answers correctly.
- **Strategic implication:** on current-state questions a newest-wins heuristic (NR) matches or beats C. C's contribution has to be shown on (a) historical/evolution intents, where NR fails by design, and (b) leakage when labels are shown but nothing is removed (B5/B6). Historical labelling is currently the weak spot, and it must be improved on dev before the freeze.

## Dev pilot v4 (15 q × 8 cond × 3 seeds; EXPLORATORY; experiments/dev-pilot-v4/analysis.md)
- **Historical intent fixed:** C answers both historical dev questions correctly (2/2); B5 1/6 runs, B6 0/2, NR 1/2. First evidence for H2, in the case newest-wins heuristics cannot handle.
- **Leakage:** B5 (labels shown, nothing removed) has 9 stale runs out of 36 on current questions and 4 wrong-period runs on historical ones, against C's 3 and 0. Re-ranking (B6) helps on current questions but not historical ones. **Removal is what fixes the historical cases.**
- C-pad keeps the historical wins but has more stale current answers than C, so part of C's current-state gain is the shorter context (the reason C-pad exists).
- Current-state questions: C 10/12, B6 10/12, B5 about 9/12, NR 12/12 (NR fails evolution).
- C's 2 failures are unrecoverable label errors: 6a1eabeb (inverted T) and 4d6b87c8 (both evidence turns out-of-period, so the generator hallucinates).
- Generator input tokens: C 407 vs B5 2013 (−80%). With labelling (2,406 per question) C uses 2,813 in total, more than B3 (1,783); never report the 80% as a total saving.
- The prompts were tuned on these 15 items, so the dev numbers are optimistic. **FROZEN 2026-11-17 (addendum A2, tag prompts-v4-frozen).**

## Blind judge on dev (2026-12-01; experiments/judge-dev/analysis.md)
- deepseek-v4-pro, non-thinking: 940 calls, no empty replies, about US$0.2. It agrees with the keyword scorer on 477/480 correctness and 430/448 stale verdicts.
- All disagreements are on `10e09553`, where the keyword "7" matched the date "7/22". The judge is right in each case. **Correction: NR is 0/6 on historical dev questions (not 3/6).** Only C and C-pad answer the historical dev questions.
- The judge is ready for the test runs; the 30% human audit (112 answers) is with the author.

## Open Questions
- Does C drop required evidence (evidence retention) often enough to hurt correctness?
- How much of the gap between C and D comes from intent errors, and how much from R/T label errors?

## Optimization Trajectory
_No runs yet._
