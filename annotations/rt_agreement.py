"""Inter-annotator agreement on the dev R/T sample: raw agreement and Cohen's kappa, separately for R and T.

  python annotations/rt_agreement.py
Compares dev_candidates_annotator2.csv with the same (question_id, mid) rows of dev_candidates_for_annotation.csv,
and lists every disagreement for the adjudication log.
"""
import csv
from collections import Counter
from pathlib import Path

ANN = Path(__file__).resolve().parent


def load(name):
    with (ANN / name).open(encoding="utf-8-sig", newline="") as f:
        return {(r["question_id"], r["mid"]): r for r in csv.DictReader(f)}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


one, two = load("dev_candidates_for_annotation.csv"), load("dev_candidates_annotator2.csv")
keys = [k for k in two if all(two[k][c].strip() and one[k][c].strip() for c in ("R_gold", "T_gold"))]
print(f"{len(keys)}/{len(two)} sample rows labelled by both annotators")
if keys:
    for c in ("R_gold", "T_gold"):
        po, k = kappa([one[x][c].strip() for x in keys], [two[x][c].strip() for x in keys])
        print(f"{c[0]}: raw agreement {po:.3f}, Cohen's kappa {k:.3f}")
    print("\nDisagreements (question_id, mid: annotator1 vs annotator2):")
    for x in keys:
        a = (one[x]["R_gold"].strip(), one[x]["T_gold"].strip())
        b = (two[x]["R_gold"].strip(), two[x]["T_gold"].strip())
        if a != b:
            print(f"  {x[0]} {x[1]}: {a} vs {b}")
