# R/T adjudication log

Differences between the author's gold labels and the agent's independent labels (decision 15), or between the two human annotators, and how each was settled. The author decides.

## Round 1 — dev questions 1–5 (100 rows), 2026-12-05
- Questions: 031748ae (evolution), 08e075c7 (current), 10e09553 (historical), 184da446 (current), 18bc8abd (current).
- Rule checks (`annotations/check_rt_labels.py`): 0 issues.
- Author vs agent: T identical on 100/100; every `required` row identical; R differs on 19 rows.
- All 19 differences have one pattern: a turn on the same topic or activity that states no value of the asked attribute (BBQ rubs and sides for a BBQ-sauce question, other smartwatches and fitness apps for a Fitbit question, lures and trip plans for a bass-count question, team workload for an engineers-led question). Author: `supportive`; agent: `irrelevant`.
- Cause: the guideline said "same attribute or entity", the frozen labeller prompt says "same topic but no value".
- **Settled (decision 16):** the author's reading stands; the guideline becomes v0.3 with the prompt's wording. The author's 100 labels are kept unchanged as gold. The agent's labels (`dev_rt_agent_labels.csv`) are kept as the original comparison record; the agent uses v0.3 for the remaining questions.
