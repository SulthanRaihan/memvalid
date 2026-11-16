# Literature survey — MemVALID

The metadata comes from the arXiv API (fetched 2026-11-17). All 18 arXiv IDs cited in the proposal resolve, and their titles match. The summaries are paraphrased from the abstracts only, so the full texts still have to be read before writing Chapter 2. The four non-arXiv references (THEANINE, HiCoMER, TSM, APEX-MEM) have **not** been verified yet.

Proposal ref numbers are given in [brackets].

## A. Benchmarks and evidence that the problem matters

| Ref | Paper | What it does | Relevance to MemVALID |
|---|---|---|---|
| [1] | **LongMemEval** (Wu et al., arXiv 2410.10813, 2024) | 500-question benchmark covering five memory abilities. Long-context and commercial assistants drop about 30% in accuracy. Proposes index–retrieve–read with session decomposition and time-aware query expansion. | Main dataset (KU subset). Source of the judge prompt. |
| [2] | **PersonaMem** (Jiang et al., arXiv 2504.14225, COLM 2025) | 180+ simulated user histories of up to 60 sessions. The task is to pick the response that fits the user's *current* profile. Frontier models score about 50%. | Evolution / transfer set. |
| [3] | **STALE** (Chao et al., arXiv 2605.06527, 2026) | 400 implicit-conflict scenarios (1,200 queries): state resolution, premise resistance, policy adaptation. Best model 55.2%. Prototype: CUPMem. | Motivation: implicit invalidation is hard. Optional extra set. |
| [4] | **Memora / FAMA** (Uddin et al., arXiv 2604.20006, 2026) | Conversations spanning weeks to months. The FAMA metric penalises reuse of obsolete memories. Memory agents bring only marginal gains. | Motivation for measuring stale reuse explicitly. Our stale-memory rate plays the same role. |
| [19] | **Supersede** (Patel, arXiv 2606.27472, 2026) | gpt-5.4 drops from 92% to 77% on LongMemEval-KU when the full history is replaced by a self-maintained memory. RL environment; GRPO on Qwen2.5-3B goes from 9.0% to 16.7%. | Shows the ceiling with full history and the gap opened by memory. Justifies a mid-size backbone. |
| [20] | **EvoArena / EvoMem** (Xu et al., arXiv 2606.13681, 2026) | Benchmark of progressive environment updates (agents average 39.6%) and a patch-based memory. | Out of scope (agentic). Optional PersonaMem-Evo. |
| [9] | **TANGLE / CAAP** (Yang et al., arXiv 2608.13921, 2026) | 541 instances of irreducible memory conflict. Models detect the conflict but act poorly on it. | Reason to keep the rules minimal. Conflict handling stays out of scope. |

## B. Validity handled at write time

| Ref | Paper | Mechanism | Contrast with MemVALID |
|---|---|---|---|
| [10] | **StateMem** (Fan et al., arXiv 2608.19652, 2026) | State-first memory that tracks supersession. StateMemBench (234 scenarios). Current-state accuracy rises 0.205→0.363 (DeepSeek-V4-Flash) and 0.149→0.233 (Qwen-3.5-9B). | Withholds superseded state at write time, so it cannot answer historical questions. Our historical probe tests exactly this. Source of the length-matched control idea. |
| [11] | **TEPA** (Zhou et al., arXiv 2608.07429, 2026) | Revokes a memory when contradicting evidence arrives under the same key, and keeps the revoked history for audit. 0.950 under full reversal vs 0.210 for last-write-wins. | Revocation at write time, keyed. MemVALID works at read time, conditioned on the question. |
| [12] | HiCoMER (Shi et al., EMNLP 2026, pp. 58002–58015) | Hierarchical memory for validity-aware retrieval. | **Still unverified.** Not found automatically in the Anthology; ask the author for the link. |

## C. Validity handled at read time (closest work)

| Ref | Paper | Mechanism | Question it leaves open → our test |
|---|---|---|---|
| [5] | **TEM** (Song et al., arXiv 2610.21900, 2026) | Training-free. Versioned, source-linked facts; historical versions are *labelled* before answering. 48.75–56.73% fewer tokens than session-aware RAG; +7.92 / +10.58 on LoCoMo. | Labels without removal → **C vs B5** (primary). |
| [6] | **RaMem** (Yang et al., arXiv 2606.22844, 2026) | Four stages; anchors memories to their episodic context and prioritises context-compatible evidence. Average F1 more than 10% above baselines. | Prioritises without removing → **C vs B6**. Qwen3-8B is one of its backbones. |
| [13] | **TSM** (Su et al., Findings ACL 2026, pp. 29935–29951, doi 10.18653/v1/2026.findings-acl.1496, verified) | Timeline indexed by *event* time (not dialogue time). Consolidates related facts into durative memories and **retrieves using the query's temporal intent**. Up to +12.2 points on LongMemEval and LoCoMo. | → C vs B3. ⚠ **TSM already conditions retrieval on temporal intent**, so MemVALID's novelty cannot be "intent" alone. It is intent-conditioned **removal under identical labels**. Cite TSM explicitly in the intent discussion. |
| [14] | **Chronos** (Sen et al., arXiv 2603.16862, 2026) | Dated event tuples in event and turn calendars, queried through tool calls. 92.60% / 95.60% on LongMemEval-S. | A full pipeline, where the value of selection alone is not isolated → our controlled design and oracle D. **Note:** these very high LongMemEval-S scores confirm the ceiling risk. |
| [15] | **TRACE** (Xiong et al., arXiv 2609.33517, 2026) | Training-free admissibility layer for returning agents ("Return View"). 98.4–99.5% rejection of invalid information; +18.5 to +27.5 on STALE Type II. | Removal-like behaviour, but in a multi-agent setting. Has component ablations, but not identical labels with vs without removal. |
| [16] | **ConvMemory v3** (Pan, arXiv 2606.26753, 2026) | Validity layer with a dual-evidence gate (MiniLM + DeBERTa slot heads). An opt-in *demote* mode raises current-active H@1 from 45.1% to 95.7%. | Demote = re-ranking, which is close to our B6. Uses trained heads; ours is LLM labelling, training-free. |
| [17] | **Memory-T1** (Du et al., arXiv 2512.20092, 2025) | Temporal + relevance pruning, then an RL policy. A 7B model reaches 67.0% on Time-Dialog. | Trained; ours is training-free. |
| [8] | **MemGuide** (Du et al., arXiv 2505.20231, 2025) | Intent-driven selection plus a slot-gain re-ranker (fine-tuned LLaMA-8B). Task success 88%→99% on MS-TOD. | Source of the *intent* idea, applied there to task-oriented dialogue. |
| [7] | **THEANINE** (Ong et al., NAACL 2025, pp. 8631–8661, doi 10.18653/v1/2025.naacl-long.435, verified) | Keeps past memories instead of deleting them, links them by time and cause-and-effect, and introduces the TeaFarm evaluation. | Source of the "keep history" idea. ⚠ The DOI in the proposal is written `naacllong` and must be `naacl-long`. |

| [21] | **APEX-MEM** (Banerjee et al., ACL 2026, pp. 16470–16489, doi 10.18653/v1/2026.acl-long.749, verified) | Property graph, append-only storage, and a multi-tool retrieval agent that resolves changing information at query time. 88.88% on LoCoMo, **86.2% on LongMemEval**. | Agentic pipeline, not compared (as in the proposal). |

## D. After generation

| Ref | Paper | Mechanism |
|---|---|---|
| [18] | **StateAuditor** (Sun & He, arXiv 2608.01619, 2026) | Proposes old→new state transitions, verifies them deterministically, and repairs the response. 0.736 vs 0.686 on STALE. |

## E. Models
| [22] | **Qwen3** (Yang et al., arXiv 2505.09388, 2025) | Dense and MoE models from 0.6B to 235B, with unified thinking/non-thinking modes. |

## Observations for the thesis (agent notes)
1. **Newer model generation.** StateMem [10] already evaluates **Qwen-3.5-9B** and **DeepSeek-V4-Flash**. A reviewer may ask why we use Qwen3-8B. The answer is RaMem comparability plus fixed open weights. Keep that justification explicit, and consider Qwen3.5 as the sensitivity model if the budget allows.
2. **Ceiling.** Chronos reports 92.6–95.6% on LongMemEval-S overall. This supports making the **stale-memory rate the primary H1 metric** (design-v2 d3).
3. **Closest competitor to the "removal vs re-ranking" framing:** ConvMemory v3 demote mode. Read its ablations in full to check whether it already compares demote with drop. If it does, cite it and reposition our contribution as the identical-labels, intent-conditioned comparison.
4. **TSM already uses query temporal intent**, so frame the contribution as intent-conditioned *removal* with identical labels, not intent per se.
5. **TEM is the most direct foil** for C vs B5 (training-free, labels historical versions, published Oct 2026).

## To do
- [x] Verified THEANINE, TSM, APEX-MEM (2026-11-17). [ ] HiCoMER still unverified.
- [ ] Read the full texts of TEM, RaMem, ConvMemory v3, StateMem, and Supersede.
- [ ] Re-scan arXiv in February 2027 for new work on removal vs labelling.
