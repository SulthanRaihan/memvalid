# Research Log

Chronological record of research decisions and actions. Append-only.

| # | Date | Type | Summary |
|---|------|------|---------|
| 1 | 2026-11-16 | bootstrap | Read the thesis proposal (MemVALID). Initialised the workspace from the autoresearch templates. Seeded the state with RQ1–RQ3, H1–H3, the 8 conditions, the datasets, the human-only tasks and the freeze rule. Compute check: GTX 1650 4 GB, so retrieval runs locally and generation goes through Colab or an API. |
| 2 | 2026-11-16 | inner-loop | M1 (protocol 1406c3a): downloaded LongMemEval-S cleaned (78 KU questions, 72 non-abstention). Retrieval audit with bge-small reproduced the proposal exactly: all@20 72/72, all@10 70/72, all@5 55/72, any@5 70/72. Froze the dev/test split (15/40/13 reserve, 4 shared-history records excluded, seed 20261116). The split rule needs confirmation from the author. |
| 3 | 2026-11-16 | bootstrap | Drafted the R/T annotation guideline v0.1 (annotations/RT_guideline.md) for human review. |
| 4 | 2026-11-16 | report | to_human/progress-001.html: M1 audit reproduction, frozen split, items needing the author. |
| 5 | 2026-11-16 | bootstrap | M3 pipeline skeleton: selector (Alg.1), B6 re-rank, condition router B1-B6/C/D, prompts v0, OpenAI-compatible client (env-var keys only), labeler JSON parser with logged fallback; 8 unit tests pass. Logged B6/B2 definition ambiguities for author. |
| 6 | 2026-11-16 | outer-loop | Proposal design review (brainstorming lenses). Found: the stale rate needs an old-value annotation that is missing; length/order confound in C vs B5 (proposed C-pad); intent untested on KU (proposed C-noIntent); low power (n=40, three greedy runs nearly identical); asymmetric label-error risk. Holding further pipeline work until the author decides (user asked to pause). Commit pending. |
| 7 | 2026-11-17 | outer-loop | Author approved all recommendations. Design-v2 protocol committed first (b420a55). Added C-pad, C-noIntent and NR to the router (9 tests pass). test_v2 = 40 + 13 reserve = 53. Built empty human sheets: old values (68), historical probe (53, 51 feasible), dev R/T candidates (300). |
| 8 | 2026-11-17 | bootstrap | M5b/M5c: src/run.py (cached labels, per-answer traces, freeze guard, D dev-only on complete gold, B4 blocked) and src/stats.py (paired bootstrap CI, McNemar exact; self-test OK). Fixed shuffle semantics: the seed permutes presentation only, never membership. Mock dry run on dev: 9 conditions × 2 seeds OK. |
| 9 | 2026-11-17 | bootstrap | M7 judge: LongMemEval KU and default judge prompts copied verbatim from evaluate_qa.py (substring 'yes' parsing kept for comparability), blind and shuffled; added an outdated-value prompt (j1) for stale/wrong-period that needs the human old-value sheet. Judge-audit sampler: 30% stratified, verdicts and condition hidden from the auditor. M6: Colab notebook for the dev pilot (vLLM Qwen3-8B, L4/A100). All mock-tested; nothing real has run yet. |
