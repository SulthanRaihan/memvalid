"""Experiment runner: (dataset, split) x conditions x seeds -> per-answer trace JSONL.

  python -m src.run --dataset ku --split dev --conds B1 B5 B6 C --seeds 0 --backend mock
  python -m src.run --dataset ku --split dev --conds B5 B6 C C-pad NR --seeds 0 1 2 --backend env

Rules enforced here:
- TEST splits (test, test_v2, probe) refuse to run unless data/processed/FREEZE exists (created only at the March freeze).
- Labels are computed once per (question, intent mode) on retrieval order and cached; every condition and seed reuses them,
  so B5/B6/C/C-pad/NR see identical labels and only the evidence differs.
- D reads human gold labels from annotations/dev_candidates_for_annotation.csv (dev only); it never runs on partial gold.
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .conditions import CONDITIONS, build_evidence
from .data import load_jsonl
from .labeling import label
from .prompts import PROMPT_VERSION, generator_prompt

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data/processed"
FREEZE = PROC / "FREEZE"
TEST_SPLITS = {"test", "test_v2"}
LABEL_CONDS = {"B5", "B6", "C", "C-pad", "NR"}


# ---------------- backends ----------------
class MockChat:
    """Deterministic offline stand-in for dry runs. Its outputs are NOT results."""
    model = "mock"

    def __call__(self, messages):
        txt = messages[-1]["content"]
        if '"intent"' in txt and "Classify" in txt:
            out = '{"intent": "current"}'
        elif '"labels"' in txt:
            n = txt.count("\nid=") + txt.startswith("id=")
            ids = range(txt.count("id="))
            out = json.dumps({"labels": [{"id": i, "R": "required" if i < 2 else "irrelevant",
                                          "T": "current-fit" if i == 0 else "time-irrelevant"} for i in ids]})
            del n
        else:
            out = "MOCK ANSWER"
        return {"text": out, "prompt_tokens": len(txt) // 4, "completion_tokens": len(out) // 4, "latency_s": 0.0, "model": "mock"}


def get_chat(backend):
    if backend == "mock":
        return MockChat()
    if backend == "local":
        from .llm import LocalChat
        return LocalChat()
    from .llm import Chat
    return Chat.generator_from_env()


# ---------------- data ----------------
def load_items(dataset, split):
    if dataset == "ku":
        ids = set(json.loads((PROC / "ku_split.json").read_text(encoding="utf-8"))[split])
        top20 = json.loads((PROC / "ku_top20.json").read_text(encoding="utf-8"))
        return [(r, top20[r["question_id"]]) for r in load_jsonl() if r["question_id"] in ids]
    if dataset == "probe":
        return load_probe()
    if dataset == "personamem":
        from .personamem import load_records
        top20 = json.loads((PROC / "personamem_top20.json").read_text(encoding="utf-8"))
        return [(r, top20[r["question_id"]]) for r in load_records()]
    raise ValueError(dataset)


def load_probe():
    """Historical probe from the HUMAN-filled sheet; only rows with question, gold and 2nd-annotator check."""
    path = ROOT / "annotations/historical_probe_sheet.csv"
    rows = [r for r in csv.DictReader(path.open(encoding="utf-8-sig"))
            if r["probe_question"].strip() and r["probe_gold_answer"].strip() and r["checked_by_2nd_annotator"].strip()]
    if not rows:
        sys.exit("Historical probe sheet is not filled/checked yet (human task).")
    from .retrieval import rank
    recs = {r["question_id"]: r for r in load_jsonl()}
    cache_p = PROC / "probe_top20.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    items = []
    for row in rows:
        base = recs[row["question_id"]]
        key = f"{row['question_id']}|{row['probe_question']}"
        if key not in cache:
            order, _ = rank(row["probe_question"], [m["text"] for m in base["memories"]])
            cache[key] = [base["memories"][i]["mid"] for i in order[:20]]
        rec = dict(base, question_id=row["question_id"] + "_hist", question=row["probe_question"], answer=row["probe_gold_answer"])
        items.append((rec, cache[key]))
    cache_p.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    return items


def load_gold_intent():
    """Human-verified intent per KU question (old_value_sheet.csv, column intent_gold). D needs it for every dev question."""
    path = ROOT / "annotations/old_value_sheet.csv"
    rows = {r["question_id"]: r.get("intent_gold", "").strip() for r in csv.DictReader(path.open(encoding="utf-8-sig"))}
    return rows


def load_gold():
    path = ROOT / "annotations/dev_candidates_for_annotation.csv"
    gold = {}
    for r in csv.DictReader(path.open(encoding="utf-8-sig")):
        if not (r["R_gold"].strip() and r["T_gold"].strip()):
            sys.exit("Dev gold R/T labels are incomplete (human task); condition D cannot run.")
        gold.setdefault(r["question_id"], {})[r["mid"]] = {"R": r["R_gold"].strip(), "T": r["T_gold"].strip()}
    return gold


# ---------------- labels (cached) ----------------
def get_labels(chat, rec, top20, mode, cache_dir):
    """mode: 'pred' (intent predicted) or 'current' (intent forced, for C-noIntent)."""
    f = cache_dir / f"{rec['question_id']}__{mode}.json"
    if f.exists():
        cached = json.loads(f.read_text(encoding="utf-8"))
        if cached.get("prompt_version") == PROMPT_VERSION:
            return cached
        # stale cache from an older prompt version: relabel (old file overwritten below)
    if os.environ.get("LLM_PROVIDER") == "deepseek":
        sys.exit(f"No cached Qwen3-8B labels for {rec['question_id']}: the sensitivity run changes the generator only.")
    by = {m["mid"]: m for m in rec["memories"]}
    cands = [by[mid] for mid in top20]
    intent, labs, trace = label(chat, rec["question"], rec["question_date"], cands, intent=None if mode == "pred" else "current")
    out = {"intent": intent, "labels": labs, "trace": trace, "prompt_version": PROMPT_VERSION}
    f.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


# ---------------- provenance ----------------
def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def write_manifest(out_dir, lab_dir, a, chat, started, stats):
    """Provenance (AGENTS.md): one entry per invocation, appended, so resumed runs keep their history. Logging only."""
    gold_f = ROOT / "annotations/dev_candidates_for_annotation.csv"
    f = out_dir / "manifest.json"
    runs = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    runs = [r for r in runs if r["started"] != started]  # this invocation's entry is rewritten after each condition
    runs.append({
        "started": started, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commit": _git("rev-parse", "HEAD"), "src_dirty": bool(_git("status", "--porcelain", "src")),
        "dataset": a.dataset, "split": a.split, "conditions": a.conds, "seeds": a.seeds, "backend": a.backend,
        "tag": a.tag, "limit": a.limit, "prompt_version": PROMPT_VERSION,
        "generator_model_requested": getattr(chat, "model", None), "models_reported": sorted(stats["models"]),
        "base_url": getattr(chat, "base_url", None), "extra": getattr(chat, "extra", None),
        "temperature": getattr(chat, "temperature", None), "max_tokens": getattr(chat, "max_tokens", None),
        "gold_sheet_sha256": hashlib.sha256(gold_f.read_bytes()).hexdigest() if "D" in a.conds else None,
        "output_dir": str(out_dir.relative_to(ROOT)), "label_cache_dir": str(lab_dir.relative_to(ROOT)),
        "answers_written": stats["answers"], "gen_prompt_tokens": stats["prompt_tokens"],
        "gen_completion_tokens": stats["completion_tokens"],
    })
    f.write_text(json.dumps(runs, indent=1), encoding="utf-8")


# ---------------- main ----------------
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=["ku", "probe", "personamem"], default="ku")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--conds", nargs="+", default=["B1", "B2", "B3", "B5", "B6", "C"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--backend", choices=["mock", "local", "env"], default="mock")
    ap.add_argument("--tag", default="")
    ap.add_argument("--limit", type=int, default=0, help="only the first N questions (smoke tests)")
    a = ap.parse_args(argv)

    is_test = a.dataset in ("probe", "personamem") or a.split in TEST_SPLITS  # PersonaMem is test-only (transfer)
    if is_test and a.backend in ("mock", "local"):
        sys.exit("Mock/local smoke runs are DEV-only.")
    if is_test and not FREEZE.exists():
        sys.exit("Refusing to run on a TEST split before the freeze (data/processed/FREEZE missing).")
    for c in a.conds:
        assert c in CONDITIONS, c
    if "D" in a.conds and a.split != "dev":
        sys.exit("Oracle D is dev-only.")
    if "B4" in a.conds:
        sys.exit("B4 is on the cut list (design-v2 f); run it separately via API if budget allows.")

    chat = get_chat(a.backend)
    items = load_items(a.dataset, a.split)
    if a.limit:
        items = items[: a.limit]
    gold = load_gold() if "D" in a.conds else None
    gold_intent = load_gold_intent() if "D" in a.conds else None
    if gold_intent is not None:
        missing = [q for q, _ in [(r["question_id"], t) for r, t in load_items(a.dataset, a.split)] if not gold_intent.get(q)]
        if missing:
            sys.exit(f"intent_gold missing for {len(missing)} dev questions in old_value_sheet.csv (human task); D cannot run.")
    name = f"{a.dataset}_{a.split}_{a.backend}{('_' + a.tag) if a.tag else ''}"
    out_dir = ROOT / "data/runs" / name
    lab_dir = ROOT / "data/labels" / f"{a.dataset}_{a.split}_{a.backend}_{PROMPT_VERSION}"  # one cache per prompt version
    out_dir.mkdir(parents=True, exist_ok=True)
    lab_dir.mkdir(parents=True, exist_ok=True)
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    stats = {"answers": 0, "prompt_tokens": 0, "completion_tokens": 0, "models": set()}

    for seed in a.seeds:
        for cond in a.conds:
            fout = out_dir / f"{cond}__seed{seed}.jsonl"
            done = {json.loads(l)["question_id"] for l in fout.open(encoding="utf-8")} if fout.exists() else set()
            with fout.open("a", encoding="utf-8") as fo:
                for rec, top20 in items:
                    if rec["question_id"] in done:
                        continue
                    kw = {}
                    lab = None
                    if cond in LABEL_CONDS or cond == "D":
                        lab = get_labels(chat, rec, top20, "pred", lab_dir)
                        kw.update(pred=lab["labels"], intent=lab["intent"])
                    if cond == "C-noIntent":
                        kw.update(pred_current=get_labels(chat, rec, top20, "current", lab_dir)["labels"])
                    if cond == "D":
                        kw.update(gold=gold[rec["question_id"]], intent=gold_intent[rec["question_id"]])  # human-verified intent
                    ev = build_evidence(cond, rec, top20, shuffle_seed=seed, **kw)
                    t0 = time.time()
                    r = chat(generator_prompt(rec["question"], rec["question_date"], ev, options=rec.get("options")))
                    fo.write(json.dumps({
                        "question_id": rec["question_id"], "condition": cond, "seed": seed, "effective_seed": ev["shuffle_seed"],
                        "question": rec["question"], "gold_answer": rec["answer"],
                        "intent": lab["intent"] if lab else None,
                        "label_errors": lab["trace"]["errors"] if lab else [],
                        "evidence_mids": [m["mid"] for m in ev["evidence"]], "n_evidence": len(ev["evidence"]),
                        "selection_log": ev.get("selection_log"), "answer": r["text"],
                        "gen_prompt_tokens": r["prompt_tokens"], "gen_completion_tokens": r["completion_tokens"],
                        "gen_latency_s": r["latency_s"], "wall_s": round(time.time() - t0, 3),
                        "model": r["model"], "prompt_version": PROMPT_VERSION,
                    }, ensure_ascii=False) + "\n")
                    stats["answers"] += 1
                    stats["prompt_tokens"] += r["prompt_tokens"]
                    stats["completion_tokens"] += r["completion_tokens"]
                    stats["models"].add(r["model"])
            write_manifest(out_dir, lab_dir, a, chat, started, stats)  # after every condition, so a crash keeps the record
            print(f"done {cond} seed{seed} -> {fout.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
