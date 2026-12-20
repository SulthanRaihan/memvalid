"""Labeller (Qwen3-8B, prompts v4) against the human gold on dev: R on all rows, T on the gold-required rows.

  python experiments/oracle-d/code/labeller_accuracy.py
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
R = ("required", "supportive", "irrelevant")


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return (po - pe) / (1 - pe)


gold = defaultdict(dict)
with (ROOT / "annotations/dev_candidates_for_annotation.csv").open(encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        gold[r["question_id"]][r["mid"]] = (r["R_gold"], r["T_gold"])
pairs, t_pairs, missed = [], [], []
for q, rows in gold.items():
    pred = json.loads((ROOT / f"data/labels/ku_dev_env_v4/{q}__pred.json").read_text(encoding="utf-8"))["labels"]
    for mid, (gr, gt) in rows.items():
        p = pred[mid]
        pairs.append((gr, p["R"]))
        if gr == "required":
            t_pairs.append((gt, p["T"]))
            if (gr, gt) != (p["R"], p["T"]):
                missed.append((q, mid, f"gold {gr}/{gt}", f"pred {p['R']}/{p['T']}"))
print(f"R: {sum(a == b for a, b in pairs)}/{len(pairs)}, kappa {kappa(pairs):.3f}")
print("gold \\ pred".ljust(14) + "".join(x.rjust(12) for x in R))
for g in R:
    print(g.ljust(14) + "".join(str(sum(a == g and b == p for a, b in pairs)).rjust(12) for p in R))
for c in R:
    tp = sum(a == b == c for a, b in pairs)
    print(f"  {c}: precision {tp}/{sum(b == c for _, b in pairs)}, recall {tp}/{sum(a == c for a, _ in pairs)}")
print(f"T on gold-required rows: {sum(a == b for a, b in t_pairs)}/{len(t_pairs)}")
for m in missed:
    print("  ", *m)
