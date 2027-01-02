#!/usr/bin/env python3
"""The steps after the runs of the ICM full run: pool, blind grading, scoring, leak probes, and the report.

    python3 evals/icm/postrun.py --study docs/work/icm/full/study-full.json --plan docs/work/icm/full/plan-full.json
                                 [--step pool|grade|score|probe|report|all] [--dry-run]

Each step that starts claude (grading, probes) goes through capped.py cmd with the pinned claude and the
cap of the plan, so the cap and the version pin reach the graders too. --dry-run prints the commands only.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import shlex
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
FOLDER = {"dev-docs": "plugin", "dev-stack": "skill", "product-flow": "skill"}


def capped(plan, command):
    return [sys.executable, str(HERE / "capped.py"), "cmd", "--area", plan["area"], "--cap", str(plan["cap_usd"]),
            "--claude-version", plan["claude_version"], "--claude-bin", plan["claude_bin"], "--"] + command


def roots_of(plan, skill):
    """{variant: runs root} of a skill from the jobs of the plan."""
    return {j["variant"]: j["runs"] for j in plan["jobs"] if j.get("skill") == skill}


def commands(study, plan, step):
    out = []
    frozen = sorted({j["root"] for j in plan["jobs"]})
    for skill, conf in study["skills"].items():
        kind, pooled, a_root = conf["kind"], conf["pooled"], conf["cases_from"]
        roots = roots_of(plan, skill)
        if step in ("pool", "all"):
            cmd = [sys.executable, str(HERE / "pool.py"), "--out", pooled, "--key", conf["key"]]
            for v, r in sorted(roots.items()):
                cmd += ["--root", f"{v}={r}", "--neutral", f"{r}={pooled}"]
            for f in frozen:
                cmd += ["--neutral", f"{f}=/opt/skills"]
            out.append(cmd)
            first = sorted(roots.values())[0]
            if kind == "dev-docs" and pathlib.Path(first, "_inputs").is_dir():
                out.append(["cp", "-r", f"{first}/_inputs", f"{pooled}/_inputs"])
        n = max(j["n"] for j in plan["jobs"] if j.get("skill") == skill) * len(roots)
        if step in ("grade", "all"):
            if kind == "dev-docs":
                out.append(capped(plan, [sys.executable, f"{a_root}/evals/dev-docs/run.py", pooled, "--eval", *conf["cases"],
                                         "--variant", "plugin", "--runs-per-variant", str(n), "--grade-only", "--parallel", "4"]))
            elif kind == "product-flow":
                out.append(capped(plan, [sys.executable, str(HERE / "pfgrade.py"), pooled, "--evals",
                                         f"{a_root}/evals/product-flow/v2/evals.json", "--eval", *conf["cases"], "--parallel", "4"]))
            else:
                out.append(capped(plan, [sys.executable, f"{a_root}/evals/dev-stack/grade.py", pooled, pooled + "-graded",
                                         "--eval", *conf["cases"], "--parallel", "4", "--model", plan["model"]]))
        if step in ("score", "all"):
            if kind == "dev-docs":
                inputs = [x for name in ("gron", "haal-centraal-brp") if pathlib.Path(pooled, "_inputs", name).is_dir()
                          for x in ("--input", f"{name}={pooled}/_inputs/{name}")]
                out.append([sys.executable, f"{a_root}/evals/dev-docs/score.py", pooled, *inputs])
            elif kind == "product-flow":
                out.append(["sh", "-c", f"{shlex.quote(sys.executable)} {shlex.quote(a_root + '/evals/product-flow/v2/score.py')} "
                                        f"{shlex.quote(pooled)} --format json > {shlex.quote(pooled + '/scores-pf.json')}"])
            else:
                out.append([sys.executable, f"{a_root}/evals/dev-stack/score.py", pooled])
        if step in ("probe", "all"):
            probe = pathlib.Path(plan["area"]) / "probe" / skill
            for mode in ("aa", "planted", "real"):
                out.append(capped(plan, [sys.executable, str(HERE / "leakprobe.py"), "--pooled", pooled, "--key", conf["key"],
                                         "--out", str(probe), "--mode", mode, "--per-variant", "25"]))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", required=True, type=pathlib.Path)
    parser.add_argument("--plan", required=True, type=pathlib.Path)
    parser.add_argument("--step", default="all", choices=("pool", "grade", "score", "probe", "all"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    study = json.loads(args.study.read_text(encoding="utf-8"))
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    status = 0
    for cmd in commands(study, plan, args.step):
        print("$", shlex.join(cmd), flush=True)
        if not args.dry_run:
            code = subprocess.run(cmd).returncode
            if code:
                print(f"exit {code}", flush=True)
                status = status or code
    return status


if __name__ == "__main__":
    sys.exit(main())
