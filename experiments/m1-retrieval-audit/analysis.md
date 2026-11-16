# M1 — Analysis (CONFIRMATORY)

## Result

| Metric | Proposal | Reproduced |
|---|---|---|
| all-evidence@20 | 72/72 | **72/72** |
| all-evidence@10 | 70/72 | **70/72** (misses: `ce6d2d27`, `184da446`) |
| all-evidence@5 | 55/72 | **55/72** |
| any-evidence@5 | 70/72 | **70/72** |

- Every number matches exactly, so the preprocessing (user turn = unit, bge-small, query prefix, 512 tokens) is the same as in the proposal.
- Evidence turns per question: 68 questions have 2 (old value + new value), 2 have 1, and 2 have 3.
- Haystack: 242.7 user turns per question on average. CPU embedding takes about 15 minutes for all 72 questions.

## What it means
A plain top-5 drops at least one evidence turn in 17/72 questions (24%), yet the top-20 never does. This supports the design decision that the problem is *choosing within the top-20*. It also means B1 starts with a retrieval handicap that C does not have, so the C vs B1 comparison mixes retrieval and selection. The primary comparison (C vs B5) is unaffected.

## Split (frozen, commit = this one)
- 4 questions share an answer session (`07741c44`/`07741c45`, `89941a93`/`89941a94`) and are excluded.
- From the remaining 68 records (seed 20261116): **dev = 15, test = 40, reserve = 13**.
- Saved in `data/processed/ku_split.json`. The top-20 candidate ids are cached in `data/processed/ku_top20.json` and are identical for every condition.
- ⚠ The meaning of "share a history" (a shared answer session) is my reading of the proposal. The thesis author must confirm it.
