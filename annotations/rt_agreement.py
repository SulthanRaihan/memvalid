"""Inter-annotator agreement on the dev R/T sample: raw agreement and Cohen's kappa, separately for R and T.

  python annotations/rt_agreement.py
Compares dev_candidates_annotator2.csv with the author's blind labels (dev_candidates_blind_pass.csv, decision 18) and
lists every disagreement for the adjudication log. Also prints agreement with the adjudicated gold, for reference.
T is reported twice: annotator 2's tool fills time-irrelevant for every non-required row, so only the rows that
either annotator marked required are informative for T.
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


two = load("dev_candidates_annotator2.csv")


def report(title, one, show):
    keys = [k for k in two if all(two[k][c].strip() and one[k][c].strip() for c in ("R_gold", "T_gold"))]
    print(f"\n{title}: {len(keys)}/{len(two)} sample rows labelled by both")
    if not keys:
        return
    req = [k for k in keys if "required" in (one[k]["R_gold"].strip(), two[k]["R_gold"].strip())]
    for name, c, ks in (("R", "R_gold", keys), ("T, all rows", "T_gold", keys), ("T, required by either", "T_gold", req)):
        if ks:
            po, k = kappa([one[x][c].strip() for x in ks], [two[x][c].strip() for x in ks])
            print(f"  {name}: n {len(ks)}, raw agreement {po:.3f}, Cohen's kappa {k:.3f}")
    if show:
        print("  Disagreements (question_id, mid: annotator1 vs annotator2):")
        for x in keys:
            a, b = [(d[x]["R_gold"].strip(), d[x]["T_gold"].strip()) for d in (one, two)]
            if a != b:
                print(f"    {x[0]} {x[1]}: {a} vs {b}")


report("Author, blind labels (the reported agreement)", load("dev_candidates_blind_pass.csv"), True)
report("Adjudicated gold (reference only)", load("dev_candidates_for_annotation.csv"), False)
