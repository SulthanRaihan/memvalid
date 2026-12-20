"""Generates colab/memvalid_oracle_d_kaggle.ipynb: C and oracle D on dev, with the dev pilot's serving cells unchanged."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMIT = "d094524149f36a42d28d39b4d2b535b9a513c0f5"  # decision-19 gold; src has the frozen method (tag prompts-v4-frozen)
RAW_SHA = "d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442"  # published by Hugging Face for this file

pilot = json.loads((HERE / "memvalid_dev_pilot_kaggle.ipynb").read_text(encoding="utf-8"))["cells"]


def from_pilot(marker):
    hit = [c for c in pilot if c["cell_type"] == "code" and marker in "".join(c["source"])]
    assert len(hit) == 1, marker
    return "".join(hit[0]["source"])


def md(s):
    return {"cell_type": "markdown", "metadata": {}, "source": s}


def code(s):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}


GET_CODE = f"""import os
%cd /kaggle/working
if not os.path.exists('MemVALID'):
    !git clone -q https://github.com/SulthanRaihan/memvalid.git MemVALID
%cd /kaggle/working/MemVALID
!git checkout -q {COMMIT}
head = !git rev-parse HEAD
assert head[0] == '{COMMIT}', head
print('OK: code at', head[0][:7])"""

GET_DATA = f"""import hashlib, os, urllib.request
raw = 'data/raw/longmemeval_s_cleaned.json'
os.makedirs('data/raw', exist_ok=True)
if not os.path.exists(raw):
    urllib.request.urlretrieve('https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_s_cleaned.json', raw)
h = hashlib.sha256()
with open(raw, 'rb') as f:
    for block in iter(lambda: f.read(1 << 20), b''):
        h.update(block)
assert h.hexdigest() == '{RAW_SHA}', 'dataset file differs or is incomplete: delete it and re-run this cell'
from src.data import build_ku_records, save_jsonl
save_jsonl(build_ku_records())
print('OK: dataset')"""

CHECK = """import csv, json
from src.data import load_jsonl
recs = {r['question_id']: r for r in load_jsonl()}
dev = json.load(open('data/processed/ku_split.json'))['dev']
top20 = json.load(open('data/processed/ku_top20.json'))
norm = lambda s: ' '.join(s.split())
bad, gold = [], {}
for r in csv.DictReader(open('annotations/dev_candidates_for_annotation.csv', encoding='utf-8-sig', newline='')):
    gold.setdefault(r['question_id'], set()).add(r['mid'])
    m = {x['mid']: x for x in recs[r['question_id']]['memories']}.get(r['mid'])
    if m is None or norm(m['text']) != norm(r['memory_text']) or m['date'] != r['memory_date']:
        bad.append((r['question_id'], r['mid']))
assert not bad, ('messages differ from the labelled sheet', bad[:5])
assert all(gold[q] == set(top20[q]) for q in dev), 'gold does not cover the top 20'
labels = [json.load(open(f'data/labels/ku_dev_env_v4/{q}__pred.json')) for q in dev]
assert all(l['prompt_version'] == 'v4' for l in labels)
print('OK:', len(dev), 'questions,', sum(map(len, gold.values())), 'gold labels, predicted labels cached')"""

RUN = "!python -m src.run --dataset ku --split dev --conds C D --seeds 0 1 2 --backend env --tag qwen3-8b-oracle-d"

AFTER = """import json
new, old = 'data/runs/ku_dev_env_qwen3-8b-oracle-d', 'data/runs/ku_dev_env_qwen3-8b-v4'
load = lambda p: {x['question_id']: x for x in map(json.loads, open(p))}
for s in (0, 1, 2):
    c, d, c0 = load(f'{new}/C__seed{s}.jsonl'), load(f'{new}/D__seed{s}.jsonl'), load(f'{old}/C__seed{s}.jsonl')
    assert len(c) == len(d) == 15, 'incomplete: re-run cell 7'
    assert all(c[q]['evidence_mids'] == c0[q]['evidence_mids'] for q in c), 'C selected other messages than in the v4 pilot'
    print(f'seed {s}: C 15, D 15 | C answers identical to the v4 pilot:', sum(c[q]['answer'] == c0[q]['answer'] for q in c), '/ 15')
changed = !git status --porcelain data/labels src
assert not changed, changed
print('OK: complete, labels and code unchanged')"""

PACK = """!pip freeze | grep -iE "^(vllm|transformers|torch)==" > data/runs/ku_dev_env_qwen3-8b-oracle-d/versions.txt
!cat data/runs/ku_dev_env_qwen3-8b-oracle-d/versions.txt
!zip -qr /kaggle/working/oracle_d_outputs.zip data/runs/ku_dev_env_qwen3-8b-oracle-d && ls -la /kaggle/working/oracle_d_outputs.zip"""

cells = [
    md("# MemVALID: oracle D on dev (Kaggle, 2× T4)\n\n"
       "**Right panel → Session options:** Accelerator = **GPU T4 x2**, Internet = **On**. No dataset to attach.\n\n"
       "Run the cells from top to bottom. Every check prints **OK**; if a cell fails, stop and send its output to Claude.\n\n"
       "Runs C (predicted labels) and D (human gold labels) on the 15 dev questions. No API key is needed, and no test data is run."),
    md("### 1. GPUs (expect 2 × Tesla T4)"), code(from_pilot("nvidia-smi")),
    md("### 2. Code, at a fixed commit"), code(GET_CODE),
    md("### 3. LongMemEval data (277 MB from Hugging Face)"), code(GET_DATA),
    md("### 4. Check data, gold labels and cached labels"), code(CHECK),
    md("### 5. Install vLLM (a few minutes; same versions as the pilot)"), code(from_pilot("vllm==")),
    md("### 6. Start the model server (downloads ~16 GB; 5–15 min), then a smoke test"),
    code(from_pilot("srv = subprocess.Popen")), code(from_pilot("single word: ok")),
    md("### 7. Run C and D: 15 questions × 2 conditions × 3 seeds = 90 answers (if it stops, re-run this cell)"), code(RUN),
    md("### 8. Check the outputs"), code(AFTER),
    md("### 9. Pack → download `oracle_d_outputs.zip` from the Output panel and give it to Claude"), code(PACK),
    md("### 10. Stop the server, then stop the session (saves GPU quota)"), code("srv.terminate()"),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                    "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
for i, c in enumerate(cells):
    c["id"] = f"cell-{i}"
if __name__ == "__main__":
    out = HERE / "memvalid_oracle_d_kaggle.ipynb"
    out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", out.name, len(cells), "cells")
