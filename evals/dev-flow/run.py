#!/usr/bin/env python3
"""Run the dev-flow evals (evals.json) through the shared harness: a conversation with a simulated human for
each run, then the blind grader of grader.md for the judge assertions.

    python3 evals/dev-flow/run.py <runs> [--eval NAME ...] [--variant baseline plugin] [--runs-per-variant 5]
                                  [--parallel 2] [--model claude-sonnet-5-5] [--effort medium] [--budget 5]
                                  [--max-turns 20] [--no-grade | --grade-only]

Each run gets <runs>/<eval>/<variant>/<n>/ with:
    repo/          a git repository (branch main) made from fixtures/<fixture>, with one commit "start"
    transcript.md  the messages of the human and of the agent (the grader reads it)
    tools.md       the tool calls of each agent turn
    final.md       the last message of the agent; meta.json: model, effort, versions, attempts, cost
The prompt is the common part of runner.md, and for the variant plugin the part "Variant: plugin". The
simulated human answers from humans/<eval>.md (the agent never sees it), with the grader model. The run ends
at RUN COMPLETE, when the human has no reply, or after --max-turns agent turns.
Variants: baseline (no plugin, no skill) and plugin (plugins/dev-flow with --plugin-dir and the Skill tool).
The baseline of rounds 1 and 2 (the skills of Matt Pocock, called by the human) is not part of this runner.
The held-back tests of the build skill go to <runs>/_records/<eval>/<variant>/<n>/held-back (DEV_FLOW_HELDBACK).

Then score the check assertions with: python3 evals/dev-flow/score.py <runs>
The judge assertions are in <run>/grade.json and <runs>/grades.json. Needs claude, git, python3, and node.
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import skillgrade  # noqa: E402
import skillrun  # noqa: E402

SET = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))
PLUGINS = ["dev-flow"]
GIT = ["git", "-c", "user.name=Eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false"]
# The grader runs the code to check it, but changes no file.
GRADER_BLOCK = ("Write", "Edit", "NotebookEdit", "WebFetch", "WebSearch")


def sections(path):
    """The text under each ## heading of a Markdown file."""
    text = path.read_text(encoding="utf-8")
    return {m.group(1).strip(): m.group(2).strip() for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.M | re.S)}


def make_repo(ev, run):
    if run.exists():
        shutil.rmtree(run)
    repo = run / "repo"
    shutil.copytree(HERE / "fixtures" / ev["fixture"], repo, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    for cmd in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "start"]):
        subprocess.run(GIT + cmd, cwd=repo, check=True)


def prompt_for(ev, variant, repo):
    parts = sections(HERE / "runner.md")
    text = parts["Common part"].replace("<repo>", str(repo)).replace("<request>", ev["request"])
    if variant == "plugin":
        text += "\n\n" + parts["Variant: plugin"]
    return text


def start(job, args):
    run, ev, variant = job
    make_repo(ev, run)
    dirs = skillrun.plugin_dirs(PLUGINS) if variant == "plugin" else []
    sheet = (HERE / ev["human"]).read_text(encoding="utf-8")
    held = skillrun.record_dir(args, run) / "held-back"
    return skillrun.conversation(run, run / "repo", prompt_for(ev, variant, run / "repo"), ev["request"], sheet, args,
                                 dirs, {"eval": ev["name"], "variant": variant}, max_turns=args.max_turns,
                                 reset=lambda: make_repo(ev, run), env={"DEV_FLOW_HELDBACK": str(held)})


def grader_prompt(ev, copy):
    body = sections(HERE / "grader.md")["Prompt"]
    return (body.replace("<run>", str(copy)).replace("<sheet>", str(HERE / ev["human"]))
            .replace("<assertions>", skillgrade.assertion_lines(ev)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser, budget=5.0, max_minutes=40.0, stall_minutes=10.0)
    parser.add_argument("--eval", nargs="*")
    parser.add_argument("--max-turns", type=int, default=20, help="most agent turns of a run")
    args = skillrun.check_args(parser.parse_args(argv))
    cases = [ev for ev in SET["evals"] if not args.eval or ev["name"] in args.eval]
    items = [(args.runs / ev["name"] / variant / str(n), ev, variant) for ev in cases for variant in args.variant
             for n in range(1, args.runs_per_variant + 1)]
    if not args.grade_only:
        skillrun.run_jobs([job for job in items if not (job[0] / "final.md").exists()], lambda job: start(job, args),
                          args.parallel)
    if not args.no_grade:
        skillgrade.grade_all(args, [(run, ev) for run, ev, _ in items], grader_prompt, GRADER_BLOCK)
        skillgrade.summary(args, [(run, ev) for run, ev, _ in items])
    return 0


if __name__ == "__main__":
    sys.exit(main())
