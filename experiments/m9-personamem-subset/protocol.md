# M9 — PersonaMem subset (evolution / transfer set)

**Locked:** 2026-11-17, before any model output on PersonaMem. **TEST-ONLY set:** prompts and rules are frozen on LongMemEval first, so this set measures transfer.

## Source
HF `bowen-upenn/PersonaMem`, 32k version: `questions_32k.csv` (589 questions) and `shared_contexts_32k.jsonl` (37 contexts). Each question's context is `shared_context[:end_index_in_shared_context]`.

## Findings that force decisions (⚠ need author confirmation)
1. **No dates.** The turns carry no timestamps; the only structure is turn order plus `system` persona messages at session boundaries. MemVALID needs a date per memory and a question time.
   **Decision:** each memory gets an ordinal pseudo-date `"Session {k}, turn {j}"`, where k counts system messages and j is the position of the user turn. The question time is "after the last turn". The labeller and the rule-5 date sort use this order. This is a **setting difference from LongMemEval (relative order, not calendar dates)** and is reported as such.
2. **Type names.** The proposal's mix (~30 / ~25 / ~15 / ~10) maps to the CSV `question_type` values like this:

| Proposal | CSV type (count in 32k) | Take |
|---|---|---|
| tracking the full preference evolution | `track_full_preference_evolution` (139) | 30 |
| acknowledging the latest preference | **no exact type.** Closest: `provide_preference_aligned_recommendations` (55), "aligned with current preferences" ⚠ | 25 |
| revisiting reasons behind preferences | `recalling_the_reasons_behind_previous_updates` (99) | 15 |
| recalling shared facts | `recall_user_shared_facts` (129) | 10 |

## Sampling (deterministic)
- Per type, use `random.Random(20261117)` to shuffle the question ids (sorted first), then take the quota greedily, **at most 3 questions per shared context per type**, so that a few personas do not dominate.
- Output `data/processed/personamem_subset.json`, containing the question ids, the mapping, and the seed.

## Memory construction
- Memory unit = one **user** turn in the sliced context. System (persona) and assistant turns are not memories.
- Query = `user_question_or_message`.
- Retrieval: same bge-small configuration, top-20 per question, cached in `data/processed/personamem_top20.json`.

## Generation and scoring
- Multiple choice: the generator gets the evidence plus the options and must reply with the option letter. The prompt is a separate template (`prompts.MC_*`), frozen together with the others.
- Score: exact match of the parsed letter against `correct_answer`. No LLM judge. Parse failures count as wrong and are logged.
- Conditions: B1, B3, B5, B6, C (proposal). The stale-rate and wrong-period rate do not apply.

## Not done here
No model is run on this set before the freeze (`src/run.py` treats `personamem` as a test dataset).
