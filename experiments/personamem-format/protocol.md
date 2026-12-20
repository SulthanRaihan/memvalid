# PersonaMem format check: protocol

**Written:** 2026-12-21, before any model output on PersonaMem (decision 21). This is not an experiment: nothing is scored, and the correct answers are not read.

## Question
Do the frozen multiple-choice prompt and the labeller produce readable output on PersonaMem, and do the test prompts fit the model server?

## Data
Three questions **outside** the 80-question test subset, one each from `track_full_preference_evolution`, `provide_preference_aligned_recommendations` and `recalling_the_reasons_behind_previous_updates`: the first one outside the subset after shuffling the sorted ids with `random.Random("format-check|<type>")`. They may share a persona with test questions (PersonaMem has only 37 contexts). They are never added to the results.

## Run
`colab/memvalid_format_check_kaggle.ipynb`: B1, B3, B5, B6, C at seed 0 = 15 replies, same serving and prompts as the test runs. The notebook also checks the data, the retriever and the longest test prompts, without any model call on test questions.

## Pass
1. 15 of 15 replies are readable under addendum A4.
2. No labelling call fails to parse entirely (`rt_parse_failure`). Missing single labels are reported.
3. Every data, retriever and size check prints OK.

## If it fails
Nothing is changed silently. The failure is recorded, and the author decides before FREEZE whether a change is needed. Any change to prompts, parser or serving is a new addendum and is reported as a deviation.
