"""M1: reproduce retrieval audit and freeze the dev/test split (see ../protocol.md)."""
import csv
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.data import build_ku_records, save_jsonl  # noqa: E402
from src.retrieval import rank  # noqa: E402

EXP = ROOT / "experiments/m1-retrieval-audit"
RES = EXP / "results"
RES.mkdir(parents=True, exist_ok=True)
KS = (5, 10, 20)
SEED = 20261116

records = build_ku_records()
assert len(records) == 72, len(records)
save_jsonl(records)

rows, top20 = [], {}
t0 = time.time()
for r in records:
    texts = [m["text"] for m in r["memories"]]
    order, _ = rank(r["question"], texts)
    ev = {i for i, m in enumerate(r["memories"]) if m["is_evidence"]}
    row = {"question_id": r["question_id"], "n_memories": len(texts), "n_evidence": len(ev)}
    for k in KS:
        top = set(order[:k])
        row[f"all@{k}"] = int(ev <= top)
        row[f"any@{k}"] = int(bool(ev & top))
    rows.append(row)
    top20[r["question_id"]] = [r["memories"][i]["mid"] for i in order[:20]]
wall = time.time() - t0

with (RES / "audit_per_question.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
(ROOT / "data/processed/ku_top20.json").write_text(json.dumps(top20, indent=1), encoding="utf-8")

summary = {f"{m}@{k}": sum(x[f"{m}@{k}"] for x in rows) for m in ("all", "any") for k in KS}
summary.update(n=len(rows), wall_time_s=round(wall, 1),
               evidence_per_q={str(n): sum(x["n_evidence"] == n for x in rows) for n in sorted({x["n_evidence"] for x in rows})},
               mean_memories=round(sum(x["n_memories"] for x in rows) / len(rows), 1))

# ---- split freeze: exclude groups sharing an answer session ----
parent = {r["question_id"]: r["question_id"] for r in records}
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
owner = {}
for r in records:
    for sid in r["answer_session_ids"]:
        if sid in owner:
            parent[find(r["question_id"])] = find(owner[sid])
        else:
            owner[sid] = r["question_id"]
groups = {}
for r in records:
    groups.setdefault(find(r["question_id"]), []).append(r["question_id"])
shared = sorted(q for g in groups.values() if len(g) > 1 for q in g)
eligible = sorted(q for g in groups.values() if len(g) == 1 for q in g)
rng = random.Random(SEED)
pool = eligible[:]
rng.shuffle(pool)
split = {"seed": SEED, "rule": "exclude questions sharing any answer_session_id; dev=15, test=40, rest=reserve",
         "dev": sorted(pool[:15]), "test": sorted(pool[15:55]), "reserve": sorted(pool[55:]),
         "excluded_shared_history": shared}
(ROOT / "data/processed/ku_split.json").write_text(json.dumps(split, indent=1), encoding="utf-8")
summary["split"] = {k: len(v) for k, v in split.items() if isinstance(v, list)}

(RES / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print(json.dumps(summary, indent=1))
