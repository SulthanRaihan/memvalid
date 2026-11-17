"""MemVALID selector (C3) — Algorithm 1 of the proposal. Deterministic, no LLM.

Each candidate is a dict with at least: mid, date, rank (0 = most similar), R, T.
R in {required, supportive, irrelevant}
T in {current-fit, historical-fit, out-of-period, time-irrelevant}
intent in {current, historical, evolution}
"""
from datetime import datetime

R_VALUES = ("required", "supportive", "irrelevant")
T_VALUES = ("current-fit", "historical-fit", "out-of-period", "time-irrelevant")
INTENTS = ("current", "historical", "evolution")

KEEP = {
    "current": {"current-fit", "time-irrelevant"},
    "historical": {"historical-fit", "time-irrelevant"},
    "evolution": set(T_VALUES),
}
R_ORDER = {"required": 0, "supportive": 1, "irrelevant": 2}
MAX_KEEP = 5


def parse_date(s):
    # LongMemEval format: "2023/04/23 (Sun) 08:57"
    return datetime.strptime(s.split(" (")[0] + " " + s.split(") ")[-1], "%Y/%m/%d %H:%M")


def date_key(s):
    """Sortable key for a memory date: LongMemEval calendar dates, or PersonaMem pseudo-dates 'Session k, turn j'."""
    if s.startswith("Session "):
        k, j = s[len("Session "):].split(", turn ")
        return (0, int(k), int(j))
    return (1, parse_date(s).timestamp(), 0)


def _date_key(m):
    # same session date -> session id, then turn index from mid "sid#ti"
    return (date_key(m["date"]), m["mid"].split("#")[0], int(m["mid"].split("#")[-1]))


def rank_by_label(cands):
    """Rule 3: required first, then supportive, then irrelevant; ties by retrieval rank."""
    return sorted(cands, key=lambda m: (R_ORDER[m["R"]], m["rank"]))


def select(cands, intent, max_keep=MAX_KEEP, log=None):
    """Condition C (and D with gold labels). Returns <=max_keep memories in date order."""
    assert intent in INTENTS, intent
    c = [m for m in cands if m["R"] != "irrelevant"]          # rule 1
    c = [m for m in c if m["T"] in KEEP[intent]]               # rule 2
    c = rank_by_label(c)                                       # rule 3
    e = c[:max_keep]                                           # rule 4 (no padding)
    e = sorted(e, key=_date_key)                               # rule 5
    if not e and log is not None:                              # line 6
        log.append("selection failure")
    return e


def rerank_only(cands, intent, valid_first=True):
    """Condition B6: re-rank, remove nothing.

    valid_first=True (default, Table 2 "valid ones first"): candidates passing rules 1-2
    come first in rule-3 order, followed by the remaining ones in rule-3 order. The top of the
    list therefore equals C before truncation, so C vs B6 isolates removal.
    valid_first=False: literal Alg.1 note, rule 3 only (R order) over all candidates.
    DECISION PENDING AUTHOR CONFIRMATION (proposal Table 2 vs Alg.1 note differ).
    """
    if not valid_first:
        return rank_by_label(cands)
    ok = lambda m: m["R"] != "irrelevant" and m["T"] in KEEP[intent]  # noqa: E731
    return rank_by_label([m for m in cands if ok(m)]) + rank_by_label([m for m in cands if not ok(m)])
