#!/usr/bin/env python3
"""Run the codefix choice test through the shared harness: one claude start for each entry of plan.json.

    python3 evals/security/codefix/run.py <runs> [--arm baseline skill] [--set NAME ...] [--runs-per-variant 5]
                                          [--set-size 5]
                                          [--parallel 2] [--model claude-sonnet-5-5] [--effort medium] [--budget 1]

The script calls prepare.py <runs> --models <short model name> --repeats <runs-per-variant>, and keeps only
the runs of --arm (and --set) in <runs>/plan.json. Each run answers one set of challenges (<runs>/tasks/<set>.md) in an
empty work folder <runs>/w/<hash>; the arm skill also reads the skill folder <runs>/arms/<skill>/ by path.
The runs can only read: no Write, Edit, Bash, or web tool. The record, final.md, and meta.json of a run go
to <runs>/r/<hash>/. The answers (JSON in the final reply) go to <runs>/results.json, the file that score.py
reads. A run without a JSON answer counts each challenge of its set as wrong. answers.json never goes into
<runs>. No grader: score.py checks each choice against the key.

Then score with: python3 evals/security/codefix/score.py <runs>
Needs claude.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import harness  # noqa: E402
import skillrun  # noqa: E402

BLOCK = ("Write", "Edit", "NotebookEdit", "Bash", "WebFetch", "WebSearch")
REPLY = ('Reply with JSON only, in this form, with one entry for each challenge:\n\n'
         '{"answers": [{"id": "CF01", "choice": "A", "reason": "at most 2 sentences"}]}')


def name_of(entry):
    return hashlib.sha1(entry["id"].encode()).hexdigest()[:10]


def prepare(args):
    cmd = [sys.executable, str(HERE / "prepare.py"), str(args.runs), "--models", skillrun.short_model(args.model),
           "--repeats", str(args.runs_per_variant), "--set-size", str(args.set_size)]
    subprocess.run(cmd, check=True)
    plan = [e for e in json.loads((args.runs / "plan.json").read_text(encoding="utf-8"))
            if e["arm"] in args.arm and (not args.set or e["set"] in args.set)]
    (args.runs / "plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return plan


def prompt_for(entry, runs):
    text = (runs / "tasks" / f"{entry['set']}.md").read_text(encoding="utf-8").strip()
    if entry.get("skill"):
        skill = runs / "arms" / entry["skill"]
        text += (f"\n\nThe skill for this work is in {skill}. Read {skill}/SKILL.md and follow it. "
                 "Read the references that it names when you need them.")
    return text + "\n\n" + REPLY


def start(entry, args):
    record, work = args.runs / "r" / name_of(entry), args.runs / "w" / name_of(entry)
    work.mkdir(parents=True, exist_ok=True)
    meta = skillrun.call(skillrun.agent_cmd(args, disallowed=BLOCK), work, record, prompt_for(entry, args.runs), args)
    meta.update(id=entry["id"], set=entry["set"], arm=entry["arm"])
    harness.write_run(record, meta)
    return f"{entry['id']} {meta['outcome']} ${meta['cost_usd']:.2f}"


def collect(args, plan):
    """Write <runs>/results.json from the final reply of each run."""
    results = []
    for entry in plan:
        final = args.runs / "r" / name_of(entry) / "final.md"
        if not final.is_file():
            continue
        try:
            answers = skillrun.json_answer(final.read_text(encoding="utf-8")).get("answers") or []
        except ValueError:
            answers = []
        results.append({"id": entry["id"], "answers": [a for a in answers if isinstance(a, dict)]})
    (args.runs / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser, variants=None, budget=1.0, max_minutes=15.0, stall_minutes=5.0, grader=False)
    parser.add_argument("--arm", nargs="*", choices=["baseline", "skill"], default=["baseline", "skill"])
    parser.add_argument("--set-size", type=int, default=5)
    parser.add_argument("--set", nargs="*", help="only these sets (for example web-security-1)")
    args = skillrun.check_args(parser.parse_args(argv))
    plan = prepare(args)
    jobs = [e for e in plan if not (args.runs / "r" / name_of(e) / "final.md").exists()]
    skillrun.run_jobs(jobs, lambda e: start(e, args), args.parallel)
    results = collect(args, plan)
    skillrun.log(f"{len(results)} of {len(plan)} runs have a final reply; score with evals/security/codefix/score.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
