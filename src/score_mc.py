"""Exact-match scoring for multiple-choice runs (PersonaMem). No LLM judge.

  python -m src.score_mc data/runs/<run_dir>
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

LETTER = re.compile(r"\(\s*([a-z])\s*\)|^\s*([a-z])[\).:\s]", re.I)


def parse_letter(text):
    m = LETTER.search(text.strip())
    return f"({(m.group(1) or m.group(2)).lower()})" if m else None


def main(run_dir):
    run_dir = Path(run_dir)
    out = run_dir.parent.parent / "judged" / run_dir.name / "mc_scores.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    acc = defaultdict(list)
    with out.open("w", encoding="utf-8") as fo:
        for f in sorted(run_dir.glob("*.jsonl")):
            for it in map(json.loads, f.open(encoding="utf-8")):
                pred = parse_letter(it["answer"])
                ok = int(pred == it["gold_answer"].strip().lower())
                acc[(it["condition"], it["seed"])].append(ok)
                fo.write(json.dumps({"question_id": it["question_id"], "condition": it["condition"], "seed": it["seed"],
                                     "pred": pred, "correct": ok, "parse_failure": pred is None}) + "\n")
    for k, v in sorted(acc.items()):
        print(k, f"{sum(v)}/{len(v)}")


if __name__ == "__main__":
    assert parse_letter("(c)") == "(c)" and parse_letter("b) because") == "(b)" and parse_letter("The answer is (D).") == "(d)"
    assert parse_letter("none") is None
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        print("parse_letter self-test ok")
