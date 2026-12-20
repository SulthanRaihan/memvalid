"""PersonaMem format check on 3 questions outside the test subset (decision 21). Reads format only: nothing is scored.

  python experiments/personamem-format/code/format_check.py      # needs the model server and data/raw/personamem
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.conditions import build_evidence  # noqa: E402
from src.labeling import label  # noqa: E402
from src.llm import Chat  # noqa: E402
from src.personamem import build_record, load_contexts, load_questions  # noqa: E402
from src.prompts import generator_prompt  # noqa: E402
from src.retrieval import rank  # noqa: E402
from src.score_mc import parse_letter  # noqa: E402

TYPES = ["track_full_preference_evolution", "provide_preference_aligned_recommendations", "recalling_the_reasons_behind_previous_updates"]


def pick(questions, subset):
    out = []
    for t in TYPES:
        pool = sorted(q["question_id"] for q in questions if q["question_type"] == t)
        random.Random(f"format-check|{t}").shuffle(pool)
        out.append(next(q for q in pool if q not in subset))
    return out


def main():
    subset = {q for v in json.loads((ROOT / "data/processed/personamem_subset.json").read_text(encoding="utf-8"))["ids"].values() for q in v}
    questions, contexts = load_questions(), load_contexts()
    chosen = pick(questions, subset)
    assert not set(chosen) & subset
    by_id = {q["question_id"]: q for q in questions}
    chat, rows, failed = Chat.generator_from_env(), [], 0
    for qid in chosen:
        rec = build_record(by_id[qid], contexts)
        rec.pop("answer")  # never read here
        top20 = [rec["memories"][i]["mid"] for i in rank(rec["question"], [m["text"] for m in rec["memories"]])[0][:20]]
        by_mid = {m["mid"]: m for m in rec["memories"]}
        intent, labels, trace = label(chat, rec["question"], rec["question_date"], [by_mid[m] for m in top20])
        failed += any(e.startswith("rt_parse_failure") for e in trace["errors"])
        print(f"\n{qid} ({rec['question_type']}): {len(rec['options'])} options, intent {intent}, label errors {trace['errors'] or 'none'}")
        for c in ("B1", "B3", "B5", "B6", "C"):
            ev = build_evidence(c, rec, top20, pred=labels, intent=intent)
            r = chat(generator_prompt(rec["question"], rec["question_date"], ev, options=rec["options"]))
            letter = parse_letter(r["text"])
            rows.append({"question_id": qid, "condition": c, "n_evidence": len(ev["evidence"]), "reply": r["text"], "letter": letter,
                         "prompt_tokens": r["prompt_tokens"], "label_errors": trace["errors"]})
            print(f"  {c}: {len(ev['evidence'])} messages, {r['prompt_tokens']} tokens, reply {r['text'][:80]!r} -> {letter or 'UNREADABLE'}")
    out = ROOT / "experiments/personamem-format/results"
    out.mkdir(exist_ok=True)
    (out / "replies.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = sum(r["letter"] is not None for r in rows)
    print(f"\n{'OK' if ok == len(rows) == 15 and not failed else 'NOT PASSED'}: {ok}/{len(rows)} replies readable, {failed}/3 labelling calls unreadable")


if __name__ == "__main__":
    main()
