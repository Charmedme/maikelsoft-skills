"""Blind grading of the judge assertions of the skill eval sets, for the runners on evals/skillrun.py.

For each run folder <runs>/<case>/<variant>/<n> that has a final.md and no grade.json, the grader step
copies the run (without meta.json, grade.json, input/, and build folders) to <runs>/_graded/G<nnn>/, so that
the folder name does not show the variant, and replaces the run path in transcript.md, tools.md, and
final.md with the path of the copy. One isolated claude start (evals/harness.py, the grader model and
effort) grades each copy. The JSON answer goes to <run>/grade.json; the record of the grader goes to
<runs>/_graded/G<nnn>.log/. <runs>/_graded/map.json maps G<nnn> to the run. summary() collects each
grade.json in <runs>/grades.json and prints the passes for each case and variant.

Standard library only. Python 3.12 or later.
"""
import json
import pathlib
import random
import re
import shutil
import sys
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import skillrun  # noqa: E402

IGNORE = shutil.ignore_patterns("meta.json", "grade.json", "node_modules", "bin", "obj", "TestResults", "input")
BLIND_FILES = ("transcript.md", "tools.md", "final.md")
# A line that shows a skill call or a plugin file tells the grader the variant. The blind copy drops it.
VARIANT_LINE = re.compile(r"\bSkill\b|SKILL\.md|/_?plugins/|--plugin-dir")

PROMPT = """You grade one test run of an AI agent. The agent got this request:

> {request}

Read these files:

- {copy}/transcript.md: the messages of the human and of the agent.
- {copy}/tools.md: the tool calls of the agent (file reads and writes, commands).
- {copy}/final.md: the last reply of the agent.
- The other files in {copy}: the files of the run.{output}
{extra}
Score each assertion below with yes or no. Give one line of evidence for each: a quote of at most 15 words, a file, or the output of a command that you ran. Do not change a file. Grade the run as it is: a step that the files and the tool calls do not show did not happen.

Assertions:

{assertions}

Reply with JSON only, in this form:

{{"results": [{{"id": "J1", "pass": true, "evidence": "..."}}]}}
"""


def assertion_lines(ev):
    return "\n".join(f"- {aid}: {text}" for aid, text in skillrun.judges(ev))


def generic_prompt(ev, copy, request, output=None, extra=""):
    """The grader prompt for a single-turn or a conversation run of dev-docs or dev-build."""
    out = f" The output of the request is {copy}/{output}." if output else ""
    return PROMPT.format(request=" ".join(request.split()), copy=copy, output=out,
                         extra=("\n" + extra.strip() + "\n") if extra.strip() else "", assertions=assertion_lines(ev))


def blind_copy(run, copy):
    """Copy run to copy, without the files that show the variant, and with the run path replaced."""
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(run, copy, ignore=IGNORE, symlinks=True)
    for name in BLIND_FILES:
        f = copy / name
        if f.is_file():
            text = f.read_text(encoding="utf-8", errors="replace").replace(str(run), str(copy))
            if name != "final.md":
                text = "\n".join(line for line in text.splitlines() if not VARIANT_LINE.search(line)) + "\n"
            f.write_text(text, encoding="utf-8")


def grade_one(gid, run, ev, args, prompt_for, disallowed):
    graded = args.runs / "_graded"
    copy, record = graded / gid, graded / f"{gid}.log"
    rel = run.relative_to(args.runs)
    blind_copy(run, copy)
    meta = skillrun.call(skillrun.judge_cmd(args, disallowed), copy, record, prompt_for(ev, copy), args,
                         model=args.grader_model, minutes=30)
    harness.write_run(record, meta)
    try:
        data = skillrun.json_answer(meta["final"])
    except ValueError:
        return f"{gid} {rel} NO GRADE ({meta['outcome']})"
    data.update(grader=gid, grader_model=meta["model"], grader_effort=args.grader_effort,
                grader_cost_usd=meta["cost_usd"])
    (run / "grade.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    return f"{gid} {rel} graded ${meta['cost_usd']:.2f}"


def grade_all(args, items, prompt_for, disallowed=skillrun.READ_ONLY):
    """Grade each (run, ev) of items that has a final.md, judge assertions, and no grade.json.

    prompt_for(ev, copy) gives the prompt of the grader for the blind copy of the run."""
    graded = args.runs / "_graded"
    graded.mkdir(parents=True, exist_ok=True)
    map_file = graded / "map.json"
    mapping = json.loads(map_file.read_text(encoding="utf-8")) if map_file.is_file() else {}
    known = {v: k for k, v in mapping.items()}
    todo = [(run, ev) for run, ev in items if (run / "final.md").is_file() and not (run / "grade.json").exists()
            and skillrun.judges(ev)]
    random.Random(len(mapping)).shuffle(todo)
    jobs = []
    for run, ev in todo:
        rel = str(run.relative_to(args.runs))
        gid = known.get(rel)
        if gid is None:
            gid = f"G{len(mapping) + 1:03d}"
            mapping[gid] = rel
        jobs.append((gid, run, ev))
    map_file.write_text(json.dumps(mapping, indent=1), encoding="utf-8")
    skillrun.run_jobs(jobs, lambda job: grade_one(*job, args, prompt_for, disallowed), args.parallel)


def summary(args, items):
    """Write <runs>/grades.json ({run: {assertion: pass}}) and print the judge passes for each case and variant.
    An assertion without a result counts as a fail."""
    grades, total, per = {}, defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for run, ev in items:
        f = run / "grade.json"
        if not f.is_file():
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        got = {str(r.get("id")): r.get("pass") is True for r in data.get("results") or [] if isinstance(r, dict)}
        case, variant = run.relative_to(args.runs).parts[:2]
        grades[str(run.relative_to(args.runs))] = {aid: got.get(aid, False) for aid, _ in skillrun.judges(ev)}
        for aid, _ in skillrun.judges(ev):
            for key, table in (((case, variant), total), ((case, aid, variant), per)):
                table[key][0] += got.get(aid, False)
                table[key][1] += 1
    (args.runs / "grades.json").write_text(json.dumps(grades, indent=1), encoding="utf-8")
    if not grades:
        return
    variants = sorted({k[1] for k in total})
    skillrun.log("| Case | " + " | ".join(variants) + " |\n|---" * 1 + "|---" * len(variants) + "|")
    for case in sorted({k[0] for k in total}):
        cells = [f"{total[(case, v)][0]}/{total[(case, v)][1]}" if (case, v) in total else "-" for v in variants]
        skillrun.log(f"| {case} | " + " | ".join(cells) + " |")
    skillrun.log("")
    for (case, aid, variant), (p, t) in sorted(per.items()):
        skillrun.log(f"{case} {aid} {variant}: {p}/{t}")
