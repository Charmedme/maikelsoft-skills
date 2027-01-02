#!/usr/bin/env python3
"""Power and minimal detectable effect (MDE) of the ICM test, from the baseline of variant A.

    python3 evals/icm/mde.py --baseline <baseline.json> [--k 5] [--alpha 0.025] [--sims 2000] [--seed 3]

baseline.json: {"<prompt>": {"mean": <A mean score>, "sd": <SD of the A run scores>}, ...} (from the A-only
screening runs). For each effect delta (percentage points), the simulation draws k run scores for each
prompt and variant from a beta distribution with the mean and SD of A (B: mean + delta_i, delta_i normal
around delta with SD delta / 2, clipped to 0.01-0.99; SD at least 0.05), and applies the paired t-test of
H1 over the prompts (two-sided, alpha 0.025: the Holm level of the first of 2 co-primary tests) and the
support rule of the plan (CI above 0 and estimate at least +5 pp). The MDE is the smallest delta with 80 %
power of the t-test.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import random
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stats  # noqa: E402


def draw(rng, mean, sd):
    mean = min(0.99, max(0.01, mean))
    var = min(sd * sd, mean * (1 - mean) * 0.95)
    nu = mean * (1 - mean) / var - 1
    return rng.betavariate(mean * nu, (1 - mean) * nu)


def power(baseline, delta, k=5, alpha=0.025, sims=2000, seed=3, sesoi=0.05):
    """(power of the t-test, power of the support rule) at effect delta (a fraction, 0.05 = 5 pp)."""
    rng = random.Random(seed)
    hit_t = hit_rule = 0
    for _ in range(sims):
        diffs = []
        for b in baseline.values():
            sd = max(b["sd"], 0.05)
            di = rng.gauss(delta, abs(delta) / 2) if delta else 0.0
            a = [draw(rng, b["mean"], sd) for _ in range(k)]
            t = [draw(rng, b["mean"] + di, sd) for _ in range(k)]
            diffs.append(statistics.mean(t) - statistics.mean(a))
        res = stats.paired_t(diffs, alpha)
        if res["p"] is not None and res["p"] <= alpha:
            hit_t += 1
            if res["ci"][0] > 0 and res["mean"] >= sesoi:
                hit_rule += 1
    return hit_t / sims, hit_rule / sims


def mde(baseline, k=5, alpha=0.025, sims=2000, seed=3, grid=range(1, 31)):
    table = {}
    found = None
    for pp in grid:
        pt, pr = power(baseline, pp / 100, k, alpha, sims, seed)
        table[pp] = {"t_test": pt, "support_rule": pr}
        if found is None and pt >= 0.8:
            found = pp
    return found, table


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--baseline", required=True, type=pathlib.Path)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--alpha", type=float, default=0.025)
    parser.add_argument("--sims", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=3)
    args = parser.parse_args(argv)
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    found, table = mde(baseline, args.k, args.alpha, args.sims, args.seed)
    false_pos = power(baseline, 0.0, args.k, args.alpha, args.sims, args.seed)[0]
    print(json.dumps({"prompts": len(baseline), "k": args.k, "alpha": args.alpha, "mde_pp": found,
                      "false_positive_at_0": false_pos, "power": table}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
