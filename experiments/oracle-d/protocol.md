# Oracle D on dev: protocol

**Written:** 2026-12-20, before any D answer exists. Dev only; diagnostic. Nothing in the method may change because of the result (A2).

## Question
How much does C lose because Qwen3-8B mislabels R and T? D is C with the human gold labels (decision 19). Selector, generator prompt, retrieval and dates are identical.

## Run
- 15 dev questions × {C, D} × seeds 0, 1, 2 = 90 answers. Notebook: `colab/memvalid_oracle_d_kaggle.ipynb`, code pinned at d094524, serving as in `experiments/design-v2/protocol.md`.
- C is generated again in the same session, so that C and D share one environment. It uses the cached v4 labels, so no label is recomputed.
- C and D present evidence in date order, so the seeds do not change their input. The unit of analysis is the **question** (n = 15), not the 45 answers.
- The predicted intent equals the gold intent on all 15 questions, so C vs D isolates the R and T labels.

## Analysis (fixed now)
1. Primary: judge-correct questions, D vs C (`deepseek-v4-pro`, prompts j1, as in `experiments/judge-dev/protocol.md`). A question counts as correct if at least 2 of 3 seeds are correct. Report the count and every question where C and D differ.
2. Secondary: stale or wrong-period answers (same majority rule), number of messages kept, generator input tokens.
3. Labeller accuracy against the gold: R (3 classes), T on the gold-required rows, and which label error explains each C/D difference.
4. No significance test: n = 15 and the prompts were tuned on these questions.

## Known limits, stated in advance
- **Little headroom:** the keyword scorer gave C 13 of 15 questions in the v4 pilot, so D can gain at most about 2. A small gap means label errors cost little on dev, not that they cost little in general.
- D is not guaranteed to beat C. Gold `supportive` rows also reach the generator, and `supportive` is broader in questions 1–5 than in 6–15 (decision 19).
- The gold was decided (decision 19) before any D answer and before the labeller accuracy was computed.

## Checks done before the run
Mock run at d094524 on records rebuilt from the annotation sheet: 90 answers, manifest written, and C selects the same messages as the v4 pilot on 15/15 questions. C and D select different messages on 14/15 questions.
