"""Check the human R/T gold labels against the guideline (v0.2) and, optionally, compare them with the agent's
independent labels (decision 15). Prints only; changes nothing.

  python annotations/check_rt_labels.py                      # rule checks on every labelled question
  python annotations/check_rt_labels.py --compare            # also list differences with dev_rt_agent_labels.csv

Rule checks (guideline v0.2):
  E1 T not allowed for the intent          E2 irrelevant but T != time-irrelevant
  W1 supportive with a value-type T (T is for turns that state a value)
  W2 current question without any required + current-fit (C would select nothing for it)
  W3 historical question without any required + historical-fit
  W4 evolution question without both a current-fit and a historical-fit required turn
  W5 labelled row without an annotator name
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ANN = Path(__file__).resolve().parent
ALLOWED_T = {
    "current": {"current-fit", "out-of-period", "time-irrelevant"},
    "historical": {"historical-fit", "out-of-period", "time-irrelevant"},
    "evolution": {"current-fit", "historical-fit", "out-of-period", "time-irrelevant"},
}


def load(name):
    with (ANN / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(rows):
    by_q = defaultdict(list)
    for r in rows:
        if r["R_gold"].strip() and r["T_gold"].strip():
            by_q[r["question_id"]].append(r)
    issues = []
    for q, rs in by_q.items():
        intent = rs[0]["intent"].strip()
        for r in rs:
            R, T = r["R_gold"].strip(), r["T_gold"].strip()
            if T not in ALLOWED_T[intent]:
                issues.append(("E1", q, r["mid"], f"T={T} not allowed for {intent}"))
            if R == "irrelevant" and T != "time-irrelevant":
                issues.append(("E2", q, r["mid"], f"irrelevant but T={T}"))
            if R == "supportive" and T != "time-irrelevant":
                issues.append(("W1", q, r["mid"], f"supportive with T={T}"))
            if not r["annotator"].strip():
                issues.append(("W5", q, r["mid"], "no annotator name"))
        req = {r["T_gold"].strip() for r in rs if r["R_gold"].strip() == "required"}
        if len(rs) == 20:
            if intent == "current" and "current-fit" not in req:
                issues.append(("W2", q, "-", "no required + current-fit"))
            if intent == "historical" and "historical-fit" not in req:
                issues.append(("W3", q, "-", "no required + historical-fit"))
            if intent == "evolution" and not {"current-fit", "historical-fit"} <= req:
                issues.append(("W4", q, "-", "needs required current-fit and historical-fit"))
    return by_q, issues


def main():
    rows = load("dev_candidates_for_annotation.csv")
    by_q, issues = check(rows)
    done = [q for q, rs in by_q.items() if len(rs) == 20]
    print(f"Labelled: {sum(len(v) for v in by_q.values())}/{len(rows)} rows; complete questions: {len(done)}")
    print(f"\nRule checks: {len(issues)} issue(s)")
    for code, q, mid, msg in issues:
        print(f"  {code} {q} {mid}: {msg}")

    if "--compare" in sys.argv:
        agent = {(a["question_id"], a["mid"]): a for a in load("dev_rt_agent_labels.csv")}
        text = {(r["question_id"], r["mid"]): r for r in rows}
        both = [k for k in agent if k[0] in done]
        diff = [k for k in both if (text[k]["R_gold"].strip(), text[k]["T_gold"].strip())
                != (agent[k]["R_agent"], agent[k]["T_agent"])]
        sameR = sum(text[k]["R_gold"].strip() == agent[k]["R_agent"] for k in both)
        sameT = sum(text[k]["T_gold"].strip() == agent[k]["T_agent"] for k in both)
        print(f"\nAuthor vs agent on {len(both)} rows: R same {sameR}, T same {sameT}, rows differing {len(diff)}")
        for k in sorted(diff, key=lambda k: (k[0], text[k]["memory_date"])):
            r, a = text[k], agent[k]
            print(f"\n  {k[0]} {k[1]} [{r['memory_date']}] intent={r['intent']}")
            print(f"    author: {r['R_gold']}/{r['T_gold']}   agent: {a['R_agent']}/{a['T_agent']}  ({a['agent_note']})")
            print(f"    text: {r['memory_text'][:300]!r}")


if __name__ == "__main__":
    main()
