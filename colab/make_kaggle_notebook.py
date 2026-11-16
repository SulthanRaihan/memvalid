"""Generates colab/memvalid_dev_pilot_kaggle.ipynb: Kaggle 2x T4 (32 GB), Qwen3-8B fp16 with tensor parallel 2."""
import json
from pathlib import Path

md = lambda s: {"cell_type": "markdown", "metadata": {}, "source": s}  # noqa: E731
code = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}  # noqa: E731

cells = [
    md("# MemVALID — DEV pilot on Kaggle (2× T4, vLLM, Qwen3-8B fp16)\n\n"
       "**Settings (right panel):** Accelerator = **GPU T4 x2**, Internet = **On** (needs a phone-verified Kaggle account).\n\n"
       "**Data:** upload the `AIResearch` folder as a private Kaggle *Dataset* named `memvalid` (include "
       "`data/processed/ku_records.jsonl`; skip `data/raw/`), then *Add Input* → that dataset.\n\n"
       "**Precision note for the thesis:** T4 has no bf16, so weights run in **fp16** (proposal: bf16 on Colab). Same weights; "
       "report as a minor deviation.\n\n"
       "**Secrets:** for the judge, add `DEEPSEEK_API_KEY` in *Add-ons → Secrets* yourself. Never paste keys into cells.\n\n"
       "Only the **dev** split runs here; test splits are blocked until `data/processed/FREEZE` exists."),
    code("!nvidia-smi --query-gpu=name,memory.total --format=csv"),
    code("import shutil, os\nshutil.copytree('/kaggle/input/memvalid', '/kaggle/working/MemVALID', dirs_exist_ok=True)\n"
         "%cd /kaggle/working/MemVALID\n!ls data/processed"),
    code("!pip -q install vllm==0.9.2\n!pip show vllm | head -2"),
    code("import subprocess, time, urllib.request\n"
         "MODEL = 'Qwen/Qwen3-8B'\n"
         "srv = subprocess.Popen(['python','-m','vllm.entrypoints.openai.api_server','--model',MODEL,'--dtype','half',\n"
         "                        '--tensor-parallel-size','2','--max-model-len','16384','--gpu-memory-utilization','0.90',\n"
         "                        '--seed','0','--port','8000'],\n"
         "                       stdout=open('/kaggle/working/vllm.log','w'), stderr=subprocess.STDOUT)\n"
         "for _ in range(150):\n"
         "    try:\n        urllib.request.urlopen('http://localhost:8000/v1/models', timeout=2); print('vLLM ready'); break\n"
         "    except Exception:\n        time.sleep(10)\n"
         "else:\n    print(open('/kaggle/working/vllm.log').read()[-3000:])"),
    code("os.environ.update(LLM_BASE_URL='http://localhost:8000/v1', LLM_API_KEY='EMPTY', LLM_MODEL='Qwen/Qwen3-8B')\n"
         "from src.llm import Chat\nprint(Chat.generator_from_env()([{'role':'user','content':'Reply with the single word: ok'}]))"),
    md("## Dev pilot: generation (resumable; labels cached in `data/labels/`)"),
    code("!python -m src.run --dataset ku --split dev --conds B1 B2 B3 B5 B6 C C-pad NR --seeds 0 1 2 --backend env --tag qwen3-8b-kaggle"),
    md("## Judge (DeepSeek API). Set `JUDGE_MODEL` to the exact id from DeepSeek's docs."),
    code("from kaggle_secrets import UserSecretsClient\n"
         "os.environ['DEEPSEEK_API_KEY'] = UserSecretsClient().get_secret('DEEPSEEK_API_KEY')\n"
         "os.environ['JUDGE_MODEL'] = ''  # <- fill in\n"
         "!python -m src.judge data/runs/ku_dev_env_qwen3-8b-kaggle --backend env"),
    md("## Save outputs\nDownload `data/runs`, `data/labels`, `data/judged` from the Output tab (or zip below) and copy them "
       "into the local `AIResearch/data/` folder so the analysis runs locally."),
    code("!cd /kaggle/working/MemVALID && zip -qr /kaggle/working/memvalid_outputs.zip data/runs data/labels data/judged && ls -la /kaggle/working/*.zip"),
    code("srv.terminate()"),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 4}
out = Path(__file__).with_name("memvalid_dev_pilot_kaggle.ipynb")
out.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("wrote", out.name, len(cells), "cells")
