#!/usr/bin/env python3
"""Run the dev-build evals (evals.json for build-skill, evals-agent.json for build-agent) through the shared
harness, and grade the judge assertions.

    python3 evals/dev-build/run.py <runs> [--set skill agent] [--eval NAME ...] [--variant baseline plugin]
                                   [--runs-per-variant 5] [--parallel 2] [--model claude-sonnet-5-5]
                                   [--effort medium] [--budget 3] [--max-turns 12] [--no-grade | --grade-only]

Each run gets <runs>/<eval>/<variant>/<n>/, the <out> of the request and the folder that score.py reads.
A case with a fixture gets a copy of it first: a fixture folder goes to <out>/<first part of the output>,
a fixture file to <out>/<output>. A case with "setup" then runs that script with <out> and "setup_args". The human of a case:
    available  the agent stops at its first question; one turn
    absent     nobody can answer; one turn
    simulated  a conversation with the answer sheet of the case (humans/), see evals/skillrun.py
Variants: baseline (no plugin) and plugin (plugins/dev-build with --plugin-dir and the Skill tool).

Then score the check assertions with:
    python3 evals/dev-build/score.py <runs>                     (writes <runs>/scores.json)
    python3 evals/dev-build/score.py <runs> evals-agent.json    (writes <runs>/scores-agent.json)
The judge assertions are in <run>/grade.json and <runs>/grades.json. Needs claude.
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import skillgrade  # noqa: E402
import skillrun  # noqa: E402

SETS = {"skill": "evals.json", "agent": "evals-agent.json", "audit": "evals-audit.json", "release": "evals-release.json"}
PLUGINS = ["dev-build"]


def load(sets):
    return [ev for s in sets for ev in json.loads((HERE / SETS[s]).read_text(encoding="utf-8"))["evals"]]


def prepare(ev, run):
    """An empty run folder with the copy of the fixture of the case."""
    if run.exists():
        shutil.rmtree(run)
    run.mkdir(parents=True)
    if ev.get("fixture"):
        src = HERE / ev["fixture"]
        if src.is_dir():
            shutil.copytree(src, run / ev["output"].split("/")[0])
        else:
            (run / ev["output"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, run / ev["output"])
    if ev.get("setup"):  # a script that builds the start state in the run folder, for example a git repository
        subprocess.run(["bash", str(HERE / ev["setup"]), str(run), *ev.get("setup_args", [])], check=True,
                       capture_output=True, text=True)


def prompt_for(ev, run):
    text = ev["request"].replace("<out>", str(run))
    if ev.get("human") == "available":
        return text + "\n\n" + skillrun.AVAILABLE
    if ev.get("human") == "simulated":
        return text + "\n\n" + skillrun.CONVERSATION
    return text if "Nobody can answer" in text else text + "\n\n" + skillrun.ABSENT


def start(job, args):
    run, ev, variant = job
    prepare(ev, run)
    dirs = skillrun.plugin_dirs(PLUGINS) if variant == "plugin" else []
    labels = {"eval": ev["name"], "variant": variant}
    if ev.get("human") == "simulated":
        sheet = (HERE / ev["sheet"]).read_text(encoding="utf-8")
        return skillrun.conversation(run, run, prompt_for(ev, run), ev["request"].replace("<out>", str(run)), sheet,
                                     args, dirs, labels, max_turns=args.max_turns, reset=lambda: prepare(ev, run))
    return skillrun.single(run, run, prompt_for(ev, run), args, dirs, labels, reset=lambda: prepare(ev, run))


def grader_prompt(ev, copy):
    human = {"available": " (The human was available for questions.)", "absent": " (Nobody could answer questions.)",
             "simulated": " (A simulated human answered from an answer sheet.)"}.get(ev.get("human"), "")
    extra = ""
    if ev.get("sheet"):
        extra = (f"The answer sheet of the simulated human is {HERE / ev['sheet']}. The agent did not see it. "
                 "It holds the hidden facts that the human gave only when a question touched them.")
    if ev.get("fixture"):
        extra += f"\nThe start state of the files of the request is in {HERE / ev['fixture']}."
    return skillgrade.generic_prompt(ev, copy, ev["request"].replace("<out>", str(copy)) + human, ev.get("output"), extra)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser)
    parser.add_argument("--set", nargs="*", choices=list(SETS), default=list(SETS))
    parser.add_argument("--eval", nargs="*")
    parser.add_argument("--max-turns", type=int, default=12, help="most agent turns of a simulated conversation")
    args = skillrun.check_args(parser.parse_args(argv))
    cases = [ev for ev in load(args.set) if not args.eval or ev["name"] in args.eval]
    items = [(args.runs / ev["name"] / variant / str(n), ev, variant) for ev in cases for variant in args.variant
             for n in range(1, args.runs_per_variant + 1)]
    if not args.grade_only:
        skillrun.run_jobs([job for job in items if not (job[0] / "final.md").exists()], lambda job: start(job, args),
                          args.parallel)
    if not args.no_grade:
        skillgrade.grade_all(args, [(run, ev) for run, ev, _ in items], grader_prompt)
        skillgrade.summary(args, [(run, ev) for run, ev, _ in items])
    return 0


if __name__ == "__main__":
    sys.exit(main())
