# Chapter 3 — Research Design and System

> **DRAFT v0.1 (agent-written, 2026-11-17), for the author to revise.** It is based on the proposal and the pre-registered design-v2 (`experiments/design-v2/protocol.md`). It contains no results. Items marked ⟦TBD⟧ depend on pilot decisions or author confirmation.

## 3.1 Problem formulation

A conversational agent holds a memory store $\mathcal{M}$ of past user turns. Each memory $m$ carries a timestamp $d(m)$, the date of its session. A question $q$ is asked at reference time $t$. A retriever returns a candidate set $M_q \subset \mathcal{M}$ with $|M_q| = 20$, ranked by semantic similarity to $q$. A frozen generator $G$ answers from the evidence $E \subseteq M_q$ it receives.

A memory can be **relevant** to $q$ and still be **invalid** for $q$. That happens when a later memory supersedes its value and $q$ asks about the present, or when it is newer than the period $q$ asks about. When an invalid memory reaches $G$, we call it **stale-evidence leakage**, and it can produce an outdated answer.

Validity depends on the question. The same memory ("I drink tea", January) is invalid for "What do I drink now?" (asked in August, after a switch to coffee). It is valid for "What did I drink in January?". A fixed newest-wins policy therefore cannot be correct for every question.

**Research question.** Suppose the same validity labels are already shown to $G$. Does *removing* invalid memories, with deterministic rules conditioned on the question's intent, improve answers? We compare it with (i) showing all labelled memories and (ii) re-ranking them without removal.

## 3.2 The MemVALID layer

MemVALID sits between retrieval and generation. It does not train or modify any model.

**Stage C1 — Retrieve.** BAAI/bge-small-en-v1.5 embeds every user turn: one turn is one memory, with a maximum of 512 tokens and normalised embeddings. The query uses the BGE retrieval prefix. The top-20 user turns by cosine similarity form $M_q$. Retrieval runs per question, over that question's own history only.

**Stage C2 — Label.** Two calls to a frozen LLM at temperature 0, in non-thinking mode:
1. *Intent* $I(q,t) \in \{\textit{current}, \textit{historical}, \textit{evolution}\}$.
2. For each candidate $m \in M_q$, given $q$, $t$, $I$ and $d(m)$:
   - *relevance* $R(m) \in \{\textit{required}, \textit{supportive}, \textit{irrelevant}\}$;
   - *temporal role* $T(m) \in \{\textit{current-fit}, \textit{historical-fit}, \textit{out-of-period}, \textit{time-irrelevant}\}$.

All 20 labels come back in a single JSON response. Malformed or missing labels fall back to $(\textit{supportive}, \textit{time-irrelevant})$, which keeps the memory under every intent. Every fallback is logged and reported per condition.

**Stage C3 — Select (Algorithm 1).** No LLM is used here.

```
KEEP(current)    = {current-fit, time-irrelevant}
KEEP(historical) = {historical-fit, time-irrelevant}
KEEP(evolution)  = all T values
1: C ← {m ∈ M_q : R(m) ≠ irrelevant}                 ▷ rule 1
2: C ← {m ∈ C : T(m) ∈ KEEP(I)}                      ▷ rule 2
3: sort C by R (required first), then retrieval rank ▷ rule 3
4: E ← first min(5, |C|) items of C (no padding)     ▷ rule 4
5: sort E by session date                            ▷ rule 5
6: if E = ∅: log "selection failure"
```

The same labels always produce the same selection. The generator then answers from $E$, with the labels shown in the same format used for B5 and B6.

## 3.3 Datasets

| Set | Source | Intent tested | Size | Use |
|---|---|---|---|---|
| LongMemEval-KU | knowledge-update questions of LongMemEval-S (cleaned) [1] | current | 78 → 72 without abstention → 68 eligible | dev 15 / test 53 |
| Historical probe | derived from the 53 test records; written and checked by humans | historical | ≤ 51 (2 records have a single evidence turn) | test only |
| PersonaMem subset [2] | 32k-token histories, multiple choice | evolution / transfer | ≈ 80 (30 / 25 / 15 / 10 by type) | test only |

**Preprocessing.** Each user turn becomes one memory, dated by its session. Evidence turns are the user turns marked `has_answer`. 68 of the 72 KU questions have exactly two evidence turns, the old value and the new value.

**Split.** Two questions count as sharing a history when they share an answer session. Four such questions are excluded. The remaining 68 are split with seed 20261116 into dev 15, test 40 and reserve 13. Under design-v2 the test set is test + reserve = 53. Results on the original 40 are also reported.

**Human annotation.**
- **Gold $R$/$T$** for the 300 dev candidates, following the annotation guideline (Appendix ⟦TBD⟧). A second annotator labels a 30% sample, and Cohen's κ is reported separately for $R$ and $T$.
- **The old value** of every KU question, which the stale-memory metric needs.
- **The historical probe question and its gold answer**, checked by a second annotator.

## 3.4 Evidence conditions

All conditions share the retrieval, the candidate set, the dates, the generator and the base prompt. Only the evidence that reaches $G$ differs.

| ID | Evidence given to $G$ | # memories | Purpose |
|---|---|---|---|
| B1 | Semantic top-5 | 5 | Plain RAG |
| B2 | Top-20 re-ranked by recency (newest session first), keep 5 ⟦TBD: confirm formula⟧ | 5 | Newest-wins heuristic |
| B3 | All 20 with dates + temporal instruction | 20 | Prompt-only temporal reasoning (supporting comparison) |
| B4 | Full history, no retrieval | all | On the cut list (design-v2 f) |
| B5 | All 20 with predicted $R$/$T$ labels | 20 | **Labels without selection** |
| B6 | All 20 labelled: candidates passing rules 1–2 first (rule-3 order), then the rest ⟦TBD: confirm⟧ | 20 | **Re-ranking without removal** |
| C | MemVALID (Algorithm 1), labels shown | ≤ 5 | Proposed |
| D | As C, with gold labels (dev only) | ≤ 5 | Upper bound under oracle labels |
| C-pad | C's selection + candidates predicted *irrelevant*, in retrieval order | ≤ 20 | Separates removal of invalid relevant memories from context length and order |
| C-noIntent | As C, with intent forced to *current* for labelling and selection (historical probe) | ≤ 5 | Value of the intent component |
| NR | Newest memory with $R$ = required only | 1 | Simple heuristic that ignores $T$ and intent |

**Planned comparisons.**
- **Primary:** C vs B5.
- **Removal vs re-ranking:** C vs B6.
- **Removal net of length and order:** C-pad vs B5, and C vs C-pad.
- **Label error:** C vs D.
- **Intent:** C vs C-noIntent on the probe.
- **Supporting:** C vs B3 and C vs NR.

## 3.5 Metrics

**Answer quality.**
- *Correctness*: a blind LLM judge using the LongMemEval knowledge-update prompt, verbatim, for KU. The default prompt is used for the probe.
- *Stale-memory rate* (KU, primary for H1): the share of answers that present the old value as the answer. A second judge prompt receives the human-annotated old value.
- *Wrong-period rate* (probe): the share of answers that give the newer value to a question about the past.
- PersonaMem: multiple-choice accuracy.

**Evidence quality.**
- Evidence retention: the share of gold evidence turns that survive selection.
- Recall@5 and nDCG@5 against gold labels (dev).
- Label accuracy and macro-F1 of the predicted $R$, $T$ and intent against gold (dev).
- Label parse-failure rate.

**Efficiency.** Generator input and output tokens, labelling tokens, end-to-end latency, and API cost per question. Because C sees a shorter context than B5 and B6, token counts are always reported next to accuracy.

**Judge validity.** About 30% of the verdicts, stratified by condition, are re-checked by hand. The auditor sees neither the verdict nor the condition. Agreement between the judge and the human is reported.

## 3.6 Models and implementation

- **Retriever:** bge-small-en-v1.5, run locally on CPU. The top-20 is cached once and reused by every condition.
- **Labeller and generator:** Qwen3-8B [22], open weights, non-thinking mode, temperature 0. It is served with vLLM on ⟦TBD: ModelScope Notebook A10 24 GB, bf16⟧ with a maximum context of 16k tokens. A dev smoke test measured about 2k input tokens for B5 and for the labelling call.
  - **Why this model:** RaMem uses it as a backbone; its weights are fixed, so runs are reproducible; and it leaves headroom below the near-ceiling accuracy of strong models with full history [19]. Newer open models, for example the Qwen3.5 family used in [10], are acknowledged; the backbone is fixed after the dev pilot.
- **Judge:** DeepSeek-V4-Pro through the API, a different model family from the generator ⟦TBD: exact model id⟧.
- **Sensitivity run:** DeepSeek-V4.1-Flash as generator for B5, B6 and C on the KU test set. All of its answers are checked by hand.
- **Labels** are computed once per question, on retrieval order, and cached. Every condition and seed reuses them.
- **Logging:** every answer is traced to its retrieved and selected memories, labels, intent, label errors, tokens, latency, model, provider and prompt version.

## 3.7 Runs and statistical analysis

- **Seeds.** Each condition runs with seeds 0–2. Seed 0 uses retrieval order. Seeds 1–2 shuffle the *presentation order* (never the membership) for conditions whose order is retrieval order (B1, B3, B5, C-pad). Conditions whose order is fixed by design (B2, B6, C, D, C-noIntent, NR) are deterministic at temperature 0, so their seeded runs are identical, and we report this.
- **Inference.** Paired differences per question, with percentile bootstrap 95% CIs (10,000 resamples), plus exact McNemar tests on discordant pairs.
- **Interpretation.** With about 50 test questions per set, no significance is promised and a null result is acceptable. Effect sizes are reported descriptively.
- **Pre-registration and freeze.** Prompts, rules and model are tuned on dev only. They are frozen in March 2027, when a FREEZE file and a git tag are created. Before that, the code refuses to run on test splits. Protocols are committed before their results.

## 3.8 Deviations from the proposal

⟦Insert the table from `experiments/design-v2/protocol.md` (a–f). Add the compute platform, ModelScope instead of Colab, and any backbone change made after the pilot.⟧

## 3.9 Threats to validity

- **Ceiling effects** on KU accuracy. LongMemEval-S systems report 86–96% [14, 21]. This is why the stale-memory rate is the primary metric.
- **Label errors and the irreversibility of removal.** C cannot recover a memory it removed by mistake, whereas B5 still shows it. We report a 2×2 analysis of label correctness against answer correctness, and the C–D gap.
- **Construct validity of the historical probe.** The author writes it, so it may contain explicit time cues that make intent classification easy. A second annotator checks it, and its limits are discussed.
- **The LLM judge** may be biased. It comes from a different family and is blind, and 30% of its verdicts are audited by hand.
- **Small n.** About 50 questions per set, so CIs are reported throughout.
- **Generalisation.** English only, one memory = one user turn, and a single backbone plus one sensitivity model.
- **Overlap with related work.** TSM [13] already conditions retrieval on temporal intent, and ConvMemory v3 [16] demotes superseded memories. The contribution claimed here is the *controlled comparison* of removal against labelling and re-ranking, with identical labels.
