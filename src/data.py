"""LongMemEval knowledge-update loader: one memory = one user turn with its session date."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_S = ROOT / "data/raw/longmemeval_s_cleaned.json"
KU_RECORDS = ROOT / "data/processed/ku_records.jsonl"


def build_ku_records(raw_path=RAW_S, include_abstention=False):
    data = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    out = []
    for q in data:
        if q["question_type"] != "knowledge-update":
            continue
        if q["question_id"].endswith("_abs") and not include_abstention:
            continue
        memories = []
        for sid, date, sess in zip(q["haystack_session_ids"], q["haystack_dates"], q["haystack_sessions"]):
            for ti, turn in enumerate(sess):
                if turn["role"] != "user":
                    continue
                memories.append({
                    "mid": f"{sid}#{ti}",
                    "session_id": sid,
                    "date": date,
                    "text": turn["content"],
                    "is_evidence": bool(turn.get("has_answer", False)),
                })
        out.append({
            "question_id": q["question_id"],
            "question": q["question"],
            "answer": q["answer"],
            "question_date": q["question_date"],
            "answer_session_ids": q["answer_session_ids"],
            "memories": memories,
        })
    return out


def save_jsonl(records, path=KU_RECORDS):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_jsonl(path=KU_RECORDS):
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]
