# M1 — Retrieval audit reproduction + dev/test split freeze

**Type:** CONFIRMATORY (reproduces proposal §4) + data preparation
**Locked:** 2026-11-16, before running

## What
1. From `longmemeval_s_cleaned.json` (HF `xiaowu0162/longmemeval-cleaned`), take the `knowledge-update` questions: 78 in total, 72 after dropping `_abs`.
2. Memory unit = one **user** turn, stored with its session date. Evidence turns = user turns with `has_answer == True`.
3. Retriever: `BAAI/bge-small-en-v1.5`, query prefix `Represent this sentence for searching relevant passages: `, `max_seq_length = 512`, normalized embeddings, cosine similarity. Retrieval runs per question over that question's own haystack only.
4. Metrics per k ∈ {5, 10, 20}:
   - **all-evidence@k**: every evidence turn is in the top-k.
   - **any-evidence@k**: at least one evidence turn is in the top-k.

## Prediction (from proposal)
all@20 = 72/72, all@10 = 70/72, all@5 = 55/72, any@5 = 70/72.
If the numbers differ by more than 2 records, look into the preprocessing differences before moving on. Possible causes: the cleaned vs original file, or truncation.

## Split freeze (deterministic)
- "Questions that share a history": two KU questions are linked if they share any **answer** session id. Connected groups of size > 1 are kept out of both splits, as the proposal requires.
- From the remaining records, with `random.Random(20261116)`, draw **dev = 15** and **test = 40**. Any leftover records become `reserve` (unused).
- Save the result to `data/processed/ku_split.json` (question ids only) and commit it. After this commit the split is frozen.
- The operationalisation of "share a history" is the agent's reading of the proposal. **Needs human confirmation** before the March freeze.

## Outputs
- `results/audit_per_question.csv`
- `results/summary.json`
- `data/processed/ku_records.jsonl`: one KU question per line with its memory units (user turns + dates + evidence flags), shared by every later stage.
