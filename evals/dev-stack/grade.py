#!/usr/bin/env python3
"""Grade the 'judge' assertions of the dev-stack eval runs with blind grader agents.

    python3 evals/dev-stack/grade.py <runs> <graded> [--eval <name> ...] [--parallel 6] [--model sonnet]

For each run folder <runs>/<eval>/<variant>/<n> that has a final.md and no grade yet, the script copies
final.md and repo (without bin, obj and TestResults) to <graded>/G<nnn>, so that the grader does not see
the variant. It writes the prompt of grader.md, runs one headless claude per copy, and saves the
grader JSON as <run>/grade.json. The map from G<nnn> to the run is in <graded>/map.json.

Needs claude and git.
"""
import argparse
import concurrent.futures
import json
import pathlib
import random
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import harness  # noqa: E402
import cases  # noqa: E402

IGNORE = shutil.ignore_patterns("bin", "obj", "TestResults", "node_modules")
# A run with the plugins installed can name the skills that it loaded. The copy for the grader hides them.
SKILL_NAME = re.compile(r"[\w./-]*_plugins/[\w./-]+|\b(?:dev|test|frontend)-stack\b(?::[A-Za-z0-9-]+)?")


def blind(text):
    return SKILL_NAME.sub("[skill]", text)


def grader_result(path):
    """The result event of a grader start (claude -p --output-format json), or None.

    The output is one result object, or (in newer CLI versions) a list of all events with the result last.
    """
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(data, list):
        data = next((e for e in reversed(data) if isinstance(e, dict) and e.get("type") == "result"), None)
    return data if isinstance(data, dict) else None


def grader_cost(path):
    """The USD of a grader start, or None."""
    try:
        return float((grader_result(path) or {}).get("total_cost_usd"))
    except (TypeError, ValueError):
        return None


def grade_in_text(text):
    """The last JSON object with a 'results' list in the answer of the grader, or None.

    A grader sometimes gives the JSON only in its answer and does not write grade.json.
    """
    decoder, found = json.JSONDecoder(), None
    for start in (i for i, ch in enumerate(text or "") if ch == "{"):
        try:
            data, _ = decoder.raw_decode(text, start)
        except ValueError:
            continue
        if isinstance(data, dict) and isinstance(data.get("results"), list):
            found = data
    return found


def grader_prompt(ev, copy):
    text = (HERE / "grader.md").read_text(encoding="utf-8")
    body = re.search(r"## Prompt\n\n(.*)", text, re.S).group(1).strip()
    assertions = "\n".join(f"- {a['id']}: {a['judge']}" for a in ev["assertions"] if "judge" in a)
    planted = HERE / "planted" / f"{ev['fixture']}.json"
    body = (body.replace("<run>", str(copy)).replace("<request>", ev["request"].replace("\n", "\n> "))
            .replace("<planted>", str(planted)).replace("<assertions>", assertions))
    return body + (f"\n\nWrite the JSON also to {copy}/grade.json. Do not change any other file. "
                   "Do not call any tool whose name starts with mcp__Agent_Mesh.")


def grade(job, args):
    gid, run, ev = job
    copy = args.graded / gid
    if not copy.exists():
        copy.mkdir(parents=True)
        (copy / "final.md").write_text(blind((run / "final.md").read_text(encoding="utf-8")), encoding="utf-8")
        shutil.copytree(run / "repo", copy / "repo", ignore=IGNORE, symlinks=True)
    # The grader is isolated like a run: no user settings, plugins, MCP servers or home CLAUDE.md.
    cmd = harness.command(args.model, args.budget, output="json")
    with open(copy / "grader.json", "w") as out, open(copy / "grader.err", "w") as err:
        subprocess.run(cmd, input=grader_prompt(ev, copy), cwd=copy, env=harness.child_env(), stdout=out,
                       stderr=err, text=True, timeout=args.timeout)
    # meta.json with the cost: the budget guard of measure.py counts the meta.json files below its root.
    (copy / "meta.json").write_text(json.dumps({"outcome": "grader", "cost_usd": grader_cost(copy / "grader.json")}),
                                    encoding="utf-8")
    result = copy / "grade.json"
    if not result.is_file():
        data = grade_in_text((grader_result(copy / "grader.json") or {}).get("result"))
        if data is not None:
            result.write_text(json.dumps(data, indent=1), encoding="utf-8")
    if result.is_file():
        try:
            data = json.loads(result.read_text(encoding="utf-8"))
            (run / "grade.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
            return f"{gid} {run.relative_to(args.runs)} ok"
        except ValueError:
            pass
    return f"{gid} {run.relative_to(args.runs)} NO GRADE"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=pathlib.Path)
    parser.add_argument("graded", type=pathlib.Path)
    parser.add_argument("--eval", nargs="*")
    parser.add_argument("--parallel", type=int, default=6)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--budget", type=float, default=5)
    args = parser.parse_args(argv)
    args.graded = harness.check_run_dir(args.graded)
    evals = cases.load()
    args.graded.mkdir(parents=True, exist_ok=True)
    map_file = args.graded / "map.json"
    mapping = json.loads(map_file.read_text()) if map_file.exists() else {}
    known = {v: k for k, v in mapping.items()}
    runs = [p.parent for p in sorted(args.runs.glob("*/*/*/final.md"))
            if p.parent.parts[-3] in evals and (not args.eval or p.parent.parts[-3] in args.eval)
            and not (p.parent / "grade.json").exists() and p.read_text(encoding="utf-8").strip()]
    random.Random(len(mapping)).shuffle(runs)
    jobs = []
    for run in runs:
        rel = str(run.relative_to(args.runs))
        gid = known.get(rel)
        if gid is None:
            gid = f"G{len(mapping) + 1:03d}"
            mapping[gid] = rel
        jobs.append((gid, run, evals[run.parts[-3]]))
    map_file.write_text(json.dumps(mapping, indent=1), encoding="utf-8")
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(lambda j: grade(j, args), jobs):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
