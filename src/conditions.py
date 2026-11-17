"""Condition router (proposal Table 2). Every condition shares retrieval, dates, generator, base prompt;
only the evidence that reaches the generator differs."""
from .selector import date_key, rerank_only, select

CONDITIONS = ("B1", "B2", "B3", "B4", "B5", "B6", "C", "D", "C-pad", "C-noIntent", "NR")  # last 3: design-v2


def candidates(record, top20_mids):
    """Top-20 memories (retrieval rank order) with rank attached."""
    by_mid = {m["mid"]: m for m in record["memories"]}
    return [dict(by_mid[mid], rank=i) for i, mid in enumerate(top20_mids)]


def attach_labels(cands, labels):
    """labels: {mid: {"R":..., "T":...}} (predicted for B5/B6/C, gold for D)."""
    return [dict(m, **labels[m["mid"]]) for m in cands]


SHUFFLABLE = ("B1", "B3", "B5", "C-pad")  # conditions whose presentation order is retrieval order


def build_evidence(cond, record, top20_mids, *, pred=None, gold=None, intent=None, full_history=None,
                   pred_current=None, shuffle_seed=0):
    """Return dict(evidence=[...memories...], show_labels=bool, temporal_instruction=bool, full_context=str|None).

    pred_current: labels produced with intent forced to 'current' (C-noIntent only).
    shuffle_seed: design-v2 (d2). 0 = retrieval order. k>0 permutes the PRESENTATION order of SHUFFLABLE
    conditions with one fixed permutation of the top-20 per (question, seed); membership never changes.
    Conditions whose order is defined by design (B2 recency, B6 labels, C/D/C-noIntent date, NR single)
    are unaffected, so their seeded runs are identical (documented limitation).
    """
    out = _build(cond, record, top20_mids, pred, gold, intent, full_history, pred_current)
    if shuffle_seed and cond in SHUFFLABLE:
        import random
        perm = list(top20_mids)
        random.Random(f"{record.get('question_id', '')}|{shuffle_seed}").shuffle(perm)
        pos = {mid: i for i, mid in enumerate(perm)}
        out["evidence"] = sorted(out["evidence"], key=lambda m: pos[m["mid"]])
    out["shuffle_seed"] = shuffle_seed if cond in SHUFFLABLE else 0
    return out


def _build(cond, record, top20_mids, pred, gold, intent, full_history, pred_current):
    cands = candidates(record, top20_mids)
    out = dict(show_labels=False, temporal_instruction=False, full_context=None)
    if cond == "B1":
        ev = cands[:5]
    elif cond == "B2":
        # recency re-ranking of the top-20, keep 5. DECISION: newest session first, ties by retrieval rank
        # (proposal does not define the recency formula) -> pending author confirmation.
        by_rank = sorted(cands, key=lambda m: m["rank"])
        ev = sorted(by_rank, key=lambda m: date_key(m["date"]), reverse=True)[:5]  # stable: ties keep rank order
    elif cond == "B3":
        ev, out["temporal_instruction"] = cands, True
    elif cond == "B4":
        ev, out["full_context"] = [], full_history
    elif cond == "B5":
        ev, out["show_labels"] = attach_labels(cands, pred), True
    elif cond == "B6":
        ev, out["show_labels"] = rerank_only(attach_labels(cands, pred), intent), True
    elif cond in ("C", "D"):
        labels = pred if cond == "C" else gold
        log = []
        ev = select(attach_labels(cands, labels), intent, log=log)
        out["show_labels"] = True   # same label rendering as B5/B6 so only removal differs
        out["selection_log"] = log
    elif cond == "C-pad":
        # C's selection + predicted-irrelevant candidates, shown in retrieval order like B5 (max 20)
        lab = attach_labels(cands, pred)
        keep = {m["mid"] for m in select(lab, intent)}
        ev = [m for m in lab if m["mid"] in keep or m["R"] == "irrelevant"]
        out["show_labels"], out["n_selected"] = True, len(keep)
    elif cond == "C-noIntent":
        ev = select(attach_labels(cands, pred_current), "current")
        out["show_labels"] = True
    elif cond == "NR":
        lab = attach_labels(cands, pred)
        req = [m for m in lab if m["R"] == "required"]
        ev = [max(req, key=lambda m: (date_key(m["date"]), -m["rank"]))] if req else lab[:1]
        out["show_labels"], out["fallback"] = True, not req
    else:
        raise ValueError(cond)
    out["evidence"] = ev
    return out
