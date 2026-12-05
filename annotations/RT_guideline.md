# R/T Annotation Guideline — v0.3 (approved by the author; v0.2 on 2026-12-01, v0.3 on 2026-12-05)

> Status: **approved** (decisions 14 and 16 in `PROJECT.md`).
>
> **Change in v0.3 (2026-12-05, decision 16):** `supportive` means *same topic or activity, no value*, the wording of the frozen labeller prompt ("same topic but no value"). Found while comparing the first 100 author labels with the agent's independent labels: all 19 differences were same-topic turns. The 100 rows already labelled follow v0.3; no relabelling is needed. Drafted by the agent; approved by the author before any gold label was written. Gold labels are produced by humans only.
>
> **Changes from v0.1 (2026-12-01), all approved:**
> 1. The annotator sees **all 20 candidates of a question at once, oldest to newest**. v0.1 said "label every candidate independently", which contradicts the definition of T: "superseded by a later turn" can only be judged by comparing turns.
> 2. The intent is **given** (the author-verified `intent_gold` from `old_value_sheet.csv`). It is not re-labelled here. v0.1 wrongly said every KU question is `current`; dev has 12 current, 2 historical and 1 evolution.
> 3. **The T values allowed depend on the intent**, as in the frozen labeller (prompts v4, `ALLOWED_T`). Gold and predicted labels then share one label space, which keeps oracle D comparable with C.
> 4. Added the evolution rules, the cumulative-count case and the conflict flag column.

## Unit and inputs
One **question** at a time. The annotator sees:
- the question `q`, its date `t`, and its intent (given, not labelled);
- the 20 retrieved candidates, each a single user turn with its session date and turn index, **sorted oldest to newest**.

The annotator does **not** see the retrieval rank, the model's predicted labels, the dataset's evidence flags or the gold answer. Each candidate gets one R and one T.

## Intent (given)

| Intent | Meaning | Cue examples |
|---|---|---|
| `current` | The value that holds at `t` | "now", "currently", "so far", "my latest"; past tense about a running or latest state ("What was my personal best?") |
| `historical` | The value during an earlier period that a later turn superseded | "in January", "previous", "before", "first", "earlier" |
| `evolution` | How the value changed, or both the earlier and the later value | "when I started … and now?", "did it go up or down?" |

If you think the given intent is wrong, still label with the given intent and write it in `notes`. Do not change it here.

## Step 1 — Relevance R (independent of time)

| Label | Definition |
|---|---|
| `required` | States, or directly implies, a value of the attribute asked about. The answer cannot be justified without some `required` turn. |
| `supportive` | On the **same topic or activity** as the question but states no value of the asked attribute: context, a plan, a reason, a related item. Same wording as the labeller prompt ("same topic but no value"). |
| `irrelevant` | A different topic or activity altogether. |

- A turn that states an **older** value is still `required`. R ignores time; T handles time.
- A hypothetical or planned value ("I might switch to coffee") is `supportive`.
- **Same topic, no value → `supportive`.** For "What brand of BBQ sauce am I obsessed with?", turns about BBQ rubs, brisket or side dishes are `supportive`; a turn about a cat or a museum is `irrelevant`. A turn that only asks for the value ("how many engineers do I lead?") is `supportive`.
- The same value repeated in several turns: every turn that states it is `required`.

## Step 2 — Temporal role T

First find the `required` turns and order them by date. A value stays valid from its turn's date until a later turn states a different value. Being dated before `t` does not by itself make a turn out of period.

Allowed T per intent (the same sets the labeller uses):

| Intent | Allowed T |
|---|---|
| `current` | `current-fit`, `out-of-period`, `time-irrelevant` |
| `historical` | `historical-fit`, `out-of-period`, `time-irrelevant` |
| `evolution` | `current-fit`, `historical-fit`, `out-of-period`, `time-irrelevant` |

| Label | Definition |
|---|---|
| `current-fit` | Its value is the latest one: no later turn (before `t`) replaces it. |
| `historical-fit` | Its value held during the past period the question asks about (historical), or is an earlier value in the change being asked about (evolution). |
| `out-of-period` | Its value is not valid for the period asked: an older, replaced value under `current`, or a value from another period under `historical`. |
| `time-irrelevant` | States no time-varying value of the attribute. **Every `irrelevant` turn gets `time-irrelevant`**; so do most `supportive` turns. |

T depends on the question: the same tea memory is `out-of-period` for "What do I drink now?" and `historical-fit` for "What did I drink in January?" (Figure 3 of the proposal).

**Evolution.** Every stated value is part of the change, so the latest value is `current-fit`, earlier values are `historical-fit`, and `out-of-period` is used only for a value outside the span asked about.

## Edge cases
1. **Same-day updates.** The later time, then the later turn index, wins.
2. **Implicit update.** If a newer turn implies a change without naming the old value ("since I quit my old job…"), the older value becomes `out-of-period` for `current`.
3. **Cumulative counts** ("I've read 120 pages" → later "I'm at page 250"). The newer total replaces the older one, so the older total is `out-of-period` for `current`. A turn that reports only an increment ("I read 30 more pages today") is `required`; its T follows the same rule as the total it belongs to, and write `increment` in `notes`.
4. **Partial update.** A turn that changes only part of a composite value ("I added a second cat") is `required` and `current-fit`. The earlier full value stays `required`; it is `current-fit` only if it is still needed to compute the answer, otherwise `out-of-period`.
5. **Unresolved conflict.** If both values could hold at `t` (no clear supersession), label both with the fitting T for the latest period, and set `conflict = 1`. Conflicts are outside the main scope.
6. **Unsure.** Pick the best label and write `unsure: <reason>` in `notes`. These are discussed at adjudication.

## Procedure
1. Open `annotations/annotate_rt.html` in a browser and load the sheet (`dev_candidates_for_annotation.csv`, or `dev_candidates_annotator2.csv` for the second annotator).
2. Fill in your annotator name. Label every candidate of a question, then move on. Progress is saved in the browser automatically.
3. Export the CSV and save it over the sheet you loaded. Then commit it.

## Agreement
A second annotator labels a fixed 30% sample of the **questions**, with all 20 candidates of each (T can only be judged against the other candidates). `annotations/prep_rt_sheets.py` draws it per intent with seed 20261116: 4 current and 1 historical question, 100 candidates, in `dev_candidates_annotator2.csv`. The second annotator never sees the first annotator's labels. `annotations/rt_agreement.py` reports raw agreement and Cohen's κ separately for R and T. Disagreements are settled by discussion and logged in `annotations/adjudication_log.md`. The main sheet keeps annotator 1's labels unless adjudication changes them.

## Files
- `annotations/dev_candidates_for_annotation.csv`: 300 rows (15 × 20) with empty `R_gold`, `T_gold`, `annotator`, `conflict`, `notes`.
- `annotations/dev_candidates_annotator2.csv`: the 30% sample, same columns, empty.
- The agent never fills the `*_gold` columns.
