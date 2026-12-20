"""Generates the Kaggle notebooks for the PersonaMem format check and the test runs T1-T4 (experiments/test/protocol.md).

The test notebooks check out the tag `test-freeze`, so they stop at step 2 until the author has approved FREEZE.
"""
import json

from make_kaggle_oracle_notebook import HERE, code, from_pilot, md

SETTINGS = "**Right panel → Session options:** Accelerator = **{acc}**, Internet = **On**. No dataset to attach.\n\n"
RULES = ("Run the cells from top to bottom. Every check prints **OK**. If a cell prints **STOP** or an error, stop and send its output to Claude. "
         "Keep the tab open while it runs.\n\n")
METHOD = "src/prompts.py src/labeling.py src/selector.py src/conditions.py src/retrieval.py src/personamem.py data/processed/ku_split.json data/processed/ku_top20.json data/processed/personamem_subset.json data/processed/personamem_top20.json"
LOCKED = "src annotations/old_value_sheet.csv annotations/historical_probe_sheet.csv data/processed ':(exclude)data/processed/probe_top20.json'"  # T2 adds this cache


def get_code(ref, freeze):
    s = f"""import os
%cd /kaggle/working
if not os.path.exists('MemVALID'):
    !git clone -q https://github.com/SulthanRaihan/memvalid.git MemVALID
%cd /kaggle/working/MemVALID
!git fetch -q --tags origin
REF = '{ref}'
known = !git rev-parse -q --verify $REF
assert known, f'STOP: {{REF}} does not exist on GitHub yet'
!git checkout -q $REF
changed = !git diff --name-only prompts-v4-frozen -- {METHOD}
assert not changed, f'STOP: method files differ from the frozen version: {{changed}}'
"""
    if freeze:
        s += f"""assert os.path.exists('data/processed/FREEZE'), 'STOP: no FREEZE file'
changed = !git diff --name-only test-freeze -- {LOCKED}
assert not changed, f'STOP: files changed after FREEZE: {{changed}}'
"""
    return s + "assert os.path.exists('colab/kaggle_checks.py'), 'STOP: this version on GitHub has no colab/kaggle_checks.py'\nhead = !git rev-parse HEAD\nprint('OK: code at', head[0])"


def install():
    return [md("### 3. Install vLLM and check the retriever package (a few minutes; pip warnings are normal)"),
            code(from_pilot("vllm==") + "\n!python -c \"import sentence_transformers\" 2>/dev/null || pip -q install sentence-transformers\n"
                 "!python -c \"import sentence_transformers as s, transformers as t; assert t.__version__ == '4.57.1', t.__version__; print('OK: sentence-transformers', s.__version__, 'transformers', t.__version__)\"")]


def server(step):
    return [md(f"### {step}. Start the model server (downloads ~16 GB; 5–15 min), then a smoke test"),
            code(from_pilot("srv = subprocess.Popen")), code(from_pilot("single word: ok"))]


def pack(step, zip_name, paths):
    return [md(f"### {step}. Pack → download `{zip_name}` from the Output panel and give it to Claude"),
            code(f"!rm -f /kaggle/working/{zip_name}\n!zip -qr /kaggle/working/{zip_name} {paths} && ls -la /kaggle/working/{zip_name}")]


def checks(step, names):
    return [md(f"### {step}. Data checks"), code("\n".join(f"!python colab/kaggle_checks.py {n}" for n in names))]


STOP = [md("### Last step. Stop the server, then stop the session (saves GPU quota)"), code("srv.terminate()")]


def gpu_run(title, about, data, dataset, conds, n, name, labels):
    split = "test_v2"  # the probe is built from test_v2; for PersonaMem the split only names the folder
    cmd = f"--dataset {dataset} --split {split} --conds {' '.join(conds)} --seeds 0 1 2 --backend env --tag qwen3-8b"
    run = f"{dataset}_{split}_env_qwen3-8b"
    extra = " data/processed/probe_top20.json" if dataset == "probe" else ""
    return [md(f"# MemVALID: {title}\n\n" + SETTINGS.format(acc="GPU T4 x2") + RULES + about + " Answers are not shown or scored here."),
            md("### 1. GPUs (expect 2 × Tesla T4)"), code(from_pilot("nvidia-smi")),
            md("### 2. Code, at the FREEZE version"), code(get_code("test-freeze", True)),
            *install(), *checks(4, data), *server(5),
            md(f"### 6. Run: {n} questions × {len(conds)} conditions × 3 seeds = {n * len(conds) * 3} answers. If it stops, run this cell again: it continues"),
            code(f"!python -m src.run {cmd}"),
            md("### 7. Check the outputs"),
            code(f"!python colab/kaggle_checks.py after {run} --questions {n} --conds {' '.join(conds)}\n"
                 f"!pip freeze | grep -iE \"^(vllm|transformers|torch|sentence-transformers)==\" > data/runs/{run}/versions.txt; cat data/runs/{run}/versions.txt"),
            *pack(8, f"{name}_outputs.zip", f"data/runs/{run} data/labels/{labels}{extra}"), *STOP]


def build():
    fmt = [md("# MemVALID: format check before FREEZE\n\n" + SETTINGS.format(acc="GPU T4 x2") + RULES +
              "Three PersonaMem questions **outside** the test set. Nothing is scored, and no test question is sent to the model. No API key is needed."),
           md("### 1. GPUs (expect 2 × Tesla T4)"), code(from_pilot("nvidia-smi")),
           md("### 2. Code"), code(get_code("origin/main", False)),
           *install(), *checks(4, ["ku", "personamem", "retriever", "sizes"]), *server(5),
           md("### 6. Format check: 3 questions × 5 conditions = 15 replies"),
           code("!python experiments/personamem-format/code/format_check.py"),
           *pack(7, "format_check_outputs.zip", "experiments/personamem-format/results"), *STOP]
    t1 = gpu_run("T1, test_v2", "52 LongMemEval questions, 8 conditions.", ["ku"], "ku",
                 ["B1", "B2", "B3", "B5", "B6", "C", "C-pad", "NR"], 52, "t1_test_v2", "ku_test_v2_env_v4")
    t2 = gpu_run("T2, historical probe", "38 questions about an earlier value, 5 conditions.", ["ku", "retriever"], "probe",
                 ["B5", "B6", "C", "C-noIntent", "NR"], 38, "t2_probe", "probe_test_v2_env_v4")
    t3 = gpu_run("T3, PersonaMem", "80 multiple-choice questions, 5 conditions.", ["personamem"], "personamem",
                 ["B1", "B3", "B5", "B6", "C"], 80, "t3_personamem", "personamem_test_v2_env_v4")
    run4 = "ku_test_v2_env_deepseek-flash"
    t4 = [md("# MemVALID: T4, sensitivity run with the DeepSeek generator\n\n" + SETTINGS.format(acc="None (no GPU needed)") + RULES +
             "**First:** T1 must be finished and its labels pushed to GitHub. Add your key yourself under **Add-ons → Secrets** with the name "
             "`DEEPSEEK_API_KEY` and attach it to this notebook. Never paste the key into a cell."),
          md("### 1. Code: main, with the files locked at FREEZE unchanged"), code(get_code("origin/main", True)),
          md("### 2. Data check and T1 labels"),
          code("!python colab/kaggle_checks.py ku\nimport glob\nn = len(glob.glob('data/labels/ku_test_v2_env_v4/*__pred.json'))\n"
               "assert n == 52, f'STOP: {n} of 52 T1 label files on GitHub'\nprint('OK: T1 labels')"),
          md("### 3. Key from Kaggle Secrets (not printed)"),
          code("from kaggle_secrets import UserSecretsClient\nos.environ.update(LLM_PROVIDER='deepseek', LLM_BASE_URL='https://api.deepseek.com', "
               "LLM_MODEL='deepseek-flash',\n                  LLM_API_KEY=UserSecretsClient().get_secret('DEEPSEEK_API_KEY'))\nprint('OK: key loaded')"),
          md("### 4. Run: 52 questions × B5, B6, C × seed 0 = 156 answers. If it stops, run this cell again"),
          code("!python -m src.run --dataset ku --split test_v2 --conds B5 B6 C --seeds 0 --backend env --tag deepseek-flash"),
          md("### 5. Check the outputs"), code(f"!python colab/kaggle_checks.py after {run4} --questions 52 --conds B5 B6 C --seeds 0"),
          *pack(6, "t4_sensitivity_outputs.zip", f"data/runs/{run4}")]
    return {"memvalid_format_check_kaggle": fmt, "memvalid_test_t1_kaggle": t1, "memvalid_test_t2_probe_kaggle": t2,
            "memvalid_test_t3_personamem_kaggle": t3, "memvalid_test_t4_sensitivity_kaggle": t4}


if __name__ == "__main__":
    for name, cells in build().items():
        cells = [dict(c, id=f"cell-{i}") for i, c in enumerate(cells)]
        nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                            "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
        (HERE / f"{name}.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", name, len(cells), "cells")
