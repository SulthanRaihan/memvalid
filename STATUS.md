# STATUS.md

## Current status
- **Verified:**
  - Retrieval audit (all@20 72/72, all@5 55/72): `experiments/m1-retrieval-audit/results/summary.json` (commit 739b27d)
  - Dev pilot v4 (exploratory, keyword-scored): `experiments/dev-pilot-v4/analysis.md` (commit 80605fd)
  - Method frozen: tag `prompts-v4-frozen`
  - Blind judge on dev v3/v4 (deepseek-v4-pro, non-thinking): `experiments/judge-dev/analysis.md`. Agrees with the keyword scorer except on 10e09553, where the judge is right; NR historical corrected to 0/6
  - Human audit of the judge on dev (author, 112 answers): agreement 111/112 correct and 102/103 stale as first entered, full agreement after one corrected entry slip: `experiments/judge-dev/analysis.md`
  - Inter-annotator agreement on the 100-row sample (author's blind labels vs Nathan): R κ 0.910 (97/100), T 100/100 (10 informative rows): `annotations/adjudication_log.md`
  - Oracle D: run on Kaggle 2026-12-20 (90 answers). Blind judge: D 15/15 questions, C 13/15; both C errors are wrong T labels: `experiments/oracle-d/analysis.md`
  - Historical probe: 38/38 drafts verified by the author (2026-12-20). Second annotator's check done: 38/38 clear and correct (2026-12-20).
- **Running:** nothing.
- **Blocked:** test runs, until FREEZE: `experiments/freeze/checklist.md`
- **Next:** see "This week's plan" below.
- **Done when (current milestone M4, dev gold R/T):** 300/300 dev candidates labelled, the second annotator has labelled the 100-row sample, κ for R and T is reported, and disagreements are logged in `annotations/adjudication_log.md`.
- **Updated:** 2026-12-21 by Claude (agent) for Sulthan Syafiq Raihan.

## This week's plan (week of 2026-11-30)
Kept small on purpose. Review at the end of the week.

| # | Who | Task | State |
|---|---|---|---|
| 1 | agent | Add AGENTS.md, PROJECT.md, STATUS.md (supervisor's note) | done |
| 2 | agent | Annotation tooling: guideline v0.2, `annotate_rt.html`, annotator-2 sample, `rt_agreement.py` | done |
| 3 | author | Approve or edit `annotations/RT_guideline.md` v0.2 | done: approved as written (decision 14) |
| 4 | author | Label the first 5 dev questions (100 rows) in `annotate_rt.html`, then note what was unclear | done 2026-12-05 |
| 4b | agent | After item 4: rule checker + independent agent labels; list differences (decision 15) | done: 0 rule issues, T 100/100 same, 19 R differences settled by decision 16 (guideline v0.3); `annotations/adjudication_log.md` |
| 4c | author | Label dev questions 6–15 (200 rows) with guideline v0.3; export and copy into `annotations/` | done 2026-12-05 |
| 4d | agent | After 4c: rule checks + independent labels for questions 6–15; list differences | done: 0 rule issues, T 199/200, 41 R differences (round 2) |
| 4e | author | Settle round 2 (decision 17): 7e974930 row applied; fill `final_R` for the 40 rows in `annotations/round2_review.csv` | done: 39 → supportive, 1 kept irrelevant |
| 4f | agent | After 4e: copy `final_R` into the gold sheet, rerun the checks | done: 0 rule issues |
| 5 | author | Ask someone to be the second annotator | moved to next week |
| 6 | author | Decide P2 and P6 | done: both as recommended (decisions 11, 12) |
| 6b | author | Create the DeepSeek account and API key | done 2026-12-01 |
| 6c | author | Confirm P7; set `DEEPSEEK_API_KEY`; top up | done (¥10 topped up) |
| 6e | agent | Judge protocol, manifest, smoke test, judge dev v4 + v3, comparison, audit sheet | done |
| 6f | author | Human audit of 112 judge verdicts (`annotations/judge_audit_ku_dev_env_qwen3-8b-v4.csv`) | moved to next week |
| 6d | agent | Judge config: `deepseek-v4-pro`, thinking disabled, documented base URL (`src/llm.py`); mock-tested | done |
| 7 | agent | After approval: write a run `manifest.json` (commit, config, seeds, paths) from `src/run.py`. Logging only; the frozen method is unchanged | moved to next week |

## Next week's plan (week of 2026-12-07), proposed; review at the end of the week
| # | Who | Task | State |
|---|---|---|---|
| 1 | author | Judge audit: 112 answers (was 6f) | done 2026-12-07: correct 111/112, stale 102/103 as first entered; 112/112 and 103/103 after the author corrected one entry slip (row 99) |
| 2 | author | Find the second annotator; give them `dev_candidates_annotator2.csv` and the v0.3 guideline (was 5) | done 2026-12-20: Nathan, 100/100 rows |
| 2b | agent | Plain-language kit for the second annotator: `annotations/annotator2/index.html` (EN/ID, autosave, CSV export) and `labelling_sheet.xlsx`, built by `annotations/build_annotator2_kit.py` | built and tested 2026-12-08; used |
| 2c | author | Keep or revisit the round 2 gold, before oracle D | done 2026-12-20: blind labels restored (decision 19) |
| 3 | agent | Run `manifest.json` in `src/run.py`, logging only (was 7) | done 2026-12-07 (author's OK): one entry per invocation with commit, config, seeds, models, paths, token counts, gold-sheet hash for D. Writer unit-tested; full mock run not possible on this machine (`data/processed/ku_records.jsonl` is not here) |
| 4 | agent + author | Oracle D on dev with the adjudicated gold (decision 18): agent prepares the run, the generator runs on Kaggle (author) | done 2026-12-20: D 15/15, C 13/15 (judge) |

## This week's plan (week of 2026-12-21), proposed
| # | Who | Task | State |
|---|---|---|---|
| 1 | agent | Fix checklist items 3, 4, 5 (audit sheet, letter parser, DeepSeek switch); judge reads the probe's newer values from the sheet | done 2026-12-21 |
| 2 | author | Review the test protocol and addendum A4 | done 2026-12-21: both approved, H2 margin stays 10 points |
| 3 | agent | Analysis script for H1–H3, tested on dev (checklist item 2) | done 2026-12-21: reviewed and committed (79243a0) |
| 4 | agent + author | Kaggle notebooks for the test runs, with the PersonaMem format check (checklist item 6) | built 2026-12-21, tested with a fake model only; the author runs the format check on Kaggle |
| 5 | author | Tell the supervisor about FREEZE in January (decision 23) | message drafted by the agent 2026-12-21; not sent |

## Proposed decisions (wait for the author)
P1–P7 are approved (decisions 7–13 in `PROJECT.md`; P4 = addendum A3). Decisions A–D of the FREEZE checklist are approved (decisions 20–23). Test protocol and addendum A4 approved 2026-12-21. H2 is decided by the Tango interval (decision 24); calibration in `experiments/test/code_review.md`. Nothing is waiting.


Left for a later review: when to create `FREEZE` and start test runs (after the judge is validated on dev and the probe is verified; the proposal plans March 2027).

## Experiment ledger
| Run | State | Commit | Config | Seeds | Output |
|---|---|---|---|---|---|
| M1 retrieval audit | VERIFIED | 739b27d | bge-small-en-v1.5, one user turn per unit, 512 tok | — | `experiments/m1-retrieval-audit/results/` |
| Dev mini-pilots #1–#3 (prompts v0–v2) | SUPERSEDED | — | Qwen3-8B, Kaggle 2×T4 | 0 | not in the repo; the author still has the Kaggle zips; notes in `findings.md` |
| Dev mini-pilot (Kaggle) | SUPERSEDED | 7b11a10 | Qwen3-8B, 2 questions | 0 | `data/runs/ku_dev_env_qwen3-8b-kaggle-mini/` |
| Dev pilot v3 (15 q × 8 cond) | SUPERSEDED | 7b11a10 | prompts v3, Qwen3-8B fp16, vLLM 0.11.0 | 0 | `data/runs/ku_dev_env_qwen3-8b-v3/`, `data/labels/ku_dev_env_v3/` |
| Dev mini-pilot v4 | SUPERSEDED | 80605fd | prompts v4 | 0 | `data/runs/ku_dev_env_qwen3-8b-v4-mini/` |
| Dev pilot v4 (15 q × 8 cond) | DONE (exploratory; judge-scored, NR historical corrected) | outputs 80605fd, code 4e9adb2 | prompts v4, Qwen3-8B fp16, TP=2, enforce-eager | 0, 1, 2 | `data/runs/ku_dev_env_qwen3-8b-v4/`, `data/labels/ku_dev_env_v4/` |
| Judge smoke test (v4-mini, 6 answers) | DONE | protocol e939360, code 3d03e16 | `deepseek-v4-pro`, non-thinking (decision 13), LongMemEval KU prompt + j1 | judge shuffle 0 | `data/judged/ku_dev_env_qwen3-8b-v4-mini/` |
| Judge on dev v4 (360) and v3 (120) | DONE (exploratory); human audit done 2026-12-07 | protocol e939360, code 3d03e16 | same | judge shuffle 0 | `data/judged/ku_dev_env_qwen3-8b-v4/`, `data/judged/ku_dev_env_qwen3-8b-v3/`, `experiments/judge-dev/analysis.md` |
| Oracle D on dev (C and D) | DONE (diagnostic, judge-scored) | code d094524 | prompts v4, gold of decision 19, Qwen3-8B fp16, TP=2 | 0, 1, 2 | `data/runs/ku_dev_env_qwen3-8b-oracle-d/`, `experiments/oracle-d/` |
| Test_v2 (B1–B3, B5, B6, C, C-pad, NR) | NOT RUN (locked) | — | — | 0, 1, 2 | — |
| Historical probe (B5, B6, C, C-noIntent, NR) | NOT RUN (locked) | — | — | 0, 1, 2 | — |
| PersonaMem (B1, B3, B5, B6, C) | NOT RUN (locked) | — | — | 0, 1, 2 | — |
| Sensitivity: DeepSeek-V4.1-Flash generator (B5, B6, C on test) | NOT RUN | — | API id `deepseek-flash` = DeepSeek-V4.1-Flash-1017 on 2026-12-01; the id is an alias whose model can change, so record the served version at run time | — | — |
| B4 full context | CUT (design-v2 f) | — | — | — | — |

Provenance note: runs from 2026-12-07 on write `data/runs/<run>/manifest.json`. The pre-freeze runs have no `manifest.json`. Their commit and config above are taken from git history and `research-log.md`.

## Weekly log
| Week of | Done | Decided | Next |
|---|---|---|---|
| 2026-11-16 | Audit, split, pipeline, dev pilots v1–v4, method freeze, old-value sheet, literature survey, Ch3 draft v0.1 | Design-v2, A1, A2, Kaggle | Annotation |
| 2026-11-30 | Repo cloned on the new machine; annotation tooling; AGENTS/PROJECT/STATUS added after supervision | Supervisor: continue as planned, decisions delegated with weekly review. P1–P6 approved (P4 = A3). Judge validated on dev (agrees with keyword scorer; NR historical corrected to 0/6); audit sheet drawn | Items 3, 4, 6f, 7 |
| 2026-12-05 (cont.) | All 300 gold R/T labels (author); rule checker; independent agent labels; adjudication rounds 1–2. Week closed 2026-12-05: items 1–4f and 6–6e done; 5, 6f, 7 moved | Decisions 16–18: `supportive` = same topic, no value (v0.3); round-2 adjudication; blind labels for agreement, adjudicated gold for oracle D | Next week's plan above |
