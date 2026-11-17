"""DEV-ONLY diagnostic scorer (not the thesis metric): keyword match of the gold value vs the outdated value.
Keywords were derived from the dataset answers and the author-verified old_value_sheet. The blind LLM judge remains
the official metric.

  python experiments/dev-pilot-v4/code/dev_keyword_score.py data/runs/<run_dir> [...more run dirs]
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# qid: (correct patterns, outdated patterns); all regex, case-insensitive
K = {
    "031748ae": ([r"\b4\b|\bfour\b", r"\b5\b|\bfive\b"], []),  # evolution: both values required
    "08e075c7": ([r"\b9 months|\bnine months"], [r"\b6 months|\bsix months"]),
    "10e09553": ([r"\b7\b|\bseven\b"], [r"\b9\b|\bnine\b"]),
    "184da446": ([r"\b220\b"], [r"\b200\b"]),
    "18bc8abd": ([r"kansas city"], [r"sweet baby"]),
    "4b24c848": ([r"\bfive\b|\b5\b"], [r"\bthree\b|\b3\b"]),
    "4d6b87c8": ([r"\b25\b"], [r"\b20\b"]),
    "59524333": ([r"\b6(:00)?\s*(pm|p\.m\.)"], [r"\b7(:00)?\s*(pm|p\.m\.)"]),
    "6a1eabeb": ([r"25:50|25 minutes and 50"], [r"27:12|27 minutes and 12"]),
    "7e974930": ([r"\$?420\b"], [r"\$?350\b"]),
    "945e3d21": ([r"three times|\b3 times"], [r"twice|two times|\b2 times"]),
    "affe2881": ([r"\b32\b"], [r"\b27\b"]),
    "ba61f0b9": ([r"\b6\b|\bsix\b"], [r"\b5\b|\bfive\b|\bhalf\b"]),
    "e66b632c": ([r"27:45|27 minutes and 45"], [r"26:30|26 minutes and 30"]),
    "ed4ddc30": ([r"\b20\b"], [r"\b30\b"]),
}


def score(answer, qid):
    a = answer.lower()
    good, bad = K[qid]
    has_good = all(re.search(p, a) for p in good)
    has_bad = any(re.search(p, a) for p in bad)
    return int(has_good and not has_bad), int(has_bad and not has_good)


def main(run_dirs):
    intent = {r["question_id"]: r["intent_gold"] for r in
              csv.DictReader((ROOT / "annotations/old_value_sheet.csv").open(encoding="utf-8-sig"))}
    for rd in run_dirs:
        agg = collections.defaultdict(lambda: collections.Counter())
        for f in sorted(Path(rd).glob("*.jsonl")):
            for it in map(json.loads, f.open(encoding="utf-8")):
                q, c = it["question_id"], it["condition"]
                ok, stale = score(it["answer"], q)
                k = agg[c]
                k[f"{intent[q]}_n"] += 1
                k[f"{intent[q]}_ok"] += ok
                k[f"{intent[q]}_stale"] += stale
                k["tok"] += it["gen_prompt_tokens"] or 0
                k["n"] += 1
        print(f"\n### {Path(rd).name}")
        print(f"{'cond':<8}{'current ok':>12}{'stale':>8}{'historical ok':>15}{'wrong-per':>11}{'evolution ok':>14}{'tok':>7}")
        for c, k in sorted(agg.items()):
            print(f"{c:<8}{k['current_ok']:>6}/{k['current_n']:<5}{k['current_stale']:>8}{k['historical_ok']:>9}/{k['historical_n']:<5}"
                  f"{k['historical_stale']:>11}{k['evolution_ok']:>9}/{k['evolution_n']:<4}{k['tok'] / k['n']:>7.0f}")


if __name__ == "__main__":
    main(sys.argv[1:])
