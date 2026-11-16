# Research Findings — MemVALID

## Research Question
When the same validity labels are already shown to the generator, does removing invalid memories add value beyond the labels themselves (C vs B5) or beyond re-ranking (C vs B6), and does this hold for historical and evolution intents?

## Current Understanding
Nothing has been measured in this workspace yet. The proposal's preliminary audit used bge-small-en-v1.5 on 72 knowledge-update (KU) records:
- the top-20 contains all evidence turns in 72/72 records;
- the top-10 contains all of them in 70/72;
- the top-5 contains all of them in only 55/72 (at least one evidence turn in 70).

So the problem is *choosing among the top-20*, not retrieval. This audit still has to be reproduced here (milestone M1).

## Key Results
_None yet._

## Patterns and Insights
_None yet._

## Lessons and Constraints
- The local GPU is a GTX 1650 (4 GB), so only retrieval and embedding run locally. Qwen3-8B generation must run on Colab (vLLM) or through an API.
- Some tasks are for humans only: gold R/T labels, second-annotator checks, historical-probe gold answers, and the 30% audit of the judge. The agent may only produce drafts that are clearly marked as unverified. Drafts never feed oracle D or the judge.
- Prompts and rules may only be tuned on DEV. Do not look at TEST outputs before the freeze.

## Open Questions
- Does C drop required evidence (evidence retention) often enough to hurt correctness?
- How much of the gap between C and D comes from intent errors, and how much from R/T label errors?

## Optimization Trajectory
_No runs yet._
