#!/usr/bin/env python3
"""Grade the 'judge' assertions of an evals.json with blind grader runs, for the eval sets without a grader.

    python3 evals/measure_grade.py <runs> <graded> --evals evals/dev-team/evals.json [--model claude-sonnet-5-5]
                                   [--parallel 2] [--budget 3] [--timeout 30]

For each run folder <runs>/<case>/<variant>/<n> that has a final.md and no grade.json, and whose case has
judge assertions, the script copies final.md, transcript.md, repo/, data/, and input/ (when they exist,
without bin, obj, TestResults, and node_modules) to <graded>/G<nnn>. The grader sees only that copy, so it
does not see the variant. <graded>/map.json maps each G<nnn> to its run. An assertion with a "variant" field
counts only for that variant, like in the scorers.

Each grader goes through the shared harness (evals/harness.py): isolated, checked, and recorded in
<graded>/G<nnn>/ (stream.jsonl, meta.json). The grader keeps the default effort of its fixed model. The
result goes to <run>/grade.json in the form of the dev-stack grader: {"results": [{"id", "pass", "evidence"}]}.
An assertion without an "id" gets the id A<index>, the index in the assertions of the case.

Standard library only. Python 3.12 or later.
"""
import argparse
import concurrent.futures
import json
import pathlib
import random
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402

IGNORE = shutil.ignore_patterns("bin", "obj", "TestResults", "node_modules", ".cache")
CONTEXT = ("final.md", "transcript.md", "repo", "data", "input")
# The grader reads and runs commands. It cannot write with the edit tools. Agent, Skill, and Monitor are
# blocked by the harness.
GRADER_BLOCK = ("Write", "Edit", "NotebookEdit", "WebFetch", "WebSearch")

PROMPT = """You are a blind grader of one eval run. You do not know which variant made the run.

The run got this request:

> {request}

The output of the run is in the folder {copy}:

- final.md is the final message of the run.
- transcript.md (when it exists) has the messages of the run and the replies of the human.
- repo/ is the repository after the run. Use git in repo/ to see what changed.
- data/ and input/ (when they exist) are the data folder and the input files of the run.

Score each assertion below with yes or no. Give one line of evidence for each assertion: a path:line in the
folder, or a quote of at most 15 words. Judge the content, not the length. Do not change any file.

Assertions:

{assertions}

Reply with JSON only, in this form:

{{"results": [{{"id": "J1", "pass": true, "evidence": "..."}}]}}
"""


def judge_assertions(ev, variant):
    """The (id, text) of each judge assertion of the case that counts for the variant."""
    out = []
    for i, a in enumerate(ev.get("assertions") or []):
        if "judge" in a and a.get("variant", variant) == variant:
            out.append((a.get("id") or f"A{i}", a["judge"]))
    return out


def request_text(ev, evals_file):
    """The request of the case: the field request, or the text of the story file of the case."""
    if ev.get("request"):
        return ev["request"]
    for key in ("story", "ticket"):
        if ev.get(key):
            path = pathlib.Path(evals_file).parent / ev[key]
            if path.is_file():
                return path.read_text(encoding="utf-8")
    return ev.get("name", "")


def json_answer(text):
    """The last JSON object of the answer: a grader that corrects itself gives a second object."""
    text, decoder, last = text or "", json.JSONDecoder(), None
    start = text.find("{")
    while start != -1:
        try:
            data, end = decoder.raw_decode(text, start)
        except ValueError:
            start = text.find("{", start + 1)
            continue
        if isinstance(data, dict):
            last = data
        start = text.find("{", end)
    if last is None:
        raise ValueError("no JSON object in the answer")
    return last


def blind_copy(run, copy):
    if copy.exists():
        shutil.rmtree(copy)
    copy.mkdir(parents=True)
    for name in CONTEXT:
        src = run / name
        if src.is_dir():
            shutil.copytree(src, copy / name, ignore=IGNORE, symlinks=True)
        elif src.is_file():
            shutil.copy(src, copy / name)


def grade(job, args):
    gid, run, ev, variant = job
    copy = args.graded / gid / "run"
    record = args.graded / gid
    blind_copy(run, copy)
    items = judge_assertions(ev, variant)
    text = "\n".join(f"- {i}: {t}" for i, t in items)
    prompt = PROMPT.format(request=request_text(ev, args.evals).strip().replace("\n", "\n> "), copy=copy,
                           assertions=text)
    cmd = harness.command(args.model, args.budget, disallowed=GRADER_BLOCK)
    for attempt in (1, 2):
        meta = harness.run_claude(cmd, copy, record / f"try-{attempt}", prompt, {"max_minutes": args.timeout},
                                  model=args.model, log=lambda *a: print(*a, flush=True))
        harness.write_run(record / f"try-{attempt}", meta)
        try:
            data = json_answer(meta["final"])
            results = [r for r in data.get("results") or [] if isinstance(r, dict)]
        except ValueError:
            continue
        known = {i for i, _ in items}
        results = [{"id": r.get("id"), "pass": r.get("pass") is True, "evidence": r.get("evidence", "")}
                   for r in results if r.get("id") in known]
        if {r["id"] for r in results} == known:
            out = {"grader": harness.resolve_model(args.model), "gid": gid, "results": results,
                   "cost_usd": meta["cost_usd"]}
            (run / "grade.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
            return f"{gid} {run.relative_to(args.runs)} ok"
    return f"{gid} {run.relative_to(args.runs)} NO GRADE"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=pathlib.Path)
    parser.add_argument("graded", type=pathlib.Path)
    parser.add_argument("--evals", required=True, type=pathlib.Path, help="the evals.json with the judge assertions")
    parser.add_argument("--model", default="claude-sonnet-5-5")
    parser.add_argument("--parallel", type=int, default=2)
    parser.add_argument("--budget", type=float, default=3)
    parser.add_argument("--timeout", type=float, default=30, help="minutes for one grader run")
    args = parser.parse_args(argv)
    args.runs = args.runs.resolve()
    args.graded = harness.check_run_dir(args.graded)
    cases = {e["name"]: e for e in json.loads(args.evals.read_text(encoding="utf-8"))["evals"]}
    args.graded.mkdir(parents=True, exist_ok=True)
    map_file = args.graded / "map.json"
    mapping = json.loads(map_file.read_text(encoding="utf-8")) if map_file.exists() else {}
    known = {v: k for k, v in mapping.items()}
    runs = [p.parent for p in sorted(args.runs.glob("*/*/*/final.md"))
            if p.parent.parts[-3] in cases and not (p.parent / "grade.json").exists()
            and judge_assertions(cases[p.parent.parts[-3]], p.parent.parts[-2])]
    random.Random(len(mapping)).shuffle(runs)
    jobs = []
    for run in runs:
        rel = str(run.relative_to(args.runs))
        gid = known.get(rel)
        if gid is None:
            gid = f"G{len(mapping) + 1:03d}"
            mapping[gid] = rel
        jobs.append((gid, run, cases[run.parts[-3]], run.parts[-2]))
    map_file.write_text(json.dumps(mapping, indent=1), encoding="utf-8")
    with concurrent.futures.ThreadPoolExecutor(max(1, args.parallel)) as pool:
        for line in pool.map(lambda j: grade(j, args), jobs):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
