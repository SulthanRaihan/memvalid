"""Prompts v0 (DEV-tunable until the March freeze). Any change must be logged with a version bump."""
PROMPT_VERSION = "v0"

# ---------------- generator (shared base prompt, all conditions) ----------------
GEN_SYSTEM = "You are a helpful assistant with access to memories of past conversations with the user."

TEMPORAL_INSTRUCTION = (
    "Some memories may be outdated. Pay attention to the dates: when the question asks about the "
    "present, prefer the most recent information; when it asks about a past period, use the information "
    "valid in that period.\n"
)

LABEL_LEGEND = (
    "Each memory is annotated with R (relevance: required / supportive / irrelevant) and "
    "T (temporal role: current-fit / historical-fit / out-of-period / time-irrelevant).\n"
)


def render_memory(m, show_labels):
    tag = f" [R={m['R']}; T={m['T']}]" if show_labels else ""
    return f"[{m['date']}]{tag} {m['text']}"


def generator_prompt(question, question_date, ev):
    """ev = output of conditions.build_evidence."""
    parts = []
    if ev.get("full_context") is not None:
        parts.append("Conversation history:\n" + ev["full_context"])
    else:
        if ev["show_labels"]:
            parts.append(LABEL_LEGEND)
        mems = "\n\n".join(render_memory(m, ev["show_labels"]) for m in ev["evidence"]) or "(no memories)"
        parts.append("Memories:\n" + mems)
    if ev["temporal_instruction"]:
        parts.append(TEMPORAL_INSTRUCTION)
    parts.append(f"Current date: {question_date}\nQuestion: {question}\nAnswer concisely.")
    return [{"role": "system", "content": GEN_SYSTEM}, {"role": "user", "content": "\n\n".join(parts)}]


# ---------------- labeler call 1: intent ----------------
INTENT_PROMPT = """Classify the temporal intent of the user's question.
- current: asks for the value that holds now (at the question date)
- historical: asks for the value during a specific past period
- evolution: asks how something changed over time, or for several values over time

Question date: {t}
Question: {q}

Reply with JSON only: {{"intent": "current" | "historical" | "evolution"}}"""

# ---------------- labeler call 2: R/T for all candidates ----------------
RT_PROMPT = """You label memories for answering a question. The question was asked on {t}. Its intent is "{intent}".

For EACH memory give:
R (relevance): "required" = states a value of what is asked; "supportive" = same topic but no value; "irrelevant" = unrelated.
T (temporal role relative to the question and intent):
  "current-fit" = its value still holds at the question date (no later memory replaces it);
  "historical-fit" = its value held in the past period asked about and was later replaced;
  "out-of-period" = its value is not valid for the period asked;
  "time-irrelevant" = contains no time-varying value.

Question: {q}

Memories:
{mems}

Reply with JSON only: {{"labels": [{{"id": <int>, "R": "...", "T": "..."}}, ...]}} with one entry per memory id."""


def intent_messages(q, t):
    return [{"role": "user", "content": INTENT_PROMPT.format(q=q, t=t)}]


def rt_messages(q, t, intent, cands):
    mems = "\n".join(f"id={i} [{m['date']}] {m['text']}" for i, m in enumerate(cands))
    return [{"role": "user", "content": RT_PROMPT.format(q=q, t=t, intent=intent, mems=mems)}]
