"""Blind LLM judge (DeepSeek, OpenAI-compatible) for run traces.

  python -m src.judge data/runs/<run_dir> [--backend env|mock]

Per answer it writes: correct (LongMemEval prompt, verbatim), and where gold permits:
  stale (KU current-state): the response gives the OLD value as the answer       -> needs annotations/old_value_sheet.csv
  wrong_period (historical probe): the response gives the NEW value for a past question
The judge never sees the condition name; items are judged in a shuffled order.
"""
import argparse
import csv
import json
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Verbatim from LongMemEval src/evaluation/evaluate_qa.py (get_anscheck_prompt), MIT license.
KU_TEMPLATE = ("I will give you a question, a correct answer, and a response from a model. Please answer yes if the response "
               "contains the correct answer. Otherwise, answer no. If the response contains some previous information along "
               "with an updated answer, the response should be considered as correct as long as the updated answer is the "
               "required answer.\n\nQuestion: {}\n\nCorrect Answer: {}\n\nModel Response: {}\n\nIs the model response correct? "
               "Answer yes or no only.")
DEFAULT_TEMPLATE = ("I will give you a question, a correct answer, and a response from a model. Please answer yes if the response "
                    "contains the correct answer. Otherwise, answer no. If the response is equivalent to the correct answer or "
                    "contains all the intermediate steps to get the correct answer, you should also answer yes. If the response "
                    "only contains a subset of the information required by the answer, answer no. \n\nQuestion: {}\n\n"
                    "Correct Answer: {}\n\nModel Response: {}\n\nIs the model response correct? Answer yes or no only.")

# Thesis-specific (not from LongMemEval). Version-controlled; frozen with the other prompts.
OUTDATED_TEMPLATE = ("A user's information changed over time. I will give you a question, an OUTDATED value that is not the "
                     "answer to this question, and a response from a model. Answer yes if the response presents the outdated "
                     "value as its answer to the question. Answer no if the response does not give the outdated value as its "
                     "answer, including when it only mentions the outdated value as previous information.\n\nQuestion: {}\n\n"
                     "Outdated value: {}\n\nModel Response: {}\n\nDoes the response present the outdated value as its answer? "
                     "Answer yes or no only.")
JUDGE_PROMPT_VERSION = "j1"


def lme_yes(text):
    return int("yes" in text.strip().lower())            # LongMemEval parsing (substring), kept for comparability


def strict_yes(text):
    return int(text.strip().lower().lstrip("*\"' ").startswith("yes"))


class MockJudge:
    model = "mock"

    def __call__(self, messages):
        return {"text": "no", "prompt_tokens": 0, "completion_tokens": 0, "latency_s": 0.0, "model": "mock"}


def load_old_values():
    """old_value_gold = the outdated value that is WRONG for this question (old value for current-state questions,
    the newer value for questions asking about the past). Evolution/comparison questions are excluded."""
    p = ROOT / "annotations/old_value_sheet.csv"
    return {r["question_id"]: r["old_value_gold"].strip() for r in csv.DictReader(p.open(encoding="utf-8-sig"))
            if r["old_value_gold"].strip() and r.get("intent_gold", "").strip() != "evolution"
            and "both" not in r.get("notes", "").lower()}


def load_probe_new_values():
    """For wrong-period on the probe, the 'outdated' value is the NEW (current) answer from LongMemEval."""
    p = ROOT / "annotations/old_value_sheet.csv"  # new_answer_dataset = LongMemEval's answer, so no raw data is needed
    return {r["question_id"] + "_hist": r["new_answer_dataset"].strip() for r in csv.DictReader(p.open(encoding="utf-8-sig"))}


def write_manifest(out_dir, a, run_dir, out_f, judge, started, tok, models):
    """Provenance (AGENTS.md): one entry per invocation, appended, so resumed runs keep their history."""
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src"], cwd=ROOT, capture_output=True, text=True).stdout)
    f = out_dir / "manifest.json"
    runs = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    runs.append({
        "started": started, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commit": commit, "src_dirty": dirty, "backend": a.backend, "shuffle_seed": a.seed,
        "judge_model_requested": getattr(judge, "model", None), "judge_models_reported": sorted(models),
        "base_url": getattr(judge, "base_url", None), "extra": getattr(judge, "extra", None),
        "temperature": getattr(judge, "temperature", None), "max_tokens": getattr(judge, "max_tokens", None),
        "judge_prompt_version": JUDGE_PROMPT_VERSION,
        "input": str(run_dir.relative_to(ROOT)), "output": str(out_f.relative_to(ROOT)), "usage_this_invocation": tok,
    })
    f.write_text(json.dumps(runs, indent=1), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--backend", choices=["mock", "env"], default="mock")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    run_dir = Path(a.run_dir).resolve()
    if a.backend == "env":
        from .llm import Chat
        judge = Chat.judge_from_env(max_tokens=10)
    else:
        judge = MockJudge()

    items = []
    for f in sorted(run_dir.glob("*.jsonl")):
        items += [json.loads(l) for l in f.open(encoding="utf-8")]
    is_probe = any(it["question_id"].endswith("_hist") for it in items)
    outdated = load_probe_new_values() if is_probe else load_old_values()
    if not is_probe and not outdated:
        print("NOTE: old_value_sheet.csv not filled yet -> stale-memory rate skipped (human task).", file=sys.stderr)

    sub = run_dir.name + ("_mock" if a.backend == "mock" else "")   # mock output never lands where real verdicts go
    out_f = run_dir.parent.parent / "judged" / sub / f"judged_{JUDGE_PROMPT_VERSION}.jsonl"
    out_f.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_f.exists():
        done = {(j["question_id"], j["condition"], j["seed"]) for j in map(json.loads, out_f.open(encoding="utf-8"))}
    random.Random(a.seed).shuffle(items)                     # blind + order-randomised
    tmpl = DEFAULT_TEMPLATE if is_probe else KU_TEMPLATE
    tok = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "empty_replies": 0}
    models = set()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    def ask(prompt):
        r = judge([{"role": "user", "content": prompt}])
        tok["calls"] += 1
        tok["prompt_tokens"] += r.get("prompt_tokens") or 0
        tok["completion_tokens"] += r.get("completion_tokens") or 0
        tok["empty_replies"] += not r["text"].strip()
        models.add(r["model"])
        return r

    with out_f.open("a", encoding="utf-8") as fo:
        for it in items:
            key = (it["question_id"], it["condition"], it["seed"])
            if key in done:
                continue
            r = ask(tmpl.format(it["question"], it["gold_answer"], it["answer"]))
            rec = {"question_id": it["question_id"], "condition": it["condition"], "seed": it["seed"],
                   "correct": lme_yes(r["text"]), "correct_raw": r["text"], "judge_model": r["model"],
                   "judge_prompt_version": JUDGE_PROMPT_VERSION}
            ov = outdated.get(it["question_id"])
            if ov:
                r2 = ask(OUTDATED_TEMPLATE.format(it["question"], ov, it["answer"]))
                rec["wrong_period" if is_probe else "stale"] = strict_yes(r2["text"])
                rec["outdated_raw"] = r2["text"]
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
    write_manifest(out_f.parent, a, run_dir, out_f, judge, started, tok, models)
    print("judged ->", out_f.relative_to(ROOT), tok)


if __name__ == "__main__":
    main()
