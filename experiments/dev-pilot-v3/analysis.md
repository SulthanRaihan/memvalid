# Dev pilot v3 — 15 dev questions, seed 0 (EXPLORATORY)

Qwen3-8B fp16 on Kaggle 2×T4 (vLLM 0.11.0, enforce-eager), prompts v3, labels cached in `data/labels/ku_dev_env_v3/`.
**Scoring: the agent's manual reading of the dev answers. This is diagnostic only; the blind judge gives the official numbers.** Dev items may be inspected and used for tuning.

## Correctness by intent (manual)

| Condition | current (12) | stale answers (current) | historical (2) | evolution (1) | gen. prompt tokens |
|---|---|---|---|---|---|
| B1 top-5 | 8 | 2 | 0 | 1 | 491 |
| B5 labels, all 20 | 11 | 1 | 0 | 1 | 2013 |
| B6 labels + re-rank | 9 | 3 | 0 | 1 | 2013 |
| **C MemVALID** | **11** | **1** | 0 | 1 | **544** |
| C-pad | 9 | 1 | 0 | 1 | 1473 |
| NR newest-required | **12** | 0 | 0 | 0 | 223 |

## What the labeller does (dataset evidence turns)
- **Intent: 15/15 match the verified intent_gold** (12 current, 2 historical, 1 evolution).
- Current questions:
  - The newest evidence turn is labelled current-fit in 11/12 cases; the exception is 6a1eabeb, where the labels are inverted.
  - The older evidence turn is labelled out-of-period in 6/12, *current-fit* in 4/12 (mostly cumulative counts: pages, tops, species, and 6a1eabeb), and supportive/time-irrelevant in 2/12.
- Historical questions fail on both. In 10e09553 both evidence turns were labelled out-of-period; in e66b632c both were historical-fit. In both, every condition answered with the newer value (wrong-period).
- R slip: in 3 questions the labeller wrote R = "time-irrelevant". The parser now normalises this to irrelevant and logs it as `r_normalized`.

## Interpretation
1. **On current-state dev questions, C ≈ B5 (11/12 each) and both beat B1 (8/12).** C does this with about 73% fewer generator input tokens than B5 (544 vs 2013), which points the same way as H3 on tokens.
2. **Re-ranking alone (B6) is worse than both (9/12, 3 stale).** Putting labelled-valid memories first did not stop the generator from using stale ones. This is an early sign for the "removal vs re-ranking" question (C vs B6).
3. **The simple NR heuristic is best on current questions (12/12)** but fails the evolution question (it reports "0 engineers"). This is what the design review predicted: on current-state questions C's advantage over a newest-wins heuristic is small. **The case for C must rest on historical/evolution intents and on label-shown-but-not-removed leakage (B5/B6).**
4. **Historical handling is the weakest part (0/2 for every condition).** The labeller does not separate the earlier value from the later one when the question asks about the past. With only 2 dev items this needs more dev evidence; the 5 historical test items and the probe are where H2 is decided.
5. C-pad (9/12) lies between B6 and C. Irrelevant padding hurt in 2 cases (4d6b87c8 answered "30"; 59524333 dropped the time). n is small, so read this cautiously.

## Next (dev only)
- v4 candidate: give the labeller the candidates **sorted by date** (oldest→newest). This targets both the inverted current labels and the historical confusion.
- Then rerun all 15 dev questions with seeds 0–2 plus D (when gold R/T exist), and run the blind judge.
