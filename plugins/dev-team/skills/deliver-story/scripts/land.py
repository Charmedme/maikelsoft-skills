#!/usr/bin/env python3
"""Land the commits of one task on the trunk, when the checks and the review of this content passed.

    python3 land.py reviewed --file <review file> [--file <security review>]
    python3 land.py push [--full]

Run it in the worktree of the task, with each change in a commit. Only the lead session runs it. Files in docs/work/
can have changes without a commit, because the flows write their logs there.

"reviewed" records the review of these commits. The last line of this form in each file must say "approved", and its
commit must have the same changes as HEAD:
    Land: approved <commit>        or        Land: refused <commit>

"push" gets the newest trunk, and pushes when each rule is true:
    1. The section "## Code workflow" of .claude/rules/delivery.md on the trunk says "Flow: trunk".
    2. checks.py passed for these files, on top of the newest trunk. The base that it compared with is on the trunk.
    3. The full checks passed (--full) when one of these is true: --full, "Push deploys: yes", or a reason
       of riskcheck.py for a security review or a migration. A change of delivery.md also needs --fresh.
    4. A review of these changes is recorded. A rebase that does not change the diff keeps the review.
Commits that change only docs/work/ need no check and no review.
It never forces a push. When the trunk moved, it does a rebase and stops: then run the checks again.

The settings in "## Code workflow": "Flow", "Trunk" (default: the default branch of the remote), "Remote" (default:
origin), and "Push deploys". A task cannot change them for its own push: the file on the trunk counts.
Exit codes: 0 the commits are on the trunk, 1 refused (the output gives the reason), 2 a wrong option,
3 the trunk moved: run the checks again, and then "push" again.
Python 3.12 or later, standard library only.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

from checks import Receipts, content_key, file_state
from checks_affected import git, ignored
from checks_base import FACTS, settings, trunk_of

# The logs and reports of the flows. All other files need the review, also the lock file of the tests.
WORK_FILES = ["docs/work/**", ".dev-team/**"]
VERDICT = re.compile(r"^Land: (approved|refused) ([0-9a-f]{7,64})[ \t]*$", re.MULTILINE)
MOVED = re.compile(r"fetch first|non-fast-forward|cannot lock ref|incorrect old value|stale info")
FULL_REASONS = re.compile(r"^(raise: yes|reason: (migration|auth|anonymous|ci-workflow))", re.MULTILINE)


class Refused(Exception):
    """A rule is not true. The text tells what to do."""


def must(root, *args):
    output = git(root, *args)
    if output is None:
        raise Refused(f"git {' '.join(args)} failed")
    return output.strip()


def require_clean(root):
    """Refuse changes without a commit, except in the work files, and refuse a rebase or a merge that is not ready."""
    for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD"):
        if pathlib.Path(must(root, "rev-parse", "--path-format=absolute", "--git-path", name)).exists():
            raise Refused("a rebase, a merge, or a cherry-pick is not ready. Finish it first")
    status = git(root, "-c", "status.renames=false", "status", "--porcelain", "-z", "--untracked-files=all", "--ignore-submodules=none")
    if status is None:
        raise Refused("git status failed")
    unmerged = [row[3:] for row in status.split("\0") if row[:2] in ("DD", "AU", "UD", "UA", "DU", "AA", "UU")]
    if unmerged:
        raise Refused(f"there is a conflict in {', '.join(unmerged[:5])}. Solve it first. After a rebase, `git stash list` "
                      "shows your open changes as \"autostash\": drop that entry when the files are right")
    loose = [row[3:] for row in status.split("\0") if row and not ignored(row[3:], WORK_FILES)]
    if loose:
        raise Refused(f"there are changes without a commit: {', '.join(loose[:5])}. Commit them, or remove them")


def trunk_facts(root, local):
    """The settings on the trunk. Refuse when they do not permit a push."""
    remote, name, ref = trunk_of(root, local)
    facts = settings(git(root, "show", f"{ref}:{FACTS}") or "")
    if facts.get("flow", "").lower() != "trunk":
        raise Refused(f'the section "## Code workflow" of {FACTS} on {remote}/{name} does not say "Flow: trunk"')
    if facts["autonomous"] or local["autonomous"]:
        raise Refused("the Autonomous process needs the Go of a person before the trunk")
    if trunk_of(root, facts) != (remote, name, ref):
        raise Refused(f"{FACTS} names another trunk or remote than the file on {remote}/{name}")
    return facts


def diff_key(root, tip, commit="HEAD"):
    """The fingerprint of the changes since the trunk, without line numbers and work files. None: no change."""
    excluded = [f":(exclude,top,glob){g}" for g in WORK_FILES]
    diff = git(root, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=none",
               "--submodule=short", "--unified=3", "--binary", f"{tip}...{commit}", "--", ":/", *excluded)
    if diff is None:
        raise Refused("git cannot compare with the trunk")
    lines = [re.sub(r"^@@ .*? @@.*", "@@", line) for line in diff.split("\n") if not line.startswith("index ")]
    return hashlib.sha256("\n".join(lines).encode("utf-8", "surrogateescape")).hexdigest() if diff else None


def reviews_file(root):
    return pathlib.Path(must(root, "rev-parse", "--path-format=absolute", "--git-path", "land-reviews.json"))


def read_reviews(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def last_verdict(review):
    """The last (word, commit) of a review file, or None."""
    found = VERDICT.findall(review.read_text(encoding="utf-8", errors="replace")) if review.is_file() else []
    return found[-1] if found else None


def reviewed(root, local, files):
    """Record the approval of each file. A refusal counts first: also with open changes, and also for an earlier commit."""
    _, _, tip = trunk_of(root, local)
    path = reviews_file(root)
    data = read_reviews(path)
    key = diff_key(root, tip)
    refusals = data.setdefault("refused", {})  # {key: the files that refused it}
    for review in files:
        name, verdict = str(review.resolve()), last_verdict(review)
        known = verdict and git(root, "rev-parse", "--verify", "--quiet", f"{verdict[1]}^{{commit}}") is not None
        its_key = diff_key(root, tip, verdict[1]) if known else None
        if known and verdict[0] == "approved" and name in refusals.get(its_key, []):
            refusals[its_key].remove(name)  # only for the changes that the reviewer approves now
        if verdict and verdict[0] == "refused":
            for bad in {key, its_key} - {None}:
                data.pop(bad, None)
                refusals[bad] = sorted({*refusals.get(bad, []), name})
    data.pop(key, None)  # a new answer replaces the earlier one
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    require_clean(root)
    trunk_facts(root, local)
    if key is None:
        raise Refused("there is no change since the trunk to review")
    for review in files:
        if not review.is_file():
            raise Refused(f"the review file {review} does not exist")
        if not last_verdict(review):
            raise Refused(f'{review} has no line "Land: approved <commit>" of the reviewer')
        word, commit = last_verdict(review)
        if word != "approved":
            raise Refused(f"{review} says refused. Fix the blocking findings, and let a new agent check the fix")
        if git(root, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}") is None or diff_key(root, tip, commit) != key:
            raise Refused(f"{review} approves {commit}, and HEAD has other changes. Let a new agent review them")
    if refusals.get(key):
        raise Refused(f"{', '.join(refusals[key])} refused these changes. Fix them, or let that reviewer approve in the same file")
    data[key] = {"files": [str(f.resolve()) for f in files], "commit": must(root, "rev-parse", "HEAD")}
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"land: the review of {data[key]['commit'][:9]} is recorded")
    return 0


def needs_full(root, facts, tip, ref, asked):
    """The reason why the affected tests are not enough, or None."""
    if asked:
        return "--full"
    if facts.get("push deploys", "").lower().startswith("yes"):
        return "a push deploys"
    script = pathlib.Path(__file__).with_name("riskcheck.py")
    if not script.is_file():
        return "riskcheck.py is missing"
    proc = subprocess.run([sys.executable, str(script), "--root", str(root), "--base", tip, "--default-branch", ref],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return "riskcheck.py could not run"
    reason = FULL_REASONS.search(proc.stdout)
    return f"riskcheck.py: {reason.group(0)}" if reason else None


def require_checks(root, facts, tip, ref, asked_full):
    """Refuse when checks.py did not pass for the files of HEAD, or ran too few tests."""
    again = f"Run checks.py --base {ref.removeprefix('refs/remotes/')}"
    state = file_state(root, set())
    if state is None:
        raise Refused("git hides changes: a file with skip-worktree or assume-unchanged, an edit in a submodule, or "
                      "another repository in this folder")
    receipt = Receipts(root).data.get(content_key(state))
    if not receipt:
        raise Refused(f"no passed run of checks.py for these files, or the run was not complete. {again}")
    full = needs_full(root, facts, tip, ref, asked_full)
    if full and not receipt["full"]:
        raise Refused(f"the full checks are necessary ({full}). Run checks.py --full")
    if must(root, "diff", "--name-only", f"{tip}...HEAD", "--", f":/{FACTS}") and not (receipt["full"] and receipt["fresh"]):
        raise Refused(f"the task changes {FACTS}, which can turn checks off. Run checks.py --fresh")
    if receipt["base"] and git(root, "merge-base", "--is-ancestor", receipt["base"], tip) is None:
        raise Refused(f"the checks compared with a commit that is not on the trunk. {again}")


def push(root, local, asked_full):
    require_clean(root)
    remote, name, ref = trunk_of(root, local)
    if git(root, "fetch", "--quiet", remote, f"+refs/heads/{name}:{ref}") is None:
        raise Refused(f"git cannot get {name} from {remote}")
    facts = trunk_facts(root, local)
    tip, head = must(root, "rev-parse", ref), must(root, "rev-parse", "HEAD")
    if git(root, "merge-base", "--is-ancestor", head, tip) is not None:
        raise Refused(f"there is no commit that {name} does not have")
    if must(root, "rev-list", "--merges", f"{tip}..{head}"):
        raise Refused(f"the task has a merge commit, and a rebase loses what it solved. Use git rebase {remote}/{name}, "
                      "put that solution in a commit again, then run the checks and a new review")
    if git(root, "merge-base", "--is-ancestor", tip, head) is None:
        rebase = subprocess.run(["git", "-C", str(root), "rebase", "--quiet", "--autostash", tip], capture_output=True, text=True)
        if rebase.returncode != 0:
            files = (git(root, "diff", "--name-only", "--diff-filter=U") or "").split()
            git(root, "rebase", "--abort")
            why = f"has conflicts in {', '.join(files)}" if files else f"failed:\n{rebase.stderr.strip()}\n"
            raise Refused(f"the rebase on {name} {why}. Solve this by hand, then run the checks and a new review")
        require_clean(root)
        print(f"land: {name} moved. These commits are now on {tip[:9]}. Run checks.py again with --base {remote}/{name}, then push")
        return 3
    key = diff_key(root, tip)
    if key is not None:
        require_checks(root, facts, tip, ref, asked_full)
        review = read_reviews(reviews_file(root)).get(key)
        if not review:
            raise Refused("no review of these changes is recorded. Let a new agent review them, then run land.py reviewed")
        for file in review["files"]:
            if (last_verdict(pathlib.Path(file)) or ("",))[0] != "approved":
                raise Refused(f"the review file {file} does not say approved any more. Run land.py reviewed again")
    require_clean(root)
    if must(root, "rev-parse", "HEAD") != head:
        raise Refused("HEAD moved during the checks of land.py. Run push again")
    commits = must(root, "log", "--oneline", f"{tip}..{head}")
    proc = subprocess.run(["git", "-C", str(root), "push", remote, f"{head}:refs/heads/{name}"], capture_output=True, text=True)
    if proc.returncode != 0:
        if MOVED.search(proc.stderr):
            print(f"land: {name} moved during the push. Run push again")
            return 3
        raise Refused(f"the push failed:\n{proc.stderr.strip()}")
    print(f"land: on {name}:\n{commits}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd())
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("reviewed").add_argument("--file", type=pathlib.Path, required=True, action="append")
    sub.add_parser("push").add_argument("--full", action="store_true", help="the task needs the full checks: security, money, or data")
    args = parser.parse_args(argv)
    try:
        top = git(args.root.resolve(), "rev-parse", "--show-toplevel")
        if top is None:
            raise Refused("this is not a git repository")
        root = pathlib.Path(top.rstrip("\n"))
        path = root / FACTS
        local = settings(path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else "")
        return reviewed(root, local, args.file) if args.command == "reviewed" else push(root, local, args.full)
    except Refused as reason:
        print(f"land: refused: {reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
