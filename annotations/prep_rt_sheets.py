"""Prepare the dev R/T sheets for human annotation (guideline v0.2). Idempotent; never touches filled labels.

  python annotations/prep_rt_sheets.py

1. dev_candidates_for_annotation.csv: the intent column takes the author-verified intent_gold from old_value_sheet.csv,
   and a `conflict` column is added. Existing R_gold/T_gold/annotator/notes are kept.
2. dev_candidates_annotator2.csv: the second-annotator sample = 30% of the dev QUESTIONS (all 20 candidates each,
   because T needs the other candidates), drawn per intent with seed 20261116. Labels empty. Never overwritten.
"""
import csv
import random
import sys
from pathlib import Path

ANN = Path(__file__).resolve().parent
MAIN = ANN / "dev_candidates_for_annotation.csv"
SECOND = ANN / "dev_candidates_annotator2.csv"
COLS = ["question_id", "question_date", "question", "intent", "retrieval_rank", "mid", "memory_date", "memory_text",
        "R_gold", "T_gold", "annotator", "conflict", "notes"]
SEED = 20261116


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows):
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)


intent = {r["question_id"]: r["intent_gold"].strip() for r in read(ANN / "old_value_sheet.csv")}
rows = read(MAIN)
out = []
for r in rows:
    if not intent.get(r["question_id"]):
        sys.exit(f"intent_gold missing for {r['question_id']}")
    out.append({c: r.get(c, "") for c in COLS} | {"intent": intent[r["question_id"]]})
write(MAIN, out)
print(f"{MAIN.name}: {len(out)} rows, columns {COLS}")

if SECOND.exists():
    print(f"{SECOND.name} exists; not redrawn")
else:
    qs = {}
    for r in out:
        qs.setdefault(r["intent"], []).append(r["question_id"]) if r["question_id"] not in qs.get(r["intent"], []) else None
    rng = random.Random(SEED)
    pick = set()
    for it in sorted(qs):
        k = round(0.3 * len(qs[it]))
        pick |= set(rng.sample(sorted(qs[it]), k))
    sample = [{c: ("" if c in ("R_gold", "T_gold", "annotator", "conflict", "notes") else r[c]) for c in COLS}
              for r in out if r["question_id"] in pick]
    write(SECOND, sample)
    print(f"{SECOND.name}: {len(pick)} questions {sorted(pick)}, {len(sample)} rows")
