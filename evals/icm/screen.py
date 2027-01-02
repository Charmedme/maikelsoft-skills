#!/usr/bin/env python3
"""A-only screening of the ICM test: the mean A score of each candidate, the selection rule, and the baseline
for mde.py.

    python3 evals/icm/screen.py --study <study.json> --candidates evals/icm/cases/candidates.json
                                [--low 0.3] [--high 0.9] [--keep 5] [--json out.json] [--baseline baseline.json]

The study file has the skills in the form of ab_report.py (one variant "a"). The rule is the one of
docs/work/icm/selection-rule.md: a candidate is kept when its mean A score is from low to high; for each
skill the first keep kept candidates in the order of candidates.json go into the full run.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ab_report  # noqa: E402


def select(means, candidates, low=0.3, high=0.9, keep=5):
    """{skill: [names]} of the kept candidates, in the order of candidates.json."""
    out = {}
    for skill, items in candidates.items():
        ordered = [c["name"] for c in sorted(items, key=lambda c: c["order"])]
        out[skill] = [n for n in ordered if n in means.get(skill, {}) and low <= means[skill][n]["mean"] <= high][:keep]
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", required=True, type=pathlib.Path)
    parser.add_argument("--candidates", required=True, type=pathlib.Path)
    parser.add_argument("--low", type=float, default=0.3)
    parser.add_argument("--high", type=float, default=0.9)
    parser.add_argument("--keep", type=int, default=5)
    parser.add_argument("--json", type=pathlib.Path)
    parser.add_argument("--baseline", type=pathlib.Path, help="write the baseline of the kept prompts for mde.py")
    args = parser.parse_args(argv)
    study = json.loads(args.study.read_text(encoding="utf-8"))
    candidates = json.loads(args.candidates.read_text(encoding="utf-8"))
    means, faults = {}, []
    for skill, conf in study["skills"].items():
        rows = ab_report.collect(skill, conf)
        faults += [f"{r['prompt']} {r['run']}: {f}" for r in rows for f in r["faults"]]
        for case in sorted({r["case"] for r in rows}):
            scores = [r["score"] for r in rows if r["case"] == case]
            means.setdefault(skill, {})[case] = {"mean": statistics.mean(scores), "sd": statistics.stdev(scores) if len(scores) > 1 else 0.0,
                                                 "runs": len(scores), "scores": scores,
                                                 "cost_usd": statistics.mean(r["cost_usd"] for r in rows if r["case"] == case)}
    kept = select(means, candidates, args.low, args.high, args.keep)
    for skill, cases in means.items():
        for case, v in cases.items():
            mark = "KEEP" if case in kept.get(skill, []) else ("in band" if args.low <= v["mean"] <= args.high else "-")
            print(f"{skill:11} {case:30} mean {v['mean']:.3f} sd {v['sd']:.3f} runs {v['runs']} cost {v['cost_usd']:.2f} {mark}")
    print("faults:", faults or "none")
    print("kept:", json.dumps(kept))
    if args.json:
        args.json.write_text(json.dumps({"means": means, "kept": kept, "faults": faults}, indent=1), encoding="utf-8")
    if args.baseline:
        args.baseline.write_text(json.dumps({f"{s}/{c}": {"mean": means[s][c]["mean"], "sd": means[s][c]["sd"]}
                                             for s, cs in kept.items() for c in cs}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
