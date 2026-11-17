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
