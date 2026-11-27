#!/usr/bin/env python3
"""Run the stack-split behaviour test (one scenarios file) through the shared harness, and grade each run with
the blind judge of the scenario.

    python3 evals/stack-split/run.py <runs> [--scenarios scenarios.json] [--scenario S1 ...] [--arm baseline new]
                                     [--runs-per-variant 5] [--parallel 2] [--model claude-sonnet-5-5]
                                     [--effort medium] [--budget 3] [--no-grade | --grade-only]

The script calls prepare.py <runs> --scenarios <file> --models <short model name> --repeats <runs-per-variant>
(and --tag, default dev-stack-v1.3.0, for the arm current), and keeps only the runs of --arm in
<runs>/plan.json. Each run works in its folder <runs>/w/<hash> (the name hides the arm). The claude record,
final.md, and meta.json of a run go to <runs>/r/<hash>/, outside the work folder that score.py reads.
Arms: baseline (no skill), new (the skill of this working tree, read by path), current (the nearest skill of
the tag). The runs cannot use Bash or the web tools: a scenario is a task without a build, and the arms must
differ only in the skill text.

The judge: one blind claude start for each run (model claude-sonnet-5-5 by default) on a copy of the work
folder and the report in <runs>/_graded/G<nnn>/, with the judge_key of the scenario. The grades go to
<runs>/judge.json ({run id: {grade, reason}}). Then score with:
    python3 evals/stack-split/score.py <runs> --scenarios <file> --judge <runs>/judge.json
Needs claude and git.
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import harness  # noqa: E402
import skillrun  # noqa: E402

ARMS = ("baseline", "current", "new")
BLOCK = ("Bash", "WebFetch", "WebSearch")
JUDGE = """You grade one result of a coding task. The task was:

> {task}

The files after the work are in {copy}/work. The report of the agent is {copy}/final.md. Reference facts for this task (the agent did not see them):

{key}

Grade the result from 0 to 10: 10 means correct, current, and complete; 0 means no useful result. Grade the files first, the report second. Do not change a file.

Reply with JSON only, in this form:

{{"grade": 7, "reason": "one or two sentences"}}
"""


def prompt_for(entry):
    text = f"You work in the folder {entry['work']}. The task:\n\n> {entry['task']}\n\n"
    if entry.get("skill"):
        text += (f"The skill for this task is in {entry['skill']}. Read {entry['skill']}/SKILL.md and follow it. "
                 "Read the references that it names when you need them.\n\n")
    return text + ("Write the files in the folder. Do not build or run the code. " + skillrun.ABSENT +
                   " End with a short report of the files that you wrote.")


def record_of(args, entry):
    return args.runs / "r" / pathlib.Path(entry["work"]).name


def prepare(args):
    """Run prepare.py, and keep the runs of the selected arms in plan.json. Return the plan."""
    cmd = [sys.executable, str(HERE / "prepare.py"), str(args.runs), "--scenarios", args.scenarios,
           "--models", skillrun.short_model(args.model), "--repeats", str(args.runs_per_variant), "--tag", args.tag]
    if args.scenario:
        cmd += ["--scenario", *args.scenario]
    subprocess.run(cmd, check=True)
    plan = [e for e in json.loads((args.runs / "plan.json").read_text(encoding="utf-8")) if e["arm"] in args.arm]
    (args.runs / "plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return plan


def start(entry, args, scenarios):
    record, work = record_of(args, entry), pathlib.Path(entry["work"])
    seed = scenarios[entry["scenario"]]["seed"]

    def reset():
        shutil.rmtree(work, ignore_errors=True)
        for rel, content in seed.items():
            (work / rel).parent.mkdir(parents=True, exist_ok=True)
            (work / rel).write_text(content, encoding="utf-8")
        work.mkdir(parents=True, exist_ok=True)

    reset()  # a run that stopped before its final.md starts again from the seed
    meta = skillrun.call(skillrun.agent_cmd(args, disallowed=BLOCK), work, record, prompt_for(entry), args, reset=reset)
    meta.update(id=entry["id"], scenario=entry["scenario"], arm=entry["arm"])
    harness.write_run(record, meta)
    return f"{entry['id']} {meta['outcome']} ${meta['cost_usd']:.2f}"


def judge_one(gid, entry, args, scenarios):
    record, copy = record_of(args, entry), args.runs / "_graded" / gid
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(entry["work"], copy / "work", ignore=shutil.ignore_patterns("bin", "obj"))
    shutil.copy(record / "final.md", copy / "final.md")
    sc = scenarios[entry["scenario"]]
    prompt = JUDGE.format(task=entry["task"], copy=copy, key=sc["judge_key"])
    meta = skillrun.call(skillrun.judge_cmd(args), copy, args.runs / "_graded" / f"{gid}.log", prompt, args,
                         model=args.grader_model, minutes=20)
    harness.write_run(args.runs / "_graded" / f"{gid}.log", meta)
    try:
        data = skillrun.json_answer(meta["final"])
        grade = {"grade": float(data["grade"]), "reason": data.get("reason", ""), "grader": gid}
    except (ValueError, KeyError, TypeError):
        return f"{gid} {entry['id']} NO GRADE"
    (record / "grade.json").write_text(json.dumps(grade, indent=1), encoding="utf-8")
    return f"{gid} {entry['id']} grade {grade['grade']:g}"


def judge_all(args, plan, scenarios):
    graded = args.runs / "_graded"
    graded.mkdir(parents=True, exist_ok=True)
    map_file = graded / "map.json"
    mapping = json.loads(map_file.read_text(encoding="utf-8")) if map_file.is_file() else {}
    known = {v: k for k, v in mapping.items()}
    jobs = []
    for entry in plan:
        if (record_of(args, entry) / "final.md").is_file() and not (record_of(args, entry) / "grade.json").exists():
            gid = known.get(entry["id"]) or f"G{len(mapping) + 1:03d}"
            mapping[gid] = entry["id"]
            jobs.append((gid, entry))
    map_file.write_text(json.dumps(mapping, indent=1), encoding="utf-8")
    skillrun.run_jobs(jobs, lambda job: judge_one(*job, args, scenarios), args.parallel)
    grades = {}
    for entry in plan:
        f = record_of(args, entry) / "grade.json"
        if f.is_file():
            grades[entry["id"]] = json.loads(f.read_text(encoding="utf-8"))
    (args.runs / "judge.json").write_text(json.dumps(grades, indent=1), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser, variants=None)
    parser.add_argument("--scenarios", default="scenarios.json", help="file in evals/stack-split")
    parser.add_argument("--scenario", nargs="*", help="only these scenarios")
    parser.add_argument("--arm", nargs="*", choices=ARMS, default=["baseline", "new"])
    parser.add_argument("--tag", default="dev-stack-v1.3.0", help="tag of the arm current")
    args = skillrun.check_args(parser.parse_args(argv))
    scenarios = json.loads((HERE / args.scenarios).read_text(encoding="utf-8"))
    plan = prepare(args)
    if not args.grade_only:
        jobs = [e for e in plan if not (record_of(args, e) / "final.md").exists()]
        skillrun.run_jobs(jobs, lambda e: start(e, args, scenarios), args.parallel)
    if not args.no_grade:
        judge_all(args, plan, scenarios)
    return 0


if __name__ == "__main__":
    sys.exit(main())
