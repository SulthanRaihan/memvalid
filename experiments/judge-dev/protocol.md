# Judge on the dev pilots — protocol

**Committed:** 2026-12-01, before any real judge call. Dev only; no test data is touched.

## Purpose
Score the existing dev pilot answers with the official metric, the blind LLM judge, instead of the dev keyword scorer. This validates the judge before the test runs. It does **not** tune anything: the method is frozen (A2), and no prompt, parser, selector or condition may change because of these results.

## Inputs (already in git)
| Run | Answers | Source commit |
|---|---|---|
| `data/runs/ku_dev_env_qwen3-8b-v4-mini/` (smoke test) | 6 | 80605fd |
| `data/runs/ku_dev_env_qwen3-8b-v4/` (main) | 360 = 15 q × 8 cond × 3 seeds | 80605fd |
| `data/runs/ku_dev_env_qwen3-8b-v3/` | 120 = 15 q × 8 cond × seed 0 | 7b11a10 |

## Judge (fixed)
- Model `deepseek-v4-pro` (DeepSeek-V4-Pro-0813 per the API docs on 2026-12-01), base URL `https://api.deepseek.com`, non-thinking, temperature 0, max 10 output tokens (decision 13).
- **Correctness:** the LongMemEval knowledge-update prompt, verbatim (`src/judge.py` `KU_TEMPLATE`), parsed as in LongMemEval (`"yes"` anywhere in the reply).
- **Stale answer:** the thesis prompt `OUTDATED_TEMPLATE` (version j1) with the author-verified `old_value_gold`, parsed strictly (reply starts with "yes"). Asked for 14 of 15 dev questions; `031748ae` (evolution) has no outdated value.
- Blind: the judge never sees the condition. Items are judged in an order shuffled with seed 0.
- Each judged directory gets a `manifest.json` (commit, judge config, prompt version, input and output paths, time, token totals).

## Procedure
1. **Smoke test** on the 6 mini-pilot answers. Pass if every verdict is non-empty, starts with yes/no, and the API reports the model `deepseek-v4-pro`. If it fails, stop and record the failure; do not run step 2.
2. Judge v4, then v3. The run resumes where it stopped, so an interrupted run is continued, not restarted.
3. **Budget cap:** stop if the total cost exceeds ¥10 (expected ≈ ¥2–3: about 950 calls × 250 input tokens).

## Analysis (planned before seeing verdicts)
- Per condition and intent: judge-correct answers and stale answers (current-state questions only), as counts over questions × seeds, as in `experiments/dev-pilot-v4/analysis.md`.
- **Agreement with the dev keyword scorer** on correctness and staleness: raw agreement and a list of every disagreement with its answer text. The keyword scorer is a diagnostic, so a disagreement is not settled by either side automatically; the 30% human audit decides.
- No significance tests: n = 15 and the prompts were tuned on these items.

## Human audit (author)
`annotations/make_judge_audit.py` draws a 30% sample per condition (seed 20261116). The sheet hides the judge verdict and the condition. The author marks correct / stale for each answer, and the judge-human agreement is reported. This is a human-only task.

## Outputs
`data/judged/<run_dir>/judged_j1.jsonl`, `data/judged/<run_dir>/manifest.json`, `experiments/judge-dev/analysis.md`, `annotations/judge_audit_<run_dir>.csv` (+ `__KEY.json`).
