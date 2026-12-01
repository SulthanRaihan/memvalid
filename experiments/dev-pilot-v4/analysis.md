# Dev pilot v4: 15 dev questions × 8 conditions × seeds 0–2 (EXPLORATORY)

Qwen3-8B fp16 on Kaggle 2×T4 (vLLM 0.11.0, enforce-eager). Prompts v4: the labeller sees candidates oldest → newest and the T vocabulary depends on intent. Labels are in `data/labels/ku_dev_env_v4/`, runs in `data/runs/ku_dev_env_qwen3-8b-v4/`.

**Scoring:** `code/dev_keyword_score.py`, a DEV-ONLY keyword match of the gold value against the outdated value. On v3 it reproduces the earlier manual reading exactly (C 11, B5 11, B6 9, B1 8, NR 12). The blind LLM judge remains the official metric.

**Seeds:** seeds only shuffle the presentation order of B1, B3, B5 and C-pad. C, B6, NR and B2 are deterministic, so their three seeds repeat the same answer. Counts below are **questions**; for the shuffled conditions they give the majority result plus how many runs were stale.

## Per-question outcome (✓ correct, S stale/wrong-period, · other wrong; three seeds)

| qid | intent | B1 | B3 | B5 | B6 | **C** | C-pad | NR |
|---|---|---|---|---|---|---|---|---|
| 031748ae | evolution | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ··· |
| 08e075c7 | current | ·✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| 10e09553 | historical | ··· | ··· | ·S✓ | ··· | **✓✓✓** | ✓✓✓ | ✓✓✓ |
| 184da446 | current | ··· | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| 18bc8abd | current | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| 4b24c848 | current | ✓✓· | ✓S✓ | ✓S✓ | ··· | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| 4d6b87c8 | current | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | **···** | ··· | ✓✓✓ |
| 59524333 | current | ✓SS | ✓SS | SSS | SSS | **✓✓✓** | SSS | ✓✓✓ |
| 6a1eabeb | current | SS✓ | SS✓ | SSS | ✓✓✓ | **SSS** | SSS | ✓✓✓ |
| 7e974930 | current | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| 945e3d21 | current | SSS | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| affe2881 | current | ✓S✓ | ✓SS | ✓SS | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| ba61f0b9 | current | ✓S✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |
| e66b632c | historical | SSS | SSS | SSS | SSS | **✓✓✓** | ✓✓✓ | SSS |
| ed4ddc30 | current | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ | ✓✓✓ |

## Totals (runs; three seeds)

| | current ok /36 | stale runs | historical ok /6 | wrong-period runs | evolution ok /3 | gen tokens |
|---|---|---|---|---|---|---|
| B1 | 22 | 9 | 0 | 3 | 3 | 491 |
| B3 | 29 | 7 | 0 | 3 | 3 | 1783 |
| B5 | 27 | 9 | 1 | 4 | 3 | 2013 |
| B6 | 30 | 3 | 0 | 3 | 3 | 2013 |
| **C** | **30** | **3** | **6** | **0** | **3** | **407** |
| C-pad | 27 | 6 | 6 | 0 | 3 | 1812 |
| NR | 36 | 0 | 3 | 3 | 0 | 223 |

## Reading (dev, small n, exploratory)
1. **The historical intent is fixed by v4.** On both historical dev questions the labeller now marks the earlier value historical-fit and the later one out-of-period. **C is the only label-using condition that answers both correctly (2/2)**; B5 manages 1 of 6 runs, B6 0/2, NR 1/2. This is the first evidence for H2, and it is the case that newest-wins heuristics cannot handle.
2. **Labels alone leak.** B5 (labels shown, nothing removed) gives 9 stale runs on current-state questions and 4 wrong-period runs on historical ones, against C's 3 and 0. B6 (re-ranked) does better than B5 on current but still fails both historical questions. **Removal, not ranking, fixes the historical cases.**
3. **Context length versus removal.** C-pad (C's selection plus irrelevant padding) keeps C's historical wins (6/6) but has more stale current answers (6 vs 3) and fails 59524333. So part of C's advantage on current questions comes from the shorter context, which is why the C-pad control exists.
4. **Current-state questions: C 10/12 questions, B6 10/12, B5 about 9/12, NR 12/12.** NR remains the strongest on current questions but fails evolution, as by design.
5. **C's two failures are label errors, and they are not recoverable:**
   - `6a1eabeb`: the T labels are still inverted (old current-fit, new out-of-period), so C answers stale. This is the hardest dev item across all versions.
   - `4d6b87c8`: both evidence turns are labelled out-of-period, so C keeps neither and the generator hallucinates "5 titles". This is the asymmetric-risk case from the design review.
6. **Efficiency:** C uses 407 generator input tokens on average, against 2013 for B5 and B6 (−80%). The labelling calls are an extra cost that RQ3 will count.

## Caveats
- 12 current, 2 historical and 1 evolution dev questions. The historical result is **2 questions**.
- The keyword scorer is a diagnostic; the judge (DeepSeek) and the 30% human audit are still to come.
- The prompts were tuned on these same 15 questions (v1–v4), so the dev numbers are optimistic by construction. Only the frozen test set can confirm them.

## Decision proposal
- Treat **v4 as the frozen candidate**. Further tuning on 15 items risks overfitting. Remaining dev work: run the judge on v3/v4, run D once gold R/T exist, and do a targeted error analysis of the two C failures, with any fix pre-registered.

## Correction (2026-12-01, blind judge)
The blind judge (`experiments/judge-dev/analysis.md`) agrees with this keyword reading except on `10e09553`, where the keyword "7" matched the date "7/22" in the question. **NR is 0/6 on historical questions, not 3/6**, and B1–B6 on `10e09553` are wrong-period answers, not "other wrong". C is unchanged (6/6 historical, 0 wrong-period).
