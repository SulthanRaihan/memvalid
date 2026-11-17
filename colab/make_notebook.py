"""Generates colab/memvalid_dev_pilot.ipynb (kept as a script so the notebook stays diff-able)."""
import json
from pathlib import Path

md = lambda s: {"cell_type": "markdown", "metadata": {}, "source": s}  # noqa: E731
code = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}  # noqa: E731

cells = [
    md("# MemVALID — DEV pilot on Colab (vLLM + Qwen3-8B)\n\n"
       "**Runtime:** GPU **L4 or A100** (Runtime → Change runtime type). A T4 (16 GB, no bf16) cannot hold Qwen3-8B in 16-bit; "
       "fallback would be an AWQ checkpoint, which changes the model and must be reported.\n\n"
       "**Before running:** upload the whole `AIResearch` folder to Google Drive as `MyDrive/MemVALID`, including "
       "`data/processed/ku_records.jsonl` (it is git-ignored but required). `data/raw/` is not needed.\n\n"
       "**Secrets (only for the judge cell):** add `DEEPSEEK_API_KEY` in Colab's 🔑 Secrets panel yourself. "
       "Never paste keys into cells.\n\n"
       "This notebook only runs the **dev** split. Test splits are blocked by `src/run.py` until `data/processed/FREEZE` exists."),
    code("!nvidia-smi --query-gpu=name,memory.total --format=csv"),
    code("from google.colab import drive\ndrive.mount('/content/drive')\n"
         "%cd /content/drive/MyDrive/MemVALID\n!ls data/processed"),
    code("# Pin versions and record them in the run log\n!pip -q install vllm==0.11.0 transformers==4.57.1\n!pip show vllm | head -2"),
    code("import subprocess, time, urllib.request\n"
         "MODEL = 'Qwen/Qwen3-8B'\n"
         "srv = subprocess.Popen(['python','-m','vllm.entrypoints.openai.api_server','--model',MODEL,'--dtype','auto',\n"
         "                        '--max-model-len','16384','--gpu-memory-utilization','0.90','--seed','0','--port','8000'],\n"
         "                       stdout=open('/content/vllm.log','w'), stderr=subprocess.STDOUT)\n"
         "for _ in range(120):\n"
         "    try:\n        urllib.request.urlopen('http://localhost:8000/v1/models', timeout=2); print('vLLM ready'); break\n"
         "    except Exception:\n        time.sleep(10)\n"
         "else:\n    print(open('/content/vllm.log').read()[-3000:])"),
    code("import os\nos.environ.update(LLM_BASE_URL='http://localhost:8000/v1', LLM_API_KEY='EMPTY', LLM_MODEL='Qwen/Qwen3-8B')\n"
         "from src.llm import Chat\nchat = Chat.generator_from_env()\n"
         "print(chat([{'role':'user','content':'Reply with the single word: ok'}]))"),
    md("## Dev pilot: generation\nLabels are cached in `data/labels/`; re-running resumes where it stopped. "
       "D needs the human gold sheet and is skipped until it is complete."),
    code("!python -m src.run --dataset ku --split dev --conds B1 B2 B3 B5 B6 C C-pad NR --seeds 0 1 2 --backend env --tag qwen3-8b"),
    md("## Judge (DeepSeek API)\nSet `JUDGE_MODEL` to the exact model id from DeepSeek's docs for the judge named in the proposal, "
       "and record it in `research-log.md`."),
    code("from google.colab import userdata\nos.environ['DEEPSEEK_API_KEY'] = userdata.get('DEEPSEEK_API_KEY')\n"
         "os.environ['JUDGE_MODEL'] = ''  # <- fill in the exact DeepSeek model id\n"
         "!python -m src.judge data/runs/ku_dev_env_qwen3-8b --backend env"),
    code("srv.terminate()"),
]
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                   "kernelspec": {"name": "python3", "display_name": "Python 3"}},
      "nbformat": 4, "nbformat_minor": 0}
out = Path(__file__).with_name("memvalid_dev_pilot.ipynb")
out.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("wrote", out.name, len(cells), "cells")
