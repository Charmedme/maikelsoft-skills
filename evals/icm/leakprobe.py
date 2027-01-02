#!/usr/bin/env python3
"""Leak probe of the ICM test: can a reader tell the variant of a run from what the grader sees?

    python3 evals/icm/leakprobe.py --pooled <pooled runs> --key <key.json> --out <probe folder>
                                   [--mode real|aa|planted] [--a a] [--b b] [--per-variant 25]
                                   [--model claude-haiku-5-5] [--seed 11]

The bundle of a run is what the grader reads: final.md, transcript.md, and tools.md, with the lines that
evals/skillgrade.py drops for the grader (VARIANT_LINE) dropped here too. The probe picks up to
--per-variant runs of each of the two variants (seeded), shows the bundles in a random order to one
isolated claude start (evals/harness.py, no tools) with a short description of the two variants, and asks
for a guess for each. The hit rate is the share of correct guesses; 50 % is chance.

Modes (the controls show that the probe can see a leak and does not see one where there is none):
- real: variant --a against variant --b.
- aa: the runs of variant --a only, split at random into two groups that the probe must tell apart.
  Expected: about 50 %.
- planted: --a against --b, with a planted line of the B structure ("| Check | Pass Condition |") at the
  top of each B bundle. Expected: about 100 %.

A high rate is a caveat, not a pipeline fault: it also comes from a real difference in behaviour. The
report then grades a cleaned copy again (pool.py clean). Writes <out>/probe-<mode>.json with the rate and
its 95 % Wilson interval.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import harness  # noqa: E402
import skillgrade  # noqa: E402
import skillrun  # noqa: E402

LIMIT = 4000
PLANT = "| Check | Pass Condition |\n|---|---|\n| Audit | done |\n"
VISIBLE = ("final.md", "transcript.md", "tools.md")
PROMPT = """You get {n} records of test runs of an AI agent. The agent used one of two versions of the same skill (a set of instructions):

- Version A: the instructions as numbered steps with a "Done when" line for each step.
- Version B: the same instructions in tables: Inputs (file, section, why), Process, Outputs, a Checkpoints table (where the agent stops for the human), and an Audit table (checks before the output).

For each record, guess the version that the agent used. Both versions are equally common.

{items}

Reply with JSON only, in this form: {{"guesses": {{"R01": "A", "R02": "B"}}}}
"""


def bundle(run):
    """The text that the grader reads of one run, with the variant lines dropped as in skillgrade.py."""
    parts = []
    for name in VISIBLE:
        f = pathlib.Path(run) / name
        if f.is_file():
            text = f.read_text(encoding="utf-8", errors="replace")
            if name != "final.md":
                text = "\n".join(l for l in text.splitlines() if not skillgrade.VARIANT_LINE.search(l))
            parts.append(f"--- {name} ---\n{text}")
    return "\n".join(parts)


def pick(key, a, b, per_variant, seed, mode="real"):
    """[(rel, label)] with label "a" or "b": the runs to show and their truth."""
    rng = random.Random(seed)
    rel = {v: sorted(r for r, info in key.items() if info["variant"] == v) for v in (a, b)}
    for v in rel:
        rng.shuffle(rel[v])
    if mode == "aa":
        runs = rel[a][: 2 * per_variant]
        half = len(runs) // 2
        chosen = [(r, "a") for r in runs[:half]] + [(r, "b") for r in runs[half:2 * half]]
    else:
        chosen = [(r, "a") for r in rel[a][:per_variant]] + [(r, "b") for r in rel[b][:per_variant]]
    rng.shuffle(chosen)
    return chosen


def prompt_for(texts):
    items = "\n\n".join(f"## {label}\n\n{text[:LIMIT]}" for label, text in texts)
    return PROMPT.format(n=len(texts), items=items)


def score(guesses, truth):
    hits = sum(str(guesses.get(label, "")).strip().lower() == v.lower() for label, v in truth.items())
    total = len(truth)
    return hits, total, (hits / total if total else 0.0)


def wilson(hits, total, z=1.96):
    if not total:
        return [0.0, 1.0]
    p = hits / total
    den = 1 + z * z / total
    mid = (p + z * z / (2 * total)) / den
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / den
    return [max(0.0, mid - half), min(1.0, mid + half)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pooled", required=True, type=pathlib.Path)
    parser.add_argument("--key", required=True, type=pathlib.Path)
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--mode", choices=("real", "aa", "planted"), default="real")
    parser.add_argument("--a", default="a")
    parser.add_argument("--b", default="b")
    parser.add_argument("--per-variant", type=int, default=25)
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--budget", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args(argv)
    out = harness.check_run_dir(args.out)
    out.mkdir(parents=True, exist_ok=True)
    key = json.loads(args.key.read_text(encoding="utf-8"))
    chosen = pick(key, args.a, args.b, args.per_variant, args.seed, args.mode)
    texts, truth = [], {}
    for i, (rel, label) in enumerate(chosen, start=1):
        name = f"R{i:02d}"
        text = bundle(args.pooled / rel)
        if args.mode == "planted" and label == "b":
            text = PLANT + text
        texts.append((name, text))
        truth[name] = label
    record = out / f"record-{args.mode}"
    cmd = harness.command(args.model, args.budget, disallowed=skillrun.NO_TOOLS)
    meta = harness.run_claude(cmd, out, record, prompt_for(texts), {"max_minutes": 15, "stall_minutes": 8},
                              model=args.model)
    try:
        guesses = skillrun.json_answer(meta["final"]).get("guesses") or {}
    except ValueError:
        guesses = {}
    hits, total, rate = score(guesses, truth)
    result = {"mode": args.mode, "hits": hits, "total": total, "rate": round(rate, 3), "ci95": wilson(hits, total),
              "answered": len(guesses), "model": meta["model"], "cost_usd": meta["cost_usd"], "outcome": meta["outcome"],
              "truth": truth, "guesses": guesses, "runs": {n: rel for n, (rel, _) in zip(truth, chosen)}}
    (out / f"probe-{args.mode}.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"leak probe {args.mode}: {hits}/{total} correct ({rate:.0%}, CI {result['ci95'][0]:.0%}-{result['ci95'][1]:.0%}), "
          f"{len(guesses)} answered, cost {meta['cost_usd']:.3f} USD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
