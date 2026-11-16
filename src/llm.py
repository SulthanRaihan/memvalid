"""Minimal OpenAI-compatible chat client (vLLM server on Colab, or DeepSeek API).

Keys are read ONLY from environment variables set by the user; never hard-code them.
  vLLM:     LLM_BASE_URL=http://<host>:8000/v1   LLM_API_KEY=EMPTY   LLM_MODEL=Qwen/Qwen3-8B
  judge:    JUDGE_BASE_URL=https://api.deepseek.com/v1  DEEPSEEK_API_KEY=...  JUDGE_MODEL=...
"""
import json
import os
import time
import urllib.request


class Chat:
    def __init__(self, base_url, api_key, model, temperature=0.0, max_tokens=512, extra=None, timeout=300):
        self.base_url, self.api_key, self.model = base_url.rstrip("/"), api_key, model
        self.temperature, self.max_tokens, self.extra, self.timeout = temperature, max_tokens, extra or {}, timeout

    @classmethod
    def generator_from_env(cls, **kw):
        # Qwen3 non-thinking mode via chat template kwarg (vLLM)
        extra = {"chat_template_kwargs": {"enable_thinking": False}}
        return cls(os.environ["LLM_BASE_URL"], os.environ.get("LLM_API_KEY", "EMPTY"), os.environ["LLM_MODEL"], extra=extra, **kw)

    @classmethod
    def judge_from_env(cls, **kw):
        missing = [v for v in ("DEEPSEEK_API_KEY", "JUDGE_MODEL") if not os.environ.get(v)]
        if missing:
            raise SystemExit(f"Set {', '.join(missing)} yourself (Colab secrets or shell env); keys are never stored in the repo.")
        return cls(os.environ.get("JUDGE_BASE_URL", "https://api.deepseek.com/v1"), os.environ["DEEPSEEK_API_KEY"],
                   os.environ["JUDGE_MODEL"], **kw)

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
                    "text": resp["choices"][0]["message"]["content"],
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "latency_s": round(time.time() - t0, 3),
                    "model": resp.get("model", self.model),
                }
            except Exception:
                if attempt == retries - 1:
                    raise
                time.sleep(2 ** attempt)
