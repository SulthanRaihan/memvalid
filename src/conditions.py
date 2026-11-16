"""Condition router (proposal Table 2). Every condition shares retrieval, dates, generator, base prompt;
only the evidence that reaches the generator differs."""
from .selector import parse_date, rerank_only, select

CONDITIONS = ("B1", "B2", "B3", "B4", "B5", "B6", "C", "D")


def candidates(record, top20_mids):
    """Top-20 memories (retrieval rank order) with rank attached."""
    by_mid = {m["mid"]: m for m in record["memories"]}
    return [dict(by_mid[mid], rank=i) for i, mid in enumerate(top20_mids)]


def attach_labels(cands, labels):
    """labels: {mid: {"R":..., "T":...}} (predicted for B5/B6/C, gold for D)."""
    return [dict(m, **labels[m["mid"]]) for m in cands]


def build_evidence(cond, record, top20_mids, *, pred=None, gold=None, intent=None, full_history=None):
    """Return dict(evidence=[...memories...], show_labels=bool, temporal_instruction=bool, full_context=str|None)."""
    cands = candidates(record, top20_mids)
    out = dict(show_labels=False, temporal_instruction=False, full_context=None)
    if cond == "B1":
        ev = cands[:5]
    elif cond == "B2":
        # recency re-ranking of the top-20, keep 5. DECISION: newest session first, ties by retrieval rank
        # (proposal does not define the recency formula) -> pending author confirmation.
        ev = sorted(cands, key=lambda m: (-parse_date(m["date"]).timestamp(), m["rank"]))[:5]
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
    else:
        raise ValueError(cond)
    out["evidence"] = ev
    return out
