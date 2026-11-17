"""Generates colab/memvalid_dev_pilot_kaggle.ipynb: Kaggle 2x T4 (32 GB), Qwen3-8B fp16 with tensor parallel 2."""
import json
from pathlib import Path

md = lambda s: {"cell_type": "markdown", "metadata": {}, "source": s}  # noqa: E731
code = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}  # noqa: E731

cells = [
    md("# MemVALID — DEV pilot on Kaggle (2× T4, vLLM, Qwen3-8B fp16)\n\n"
       "**Right panel → Session options:** Accelerator = **GPU T4 x2**, Internet = **On**.\n\n"
       "**Data:** `memvalid_upload.zip` uploaded as a private Kaggle Dataset and attached via *Add Input*.\n\n"
       "Run the cells one by one. **Stop after cell 6 (mini pilot) and send the output to Claude.**\n\n"
       "Precision note for the thesis: T4 has no bf16, so weights run in **fp16** (proposal: bf16). Same weights.\n"
       "Only the **dev** split runs here; test splits are blocked until `data/processed/FREEZE` exists."),
    md("### 1. Check the GPUs (expect 2 × Tesla T4, 15 GB each)"),
    code("!nvidia-smi --query-gpu=name,memory.total --format=csv"),
    md("### 2. Find the uploaded project and copy it to a writable folder"),
    code("import glob, os, shutil\n"
         "hits = glob.glob('/kaggle/input/**/src/run.py', recursive=True)\n"
         "assert hits, 'Project not found: attach the memvalid dataset via Add Input'\n"
         "src_root = os.path.dirname(os.path.dirname(hits[0]))\nprint('found project at', src_root)\n"
         "shutil.copytree(src_root, '/kaggle/working/MemVALID', dirs_exist_ok=True)\n"
         "%cd /kaggle/working/MemVALID\n!ls data/processed"),
    md("### 3. Install vLLM + compatible transformers (a few minutes). Re-run cells 1-3 after every session restart."),
    code("import sys; print(sys.version)\n!pip -q install vllm==0.11.0 transformers==4.57.1\n!pip show vllm | head -2\n"
         "!python -c \"import torch; print('torch', torch.__version__, 'cuda', torch.version.cuda, 'cap', torch.cuda.get_device_capability())\""),
    md("### 4. Start the vLLM server across both T4s (downloads ~16 GB of weights; 5–15 min)"),
    code("import subprocess, time, urllib.request, os\n"
         "MODEL = 'Qwen/Qwen3-8B'\n"
         "srv = subprocess.Popen(['python','-m','vllm.entrypoints.openai.api_server','--model',MODEL,'--dtype','half',\n"
         "                        '--tensor-parallel-size','2','--max-model-len','16384','--gpu-memory-utilization','0.85',\n"
         "                        '--max-num-seqs','16',  # T4: avoid OOM in sampler warm-up (default 256)\n"
         "                        '--enforce-eager',  # T4: no CUDA graphs (allocator crash + memory)\n"
         "                        '--seed','0','--port','8000'],\n"
         "                       stdout=open('/kaggle/working/vllm.log','w'), stderr=subprocess.STDOUT,\n"
         "                       env={**os.environ, 'VLLM_USE_FLASHINFER_SAMPLER': '0'})  # T4: FlashInfer sampler unsupported\n"
         "for _ in range(180):\n"
         "    if srv.poll() is not None:\n        print('vLLM server EXITED, log tail:'); print(open('/kaggle/working/vllm.log').read()[-3000:]); break\n"
         "    try:\n        urllib.request.urlopen('http://localhost:8000/v1/models', timeout=2); print('vLLM ready'); break\n"
         "    except Exception:\n        time.sleep(10)\n"
         "else:\n    print(open('/kaggle/working/vllm.log').read()[-3000:])"),
    md("### 5. Smoke test (expect a reply containing 'ok')"),
    code("os.environ.update(LLM_BASE_URL='http://localhost:8000/v1', LLM_API_KEY='EMPTY', LLM_MODEL='Qwen/Qwen3-8B')\n"
         "from src.llm import Chat\nprint(Chat.generator_from_env()([{'role':'user','content':'Reply with the single word: ok'}]))"),
    md("### 6. MINI PILOT: 2 dev questions × 3 conditions. Send this output to Claude, then wait."),
    code("!python -m src.run --dataset ku --split dev --conds B1 B5 C --seeds 0 --backend env --limit 2 --tag qwen3-8b-kaggle-mini\n"
         "import json\n"
         "for f in sorted(glob.glob('data/labels/ku_dev_env_v4/*.json')):\n"
         "    d = json.load(open(f)); labs = d['labels'].values()\n"
         "    from collections import Counter\n"
         "    print(os.path.basename(f), '| intent:', d['intent'], '| errors:', d['trace']['errors'])\n"
         "    print('   R:', dict(Counter(l['R'] for l in labs)), ' T:', dict(Counter(l['T'] for l in labs)))\n"
         "for f in sorted(glob.glob('data/runs/ku_dev_env_qwen3-8b-kaggle-mini/*.jsonl')):\n"
         "    for line in open(f):\n"
         "        x = json.loads(line)\n"
         "        print(x['condition'], x['question_id'], 'n_ev', x['n_evidence'], '| A:', x['answer'][:120].replace(chr(10),' '), '| gold:', x['gold_answer'][:60])"),
    md("### 7. FULL DEV PILOT: only after Claude says OK (resumable: re-run if the session stops)"),
    code("!python -m src.run --dataset ku --split dev --conds B1 B2 B3 B5 B6 C C-pad NR --seeds 0 1 2 --backend env --tag qwen3-8b-kaggle"),
    md("### 8. Pack outputs → download `memvalid_outputs.zip` from the Output panel (right side) and give it to Claude"),
    code("!zip -qr /kaggle/working/memvalid_outputs.zip data/runs data/labels && ls -la /kaggle/working/memvalid_outputs.zip"),
    code("srv.terminate()  # stop the server when done (saves GPU quota)"),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 4}
out = Path(__file__).with_name("memvalid_dev_pilot_kaggle.ipynb")
out.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("wrote", out.name, len(cells), "cells")
