"""Quick DEV-pilot diagnostics (no judge needed).

  python -m src.analyze_pilot data/runs/<run_dir> [data/labels/<label_dir>]

Reports per condition: answers, mean #evidence memories, generator prompt tokens, latency,
evidence retention (share of dataset evidence turns, has_answer, that reach the generator),
and, from the label cache: intent distribution, R/T distribution, parse errors, and how the labeller
treated the dataset evidence turns (old vs new value).
If annotations/old_value_sheet.csv is filled, also a crude string-match of new vs old value in answers
(diagnostic only; the judge decides the real metrics).
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .data import load_jsonl

ROOT = Path(__file__).resolve().parents[1]


def norm(s):
    return " ".join(str(s).lower().replace(",", " ").split())


def main(run_dir, label_dir=None):
    run_dir = Path(run_dir)
    recs = {r["question_id"]: r for r in load_jsonl()}
    ev_ids = {q: {m["mid"] for m in r["memories"] if m["is_evidence"]} for q, r in recs.items()}
    dates = {q: {m["mid"]: m["date"] for m in r["memories"]} for q, r in recs.items()}
    old = {}
    p = ROOT / "annotations/old_value_sheet.csv"
    if p.exists():
        old = {r["question_id"]: r["old_value_gold"].strip() for r in csv.DictReader(p.open(encoding="utf-8-sig"))
               if r["old_value_gold"].strip() and r.get("intent_gold", "").strip() != "evolution"
               and "both" not in r.get("notes", "").lower()}

    rows = defaultdict(list)
    for f in sorted(run_dir.glob("*.jsonl")):
        for it in map(json.loads, f.open(encoding="utf-8")):
            rows[it["condition"]].append(it)

    print(f"{'cond':<11}{'n':>4}{'#ev':>6}{'ptok':>7}{'lat_s':>7}{'ev_kept':>9}{'lab_err':>8}{'has_new*':>9}{'has_old*':>9}")
    for c, its in sorted(rows.items()):
        kept = [len(ev_ids[i["question_id"]] & set(i["evidence_mids"])) / max(1, len(ev_ids[i["question_id"]])) for i in its]
        lab_err = sum(1 for i in its if i.get("label_errors"))
        has_new = has_old = 0
        for i in its:
            a = norm(i["answer"])
            has_new += any(tok in a for tok in [norm(i["gold_answer"])[:25]])
            if i["question_id"] in old:
                has_old += norm(old[i["question_id"]]) in a
        n = len(its)
        print(f"{c:<11}{n:>4}{sum(i['n_evidence'] for i in its)/n:>6.1f}{sum(i['gen_prompt_tokens'] or 0 for i in its)/n:>7.0f}"
              f"{sum(i['gen_latency_s'] or 0 for i in its)/n:>7.1f}{sum(kept)/n:>9.2f}{lab_err:>8}{has_new:>9}"
              f"{(str(has_old) if old else '-'):>9}")
    print("* crude string match, diagnostic only (judge gives the real correctness/stale metrics)")

    if label_dir:
        intents, R, T, errs, ev_lab = Counter(), Counter(), Counter(), Counter(), Counter()
        for f in Path(label_dir).glob("*__pred.json"):
            d = json.load(f.open(encoding="utf-8"))
            q = f.name.split("__")[0]
            intents[d["intent"]] += 1
            for e in d["trace"]["errors"]:
                errs[e.split(":")[0]] += 1
            evs = sorted(ev_ids.get(q, set()), key=lambda m: dates[q][m])
            for mid, lab in d["labels"].items():
                R[lab["R"]] += 1
                T[lab["T"]] += 1
            for k, mid in enumerate(evs):
                if mid in d["labels"]:
                    role = "newest_ev" if k == len(evs) - 1 else "older_ev"
                    ev_lab[(role, d["labels"][mid]["R"], d["labels"][mid]["T"])] += 1
        print("\nintent:", dict(intents), "| parse errors:", dict(errs) or "none")
        print("R:", dict(R))
        print("T:", dict(T))
        print("labels on dataset evidence turns (role, R, T):")
        for k, v in sorted(ev_lab.items()):
            print("  ", k, v)


if __name__ == "__main__":
    main(*sys.argv[1:3])
