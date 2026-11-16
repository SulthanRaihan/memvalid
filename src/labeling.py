"""Labeler (C2): two frozen LLM calls -> intent, then R/T per candidate. Robust JSON parsing with logged fallbacks."""
import json
import re

from .prompts import intent_messages, rt_messages
from .selector import INTENTS, R_VALUES, T_VALUES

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


def parse_rt(text, n):
    errors, labels = [], {}
    try:
        for e in _json(text).get("labels", []):
            i = int(e.get("id", -1))
            if 0 <= i < n and e.get("R") in R_VALUES and e.get("T") in T_VALUES:
                labels[i] = {"R": e["R"], "T": e["T"]}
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
    r = chat(rt_messages(question, qdate, intent, cands))
    trace["calls"].append(r)
    labs, errs = parse_rt(r["text"], len(cands))
    trace["errors"] += errs
    return intent, {m["mid"]: l for m, l in zip(cands, labs)}, trace
