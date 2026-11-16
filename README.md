# MemVALID — autoresearch workspace

Thesis: *MemVALID: Validity-Aware Labeling for Intent-Driven Memory Selection in Conversational Agents*. The proposal is in `../Revised/`.

| Path | Purpose |
|---|---|
| `research-state.yaml` | Central state: hypotheses, milestones, constraints |
| `findings.md` | Evolving synthesis (read first every session) |
| `research-log.md` | Append-only decision log |
| `literature/` | One note per paper, plus `survey.md` |
| `src/` | Reusable pipeline code (loader, retrieval, labeling, selector, judge) |
| `data/` | `raw/` (git-ignored downloads) and `processed/` (frozen splits, metrics CSV) |
| `annotations/` | Guideline and sheets for HUMAN annotation (never auto-filled as gold) |
| `experiments/<slug>/` | `protocol.md` (committed before running), code, results, `analysis.md` |
| `to_human/` | Progress reports (HTML) |
| `paper/` | Thesis chapters |
