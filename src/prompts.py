"""Prompts (DEV-tunable until the March freeze). Any change must be logged with a version bump.
v1 (2026-11-17, dev pilot): intent prompt clarifies that past tense alone is not 'historical'
(dev 6a1eabeb "What was my personal best time...?" was misclassified as historical).
v2 (2026-11-17, dev pilot): RT prompt makes T supersession-based (a value stays current until a LATER memory
replaces it; being dated before the question is not out-of-period), irrelevant -> time-irrelevant, one worked example
(dev 6a1eabeb: newest evidence was labelled out-of-period, old one historical-fit, so C selected nothing).
v3 (2026-11-17, dev pilot): the T vocabulary offered to the labeller depends on the intent (historical-fit only for
historical/evolution, current-fit only for current/evolution); the worked example matches the intent; the parser
rejects T values outside the intent's set (logged). (dev 6a1eabeb under v2: both evidence turns -> historical-fit.)
v4 (2026-11-17, dev pilot v3 analysis): candidates are listed to the labeller OLDEST -> NEWEST and the prompt says so
(dev v3: older evidence labelled current-fit in 4/12 current questions; historical questions 0/2)."""
PROMPT_VERSION = "v4"

ALLOWED_T = {
    "current": ("current-fit", "out-of-period", "time-irrelevant"),
    "historical": ("historical-fit", "out-of-period", "time-irrelevant"),
    "evolution": ("current-fit", "historical-fit", "out-of-period", "time-irrelevant"),
}
T_DEFS = {
    "current-fit": '"current-fit" = states the most recent value (no later memory replaces it).',
    "historical-fit": '"historical-fit" = states a value that was valid in the specific past period the question asks about.',
    "out-of-period": ('"out-of-period" = states a value that is NOT valid for the period the question asks about'
                      ' (for a question about now: an older value that a later memory replaced).'),
    "time-irrelevant": '"time-irrelevant" = states no value of the asked attribute (use this for all irrelevant memories).',
}
T_EXAMPLE = {
    "current": ('Example (question "What do I drink in the morning?"): [2023/01/10] "I drink tea every morning" -> required, '
                'out-of-period; [2023/08/05] "I switched to coffee" -> required, current-fit; [2023/05/01] "My cat is called '
                'Mochi" -> irrelevant, time-irrelevant.'),
    "historical": ('Example (question "What did I drink in the morning back in January?"): [2023/01/10] "I drink tea every '
                   'morning" -> required, historical-fit; [2023/08/05] "I switched to coffee" -> required, out-of-period; '
                   '[2023/05/01] "My cat is called Mochi" -> irrelevant, time-irrelevant.'),
    "evolution": ('Example (question "How has my morning drink changed?"): [2023/01/10] "I drink tea every morning" -> '
                  'required, historical-fit; [2023/08/05] "I switched to coffee" -> required, current-fit; [2023/05/01] '
                  '"My cat is called Mochi" -> irrelevant, time-irrelevant.'),
}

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


MC_INSTRUCTION = ("Above are the user's latest message and candidate responses. Choose the response that best fits "
                  "this user given the memories. Reply with the option letter only, e.g. (a).")


def generator_prompt(question, question_date, ev, options=None):
    """ev = output of conditions.build_evidence. options: list of strings for multiple-choice sets (PersonaMem)."""
    if options:
        msgs = generator_prompt(question, question_date, ev)
        body = msgs[1]["content"].rsplit("Current date:", 1)[0]
        msgs[1]["content"] = (body + f"Current position in the conversation: {question_date}\n"
                              f"User message: {question}\n\n" + "\n".join(options) + "\n\n" + MC_INSTRUCTION)
        return msgs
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
- current: asks for the value that holds now (at the question date). This includes questions phrased in the past
  tense about a running or latest state, e.g. "What was my personal best?" or "Where did I go on my most recent trip?".
- historical: asks for the value during a specific EARLIER period that has since been superseded. It needs an explicit
  cue such as a past date or period ("in January", "back in May"), or words like "previous", "before", "earlier",
  "first", "original", "at the start". Past tense alone is NOT enough.
- evolution: asks how something changed over time, compares earlier and later values, or asks for both
  (e.g. "How many did I have when I started, and how many now?", "Did I increase or decrease ...?")

Question date: {t}
Question: {q}

Reply with JSON only: {{"intent": "current" | "historical" | "evolution"}}"""

# ---------------- labeler call 2: R/T for all candidates ----------------
RT_PROMPT = """You label memories for answering a question. The question was asked on {t}. Its intent is "{intent}".

For EACH memory give:
R (relevance): "required" = states a value of what is asked; "supportive" = same topic but no value; "irrelevant" = unrelated.
T (temporal role). First find the memories that state a value of the asked attribute and compare THEIR DATES:
  A value stays valid from its memory's date until a LATER memory states a different value. All memories are dated
  before the question; that alone does NOT make them out-of-period.
  For this question use ONLY these T values:
{t_defs}
{example}

Question: {q}

Memories (listed from OLDEST to NEWEST; a memory further down is more recent):
{mems}

Reply with JSON only: {{"labels": [{{"id": <int>, "R": "...", "T": "..."}}, ...]}} with one entry per memory id."""


def intent_messages(q, t):
    return [{"role": "user", "content": INTENT_PROMPT.format(q=q, t=t)}]


def rt_messages(q, t, intent, cands):
    mems = "\n".join(f"id={i} [{m['date']}] {m['text']}" for i, m in enumerate(cands))
    t_defs = "\n".join("  " + T_DEFS[v] for v in ALLOWED_T[intent])
    return [{"role": "user", "content": RT_PROMPT.format(q=q, t=t, intent=intent, mems=mems,
                                                         t_defs=t_defs, example=T_EXAMPLE[intent])}]
