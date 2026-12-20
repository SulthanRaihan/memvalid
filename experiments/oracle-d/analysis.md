# Oracle D on dev: results (DIAGNOSTIC)

Plan: `protocol.md`. Run: `data/runs/ku_dev_env_qwen3-8b-oracle-d/` (Kaggle 2×T4, 2026-12-20, code d094524, 90 answers, 0 empty). Scores are from the blind judge (`deepseek-v4-pro`, prompts j1, 174 calls, 0 empty replies): `data/judged/ku_dev_env_qwen3-8b-oracle-d/`.

**Reproducibility:** C gave the same evidence and the same answer text as the v4 pilot on 45/45 answers. D's wording differs between seeds on 3 questions although its input is identical; the value given is the same.

## C vs D (questions correct; judge; every question has the same outcome in all three seeds)

**Judge check:** the judge agrees with the dev keyword scorer on 90/90 correctness and 84/84 stale verdicts, and gives C the same verdicts as in the v4 pilot (45/45).

| | current /12 | historical /2 | evolution /1 | all /15 | stale | messages kept | generator input tokens |
|---|---|---|---|---|---|---|---|
| C (predicted labels) | 10 | 2 | 1 | 13 | 1 | 2.9 | 407 |
| D (gold labels) | 12 | 2 | 1 | 15 | 0 | 3.9 | 487 |

C and D differ on two questions, both caused by wrong T labels on correctly detected `required` messages:
- `6a1eabeb`: T inverted (old value current-fit, new value out-of-period), so C answers with the old time.
- `4d6b87c8`: both messages with the current value labelled out-of-period, so C removes the answer and the generator makes one up.

## Labeller accuracy against the gold (`code/labeller_accuracy.py`)
- R: 247/300, κ 0.618. `required`: precision 33/37, recall 33/37. Most R errors (45 of 53) are between `supportive` and `irrelevant`, the boundary that decision 19 reports as uneven in the gold.
- T on the 37 gold-required messages: 27/37.

## Reading
1. On these 15 questions the selector and generator answer everything when the labels are right, so C's two remaining errors are labelling errors.
2. T is the weak label: 10 of 37 required messages have the wrong T. Not every T error costs an answer: 59524333, affe2881 and ba61f0b9 have an old value marked current-fit, and C is still correct there.
3. Limits: n = 15, prompts tuned on these questions, no significance test. The method stays frozen.
