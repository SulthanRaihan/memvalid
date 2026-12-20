"""Data and output checks for the Kaggle notebooks. Every check prints OK or stops. No answer is scored or shown.

  python colab/kaggle_checks.py ku          # download LongMemEval, verify it, build the records
  python colab/kaggle_checks.py personamem  # download PersonaMem 32k, rebuild the subset, compare with the committed one
  python colab/kaggle_checks.py retriever   # the retriever reproduces the committed top-20 on the 15 dev questions
  python colab/kaggle_checks.py sizes       # longest prompts of the test sets fit the model server (no model call)
  python colab/kaggle_checks.py after RUN --questions N --conds B5 C --seeds 0 1 2
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PROC = ROOT / "data/processed"
KU_URL = "https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_s_cleaned.json"
KU_SHA256 = "d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442"
PM_URL = "https://huggingface.co/datasets/bowen-upenn/PersonaMem-v1/resolve/a8076d5608c93ba2a28983cd78aa99b01a163ae7/"
PM_BLOBS = {"questions_32k.csv": "4e178038845532f7eb865aa18e228dc664658b66",  # git blob hashes published by Hugging Face
            "shared_contexts_32k.jsonl": "473447f007a1bcec2ee9d149b9396271b6b78fc4"}
CONTEXT, MAX_OUT = 16384, 1024  # server context length and src/llm.py max_tokens


def need(ok, message):
    if not ok:
        sys.exit("STOP: " + message)


def fetch(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        urllib.request.urlretrieve(url, part)
        part.rename(path)


def read(name):
    return json.loads((PROC / name).read_text(encoding="utf-8"))


def ku():
    raw = ROOT / "data/raw/longmemeval_s_cleaned.json"
    fetch(KU_URL, raw)
    h = hashlib.sha256()
    with raw.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    need(h.hexdigest() == KU_SHA256, f"{raw} differs from the published file; delete it and run the cell again")
    from src.data import build_ku_records, save_jsonl
    save_jsonl(build_ku_records())
    ku_content()


def ku_content():
    from src.data import load_jsonl
    recs = {r["question_id"]: r for r in load_jsonl()}
    top20, split = read("ku_top20.json"), read("ku_split.json")
    for q in split["dev"] + split["test_v2"]:
        need(set(top20[q]) <= {m["mid"] for m in recs[q]["memories"]}, f"{q}: cached top-20 is not in the records")
    with (ROOT / "annotations/dev_candidates_for_annotation.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            text = {m["mid"]: m["text"] for m in recs[r["question_id"]]["memories"]}[r["mid"]]
            need(text.split() == r["memory_text"].split(), f"{r['question_id']} {r['mid']}: text differs from the labelled sheet")
    with (ROOT / "annotations/old_value_sheet.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            need(str(recs[r["question_id"]]["answer"]).split() == r["new_answer_dataset"].split(), f"{r['question_id']}: answer differs from the sheet")
    print(f"OK: LongMemEval records, {len(split['dev'])} dev and {len(split['test_v2'])} test questions")


def personamem():
    raw = ROOT / "data/raw/personamem"
    for name, blob in PM_BLOBS.items():
        fetch(PM_URL + name, raw / name)
        data = (raw / name).read_bytes()
        need(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == blob, f"{name} differs from the published file; delete it and run the cell again")
    files = ["personamem_subset.json", "personamem_top20.json"]
    committed = {f: (PROC / f).read_bytes() for f in files}
    from src.personamem import build
    try:
        _, recs = build()
        rebuilt = {f: read(f) for f in files}
    finally:  # the committed files are the ones used
        for f, data in committed.items():
            (PROC / f).write_bytes(data)
    need(rebuilt[files[0]]["ids"] == read(files[0])["ids"], "the rebuilt PersonaMem subset differs from the committed one")
    top20 = read(files[1])
    need({r["question_id"] for r in recs} == set(top20), "PersonaMem question ids differ from the cached top-20")
    for r in recs:
        need(set(top20[r["question_id"]]) <= {m["mid"] for m in r["memories"]}, f"{r['question_id']}: cached top-20 is not in the records")
    same = sum(rebuilt[files[1]][q] == top20[q] for q in top20)
    print(f"OK: PersonaMem, {len(recs)} questions; options per question {sorted({len(r['options']) for r in recs})}; "
          f"rebuilt top-20 identical for {same}/{len(top20)} (the committed one is used)")


def retriever():
    from src.data import load_jsonl
    from src.retrieval import rank
    dev, top20 = set(read("ku_split.json")["dev"]), read("ku_top20.json")
    order = 0
    for r in load_jsonl():
        if r["question_id"] in dev:
            got = [r["memories"][i]["mid"] for i in rank(r["question"], [m["text"] for m in r["memories"]])[0][:20]]
            need(set(got) == set(top20[r["question_id"]]), f"{r['question_id']}: the retriever returns another top-20")
            order += got == top20[r["question_id"]]
    print(f"OK: retriever, same top-20 on {len(dev)}/{len(dev)} dev questions, same order on {order}")


def sizes():
    from transformers import AutoTokenizer

    from src.conditions import build_evidence
    from src.data import load_jsonl
    from src.personamem import load_records
    from src.prompts import generator_prompt, rt_messages
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")

    def count(messages):
        return len(tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, enable_thinking=False))
    ids = set(read("ku_split.json")["test_v2"])
    worst_label = {"R": "supportive", "T": "time-irrelevant"}  # longest label text
    for name, recs, top20 in [("test_v2", [r for r in load_jsonl() if r["question_id"] in ids], read("ku_top20.json")),
                              ("PersonaMem", load_records(), read("personamem_top20.json"))]:
        gen, lab = [], []
        for r in recs:
            t = top20[r["question_id"]]
            for c in ("B3", "B5"):
                ev = build_evidence(c, r, t, pred={m: worst_label for m in t})
                gen.append(count(generator_prompt(r["question"], r["question_date"], ev, options=r.get("options"))))
            by = {m["mid"]: m for m in r["memories"]}
            lab.append(count(rt_messages(r["question"], r["question_date"], "evolution", [by[m] for m in t])))
        need(max(gen + lab) + MAX_OUT <= CONTEXT, f"{name}: longest prompt {max(gen + lab)} tokens does not fit {CONTEXT} with {MAX_OUT} for the reply")
        print(f"OK: {name}, {len(recs)} questions; longest generator prompt {max(gen)}, longest labelling prompt {max(lab)} tokens (limit {CONTEXT - MAX_OUT})")


def after(run, n, conds, seeds):
    """Completeness and label health. Writes the dataset's evidence turns for the retention measure."""
    out = ROOT / "data/runs" / run
    ids = None
    for c in conds:
        for s in seeds:
            f = out / f"{c}__seed{s}.jsonl"
            need(f.exists(), f"{f.name} is missing; run the run cell again")
            rows = [json.loads(line) for line in f.open(encoding="utf-8")]
            got = [r["question_id"] for r in rows]
            need(len(got) == len(set(got)) == n, f"{c} seed {s}: {len(set(got))} of {n} questions; run the run cell again")
            ids = ids or set(got)
            need(set(got) == ids, f"{c} seed {s}: other questions than the first file")
            print(f"{c:<11}seed {s}: {n} answers, {sum(not r['answer'].strip() for r in rows)} empty, mean messages {sum(r['n_evidence'] for r in rows) / n:.1f}")
    lab_dir = ROOT / json.loads((out / "manifest.json").read_text(encoding="utf-8"))[-1]["label_cache_dir"]
    errors, labels = Counter(), 0
    for f in lab_dir.glob("*.json"):
        labels += 1
        errors.update(e.split(":")[0] for e in json.loads(f.read_text(encoding="utf-8"))["trace"]["errors"])
    if not next(iter(ids)).startswith("pm_"):
        from src.data import load_jsonl
        ev = {r["question_id"]: [m["mid"] for m in r["memories"] if m["is_evidence"]] for r in load_jsonl()}
        (out / "evidence_mids.json").write_text(json.dumps({q: ev[q.replace("_hist", "")] for q in sorted(ids)}, indent=1), encoding="utf-8")
    changed = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "src", "annotations"], cwd=ROOT, capture_output=True, text=True).stdout
    need(not changed, "code or sheets changed during the run:\n" + changed)
    print(f"OK: complete; {labels} label files, label errors: {dict(errors) or 'none'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("check", choices=["ku", "personamem", "retriever", "sizes", "after"])
    ap.add_argument("run", nargs="?")
    ap.add_argument("--questions", type=int)
    ap.add_argument("--conds", nargs="+")
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    a = ap.parse_args()
    after(a.run, a.questions, a.conds, a.seeds) if a.check == "after" else globals()[a.check]()
