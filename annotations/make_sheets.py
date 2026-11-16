"""Design-v2 data prep: extend test split to 53, and build EMPTY annotation sheets for the human.
The agent never fills *_gold / probe columns. Sheets are UTF-8 with BOM so Excel opens them correctly."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data import load_jsonl  # noqa: E402

SPLIT = ROOT / "data/processed/ku_split.json"
ANN = ROOT / "annotations"

split = json.loads(SPLIT.read_text(encoding="utf-8"))
if "test_v2" not in split:
    split["test_v2"] = sorted(split["test"] + split["reserve"])
    split["test_v2_rule"] = "design-v2 (d1): frozen test 40 + reserve 13; original 'test' kept for reporting"
    SPLIT.write_text(json.dumps(split, indent=1), encoding="utf-8")

recs = {r["question_id"]: r for r in load_jsonl()}
top20 = json.loads((ROOT / "data/processed/ku_top20.json").read_text(encoding="utf-8"))


def ev_turns(r):
    return [m for m in r["memories"] if m["is_evidence"]]


def write(path, header, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(path.name, len(rows), "rows")


# 1) Old-value sheet (design-v2 a): dev + test_v2
rows = []
for sp in ("dev", "test_v2"):
    for qid in split[sp]:
        r = recs[qid]
        ev = sorted(ev_turns(r), key=lambda m: m["date"])
        evtxt = "\n---\n".join(f"[{m['date']}] {m['text'][:600]}" for m in ev)
        rows.append([qid, sp, r["question_date"], r["question"], r["answer"], len(ev), evtxt, "", "", ""])
write(ANN / "old_value_sheet.csv",
      ["question_id", "split", "question_date", "question", "new_answer_dataset", "n_evidence_turns",
       "evidence_turns_by_date", "old_value_gold", "notes", "annotator"], rows)

# 2) Historical-probe sheet (test_v2 only, test only per proposal). Human writes question + gold.
rows = []
for qid in split["test_v2"]:
    r = recs[qid]
    ev = sorted(ev_turns(r), key=lambda m: m["date"])
    feasible = "yes" if len(ev) >= 2 else "no (single evidence turn)"
    evtxt = "\n---\n".join(f"[{m['date']}] {m['text'][:600]}" for m in ev)
    rows.append([qid, r["question_date"], r["question"], feasible, evtxt, "", "", "", "", ""])
write(ANN / "historical_probe_sheet.csv",
      ["question_id", "question_date", "original_question", "probe_feasible", "evidence_turns_by_date",
       "probe_question", "probe_gold_answer", "probe_time_anchor", "checked_by_2nd_annotator", "notes"], rows)

# 3) Dev R/T candidate sheet (M4): 15 x 20; no evidence flag shown to avoid biasing R
rows = []
for qid in split["dev"]:
    r = recs[qid]
    by = {m["mid"]: m for m in r["memories"]}
    for rank, mid in enumerate(top20[qid]):
        m = by[mid]
        rows.append([qid, r["question_date"], r["question"], "current", rank, mid, m["date"], m["text"], "", "", "", ""])
write(ANN / "dev_candidates_for_annotation.csv",
      ["question_id", "question_date", "question", "intent", "retrieval_rank", "mid", "memory_date", "memory_text",
       "R_gold", "T_gold", "annotator", "notes"], rows)
