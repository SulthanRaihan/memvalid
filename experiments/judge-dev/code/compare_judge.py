"""Judge verdicts per condition and intent, and agreement with the DEV-ONLY keyword scorer (protocol: ../protocol.md).

  python experiments/judge-dev/code/compare_judge.py ku_dev_env_qwen3-8b-v4 [ku_dev_env_qwen3-8b-v3 ...]
Reads data/runs/<name>/*.jsonl and data/judged/<name>/judged_j1.jsonl. Writes nothing; prints tables and disagreements.
"""
import collections
import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("kw", ROOT / "experiments/dev-pilot-v4/code/dev_keyword_score.py")
kw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kw)
INTENT = {r["question_id"]: r["intent_gold"] for r in
          csv.DictReader((ROOT / "annotations/old_value_sheet.csv").open(encoding="utf-8-sig"))}
ORDER = ["B1", "B2", "B3", "B5", "B6", "C", "C-pad", "NR"]


def main(names):
    for name in names:
        runs = {}
        for f in (ROOT / "data/runs" / name).glob("*.jsonl"):
            for it in map(json.loads, f.open(encoding="utf-8")):
                runs[(it["question_id"], it["condition"], it["seed"])] = it
        judged = [json.loads(l) for l in (ROOT / "data/judged" / name / "judged_j1.jsonl").open(encoding="utf-8")]
        assert len(judged) == len(runs), f"{name}: {len(judged)} judged vs {len(runs)} answers"
        agg = collections.defaultdict(collections.Counter)
        agree = collections.Counter()
        dis = []
        for j in judged:
            k = (j["question_id"], j["condition"], j["seed"])
            it, q, it_ = runs[k], j["question_id"], INTENT[j["question_id"]]
            ok_kw, stale_kw = kw.score(it["answer"], q)
            a = agg[j["condition"]]
            a[f"{it_}_n"] += 1
            a[f"{it_}_ok"] += j["correct"]
            if "stale" in j:
                a[f"{it_}_stale"] += j["stale"]
            agree["ok_n"] += 1
            agree["ok_same"] += ok_kw == j["correct"]
            if "stale" in j:
                agree["stale_n"] += 1
                agree["stale_same"] += stale_kw == j["stale"]
            if ok_kw != j["correct"] or ("stale" in j and stale_kw != j["stale"]):
                dis.append((q, j["condition"], j["seed"], j["correct"], ok_kw, j.get("stale"), stale_kw, it["answer"]))

        print(f"\n### {name}  (judge = deepseek-v4-pro, counts over questions x seeds)")
        print(f"{'cond':<7}{'current ok':>12}{'stale':>7}{'historical ok':>15}{'wrong-per':>11}{'evolution ok':>14}")
        for c in [c for c in ORDER if c in agg]:
            a = agg[c]
            print(f"{c:<7}{a['current_ok']:>6}/{a['current_n']:<5}{a['current_stale']:>7}{a['historical_ok']:>9}/{a['historical_n']:<5}"
                  f"{a['historical_stale']:>11}{a['evolution_ok']:>9}/{a['evolution_n']:<4}")
        print(f"\nAgreement with the keyword scorer: correct {agree['ok_same']}/{agree['ok_n']}, "
              f"stale {agree['stale_same']}/{agree['stale_n']}")
        print(f"Disagreements ({len(dis)}): qid cond seed | judge_ok kw_ok | judge_stale kw_stale | answer")
        for q, c, s, jo, ko, js, ks, ans in sorted(dis):
            print(f"  {q} {c:<6}{s} | {jo} {ko} | {js} {ks} | {ans[:160]!r}")


if __name__ == "__main__":
    main(sys.argv[1:])
