"""Draw a ~30% stratified sample of judged answers for HUMAN audit of the LLM judge.

  python annotations/make_judge_audit.py data/judged/<run_name>/judged_j1.jsonl [--all]   # --all: every answer (T4)

The sheet hides the judge's verdict and the condition (to avoid anchoring); the key file keeps them for comparison.
"""
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.judge import load_old_values, load_probe_new_values  # noqa: E402

# the value that is WRONG for the question (blank: none, e.g. evolution); probe ids end in _hist, so the two never collide
OUTDATED = {**load_old_values(), **load_probe_new_values()}
judged_f = Path(sys.argv[1])
run_name = judged_f.parent.name
runs = {}
for f in (ROOT / "data/runs" / run_name).glob("*.jsonl"):
    for it in map(json.loads, f.open(encoding="utf-8")):
        runs[(it["question_id"], it["condition"], it["seed"])] = it
judged = [json.loads(l) for l in judged_f.open(encoding="utf-8")]

by_cond = defaultdict(list)
for j in judged:
    by_cond[j["condition"]].append(j)
rng = random.Random(20261116)
sample = []
for c, js in sorted(by_cond.items()):
    js = sorted(js, key=lambda j: (j["question_id"], j["seed"]))
    sample += rng.sample(js, len(js) if "--all" in sys.argv else max(1, round(0.3 * len(js))))
rng.shuffle(sample)

sheet = ROOT / "annotations" / f"judge_audit_{run_name}.csv"
key = ROOT / "annotations" / f"judge_audit_{run_name}__KEY.json"
with sheet.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["audit_id", "question", "gold_answer", "outdated_value", "model_response", "human_correct (1/0)", "human_stale_or_wrong_period (1/0)", "notes"])
    for i, j in enumerate(sample):
        it = runs[(j["question_id"], j["condition"], j["seed"])]
        w.writerow([i, it["question"], it["gold_answer"], OUTDATED.get(it["question_id"], ""), it["answer"], "", "", ""])
key.write_text(json.dumps([{"audit_id": i, **j} for i, j in enumerate(sample)], ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(sample)}/{len(judged)} items -> {sheet.name} (verdicts in {key.name})")
