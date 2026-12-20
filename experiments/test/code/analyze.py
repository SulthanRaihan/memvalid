"""H1-H3 tables from judged runs, as fixed in experiments/test/protocol.md.

  python experiments/test/code/analyze.py ku_dev_env_qwen3-8b-v4 --labels ku_dev_env_v4      # dev (not a hypothesis test)
  python experiments/test/code/analyze.py <probe run> --labels <label dir>                   # probe: ids end in _hist
  python experiments/test/code/analyze.py <PersonaMem run> --labels <label dir>              # uses mc_scores.jsonl

Reads data/runs/<run>/*.jsonl and data/judged/<run>/. Seed 0 is the primary result. Writes nothing; prints Markdown.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.stats import mcnemar_exact, paired_bootstrap_ci, tango_ci  # noqa: E402

MARGIN = 0.10  # H2, decisions 20 and 24 (Tango CI decides): fixed before any test output
ALPHA = 0.05
ORDER = ["B1", "B2", "B3", "B5", "B6", "C", "D", "C-pad", "C-noIntent", "NR"]
LABELLED = {"B5": "pred", "B6": "pred", "C": "pred", "C-pad": "pred", "NR": "pred", "C-noIntent": "current"}


def read_jsonl(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def key(x):
    return x["condition"], x["seed"], x["question_id"]


def index(rows, what):
    out = {key(x): x for x in rows}
    if len(out) != len(rows):
        sys.exit(f"Duplicate {what} entries.")
    return out


def expected_ids(kind, run):
    """Every condition and seed must contain exactly the planned questions."""
    if kind == "probe":
        with (ROOT / "annotations/historical_probe_sheet.csv").open(encoding="utf-8-sig", newline="") as f:
            return {r["question_id"] + "_hist" for r in csv.DictReader(f) if r["probe_question"].strip()}
    if kind == "personamem":
        ids = json.loads((ROOT / "data/processed/personamem_subset.json").read_text(encoding="utf-8"))["ids"]
        return {"pm_" + q for v in ids.values() for q in v}
    split = json.loads((ROOT / "data/processed/ku_split.json").read_text(encoding="utf-8"))
    return set(split["test_v2" if "test_v2" in run else "dev"])


def load(run):
    files = sorted((ROOT / "data/runs" / run).glob("*.jsonl"))
    runs = index([x for f in files for x in read_jsonl(f)], "answer")
    ids = {k[2] for k in runs}
    kind = "probe" if any(q.endswith("_hist") for q in ids) else "personamem" if any(q.startswith("pm_") for q in ids) else "ku"
    name = "mc_scores.jsonl" if kind == "personamem" else "judged_j1.jsonl"
    judged = index(read_jsonl(ROOT / "data/judged" / run / name), "verdict")
    if set(runs) != set(judged):
        sys.exit(f"Answers and verdicts do not match: {len(runs)} answers, {len(judged)} verdicts.")
    want = expected_ids(kind, run)
    for c, s in sorted({k[:2] for k in runs}):
        have = {k[2] for k in runs if k[:2] == (c, s)}
        if have != want:
            sys.exit(f"{c} seed {s}: {len(have)} questions, {len(want)} planned; missing {sorted(want - have)[:5]}")
    return kind, runs, judged


def column(judged, cond, field, seed=0, only=None):
    return {q: v[field] for (c, s, q), v in judged.items() if c == cond and s == seed and field in v and (only is None or q in only)}


def compare(a, b):
    """Paired comparison a - b on the same questions."""
    if set(a) != set(b) or not a:
        sys.exit("Paired comparison needs the same questions in both conditions.")
    m, ci = mcnemar_exact(a, b), paired_bootstrap_ci(a, b)
    return {"n": len(a), "a": sum(a.values()), "b": sum(b.values()), "a_only": m["a_only"], "b_only": m["b_only"], "diff": ci["mean_diff"],
            "ci": (ci["ci_low"], ci["ci_high"]), "tango": tango_ci(m["a_only"], m["b_only"], len(a)), "p": m["p"]}


def pp(x):
    return f"{100 * x:+.1f}"


def comparison_table(title, judged, field, only, base="C"):
    conds = [c for c in ORDER if c != base and (c, 0) in {k[:2] for k in judged}]
    print(f"\n### {title}: {base} vs each condition (seed 0)\n")
    print(f"| {base} vs | n | {base} | other | {base} only | other only | difference (pp) | 95% CI bootstrap | 95% CI Tango | McNemar p |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    out = {}
    for c in conds:
        r = out[c] = compare(column(judged, base, field, only=only), column(judged, c, field, only=only))
        print(f"| {c}{' (primary)' if c == 'B5' else ''} | {r['n']} | {r['a']} | {r['b']} | {r['a_only']} | {r['b_only']} | {pp(r['diff'])} | "
              f"[{pp(r['ci'][0])}, {pp(r['ci'][1])}] | [{pp(r['tango'][0])}, {pp(r['tango'][1])}] | {r['p']:.4f} |")
    return out


def verdict(ok):
    return "**DEMONSTRATED**" if ok else "**NOT DEMONSTRATED** (this is not evidence of no effect or of the opposite)"


def h1(stale, correct, other):
    s, c = stale[other], correct[other]
    checks = [(f"stale-rate CI below 0 (upper end {pp(s['ci'][1])})", s["ci"][1] < 0),
              (f"McNemar p < {ALPHA} (p = {s['p']:.4f})", s["p"] < ALPHA),
              (f"correct answers of C not lower ({c['a']} vs {c['b']} of {c['n']})", c["a"] >= c["b"])]
    print(f"\n**H1, C vs {other}:** {verdict(all(ok for _, ok in checks))}")
    for text, ok in checks:
        print(f"- [{'x' if ok else ' '}] {text}")


def h2(correct):
    r = correct["B5"]
    print(f"\n**H2, C not worse than B5 (margin {100 * MARGIN:.0f} pp):** {verdict(r['tango'][0] > -MARGIN)}")
    print(f"- decision: lower end of the Tango 95% CI {pp(r['tango'][0])} pp, must be above {-100 * MARGIN:.1f} (one-sided 2.5% test at the margin)")
    print(f"- sensitivity only: lower end of the bootstrap CI {pp(r['ci'][0])} pp; this does not change the verdict")


def label_cost(label_dir, mode, qids):
    """Mean labelling tokens and seconds per question, from the label cache."""
    p = c = t = 0
    for q in qids:
        calls = json.loads((label_dir / f"{q}__{mode}.json").read_text(encoding="utf-8"))["trace"]["calls"]
        p += sum(x["prompt_tokens"] for x in calls)
        c += sum(x["completion_tokens"] for x in calls)
        t += sum(x["latency_s"] for x in calls)
    return p / len(qids), c / len(qids), t / len(qids)


def h3(runs, label_dir):
    print("\n### H3: cost per question (seed 0, means; descriptive)\n")
    print("Savings below are generator tokens only. 'input in total' adds the labelling calls (0 if --labels is not given).\n")
    print("| condition | generator input | generator output | generator s | labelling input | labelling output | labelling s | input in total |")
    print("|---|---|---|---|---|---|---|---|")
    tok = {}
    for c in [c for c in ORDER if (c, 0) in {k[:2] for k in runs}]:
        rows = {q: x for (cc, s, q), x in runs.items() if cc == c and s == 0}
        tok[c] = {q: x["gen_prompt_tokens"] for q, x in rows.items()}
        g = [sum(x[f] for x in rows.values()) / len(rows) for f in ("gen_prompt_tokens", "gen_completion_tokens", "gen_latency_s")]
        lab = label_cost(label_dir, LABELLED[c], rows) if label_dir and c in LABELLED else (0, 0, 0)
        print(f"| {c} | {g[0]:.0f} | {g[1]:.0f} | {g[2]:.1f} | {lab[0]:.0f} | {lab[1]:.0f} | {lab[2]:.1f} | {g[0] + lab[0]:.0f} |")
    print()
    for c in ("B3", "B5", "B6"):
        if c in tok and "C" in tok:
            r = paired_bootstrap_ci(tok["C"], tok[c])
            base = sum(tok[c].values()) / len(tok[c])
            print(f"- C - {c}: {r['mean_diff']:+.0f} generator input tokens per question ({100 * r['mean_diff'] / base:+.0f}%), "
                  f"95% CI [{r['ci_low']:+.0f}, {r['ci_high']:+.0f}]")


def retention(run, runs, conds):
    f = ROOT / "data/runs" / run / "evidence_mids.json"  # written by colab/kaggle_checks.py after
    if not f.exists():
        return
    ev = json.loads(f.read_text(encoding="utf-8"))
    print("\n### Evidence retention (seed 0): the dataset's evidence turns that reach the generator\n")
    print("| condition | turns kept | questions with every turn | questions with none |\n|---|---|---|---|")
    for c in conds:
        kept = {q: len(set(ev[q]) & set(x["evidence_mids"])) for (cc, s, q), x in runs.items() if cc == c and s == 0}
        print(f"| {c} | {sum(kept.values())}/{sum(len(ev[q]) for q in kept)} | {sum(kept[q] == len(ev[q]) for q in kept)}/{len(kept)} | {sum(k == 0 for k in kept.values())} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--labels", help="directory under data/labels, for the labelling cost")
    a = ap.parse_args()
    kind, runs, judged = load(a.run)
    with (ROOT / "annotations/old_value_sheet.csv").open(encoding="utf-8-sig", newline="") as f:
        intent = {r["question_id"]: r["intent_gold"].strip() for r in csv.DictReader(f)}
    ids = {k[2] for k in runs}
    conds = [c for c in ORDER if (c, 0) in {k[:2] for k in runs}]
    seeds = sorted({k[1] for k in runs})
    confirmatory = kind != "ku" or "test_v2" in a.run
    print(f"# {a.run}\n\n{len(ids)} questions, conditions {', '.join(conds)}, seeds {seeds}.")
    if not confirmatory:
        print("\n**DEV data: checks the script only. The prompts were tuned on these questions, so the verdicts below are not results.**")

    wrong = {"ku": "stale", "probe": "wrong_period"}.get(kind)
    print("\n### Counts per seed (correct" + (f" / {wrong}" if wrong else " / unreadable") + ")\n")
    print("| condition | " + " | ".join(f"seed {s}" for s in seeds) + " |\n|---|" + "---|" * len(seeds))
    for c in conds:
        cells = []
        for s in seeds:
            v = [x for (cc, ss, _), x in judged.items() if cc == c and ss == s]
            bad = sum(x.get(wrong, 0) for x in v) if wrong else sum(x["status"] == "unreadable" for x in v)
            cells.append(f"{sum(x['correct'] for x in v)}/{len(v)} / {bad}" if v else "-")
        print(f"| {c} | " + " | ".join(cells) + " |")

    if kind == "ku":
        groups = {g: {q for q in ids if intent[q] == g} for g in ("current", "historical", "evolution")}
        print("\n### Correct by question type (seed 0; historical and evolution are descriptive)\n")
        print("| condition | " + " | ".join(groups) + " |\n|---|---|---|---|")
        for c in conds:
            print(f"| {c} | " + " | ".join(f"{sum(column(judged, c, 'correct', only=g).values())}/{len(g)}" for g in groups.values()) + " |")
        stale = comparison_table("Stale answers, current questions with an outdated value", judged, "stale", groups["current"])
        correct = comparison_table("Correct answers, current questions", judged, "correct", groups["current"])
        for other in ("B5", "B6"):
            if other in stale:
                h1(stale, correct, other)
    else:
        correct = comparison_table("Correct answers", judged, "correct", None)
        if kind == "probe":
            comparison_table("Wrong-period answers", judged, "wrong_period", None)
            h2(correct)
        else:
            for c in conds:
                v = [x for (cc, s, _), x in judged.items() if cc == c and s == 0 and x["status"] != "unreadable"]
                print(f"- {c}: {sum(x['correct'] for x in v)}/{len(v)} correct among readable replies")
    retention(a.run, runs, conds)
    h3(runs, ROOT / "data/labels" / a.labels if a.labels else None)


if __name__ == "__main__":
    main()
