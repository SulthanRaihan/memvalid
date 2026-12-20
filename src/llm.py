"""Chat clients. Keys are read ONLY from environment variables set by the user; never hard-code them.

  vLLM (Colab/Kaggle): LLM_BASE_URL=http://localhost:8000/v1  LLM_API_KEY=EMPTY  LLM_MODEL=Qwen/Qwen3-8B
  OpenRouter:          LLM_PROVIDER=openrouter  LLM_BASE_URL=https://openrouter.ai/api/v1  LLM_API_KEY=<your key>
                       LLM_MODEL=qwen/qwen3-8b   [LLM_OR_PROVIDER=<provider name to pin>]
  sensitivity run:     LLM_PROVIDER=deepseek  LLM_BASE_URL=https://api.deepseek.com  LLM_API_KEY=<your key>
                       LLM_MODEL=deepseek-flash   (needs the cached Qwen3-8B labels; see src/run.py get_labels)
  judge (DeepSeek):    [JUDGE_BASE_URL=https://api.deepseek.com]  DEEPSEEK_API_KEY=...  JUDGE_MODEL=deepseek-v4-pro
  local smoke test:    LocalChat("Qwen/Qwen3-0.6B")  (CPU, transformers; debugging only, never results)
"""
import json
import os
import re
import time
import urllib.request

THINK = re.compile(r"<think>.*?</think>\s*", flags=re.S)


class Chat:
    def __init__(self, base_url, api_key, model, temperature=0.0, max_tokens=1024, extra=None, timeout=300):
        self.base_url, self.api_key, self.model = base_url.rstrip("/"), api_key, model
        self.temperature, self.max_tokens, self.extra, self.timeout = temperature, max_tokens, extra or {}, timeout

    @classmethod
    def generator_from_env(cls, **kw):
        if os.environ.get("LLM_PROVIDER") == "openrouter":
            # Non-thinking + pin one provider without fallbacks so every call hits the same deployment.
            # Field names follow OpenRouter's docs (reasoning / provider routing); verify there if a call errors.
            extra = {"reasoning": {"enabled": False}}
            if os.environ.get("LLM_OR_PROVIDER"):
                extra["provider"] = {"order": [os.environ["LLM_OR_PROVIDER"]], "allow_fallbacks": False}
        elif os.environ.get("LLM_PROVIDER") == "deepseek":
            extra = {"thinking": {"type": "disabled"}}  # thinking is ON by default, as for the judge below
        else:
            extra = {"chat_template_kwargs": {"enable_thinking": False}}  # vLLM
        if not os.environ.get("LLM_BASE_URL") or not os.environ.get("LLM_MODEL"):
            raise SystemExit("Set LLM_BASE_URL and LLM_MODEL (and LLM_API_KEY for hosted APIs) yourself.")
        return cls(os.environ["LLM_BASE_URL"], os.environ.get("LLM_API_KEY", "EMPTY"), os.environ["LLM_MODEL"], extra=extra, **kw)

    @classmethod
    def judge_from_env(cls, **kw):
        missing = [v for v in ("DEEPSEEK_API_KEY", "JUDGE_MODEL") if not os.environ.get(v)]
        if missing:
            raise SystemExit(f"Set {', '.join(missing)} yourself (Colab secrets or shell env); keys are never stored in the repo.")
        # DeepSeek turns thinking ON by default (docs read 2026-12-01). In thinking mode temperature is ignored and the
        # reasoning tokens count against max_tokens, so a 10-token yes/no judge call would come back empty. Decision 13 in PROJECT.md.
        return cls(os.environ.get("JUDGE_BASE_URL", "https://api.deepseek.com"), os.environ["DEEPSEEK_API_KEY"],
                   os.environ["JUDGE_MODEL"], extra={"thinking": {"type": "disabled"}}, **kw)

    def __call__(self, messages, retries=3):
        body = dict(model=self.model, messages=messages, temperature=self.temperature, max_tokens=self.max_tokens, **self.extra)
        req = urllib.request.Request(self.base_url + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"})
        for attempt in range(retries):
            try:
                t0 = time.time()
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    resp = json.loads(r.read())
                usage = resp.get("usage", {})
                return {
                    "text": THINK.sub("", resp["choices"][0]["message"]["content"] or ""),
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "latency_s": round(time.time() - t0, 3),
                    "model": resp.get("model", self.model),
                    "provider": resp.get("provider"),
                }
            except Exception:
                if attempt == retries - 1:
                    raise
                time.sleep(2 ** attempt)


class LocalChat:
    """CPU transformers backend for smoke tests only (tiny model). Greedy, non-thinking."""

    def __init__(self, model="Qwen/Qwen3-0.6B", max_tokens=1024):
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.model = model
        self.tok = AutoTokenizer.from_pretrained(model)
        self.lm = AutoModelForCausalLM.from_pretrained(model, torch_dtype="auto")
        self.lm.eval()
        self.max_tokens = max_tokens

    def __call__(self, messages):
        import torch
        # render to text first: newer transformers return a BatchEncoding from apply_chat_template(return_tensors=...)
        text = self.tok.apply_chat_template(messages, add_generation_prompt=True, enable_thinking=False, tokenize=False)
        ids = self.tok(text, return_tensors="pt").input_ids
        t0 = time.time()
        with torch.no_grad():
            out = self.lm.generate(ids, max_new_tokens=self.max_tokens, do_sample=False)
        gen = out[0, ids.shape[1]:]
        return {"text": THINK.sub("", self.tok.decode(gen, skip_special_tokens=True)),
                "prompt_tokens": int(ids.shape[1]), "completion_tokens": int(gen.shape[0]),
                "latency_s": round(time.time() - t0, 3), "model": self.model}
