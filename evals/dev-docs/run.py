#!/usr/bin/env python3
"""Run the dev-docs evals (evals.json) through the shared harness, and grade the judge assertions.

    python3 evals/dev-docs/run.py <runs> [--eval NAME ...] [--variant baseline plugin] [--runs-per-variant 5]
                                  [--parallel 2] [--model claude-sonnet-5-5] [--effort medium] [--budget 3]
                                  [--no-grade | --grade-only]

Each run gets <runs>/<eval>/<variant>/<n>/: the working folder of the run and the folder that score.py reads.
The inputs of a case (<gron>, <haal-centraal-brp>, <fixtures>) are copied to <run>/input/<name>, so that a
run can change its copy only. The pinned clones of the external inputs are in <runs>/_inputs/. The setup
of a case (a copy of a fixture to <run>/...) runs before the run. The prompt is the prompt of the case, the
line "Save the result as <run>/<output>." for an output file without a folder, and the human line of
the method: "available" stops at the first question, all other cases tell that nobody can answer.

Variants: baseline (no plugin) and plugin (plugins/dev-docs with --plugin-dir and the Skill tool; the agent
selects the skill from the descriptions, as in the earlier rounds).

Then score the check assertions with:
    python3 evals/dev-docs/score.py <runs> --input gron=<runs>/_inputs/gron \
        --input haal-centraal-brp=<runs>/_inputs/haal-centraal-brp
The judge assertions are in <run>/grade.json and <runs>/grades.json. Needs claude and git.
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import skillgrade  # noqa: E402
import skillrun  # noqa: E402

SET = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))
PLUGINS = ["dev-docs"]
# Prepare rule of the input gron for eval 1 (evals.json, inputs.gron.prepare).
STRIP = {"readme-from-code": {"gron": ["README.mkd", "ADVANCED.mkd", "docs"]}}
_LOCK = threading.Lock()
# name -> unchanged input folder (the clones in <runs>/_inputs and the fixtures), set by main.
PRISTINE = {}


def clone_inputs(runs, needed=None):
    """The pinned clone of each external input (of needed, or all) in <runs>/_inputs/<name>, and the fixtures folder."""
    paths = {"fixtures": HERE / "fixtures"}
    with _LOCK:
        for name, spec in SET["inputs"].items():
            if not spec.get("repo") or (needed is not None and name not in needed):
                continue
            target = runs / "_inputs" / name
            if not (target / ".git").is_dir():
                shutil.rmtree(target, ignore_errors=True)
                target.mkdir(parents=True)
                for cmd in (["git", "init", "-q"], ["git", "remote", "add", "origin", spec["repo"]],
                            ["git", "fetch", "-q", "--depth", "1", "origin", spec["commit"]],
                            ["git", "checkout", "-q", "FETCH_HEAD"]):
                    subprocess.run(cmd, cwd=target, check=True)
            paths[name] = target
    return paths


NAMES = list(dict.fromkeys(["fixtures", *SET["inputs"]]))


def names_in(ev):
    text = " ".join(str(ev.get(k) or "") for k in ("prompt", "source", "setup"))
    return [n for n in NAMES if f"<{n}>" in text]


def fill(text, run):
    text = text.replace("<run>", str(run))
    for name in NAMES:
        text = text.replace(f"<{name}>", str(run / "input" / name))
    return text


def prepare(ev, run, pristine):
    """Make the run folder: a copy of each input, the strip rule of eval 1, and the setup of the case."""
    for child in run.iterdir() if run.exists() else []:
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    run.mkdir(parents=True, exist_ok=True)
    for name in names_in(ev):
        shutil.copytree(pristine[name], run / "input" / name, ignore=shutil.ignore_patterns(".git"))
        for rel in STRIP.get(ev["name"], {}).get(name, []):
            target = run / "input" / name / rel
            shutil.rmtree(target) if target.is_dir() else target.unlink(missing_ok=True)
    m = re.match(r"Copy (\S+) to (\S+) before the run", ev.get("setup") or "")
    if m:
        src, dst = pathlib.Path(fill(m.group(1), run)), pathlib.Path(fill(m.group(2), run))
        shutil.copytree(src, dst) if src.is_dir() else shutil.copy(src, dst)


def prompt_for(ev, run):
    text = fill(ev["prompt"], run)
    out = ev.get("output")
    if out and "/" not in out and "*" not in out:
        text += f"\n\nSave the result as {run}/{out}."
    if ev.get("human") == "available":
        text += "\n\n" + skillrun.AVAILABLE
    elif "Nobody can answer" not in text:
        text += "\n\n" + skillrun.ABSENT
    return text


def start(job, args, pristine):
    run, ev, variant = job
    prepare(ev, run, pristine)
    dirs = skillrun.plugin_dirs(PLUGINS) if variant == "plugin" else []
    return skillrun.single(run, run, prompt_for(ev, run), args, dirs, labels={"eval": ev["name"], "variant": variant},
                           reset=lambda: prepare(ev, run, pristine))


def grader_prompt(ev, copy):
    sources = ", ".join(f"<{n}> is {p}" for n, p in PRISTINE.items() if n in names_in(ev))
    extra = (f"The inputs of the request are unchanged in these folders: {sources}. In the request, "
             f"<name> stood for a copy of them in the run.") if sources else ""
    request = ev["prompt"] + (" (The human was available for questions.)" if ev.get("human") == "available"
                              else " (Nobody could answer questions.)")
    out = ev.get("output") if ev.get("output") and "*" not in ev["output"] else None
    return skillgrade.generic_prompt(ev, copy, request, out, extra)



def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser)
    parser.add_argument("--eval", nargs="*")
    args = skillrun.check_args(parser.parse_args(argv))
    cases = [ev for ev in SET["evals"] if not args.eval or ev["name"] in args.eval]
    PRISTINE.update(clone_inputs(args.runs, {n for ev in cases for n in names_in(ev)}))
    items = [(args.runs / ev["name"] / variant / str(n), ev, variant) for ev in cases for variant in args.variant
             for n in range(1, args.runs_per_variant + 1)]
    if not args.grade_only:
        jobs = [job for job in items if not (job[0] / "final.md").exists()]
        skillrun.run_jobs(jobs, lambda job: start(job, args, PRISTINE), args.parallel)
    if not args.no_grade:
        skillgrade.grade_all(args, [(run, ev) for run, ev, _ in items], grader_prompt)
        skillgrade.summary(args, [(run, ev) for run, ev, _ in items])
    return 0


if __name__ == "__main__":
    sys.exit(main())
