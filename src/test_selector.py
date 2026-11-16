"""Unit tests for Algorithm 1 and the condition router. Run: python -m pytest src -q  (or python -m src.test_selector)"""
import json
from pathlib import Path

from .conditions import build_evidence
from .labeling import parse_rt
from .selector import rerank_only, select

TEA = {"mid": "s1#0", "date": "2023/01/10 (Tue) 08:00", "rank": 1, "text": "I drink tea every morning."}
COFFEE = {"mid": "s2#0", "date": "2023/08/05 (Sat) 09:00", "rank": 0, "text": "I switched to coffee now."}
NOISE = {"mid": "s3#0", "date": "2023/05/01 (Mon) 10:00", "rank": 2, "text": "My cat is called Mochi."}


def lab(m, R, T):
    return dict(m, R=R, T=T)


def test_current_intent_removes_stale():
    c = [lab(TEA, "required", "out-of-period"), lab(COFFEE, "required", "current-fit"), lab(NOISE, "irrelevant", "time-irrelevant")]
    assert [m["mid"] for m in select(c, "current")] == ["s2#0"]


def test_historical_intent_keeps_old():
    c = [lab(TEA, "required", "historical-fit"), lab(COFFEE, "required", "out-of-period")]
    assert [m["mid"] for m in select(c, "historical")] == ["s1#0"]


def test_evolution_keeps_all_relevant_in_date_order():
    c = [lab(COFFEE, "required", "current-fit"), lab(TEA, "required", "historical-fit"), lab(NOISE, "irrelevant", "time-irrelevant")]
    assert [m["mid"] for m in select(c, "evolution")] == ["s1#0", "s2#0"]


def test_max_five_no_padding_and_failure_log():
    many = [dict(TEA, mid=f"x{i}#0", rank=i, R="supportive", T="current-fit") for i in range(9)]
    assert len(select(many, "current")) == 5
    log = []
    assert select([lab(NOISE, "irrelevant", "time-irrelevant")], "current", log=log) == [] and log == ["selection failure"]


def test_required_before_supportive_then_rank():
    a = dict(TEA, mid="a#0", rank=0, R="supportive", T="current-fit")
    b = dict(TEA, mid="b#0", rank=5, R="required", T="current-fit")
    assert [m["mid"] for m in rerank_only([a, b], "current", valid_first=False)] == ["b#0", "a#0"]


def test_b6_keeps_everything_valid_first():
    c = [lab(TEA, "required", "out-of-period"), lab(COFFEE, "required", "current-fit"), lab(NOISE, "irrelevant", "time-irrelevant")]
    out = rerank_only(c, "current")
    assert len(out) == 3 and out[0]["mid"] == "s2#0"


def test_parse_rt_fallback():
    labs, errs = parse_rt('{"labels":[{"id":0,"R":"required","T":"current-fit"}]}', 2)
    assert labs[0]["R"] == "required" and labs[1]["R"] == "supportive" and errs == ["rt_missing:1"]


def test_parse_rt_bare_array_and_fence():
    txt = '```json\n[{"id": 0, "R": "required", "T": "current-fit"}, {"id": 1, "R": "out-of-period", "T": "x"}]\n```'
    labs, errs = parse_rt(txt, 2)
    assert labs[0] == {"R": "required", "T": "current-fit"} and errs == ["rt_missing:1"]  # invalid values rejected, logged


def test_router_on_dev_record():
    root = Path(__file__).resolve().parents[1]
    split = json.loads((root / "data/processed/ku_split.json").read_text())
    top20 = json.loads((root / "data/processed/ku_top20.json").read_text())
    from .data import load_jsonl
    rec = next(r for r in load_jsonl() if r["question_id"] == split["dev"][0])
    mids = top20[rec["question_id"]]
    fake = {m: {"R": "supportive", "T": "current-fit"} for m in mids}
    sizes = {c: len(build_evidence(c, rec, mids, pred=fake, gold=fake, intent="current")["evidence"])
             for c in ("B1", "B2", "B3", "B5", "B6", "C", "D")}
    assert sizes == {"B1": 5, "B2": 5, "B3": 20, "B5": 20, "B6": 20, "C": 5, "D": 5}, sizes


def test_design_v2_conditions():
    rec = {"memories": [TEA, COFFEE, NOISE]}
    mids = ["s2#0", "s1#0", "s3#0"]  # retrieval order
    pred = {"s1#0": {"R": "required", "T": "out-of-period"}, "s2#0": {"R": "required", "T": "current-fit"},
            "s3#0": {"R": "irrelevant", "T": "time-irrelevant"}}
    ids = lambda c, **kw: [m["mid"] for m in build_evidence(c, rec, mids, pred=pred, intent="current", **kw)["evidence"]]  # noqa: E731
    assert ids("C-pad") == ["s2#0", "s3#0"]          # stale tea removed, irrelevant padding kept, retrieval order
    assert ids("NR") == ["s2#0"]                     # newest required
    cur = {"s1#0": {"R": "required", "T": "out-of-period"}, "s2#0": {"R": "required", "T": "current-fit"},
           "s3#0": {"R": "irrelevant", "T": "time-irrelevant"}}
    assert ids("C-noIntent", pred_current=cur) == ["s2#0"]
    base = set(ids("B5"))
    shuf = [ids("B5", shuffle_seed=s) for s in (1, 2, 3)]
    assert all(set(x) == base for x in shuf)          # membership unchanged under shuffle
    assert ids("C", shuffle_seed=2) == ids("C")       # date-ordered condition unaffected


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
