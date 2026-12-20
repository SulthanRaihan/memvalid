# MemVALID

**Validity-Aware Labeling for Intent-Driven Memory Selection in Conversational Agents**

Master's thesis project by Sulthan Syafiq Raihan, School of Information Engineering, Nanjing Xiaozhuang University (2026–2027).

> **Status (Nov 2026):** method frozen (`prompts-v4-frozen`), development pilot done. The confirmatory test runs are scheduled after the freeze in March 2027. All numbers below are **development-set, exploratory** results.

---

## The problem

Conversational agents answer from a long-term memory of past turns, but user facts change over time. A retrieved memory can be **relevant** to the question and still be **no longer valid**:

> *January:* "I drink tea every morning." · *August:* "I switched to coffee."
> **Q (now):** "What do I drink in the morning?"

Recent temporal-memory systems *label* or *re-rank* such memories but still pass them to the generator. This thesis calls the result **stale-evidence leakage**. Validity also depends on the question: for "What did I drink in **January**?" the tea memory is the valid one, so "always take the newest" is not enough.

**Research question.** When the same validity labels are already shown to the model, does **removing** invalid memories (selection driven by the question's intent) help beyond the labels themselves, or beyond re-ranking?

## Method

MemVALID is a training-free layer between retrieval and generation:

1. **Retrieve.** `bge-small-en-v1.5` returns the top-20 user turns (one memory = one user turn with its session date).
2. **Label.** A frozen LLM (Qwen3-8B, non-thinking, temperature 0) classifies the question's **intent** (`current` / `historical` / `evolution`) and labels each candidate's **relevance R** and **temporal role T** relative to the question.
3. **Select.** Deterministic rules with no LLM (Algorithm 1): drop irrelevant memories, keep the temporal roles that match the intent, rank required memories first, keep at most 5, and sort them by date.

The generator then answers from the selected evidence only.

### Evidence conditions (same retrieval, labels, model and prompt; only the evidence differs)

| ID | Evidence given to the generator |
|---|---|
| B1 | Semantic top-5 |
| B2 | Top-20 re-ranked by recency, keep 5 |
| B3 | All 20 with dates + a temporal instruction |
| B5 | All 20 with predicted R/T labels (**labels, no removal**) |
| B6 | All 20 labelled, valid ones first (**re-ranking, no removal**) |
| **C** | **MemVALID**: at most 5 memories kept by the rules |
| D | As C with human gold labels (dev only, oracle) |
| C-pad | C's selection padded with irrelevant memories (controls for context length) |
| C-noIntent | As C with intent forced to `current` (ablation on the historical probe) |
| NR | Newest *required* memory only (simple heuristic baseline) |

Primary comparison: **C vs B5**. Secondary comparisons: C vs B6 (removal vs re-ranking), C vs D (label errors), C vs C-pad (length), C vs C-noIntent (intent).

## Data

| Set | Role | Size |
|---|---|---|
| LongMemEval, knowledge-update subset | current / historical / evolution questions | dev 15 · test 52 |
| Historical probe (derived from the test records) | past-state questions | ~38 (author + second annotator) |
| PersonaMem (32k) subset | preference evolution / transfer | 80 |

The raw datasets are **not** redistributed here. They are downloaded from their original sources (see `src/data.py` and `src/personamem.py`) under their own licenses.

## Development pilot (exploratory)

Qwen3-8B fp16 on Kaggle 2×T4, prompts v4, 15 dev questions × 3 seeds. Scored with a dev-only keyword scorer, then confirmed by the blind LLM judge.

| | current-state correct (of 12 q) | stale runs (of 36) | historical correct (of 2 q) | generator input tokens |
|---|---|---|---|---|
| B1 top-5 | ~8 | 9 | 0 | 491 |
| B5 labels, no removal | ~9 | 9 | 0–1 | 2013 |
| B6 re-ranking | 10 | 3 | 0 | 2013 |
| **C MemVALID** | **10** | **3** | **2** | **407** |
| NR newest-required | 12 | 0 | 0 | 223 |

Early reading:
- Labels alone still leak stale evidence.
- Removal (C) is the only label-based condition that answers both historical questions.
- C uses about 80% fewer **generator** input tokens than B5. This is not a saving in total: with the labelling calls, C uses 2,813 input tokens per question on dev, against 4,419 for B5 and 1,783 for B3, which needs no labels.
- A newest-wins heuristic is enough for current-state questions but fails on evolution and historical ones.

The blind judge (deepseek-v4-pro, Dec 2026) confirms these numbers except NR on historical questions, which is **0**: the keyword scorer had read the date "7/22" as the answer 7 ([`experiments/judge-dev/analysis.md`](experiments/judge-dev/analysis.md)).

The prompts were tuned on these same 15 questions, so the numbers are optimistic by construction. Details: [`experiments/dev-pilot-v4/analysis.md`](experiments/dev-pilot-v4/analysis.md).

## Research integrity

- **Pre-registration through git.** Every experiment's `protocol.md` is committed before its results (`research(protocol): …` comes before `research(results): …`). Design changes are recorded as addenda in [`experiments/design-v2/protocol.md`](experiments/design-v2/protocol.md).
- **Method freeze.** Tag `prompts-v4-frozen` fixes the prompts, parser, selector and conditions. Tuning happens on dev only.
- **Test lock.** `src/run.py` refuses to run on test splits until `data/processed/FREEZE` exists.
- **Annotation provenance.** Outdated values and question intents were pre-extracted by an LLM assistant and verified by the author (recorded in the `annotator` column). Gold R/T labels for the dev set, the second-annotator check of the probe, and the 30% audit of the judge are done by humans.

## Repository layout

```
src/                 pipeline: data, retrieval, labeling, selector (Algorithm 1), conditions, run, judge, stats
experiments/         one folder per experiment: protocol.md (committed first), code/, analysis.md
annotations/         annotation guideline and sheets (old values, historical probe, dev R/T candidates)
data/processed/      frozen splits, cached top-20 candidates
data/runs, labels/   model outputs (dev only)
colab/               notebooks for Kaggle / Colab / ModelScope (vLLM + Qwen3-8B)
literature/          survey of the related work
paper/               thesis chapter drafts
to_human/            progress reports (HTML)
AGENTS.md            how an agent works here (read first)
PROJECT.md           research question, fixed rules, decision record
STATUS.md            current status, weekly plan, experiment ledger
research-state.yaml  current state, hypotheses, milestones
findings.md          running synthesis of what we know
research-log.md      append-only decision log
```

## Reproducing

```bash
pip install sentence-transformers torch pyyaml        # local: retrieval and analysis (CPU is enough)
python experiments/m1-retrieval-audit/code/run_audit.py   # downloads LongMemEval separately; reproduces the retrieval audit
python -m src.test_selector                           # unit tests for Algorithm 1 and the condition router
```

Generation needs a GPU. Use `colab/memvalid_dev_pilot_kaggle.ipynb` (Kaggle, GPU T4 ×2: vLLM 0.11.0, transformers 4.57.1, fp16, `--enforce-eager`, `--max-num-seqs 16`). Then run:

```bash
python -m src.analyze_pilot data/runs/<run_dir> data/labels/<label_dir>
```

## Citation

If you refer to this work, please cite the thesis (to be finalised in 2027):

```
Sulthan Syafiq Raihan. MemVALID: Validity-Aware Labeling for Intent-Driven Memory Selection
in Conversational Agents. Master's thesis, Nanjing Xiaozhuang University, 2027.
```
