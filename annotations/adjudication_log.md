# R/T adjudication log

Differences between the author's gold labels and the agent's independent labels (decision 15), or between the two human annotators, and how each was settled. The author decides.

## Round 1 — dev questions 1–5 (100 rows), 2026-12-05
- Questions: 031748ae (evolution), 08e075c7 (current), 10e09553 (historical), 184da446 (current), 18bc8abd (current).
- Rule checks (`annotations/check_rt_labels.py`): 0 issues.
- Author vs agent: T identical on 100/100; every `required` row identical; R differs on 19 rows.
- All 19 differences have one pattern: a turn on the same topic or activity that states no value of the asked attribute (BBQ rubs and sides for a BBQ-sauce question, other smartwatches and fitness apps for a Fitbit question, lures and trip plans for a bass-count question, team workload for an engineers-led question). Author: `supportive`; agent: `irrelevant`.
- Cause: the guideline said "same attribute or entity", the frozen labeller prompt says "same topic but no value".
- **Settled (decision 16):** the author's reading stands; the guideline becomes v0.3 with the prompt's wording. The author's 100 labels are kept unchanged as gold. The agent's labels (`dev_rt_agent_labels.csv`) are kept as the original comparison record; the agent uses v0.3 for the remaining questions.

## Round 2 — dev questions 6–15 (200 rows), 2026-12-05
- Questions: 4b24c848, 4d6b87c8, 59524333, 6a1eabeb, 7e974930, 945e3d21, affe2881, ba61f0b9, e66b632c, ed4ddc30. The author exported all 300 rows; questions 1–5 are unchanged.
- The agent labelled questions 6–15 with v0.3 from the blank sheet before opening the author's labels.
- Rule checks: 0 issues on 300 rows.
- Author vs agent on questions 6–15: T identical on 199/200; R differs on 41 rows.
- **1 value difference.** 7e974930 `answer_c9f5693c_1#2` (a list of market earnings that includes "Downtown Farmers Market, $220" and "$350"). Author `supportive/time-irrelevant`, agent `required/out-of-period` (older values, replaced by $420). With the author's label, oracle D for a `current` question keeps this turn as a filler memory, so D's context contains the two stale amounts.
- **40 scope differences**, all author `irrelevant`, agent `supportive`: turns in the wider domain of the question (other clothes shopping for an H&M-tops question; other TV shows; triathlon workouts for a gym-time question; marathon training for a 5K-PB question; birding trips for a local-park species count; company gender-diversity programmes for a Rachel's-team question; a yoga research project; milk stock and the chicken coop for an egg-count question). In round 1 the author labelled the same kind of turn `supportive` (BBQ rubs and brisket for a BBQ-sauce question).
- Effect: R ranks supportive above irrelevant, and C/D keep supportive time-irrelevant turns as filler up to 5 memories. The required turns are identical, so the value D sees first does not change; only the filler slots and the R agreement figure do.
- **Open, author decides:** (1) the 7e974930 row; (2) whether the domain-level turns are `supportive` (as in round 1) or `irrelevant` (as in round 2).
- **Settled (decision 17):** (1) the 7e974930 row is now `required/out-of-period` in the gold sheet (applied by the agent on the author's explicit instruction). (2) Option 2: the author re-checks the 40 domain-level rows against v0.3 and its brisket example, with questions 1–5 as the reference; the guideline stays v0.3. Rule given by the author: `supportive` = same domain or activity, gives context for the question, need not name the same entity or value; `irrelevant` = no useful context, only shared words or a distant link. The author fills `final_R` in `annotations/round2_review.csv`; the agent then copies those values into the gold sheet (T stays `time-irrelevant`).
- **Re-check done (2026-12-05):** the author filled `final_R` for the 40 rows (`annotations/round2_review.csv`). 39 changed to `supportive`; 1 kept `irrelevant` (ed4ddc30 `answer_babbaccb_1#8`, milk stock). The agent copied the values into the gold sheet; T unchanged. Rule checks: 0 issues. Gold vs agent now: T 300/300, R 280/300 (19 are round-1 rows where the agent's pre-v0.3 labels are kept as the record, plus the milk row).
- Note for the thesis: in the re-check the author saw the agent's label next to each row, so these 40 rows are adjudicated labels, not blind ones. The author's blind export is kept unchanged in `annotations/dev_candidates_blind_pass.csv` (differs from the gold sheet on 40 rows: the 39 changed in the re-check and the 7e974930 row), so κ and C-vs-D can also be reported on blind labels.

## Second annotator (100 rows, 5 questions), received 2026-12-20
- Annotator: Nathan. Sheet: `annotations/dev_candidates_annotator2.csv` (100/100 rows; message texts identical to the blank sample). Figures: `python annotations/rt_agreement.py`.
- **Provenance, as reported by the author on 2026-12-20:** Nathan labelled alone, without AI. Before that, on about 2026-12-08, the blank Excel sheet had been given to an AI assistant, which commented on a few messages (Q4 messages 16 and 19, Q5 message 5) and filled in no label. Nathan may have read those comments.
- Agreement with the author's **blind** labels (decision 18): R 97/100, κ 0.910; T 100/100, κ 1.000; T on the 10 rows required by either annotator 10/10. The tool sets `time-irrelevant` for every non-required row, so only those 10 rows test T.
- Agreement with the **adjudicated** gold, for reference: R 76/100, κ 0.519; T 100/100.
- The 3 R differences from the blind labels are all running turns, supportive vs irrelevant: 6a1eabeb `answer_a25d4a91_2#4` (author irrelevant, Nathan supportive); e66b632c `answer_ac0140ce_2#6` and `answer_ac0140ce_2#4` (author supportive, Nathan irrelevant).
- **Why it matters:** Nathan reads "same topic" as narrowly as the author did before round 2. The round 2 re-check, which the agent recommended and which showed the agent's labels, moved the gold away from both humans' blind reading. The choice was to keep the round 2 gold or revisit it before oracle D is run.
- **Settled (decision 19, 2026-12-20):** the 39 rows go back to the author's blind `irrelevant`; the 7e974930 correction stays. The gold now differs from `dev_candidates_blind_pass.csv` on that row only. `round2_review.csv` is kept as the record of the withdrawn re-check. The "adjudicated" figure above (R κ 0.519) refers to the gold before this decision.
- Limitation to report: the author labelled same-domain turns `supportive` in questions 1–5 and mostly `irrelevant` in questions 6–15. This affects filler memories in oracle D and R agreement, not the `required` rows.
