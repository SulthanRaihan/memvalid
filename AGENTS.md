# AGENTS.md — how an agent works in this repository

## Before acting
1. Read `PROJECT.md` (what we research, fixed rules, decision record) and `STATUS.md` (where we are, this week's plan).
2. Skim the last rows of `research-log.md`.
3. Work only on items in **This week's plan** in `STATUS.md`. Anything else is proposed there for the next weekly review, not started.

## Working rules
- **Keep the splits and evaluation rules fixed.** `data/processed/ku_split.json`, the test lock (`data/processed/FREEZE`), the method freeze (tag `prompts-v4-frozen`), the judge prompts and the metric definitions do not change. A change that cannot be avoided becomes a new addendum in `experiments/design-v2/protocol.md`, committed **before** any result it affects, and is reported as a deviation.
- **Protocol before results.** Every experiment has `experiments/<name>/protocol.md`, committed before its outputs (`research(protocol): …` before `research(results): …`).
- **Record provenance for every run:** git commit, config (model, serving settings, prompt version, conditions), seed(s), and output paths. Write them in the run's `manifest.json` and in the experiment ledger in `STATUS.md`.
- **Mark unrun experiments** as `NOT RUN` in the ledger. Never present a planned number as a result.
- **Preserve failed runs.** Do not delete or overwrite failed, aborted or superseded outputs. Keep them in place, mark them `FAILED` or `SUPERSEDED` in the ledger, and log the reason.
- **Update `STATUS.md` after every work session** (status block, ledger, weekly log), and append one row to `research-log.md`.

## Limits
- Human-only tasks are never done by the agent: gold R/T labels, second-annotator checks, verification of the historical probe, the 30% judge audit. The agent may only prepare drafts marked `UNVERIFIED`.
- The agent never types, stores or asks for API keys. The author puts them in environment variables or Kaggle Secrets.
- TEST outputs are not looked at or run before the FREEZE file exists.
- **Weekly scope.** The supervisor reviews progress weekly. Do the agreed plan, then stop and summarise for review. Do not over-deliver beyond the plan.

## Decisions
The supervisor delegated design decisions to the author, on condition that each one is recorded. The agent proposes a decision with its reason; it counts only after the author approves it in the weekly review. Approved decisions go into the decision record in `PROJECT.md`.

## Conventions
- Commit messages: `research(<type>): <summary>`, with types such as protocol, results, data, annotation, pipeline, prompts, report, docs.
- Repository documents are in English. The author chats in Indonesian.
- Commit only when the author asks.
