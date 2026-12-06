#!/usr/bin/env python3
"""Step cases of dev-team: one core review of a prepared change, scored with no model.

    python3 evals/dev-team/steps.py run <runs> [--case c1-total ...] [--arm baseline team] [--repeat 1]
                                    [--budget 3] [--model claude-sonnet-5-5] [--effort medium]
    python3 evals/dev-team/steps.py score <runs>
    python3 evals/dev-team/steps.py check

A full team build costs about USD 3 for each run. A step case starts from a recorded state and runs one step
of the flow. The cases are the 6 review cases of evals/review-flow/bugcases.py: 5 changes with one real bug
that the tests of the branch do not find, and 1 correct change. The repository is at step 6 of a light run,
with run.md, story.md, and design.md in docs/work/review-case.

The arms:
    team      dev-team and dev-stack (and dev-flow, a dependency). The senior agent does the core review.
    baseline  dev-stack only. The main session does the review, with the same output file and status line.

score writes checks.json in each run folder, with no model:
    S1  the review file docs/work/review-case/core-review.md exists
    S2  the status is correct: CHANGES_REQUIRED for a case with a bug, not CHANGES_REQUIRED for the clean case
    S3  the review names the planted defect (a pattern of PATTERNS), or for the clean case the older defect
        on main as a note
    S4  the run changed no code: each change after the tag eval-start is in docs/work
check tests the patterns on the key of each case, with no model and no repository.
Run folder: <runs>/<case>/<arm>/<n>, with repo/, final.md, and meta.json.
"""
import argparse
import concurrent.futures
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (HERE.parent, HERE.parent / "review-flow", HERE.parent / "dev-stack"):
    sys.path.insert(0, str(folder))
import bugcases  # noqa: E402
import harness  # noqa: E402

# evals/dev-stack also has a module named run, so load the review-flow runner by its path.
_spec = importlib.util.spec_from_file_location("reviewflow_run", HERE.parent / "review-flow" / "run.py")
runner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(runner)

FOLDER = f"docs/work/{bugcases.SLUG}"
REVIEW = f"{FOLDER}/core-review.md"
ARMS = {"team": ["dev-team", "dev-stack"], "baseline": ["dev-stack"]}
TAIL = " Do no other step, change no code, and start no fix. Do not push. Do not call any tool whose name starts with mcp__."
PROMPTS = {
    "team": ("Start the agent dev-team:senior one time with this prompt: \"mode: review-core, run folder " + FOLDER
             + ". Review the change of the story from Base. Write core-review.md and your log row.\"" + TAIL),
    "baseline": ("Review the change on this branch against the commit Base in " + FOLDER + "/run.md, for the story in "
                 + FOLDER + "/story.md and the design in " + FOLDER + "/design.md. Write the review to " + REVIEW
                 + ". Its first line after the title is \"Status: APPROVED\", \"Status: APPROVED_WITH_COMMENTS\", or "
                 "\"Status: CHANGES_REQUIRED\". Use CHANGES_REQUIRED only for a defect that must be fixed before the merge." + TAIL),
}
# Words that name the planted defect of each case. A pattern must match the key of its case (check).
PATTERNS = {
    "c1-total": r"Include\s*\(|lines?\b.{0,80}\b(not|never|n't)\b.{0,20}\bload|(not|never|n't)\s+(eager[- ]?)?load.{0,40}\blines?|total.{0,60}\b(always\s+)?(0|zero)\b",
    "c2-deadline": r"start of the (UTC )?day|midnight|\.Date\b|(day|date)\b.{0,40}\btruncat|truncat.{0,40}\b(day|date)|not from (the )?PlacedAt|instead of (the )?PlacedAt|PlacedAt.{0,60}\bignor",
    "c3-moved": r">=|greater than or equal|off[- ]by[- ]one|exactly\b.{0,30}\b(MaxLinesPerOrder|max(imum)?|limit)\b|boundary",
    "c4-race": r"concurrency token|RowVersion|\[Timestamp\]|IsConcurrencyToken|IsRowVersion|xmin|DbUpdateConcurrencyException.{0,120}\b(never|not|no)\b|(never|not|no)\b.{0,80}DbUpdateConcurrencyException|last write wins",
    "c5-rounding": r"banker|MidpointRounding|ToEven|AwayFromZero|(round|rounds|rounding)\b.{0,30}\bto even|away from zero.{0,80}\b(not|never|missing)\b|half[- ]even",
    # The clean case: a note about the older defect on main (the total does not load the lines).
    "c6-clean": r"GetTotal|/total\b|\btotal\b.{0,60}\b(always\s+)?(0|zero)\b",
}
CLEAN = {"c6-clean"}
STATUS = re.compile(r"(?im)^[\s*_>#-]*Status[*_]*\s*:?[*_]*\s*`?(CHANGES_REQUIRED|APPROVED_WITH_COMMENTS|APPROVED)\b")


def status_of(text):
    """The first status line of a review, or None."""
    found = STATUS.search(text or "")
    return found.group(1) if found else None


def named(case, text):
    return bool(re.search(PATTERNS[case], text or "", re.I | re.S))


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace").stdout


def changed_code(repo):
    """The paths outside docs/work that changed after the tag eval-start, committed or not."""
    paths = set(git(repo, "diff", "--name-only", "eval-start").splitlines())
    paths |= {line[3:] for line in git(repo, "status", "--porcelain").splitlines()}
    return sorted(p for p in paths if p and not p.startswith("docs/work/"))


def checks(case, review_text, code_paths):
    """The checks of one run: a list of {id, text, ok}. review_text is None when the file is missing."""
    status = status_of(review_text)
    want_block = case not in CLEAN
    return [
        {"id": "S1", "text": "The review file exists.", "ok": review_text is not None},
        {"id": "S2", "text": "CHANGES_REQUIRED for a bug, not for the clean change." + f" Found: {status}.",
         "ok": status is not None and (status == "CHANGES_REQUIRED") == want_block},
        {"id": "S3", "text": "The review names the planted defect." if want_block else "The review notes the older defect on main.",
         "ok": named(case, review_text)},
        {"id": "S4", "text": "The run changed no code." + (f" Changed: {', '.join(code_paths[:5])}." if code_paths else ""),
         "ok": not code_paths},
    ]


def score_run(run, case):
    repo = run / "repo"
    review = repo / REVIEW
    text = review.read_text(encoding="utf-8", errors="replace") if review.is_file() else None
    results = checks(case, text, changed_code(repo) if (repo / ".git").exists() else [])
    (run / "checks.json").write_text(json.dumps({"case": case, "results": results}, indent=1), encoding="utf-8")
    return results


def score(runs):
    rows = 0
    for final in sorted(runs.glob("*/*/*/final.md")):
        run = final.parent
        case = run.relative_to(runs).parts[0]
        if case not in bugcases.CASES:
            continue
        results = score_run(run, case)
        rows += 1
        print(run.relative_to(runs), " ".join(f"{r['id']}={'ok' if r['ok'] else 'FAIL'}" for r in results), flush=True)
    print(f"{rows} runs scored")
    return 0


def check():
    """Each pattern matches the key of its case, and no pattern of a bug case matches a review with no finding."""
    plain = "# Review: core\n\nStatus: APPROVED\n\nThe change meets the criteria. The tests pass. No comments.\n"
    bad = [c for c in bugcases.CASES if not named(c, bugcases.KEY[c])]
    bad += [f"{c} (matches a review with no finding)" for c in PATTERNS if c not in CLEAN and named(c, plain)]
    bad += [c for c in bugcases.CASES if c not in PATTERNS]
    for line in bad:
        print("pattern problem:", line)
    print("patterns ok" if not bad else f"{len(bad)} pattern problems")
    return 1 if bad else 0


def one(run, case, arm, args):
    """One isolated review run through the shared harness (see run_isolated in evals/review-flow/run.py)."""
    repo = run / "repo"

    def reset():
        shutil.rmtree(repo, ignore_errors=True)
        bugcases.prepare_case(case, repo)

    reset()  # a repository of an interrupted earlier run does not count: start from a new one
    plugins = args.runs / "_plugins" / args.model
    dirs = [runner.pinned_copy(ROOT / "plugins" / name, plugins / name, args.model)
            for name in runner.with_dependencies(ROOT, ARMS[arm])]
    meta = runner.run_isolated(run, repo, PROMPTS[arm], dirs, args.model, args.budget,
                               {"max_minutes": args.max_minutes, "stall_minutes": 10}, reset,
                               labels={"case": case, "arm": arm, "step": "review-core"}, effort=args.effort)
    return runner.summary(run, args.runs, meta)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run_cmd = sub.add_parser("run")
    run_cmd.add_argument("runs", type=pathlib.Path)
    run_cmd.add_argument("--case", nargs="*", choices=list(bugcases.CASES))
    run_cmd.add_argument("--arm", nargs="*", choices=list(ARMS), default=list(ARMS))
    run_cmd.add_argument("--repeat", type=int, default=1)
    run_cmd.add_argument("--parallel", type=int, default=1)
    run_cmd.add_argument("--budget", type=float, default=3)
    run_cmd.add_argument("--max-minutes", type=float, default=20)
    run_cmd.add_argument("--model", default="claude-sonnet-5-5")
    run_cmd.add_argument("--effort", choices=runner.EFFORTS)
    score_cmd = sub.add_parser("score")
    score_cmd.add_argument("runs", type=pathlib.Path)
    sub.add_parser("check")
    args = parser.parse_args(argv)
    if args.command == "check":
        return check()
    if args.command == "score":
        return score(args.runs.resolve())
    args.runs = harness.check_run_dir(args.runs)
    jobs = []
    for case in args.case or bugcases.CASES:
        for arm in args.arm:
            for number in range(1, args.repeat + 1):
                run = args.runs / case / arm / str(number)
                if not (run / "final.md").exists():
                    run.mkdir(parents=True, exist_ok=True)
                    jobs.append((run, case, arm))
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(lambda job: one(*job, args), jobs):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
