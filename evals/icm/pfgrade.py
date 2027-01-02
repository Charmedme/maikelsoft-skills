#!/usr/bin/env python3
"""Blind grading of the judge assertions of the product-flow v2 runs (refine) for the ICM test.

    python3 evals/icm/pfgrade.py <pooled runs> --evals <frozen copy>/evals/product-flow/v2/evals.json
                                 [--eval NAME ...] [--parallel 3] [--grader-model claude-sonnet-5-5]

The runner of product-flow v2 has no grader script. This one uses evals/skillgrade.py (blind copy G<nnn>,
one isolated claude start for each run, JSON answer in <run>/grade.json). The judge assertions get the ids
J1, J2, ... in their order (skillrun.judges). The grader reads transcript.md (the messages of the agent and
of the human), final.md, and the files of repo/.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import skillgrade  # noqa: E402
import skillrun  # noqa: E402

PROMPT = """You grade one test run of an AI agent. A human asked the agent:

> {request}

The human answered the questions of the agent in later messages. Read these files:

- {copy}/transcript.md: the messages of the human and of the agent, in order.
- {copy}/final.md: the last message of the agent.
- {copy}/repo/: the repository after the run (git log and git diff show what the agent changed).

Score each assertion below with yes or no. Give one line of evidence for each: a quote of at most 15 words, a file, or the output of a command that you ran. Do not change a file. Grade the run as it is: a step that the files and the messages do not show did not happen.

Assertions:

{assertions}

Reply with JSON only, in this form:

{{"results": [{{"id": "J1", "pass": true, "evidence": "..."}}]}}
"""


def prompt_for(ev, copy):
    return PROMPT.format(request=" ".join(ev["request"].split()), copy=copy,
                         assertions=skillgrade.assertion_lines(ev))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser, variants=None)
    parser.add_argument("--evals", required=True, type=pathlib.Path)
    parser.add_argument("--eval", nargs="*")
    args = skillrun.check_args(parser.parse_args(argv))
    evals = [e for e in json.loads(args.evals.read_text(encoding="utf-8"))["evals"] if not args.eval or e["name"] in args.eval]
    items = [(run, ev) for ev in evals for run in sorted((args.runs / ev["name"]).glob("*/*"))
             if (run / "final.md").is_file()]
    skillgrade.grade_all(args, items, prompt_for)
    skillgrade.summary(args, items)
    return 0


if __name__ == "__main__":
    sys.exit(main())
