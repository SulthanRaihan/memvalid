"""PersonaMem (32k) subset builder and loader — see experiments/m9-personamem-subset/protocol.md.

  python -m src.personamem   # builds data/processed/personamem_subset.json, personamem_records.jsonl, personamem_top20.json
"""
import ast
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/personamem"
PROC = ROOT / "data/processed"
SEED = 20261117
QUOTA = {  # proposal mix -> CSV types (protocol table)
    "track_full_preference_evolution": 30,
    "provide_preference_aligned_recommendations": 25,   # proxy for "acknowledge latest preference" (needs confirmation)
    "recalling_the_reasons_behind_previous_updates": 15,
    "recall_user_shared_facts": 10,
}
MAX_PER_CONTEXT = 3


def load_questions():
    return list(csv.DictReader((RAW / "questions_32k.csv").open(encoding="utf-8")))


def load_contexts():
    ctx = {}
    for line in (RAW / "shared_contexts_32k.jsonl").open(encoding="utf-8"):
        ctx.update(json.loads(line))
    return ctx


def sample_subset(questions):
    chosen = {}
    for qtype, k in QUOTA.items():
        pool = sorted(q["question_id"] for q in questions if q["question_type"] == qtype)
        random.Random(f"{SEED}|{qtype}").shuffle(pool)
        by_id = {q["question_id"]: q for q in questions}
        per_ctx, picked = defaultdict(int), []
        for qid in pool:
            c = by_id[qid]["shared_context_id"]
            if per_ctx[c] < MAX_PER_CONTEXT:
                picked.append(qid)
                per_ctx[c] += 1
            if len(picked) == k:
                break
        chosen[qtype] = picked
    return chosen


def build_record(q, contexts):
    turns = contexts[q["shared_context_id"]][: int(q["end_index_in_shared_context"])]
    sess, mems = 0, []
    for i, t in enumerate(turns):
        if t["role"] == "system":
            sess += 1
            continue
        if t["role"] == "user":
            mems.append({"mid": f"pm{sess}#{i}", "session_id": f"pm{sess}", "date": f"Session {max(sess, 1)}, turn {i}",
                         "text": t["content"], "is_evidence": False})
    opts = q["all_options"]
    try:
        opts = json.loads(opts)
    except json.JSONDecodeError:
        opts = ast.literal_eval(opts)
    return {"question_id": "pm_" + q["question_id"], "question": q["user_question_or_message"],
            "answer": q["correct_answer"].strip(), "options": opts, "question_type": q["question_type"],
            "question_date": f"after Session {max(sess, 1)}, turn {len(turns)}", "memories": mems}


def build():
    questions = load_questions()
    contexts = load_contexts()
    chosen = sample_subset(questions)
    by_id = {q["question_id"]: q for q in questions}
    recs = [build_record(by_id[qid], contexts) for ids in chosen.values() for qid in ids]
    PROC.mkdir(parents=True, exist_ok=True)
    (PROC / "personamem_subset.json").write_text(json.dumps(
        {"seed": SEED, "quota": QUOTA, "max_per_context": MAX_PER_CONTEXT, "ids": chosen}, indent=1), encoding="utf-8")
    with (PROC / "personamem_records.jsonl").open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from .retrieval import rank
    top20 = {}
    for r in recs:
        order, _ = rank(r["question"], [m["text"] for m in r["memories"]])
        top20[r["question_id"]] = [r["memories"][i]["mid"] for i in order[:20]]
    (PROC / "personamem_top20.json").write_text(json.dumps(top20, indent=1), encoding="utf-8")
    return chosen, recs


def load_records():
    return [json.loads(l) for l in (PROC / "personamem_records.jsonl").open(encoding="utf-8")]


if __name__ == "__main__":
    chosen, recs = build()
    n_ctx = len({r["memories"][0]["mid"] and r["question_id"] for r in recs})
    print({k: len(v) for k, v in chosen.items()}, "records", len(recs), "unique q", n_ctx)
    print("user-turn memories per q: min/mean/max",
          min(len(r["memories"]) for r in recs), round(sum(len(r["memories"]) for r in recs) / len(recs), 1),
          max(len(r["memories"]) for r in recs))
    print("options per q:", sorted({len(r["options"]) for r in recs}), "answers:", sorted({r["answer"] for r in recs}))
