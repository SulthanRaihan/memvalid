"""Exact-match scoring for multiple-choice runs (PersonaMem). No LLM judge.

  python -m src.score_mc data/runs/<run_dir>
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

PAREN = re.compile(r"\(\s*([a-z])\s*\)", re.I)               # "(b)" anywhere: the format the prompt asks for
BARE = re.compile(r"^[\s*]*([a-z])\s*(?:[).:*]|$)", re.I)    # otherwise "b", "b)", "b." or "b:" at the start


def parse_letter(text):
    """Addendum A4: only an explicitly stated letter counts. None = unreadable (no letter, or different letters)."""
    found = {x.lower() for x in PAREN.findall(text)}
    if not found:
        m = BARE.search(text.strip())
        found = {m.group(1).lower()} if m else set()
    return f"({found.pop()})" if len(found) == 1 else None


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
                acc[(it["condition"], it["seed"])].append((ok, pred is None))
                fo.write(json.dumps({"question_id": it["question_id"], "condition": it["condition"], "seed": it["seed"],
                                     "pred": pred, "correct": ok,
                                     "status": "unreadable" if pred is None else "correct" if ok else "incorrect"}) + "\n")
    for k, v in sorted(acc.items()):
        bad = sum(u for _, u in v)
        print(k, f"correct {sum(o for o, _ in v)}/{len(v)}, unreadable {bad}")


if __name__ == "__main__":
    assert parse_letter("(c)") == "(c)" and parse_letter("b) because") == "(b)" and parse_letter("The answer is (D).") == "(d)"
    assert parse_letter("I think (b) fits best.") == "(b)" and parse_letter("A good choice is (c).") == "(c)"
    assert parse_letter("**b**") == "(b)" and parse_letter("b") == "(b)"
    assert parse_letter("none") is None and parse_letter("A good choice.") is None
    assert parse_letter("(a) or (b)") is None and parse_letter("(b), because (b) fits") == "(b)"
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        print("parse_letter self-test ok")
