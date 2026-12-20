# Design v2 — deviations from the proposal (pre-registered)

**Locked:** 2026-11-17, before any generation run. Approved by the author in chat ("setuju lanjut aja dlu").
**Status with supervisor:** to be discussed. These changes tighten the design; RQ1–RQ3 and H1–H3 are unchanged.

| # | Change | Why | Where it reports |
|---|---|---|---|
| a | Annotate the **old value** for every KU dev and test question (human). | The stale-memory rate needs to know what a stale answer looks like. | H1 |
| b | New condition **C-pad**: C's selected memories plus candidates with predicted R = irrelevant, in retrieval-rank order (as in B5), up to 20. Labels are shown. | Separates *removing stale evidence* from *shorter context and date order*. C-pad vs B5 = effect of removing stale/invalid relevant memories; C vs C-pad = effect of length and order. | H1 (supporting) |
| c | New ablation **C-noIntent**: the labeler and selector run with intent forced to `current`. Historical probe only. | Direct test of whether the intent component matters. | H2 (supporting) |
| d1 | Test set = 40 frozen test + 13 reserve = **53** KU questions. The original 40-question subset is also reported. | Power. The reserve has never been used. | all |
| d2 | The three runs per condition use **candidate order shuffled with seeds 1–3** instead of identical greedy repeats. Run 0 (retrieval order) is the primary result. | Greedy repeats are nearly identical, so shuffling gives real variance and an order-sensitivity measure. | all |
| d3 | Report **McNemar exact** on discordant pairs alongside the paired bootstrap 95% CI. The **stale-memory rate** is the primary metric for H1. | Small n; accuracy has a ceiling. | H1 |
| e | New baseline **NR (newest-required)**: from the predicted labels, keep only the newest memory with R = required (fallback: retrieval top-1). Labels are shown. | A simple heuristic that ignores T and intent. If C ≈ NR on current-state questions, C's added value is on historical questions. | H1, H2 (supporting) |
| f | **B4** (full context, 128k) moves to the cut list. It runs through an API only if the budget allows after the main runs. | It is not part of any primary comparison; the 128k KV cache does not fit typical Colab GPUs. | — |

## Unchanged
Retrieval (bge-small, top-20), labels (two LLM calls), Algorithm 1, generator Qwen3-8B (temperature 0, non-thinking), judge, B1–B3, B5, B6, C, D, PersonaMem conditions, and the freeze in March.

## Reporting
The thesis gets a "Deviations from the proposal" subsection that lists this table.

## Addendum A1 (2026-11-17, before any test run): exclude `618f13b2`
- **Why:** LongMemEval label noise. Both evidence turns are dated 2023/05/30, but the turn stating "four times" is timestamped 22:16, *after* the "six times" turn at 17:45, while the gold answer is *six*. Every date-based condition (B2, NR, C, D) is penalised by this data error rather than by its method.
- **Rule:** remove it from `test_v2` (53 → 52) and from the original `test` subset if present. Report it in the thesis as a known label-noise exclusion.
- Decided by the author on review of the LLM-filled old-value sheet. No model output on test exists at the time of this decision.

## Addendum A2 (2026-11-17): PROMPT AND METHOD FREEZE (v4)
Decided by the author after dev pilot v4 (`experiments/dev-pilot-v4/analysis.md`), to stop tuning on the 15 dev questions.
Frozen from this commit (git tag `prompts-v4-frozen`):
- **Prompts v4** (`src/prompts.py`, PROMPT_VERSION = "v4"): the intent prompt (past tense ≠ historical), the R/T prompt with an intent-conditioned T vocabulary and a matching example, and candidates listed oldest → newest to the labeller.
- **Parser** (`src/labeling.py`): JSON array/fence tolerant; out-of-set T rejected; R "time-irrelevant" → irrelevant; every fallback logged.
- **Algorithm 1 exactly as in the proposal.** No fallback for an empty selection; `C-fb` is NOT adopted.
- **Conditions:** B1, B2, B3, B5, B6, C, D (dev only), C-pad, C-noIntent (probe), NR; B4 stays on the cut list.
- **Model and serving:** Qwen3-8B, temperature 0, non-thinking; vLLM 0.11.0 + transformers 4.57.1, fp16, TP=2, enforce-eager, max-num-seqs 16, FlashInfer sampler off (Kaggle 2×T4).
- **Seeds 0–2** (presentation shuffle for B1/B3/B5/C-pad only).

Still allowed on dev after the freeze (they measure, they do not change the method): the blind judge, oracle D once gold R/T exist, the judge audit, and error analysis.
Not allowed: any change to the prompts, parser, selector or conditions. If a change ever becomes unavoidable, it gets a new addendum, a version bump, and it is reported as a deviation.
Dev results v1–v4 are reported as **development/pilot** results (optimistic by construction); the confirmatory claims come from test_v2 (n = 52), the historical probe and PersonaMem after the FREEZE file is created.

## Addendum A3 (2026-12-01): seeds, clarification only
- **Why:** d2 says the three runs use "seeds 1–3" with run 0 as the primary result, while A2 says "seeds 0–2". The two texts disagree; the code and dev pilot v4 follow A2.
- **Rule:** the three runs per condition are seed 0 = retrieval order (the primary result) and seeds 1 and 2 = presentation order shuffled (B1, B3, B5, C-pad only; other conditions repeat seed 0's evidence). Across-seed variance is reported for the shuffled conditions only.
- **No code change.** This is `src/conditions.py` as frozen under A2. Decided by the author on the agent's recommendation (decision 9 in `PROJECT.md`). No test output exists at the time of this decision.

## Addendum A4 (2026-12-21): PersonaMem letter parsing
Approved by the author on 2026-12-21. Scoring only: prompts and method are unchanged. No PersonaMem output exists at the time of this change.
- **Why:** the parser in `src/score_mc.py` took a first word for the answer: "I think (b)" was read as (i), "A good choice is (c)" as (a).
- **Only an explicitly stated letter counts:** a single letter in brackets anywhere, so "(b)" and "I think (b)" are both B; or a reply that is only a letter or starts with "b)", "b." or "b:".
- **Explanations are never used to guess a choice.** A reply that describes an option without its letter has no identifiable choice.
- **Ambiguous:** two or more different letters in brackets, for example "(a) or (b)", also has no identifiable choice, even if one of them comes first.
- **Handling:** such replies get their own status, `unreadable`, separate from `incorrect`. Accuracy is the number correct out of all questions, so an unreadable reply earns no credit and no question drops out. The number of unreadable replies is always reported, together with the accuracy among readable replies.
