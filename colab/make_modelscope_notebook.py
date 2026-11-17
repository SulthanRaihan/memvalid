"""Generates colab/memvalid_dev_pilot_modelscope.ipynb: ModelScope Notebook GPU (A10 24 GB), vLLM, Qwen3-8B bf16.
Model weights come from ModelScope (no Hugging Face / VPN needed)."""
import json
from pathlib import Path

md = lambda s: {"cell_type": "markdown", "metadata": {}, "source": s}  # noqa: E731
code = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}  # noqa: E731

cells = [
    md("# MemVALID — DEV pilot on ModelScope Notebook (A10 24 GB, vLLM, Qwen3-8B bf16)\n\n"
       "1. Upload `memvalid_upload.zip` into `/mnt/workspace` (drag it into the file browser on the left).\n"
       "2. Run the cells top to bottom. Each cell says what it does; stop and report if one fails.\n\n"
       "Only the **dev** split runs here; test splits are blocked until `data/processed/FREEZE` exists.\n"
       "Keys are typed into a hidden prompt and never saved in the notebook."),
    md("### 1. Check the GPU (expect an A10 / 24 GB or larger)"),
    code("!nvidia-smi --query-gpu=name,memory.total --format=csv\n!python --version"),
    md("### 2. Unpack the project"),
    code("%cd /mnt/workspace\n!unzip -oq memvalid_upload.zip -d MemVALID\n%cd /mnt/workspace/MemVALID\n!ls && ls data/processed"),
    md("### 3. Install vLLM (skip if the image already has it) and download Qwen3-8B from ModelScope"),
    code("import importlib.util\nif importlib.util.find_spec('vllm') is None:\n    !pip -q install vllm==0.11.0 transformers==4.57.1\n"
         "!pip show vllm | head -2\n"
         "!modelscope download --model Qwen/Qwen3-8B --local_dir /mnt/workspace/models/Qwen3-8B\n"
         "!ls /mnt/workspace/models/Qwen3-8B | head"),
    md("### 4. Start the vLLM server (takes a few minutes)"),
    code("import subprocess, time, urllib.request, os\n"
         "MODEL_DIR = '/mnt/workspace/models/Qwen3-8B'\n"
         "srv = subprocess.Popen(['python','-m','vllm.entrypoints.openai.api_server','--model',MODEL_DIR,\n"
         "                        '--served-model-name','Qwen/Qwen3-8B','--dtype','bfloat16','--max-model-len','16384',\n"
         "                        '--gpu-memory-utilization','0.90','--seed','0','--port','8000'],\n"
         "                       stdout=open('/mnt/workspace/vllm.log','w'), stderr=subprocess.STDOUT)\n"
         "for _ in range(120):\n"
         "    try:\n        urllib.request.urlopen('http://localhost:8000/v1/models', timeout=2); print('vLLM ready'); break\n"
         "    except Exception:\n        time.sleep(10)\n"
         "else:\n    print(open('/mnt/workspace/vllm.log').read()[-3000:])"),
    md("### 5. Smoke test"),
    code("os.environ.update(LLM_BASE_URL='http://localhost:8000/v1', LLM_API_KEY='EMPTY', LLM_MODEL='Qwen/Qwen3-8B')\n"
         "from src.llm import Chat\nprint(Chat.generator_from_env()([{'role':'user','content':'Reply with the single word: ok'}]))"),
    md("### 6. Mini pilot first: 2 dev questions, 3 conditions (check labels parse cleanly)"),
    code("!python -m src.run --dataset ku --split dev --conds B1 B5 C --seeds 0 --backend env --limit 2 --tag qwen3-8b-ms-mini\n"
         "import json, glob\nfor f in glob.glob('data/labels/ku_dev_env/*.json'):\n"
         "    d = json.load(open(f)); print(f.split('/')[-1], d['intent'], d['trace']['errors'])"),
    md("### 7. Full dev pilot (resumable: if the session stops, just re-run this cell)"),
    code("!python -m src.run --dataset ku --split dev --conds B1 B2 B3 B5 B6 C C-pad NR --seeds 0 1 2 --backend env --tag qwen3-8b-ms"),
    md("### 8. Pack the outputs and download `memvalid_outputs.zip` (right-click → Download), "
       "then unzip it into the local `AIResearch/` folder."),
    code("!zip -qr /mnt/workspace/memvalid_outputs.zip data/runs data/labels && ls -la /mnt/workspace/memvalid_outputs.zip"),
    md("### 9. (Later) Judge with DeepSeek — only after the DeepSeek key exists. Set JUDGE_MODEL to the exact id from DeepSeek's docs."),
    code("import getpass\nos.environ['DEEPSEEK_API_KEY'] = getpass.getpass('DeepSeek key: ')\n"
         "os.environ['JUDGE_MODEL'] = ''  # <- fill in\n"
         "!python -m src.judge data/runs/ku_dev_env_qwen3-8b-ms --backend env"),
    code("srv.terminate()  # stop the server when done (saves free GPU hours)"),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 4}
out = Path(__file__).with_name("memvalid_dev_pilot_modelscope.ipynb")
out.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("wrote", out.name, len(cells), "cells")
