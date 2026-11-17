"""Labeler (C2): two frozen LLM calls -> intent, then R/T per candidate. Robust JSON parsing with logged fallbacks."""
import json
import re

from .prompts import ALLOWED_T, intent_messages, rt_messages
from .selector import INTENTS, R_VALUES, T_VALUES, date_key

FALLBACK = {"R": "supportive", "T": "time-irrelevant"}  # keeps a memory under every intent; logged as parse failure


def _json(text):
    """First JSON value in the text (object or array), tolerant of <think> blocks and ``` fences.
    A bare array is wrapped as {"labels": [...]} (small models often drop the wrapper)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    text = re.sub(r"```(?:json)?", "", text)
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON")
    val, _ = json.JSONDecoder().raw_decode(text[min(starts):])
    return {"labels": val} if isinstance(val, list) else val


def parse_intent(text):
    try:
        v = _json(text).get("intent")
        if v in INTENTS:
            return v, None
    except Exception:
        pass
    return "current", "intent_parse_failure"


def parse_rt(text, n, allowed_t=T_VALUES):
    """allowed_t: T values valid for the question's intent (v3); others count as missing and are logged."""
    errors, labels, normalized = [], {}, 0
    try:
        for e in _json(text).get("labels", []):
            i = int(e.get("id", -1))
            r = e.get("R")
            if r == "time-irrelevant" and e.get("T") == "time-irrelevant":  # observed slip (dev v3): T value written as R
                r, normalized = "irrelevant", normalized + 1
            if 0 <= i < n and r in R_VALUES and e.get("T") in allowed_t:
                labels[i] = {"R": r, "T": e["T"]}
        if normalized:
            errors.append(f"r_normalized:{normalized}")
    except Exception as ex:
        errors.append(f"rt_parse_failure:{type(ex).__name__}")
    missing = [i for i in range(n) if i not in labels]
    if missing:
        errors.append(f"rt_missing:{len(missing)}")
    return [labels.get(i, dict(FALLBACK)) for i in range(n)], errors


def label(chat, question, qdate, cands, intent=None):
    """Returns intent, {mid: {R,T}}, trace (raw outputs, tokens, latency, errors)."""
    trace = {"calls": [], "errors": []}
    if intent is None:
        r = chat(intent_messages(question, qdate))
        trace["calls"].append(r)
        intent, err = parse_intent(r["text"])
        if err:
            trace["errors"].append(err)
    # v4: present candidates oldest -> newest so supersession is a local comparison; labels map back by mid
    ordered = sorted(cands, key=lambda m: (date_key(m["date"]), m["mid"].split("#")[0], int(m["mid"].split("#")[-1])))
    r = chat(rt_messages(question, qdate, intent, ordered))
    trace["calls"].append(r)
    labs, errs = parse_rt(r["text"], len(ordered), ALLOWED_T[intent])
    trace["errors"] += errs
    return intent, {m["mid"]: l for m, l in zip(ordered, labs)}, trace
