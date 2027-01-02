#!/usr/bin/env python3
"""Check a change: the build, the tests, the format, and the locked tests. Write one checks file.

    python3 checks.py --root . --out <file>          # quick: what the change can break. Use it during the work
    python3 checks.py --root . --out <file> --full   # all tests, and all format rules for the changed files. Use it at the end
    python3 checks.py --root . --start               # one time, before the first change: the base and its old faults
    python3 checks.py --list                         # show the checks that apply, run nothing

Other options: --base <ref> (the commit to compare with), --solution <file> (when the script cannot choose), --only
build,test (some checks only), and --fresh (--full, and no earlier pass counts). Set the timeout of the Bash tool to
600000: the first build of a large solution takes more than 2 minutes.

Checks (each runs only when the repository has the tool):
    locks    the locked test files of .dev-flow/spec-lock.json did not change
    build    dotnet build of the nearest solution that holds the changed projects
    test     dotnet test, quick: the test projects that the change can break
    format   dotnet format of the changed files, quick: white space only
    npm      npm run build, npm test, npm run lint (scripts in package.json that exist)
    tsc      npx tsc --noEmit (a tsconfig.json file)
    docker   hadolint (a Dockerfile, when hadolint is installed)
    k8s      kubeconform (Kubernetes manifests, when kubeconform is installed)
    ci-N     each command in the section "## CI checks" of docs/dev-team/conventions.md. A bullet
             with the command in backticks is one command. The project lists here what its pipeline
             runs beyond the checks above (for example an analyzer step). This script names no
             analyzer. Without the section, the output file says that the parity with the pipeline
             is not known.

The base is the commit where the branch left the trunk. For work on the trunk without a remote, it is the commit of
--start. Only a new fault makes a .NET check fail: a warning, a failed test, or a format fault that the base does not
have (checks_base.py). The report counts the old ones. A new style warning (SA, SX, and IDE rules) is only reported, unless
the project makes it an error. Without a base, all checks run and each fault counts. An error of
the build always counts. The other checks (npm, tsc, ci-N) have no comparison.
The quick build compiles only the changed projects again. A new warning in a project that uses them can stay hidden when
the agent built it before. The full build compiles these projects too.

The quick tests follow the project references of .NET from each changed file (also uncommitted and new files). They are
all tests when the script cannot be sure: a changed file outside each project, a shared build file, a submodule, or a
reference with a variable. The full run must still come at the end of an item.

A pass counts again when the files and the command are the same as in that pass, for 24 hours. A
failure never counts again. A file that git ignores is not part of the comparison. The passes are in
the git folder of the worktree (checks-passes.json).

The section "## Build" of .claude/rules/delivery.md can have these lines:
    - Run checks with: `sh /path/queue.sh`       a command that goes before each check
    - No test reads: `docs/work/**`, `*.md`      files that no build and no test reads
    - Tests for `src/web/**`: `Web.Tests`         the test projects for files outside each project

Output file: a Markdown table with one row per check (pass, fail, or skipped), the seconds, the command,
and the last lines of the output of each failed check. The run time is in the file, so a
later reader can compare it with the time of the last change.
The full output of a failed check is in the git folder of the worktree (checks-logs/). The report names it.
The last line of the output is RESULT: pass, or RESULT: FAIL with the names of the checks. "Not complete" means that a
check that can be necessary did not run. The line before it gives the reason.
Exit code: 1 when a check fails or its tool is missing, 2 for a wrong option, else 0. Do not send the output through another
command such as tail: then the shell gives the exit code of that command.

Python 3.12 or later, standard library only.
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import sys
import tempfile
import time

from checks_affected import all_staged, changed_files, git, ignored
from checks_base import Base, failed_tests, find_base, git_path, leftovers, read_json, record_start, top_of, write_json
from checks_dotnet import PROJECT_FILES, Check, NoChoice, dotnet_checks, find, members, relative
from checks_run import Runner, run

TAIL_LINES = 15
START_TEST_SECONDS = 120  # --start runs the suite only when it is this quick
PASS_HOURS = 24
# Work files of the flows. No build and no test reads them.
NO_TEST_READS = ["docs/work/**", ".dev-team/**", ".dev-flow/**", "docs/dev-team/**"]


CI_SECTION = re.compile(r"^##[ \t]+CI checks[ \t]*$(.*?)(?=^##[ \t]|\Z)", re.IGNORECASE | re.MULTILINE | re.DOTALL)
CI_COMMAND = re.compile(r"^[ \t]*[-*][ \t]+`([^`]+)`", re.MULTILINE)


def ci_commands(root):
    """The commands of the section "## CI checks" in conventions.md, or None when the section is missing."""
    conventions = root / "docs" / "dev-team" / "conventions.md"
    if not conventions.is_file():
        return None
    section = CI_SECTION.search(conventions.read_text(encoding="utf-8", errors="ignore"))
    if not section:
        return None
    return [shlex.split(c, posix=os.name != "nt") for c in CI_COMMAND.findall(section.group(1))]


def build_facts(root):
    """The lines of "## Build" in delivery.md: (command before each check, globs that no test reads, tests for a glob)."""
    path = root / ".claude" / "rules" / "delivery.md"
    prefix, globs, tests_for = [], list(NO_TEST_READS), []
    if path.is_file():
        text = path.read_text(encoding="utf-8", errors="ignore")
        section = re.search(r"^##[ \t]+Build[ \t]*$(.*?)(?=^##[ \t]|\Z)", text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        for line in (section.group(1).splitlines() if section else []):
            name, _, value = line.strip().lstrip("-* ").partition(":")
            source = re.fullmatch(r"tests for\s+`([^`]+)`", name.strip(), re.IGNORECASE)
            quoted = re.findall(r"`([^`]+)`", value)
            if name.strip().lower() == "run checks with" and quoted:
                prefix = shlex.split(quoted[0], posix=os.name != "nt")
            elif name.strip().lower() == "no test reads":
                globs += quoted
            elif source and quoted:
                tests_for.append((source.group(1), quoted))
    return prefix, globs, tests_for


def lock_changes(root):
    """The locked test files that changed or are gone, or None when the repository has no lock file."""
    path = root / ".dev-flow" / "spec-lock.json"
    if not path.is_file():
        return None
    bad = []
    for name, entry in sorted(json.loads(path.read_text(encoding="utf-8")).get("files", {}).items()):
        locked = root / name
        if not locked.is_file():
            bad.append(f"{name}: deleted")
        elif hashlib.sha256(locked.read_bytes()).hexdigest() != entry["sha256"]:
            bad.append(f"{name}: changed")
    return bad


def file_state(root, skip):
    """The list "mode, content hash, path" of each file that git does not ignore, or None without git."""
    top = git(root, "rev-parse", "--show-toplevel")
    with all_staged(root) as env:
        if env is None or top is None:
            return None
        listing = git(top.rstrip("\n"), "ls-files", "--stage", "-z", env=env)
        modules = git(top.rstrip("\n"), "--no-optional-locks", "status", "--porcelain=v2", "--ignore-submodules=none")
        tracked = git(top.rstrip("\n"), "ls-files", "--stage", "-z")
        flags = git(top.rstrip("\n"), "ls-files", "-v", "-z")
    if listing is None or modules is None or tracked is None or flags is None:
        return None
    if re.search(r"(^|\0)([a-z]|S) ", flags):
        return None  # assume-unchanged or skip-worktree: git hides an edit of such a file
    if {r.split("\t", 1)[1] for r in listing.split("\0") if r.startswith("160000 ")} - {
            r.split("\t", 1)[1] for r in tracked.split("\0") if r.startswith("160000 ")}:
        return None  # a separate repository in this folder: git does not list its files
    if re.search(r"^[12u] \S+ S.(M.|.U)", modules, re.MULTILINE):
        return None  # edits inside a submodule are not in the list
    skip = skip | leftovers(root)
    return [row for row in listing.split("\0") if row and row.split("\t", 1)[1] not in skip]


def pass_key(state, place, name, command, globs, base=""):
    """The fingerprint of one check. A command of the project can read each file, so it gets the full list.
    A pass with old faults counts only for the base that has these faults."""
    rows = state if name.startswith("ci-") else [r for r in state if not ignored(r.split("\t", 1)[1], globs)]
    data = json.dumps([place, name, command, rows, base])
    return hashlib.sha256(data.encode("utf-8", "surrogateescape")).hexdigest()


def content_key(state):
    """The fingerprint of all files, without the logs of the flows. The settings of the project do not change it."""
    rows = [r for r in state if not ignored(r.split("\t", 1)[1], ["docs/work/**", ".dev-team/**"])]
    return hashlib.sha256("\0".join(rows).encode("utf-8", "surrogateescape")).hexdigest()


class Passes:
    """The earlier passes of this worktree."""

    name = "checks-passes.json"

    def __init__(self, root):
        self.path = git_path(root, self.name)
        limit = time.time() - PASS_HOURS * 3600
        self.data = {k: v for k, v in read_json(self.path).items() if isinstance(v, dict) and v.get("time", 0) > limit}

    def add(self, key, value=None):
        self.data[key] = dict(value or {}, time=time.time())
        self.save()

    def drop(self, key):
        if self.data.pop(key, None) is not None:
            self.save()

    def save(self):
        write_json(self.path, self.data)


class Receipts(Passes):
    """The runs where each check passed, by content_key. land.py reads them."""

    name = "checks-receipts.json"


def plan(root):
    """The checks that do not depend on the change, as a list of Check."""
    checks = []
    package_json = root / "package.json"
    if package_json.is_file():
        try:
            scripts = json.loads(package_json.read_text(encoding="utf-8")).get("scripts", {})
        except ValueError:
            scripts = {}
        for script in ("build", "test", "lint"):
            if script in scripts:
                cmd = ["npm", "run", script] if script != "test" else ["npm", "test", "--", "--watch=false"]
                checks.append(Check(f"npm-{script}", cmd, "package.json script"))
        if (root / "tsconfig.json").is_file():
            checks.append(Check("tsc", ["npx", "--no-install", "tsc", "--noEmit"], "tsconfig.json"))
    dockerfiles = find(root, ["Dockerfile", "*.Dockerfile"])
    if dockerfiles and shutil.which("hadolint"):
        checks.append(Check("docker", ["hadolint", *[str(p.relative_to(root)) for p in dockerfiles]], "Dockerfile"))
    manifests = [p for p in find(root, ["*.yaml", "*.yml"]) if "kind:" in p.read_text(encoding="utf-8", errors="ignore")
                 and "apiVersion:" in p.read_text(encoding="utf-8", errors="ignore")]
    if manifests and shutil.which("kubeconform"):
        checks.append(Check("k8s", ["kubeconform", "-strict", "-summary", *[str(p.relative_to(root)) for p in manifests]],
                            "Kubernetes manifests"))
    for number, command in enumerate(ci_commands(root) or [], start=1):
        checks.append(Check(f"ci-{number}", command, 'section "CI checks" of conventions.md'))
    return checks


def short(root, name, output, shown=TAIL_LINES):
    """The last lines of the output. The full output of a failure goes to a log in the git folder."""
    lines = output.splitlines()
    if len(lines) <= shown:
        return output
    folder = git(root, "rev-parse", "--path-format=absolute", "--git-path", "checks-logs")
    note = f"({len(lines) - shown} earlier lines are not shown)"
    if folder:
        log = pathlib.Path(folder.rstrip("\n")) / f"{re.sub(r'[^A-Za-z0-9._-]', '_', name)}.log"
        log.parent.mkdir(exist_ok=True)
        log.write_text(output + "\n", encoding="utf-8")
        note = f"Full output: {log}"
    return "\n".join([note, *lines[len(lines) - shown:]])


def write_report(out, root, results, ci_declared=True, scope=""):
    """results: rows of (name, command, status, tail, seconds, text about old and new faults)."""
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = ["# Checks", "", f"Run at {now} by `checks.py` in `{root}`.", ""]
    if scope:
        lines += [f"Scope: {scope}.", ""]
    lines += ["| Check | Result | Seconds | Command |", "|-------|--------|---------|---------|"]
    for name, command, status, _, seconds, text in results:
        shown = "same files as an earlier pass" if seconds is None else str(round(seconds))
        first = text.split("\n", 1)[0]
        lines.append(f"| {name} | {status}{f' ({first})' if first else ''} | {shown} | `{' '.join(command)}` |")
    if not results:
        lines.append("| - | skipped | 0 | No check applies. |")
    if not ci_declared:
        lines += ["", "CI parity: not known. `docs/dev-team/conventions.md` has no section `## CI checks`. "
                  "The pipeline can run checks that this file does not."]
    for name, _, status, tail, _, text in results:
        if status == "pass" and "\n" in text:
            lines += ["", f"## {name}: only reported", "", "```", text, "```"]
        if status != "pass" and tail:
            lines += ["", f"## {name}: {status}", "", "```", tail, "```"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def start(root, prefix, solution):
    """Record HEAD as the base, build it, and keep its warnings and its failed tests."""
    if record_start(root, relative(solution, root) if solution else None) is None:
        print("checks.py: --start needs a git repository with a commit", file=sys.stderr)
        return 2
    commit, how = find_base(root)
    print(f"start: the base of this item is {commit[:9]} ({how})", flush=True)
    skip = leftovers(root)
    dirty = [p for p in changed_files(root, commit) or [] if relative(p, top_of(root)) not in skip
             and not (p.is_relative_to(root) and ignored(relative(p, root), NO_TEST_READS))]
    if dirty:
        print("start: there are changes since the base already, so this run records no old faults. The full run builds the base when it must")
        return 0
    checks, _, _ = dotnet_checks(root, None, None, True, chosen=solution)
    with Base(root, commit, prefix) as base:
        for check in checks:
            inside = members(check.target) if check.target.suffix in (".sln", ".slnx") else {check.target}
            if check.kind == "build":
                clean = not (base.top / "artifacts" / "obj").exists() and not any(next(p.parent.glob("obj/**/*.dll"), None) for p in inside)
                words = [w for w in check.command if w != "-warnaserror"] + ([] if clean else ["--no-incremental"])
                code, output = run(check.folder, "build", words, prefix)  # old output would hide warnings
                print(f"build: {'pass' if code == 0 else 'fail'}", flush=True)
                if code != 0:
                    print(short(root, "start-build", output))
                    return 1
                base.record(relative(check.target, root), build=output)
            elif check.kind == "test":
                runner = Runner(root, None, prefix)
                with tempfile.TemporaryDirectory(prefix="checks-results-") as results:
                    options = runner.test_options(check, check.folder, results)
                    code, output = run(check.folder, "test", [*check.command, *options, "--no-build"], prefix, START_TEST_SECONDS)
                    if code is None:
                        print(f"test: not done after {START_TEST_SECONDS} s. A test that fails later runs on the base by itself")
                        continue
                    base.record(None, tests=(code, output), results=pathlib.Path(results))
                    clear = code == 0 or failed_tests(output, pathlib.Path(results), base.top) is not None
                print(f"test: {len([t for t in base.data['tests'].values() if t])} tests fail before the change" if clear
                      else "test: the result is not clear. A test that fails later runs on the base by itself", flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd())
    parser.add_argument("--out", type=pathlib.Path, default=None, help="default: <root>/checks.md")
    parser.add_argument("--only", default="", help="comma-separated check names")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--full", action="store_true", help="all tests, and all format rules for the changed files, for the end of an item")
    parser.add_argument("--start", action="store_true", help="before the first change: record the base and its old faults")
    parser.add_argument("--base", help="the commit to compare with, for example origin/main. Default: the script finds it")
    parser.add_argument("--solution", type=pathlib.Path, help="the solution to build, when the script cannot choose")
    parser.add_argument("--fresh", action="store_true", help="--full, and do not count an earlier pass again")
    args = parser.parse_args(argv)
    signal.signal(signal.SIGTERM, stopped)
    root, full = args.root.resolve(), args.full or args.fresh
    out = (args.out or (root / "checks.md")).resolve()
    prefix, globs, tests_for = build_facts(root)
    globs = NO_TEST_READS if full else globs  # a setting of the project cannot make the full run smaller
    solution = args.solution and (args.solution if args.solution.is_absolute() else root / args.solution).resolve()
    if solution and not (solution.is_file() and solution.is_relative_to(root)):
        parser.error(f"--solution: {args.solution} is not a file in {root}")
    base, how = find_base(root, args.base)
    changed = changed_files(root, base) if base else None
    if args.base and changed is None:
        parser.error(f"git cannot compare with the base {args.base!r}")
    fallback = None
    try:
        if args.start:
            return start(root, prefix, solution)
        if changed is not None:
            hint = read_json(git_path(root, "checks-start.json")).get("solution")
            fallback = root / hint if hint and (root / hint).is_file() else None
            extra = leftovers(root)
            changed = [p for p in changed if p != out and relative(p, top_of(root)) not in extra]
        dotnet, scope, gap = dotnet_checks(root, base, changed, full, globs, tests_for, solution, fallback)
    except NoChoice as error:
        parser.error(str(error))
    checks = [*dotnet, *plan(root)]
    if base:
        scope = f"compared with {how} ({base[:9]}). {scope}".removesuffix(" ")
    has_dotnet = bool(find(root, [*PROJECT_FILES, "*.sln", "*.slnx"], 8))
    has_checks = bool(checks or has_dotnet)
    wanted = {w.strip() for w in args.only.split(",") if w.strip()}
    known = {"locks"} | {c.name for c in checks} | {c.name.split("-")[0] for c in checks} | ({"build", "test", "format"} if has_dotnet else set())
    if wanted - known:
        parser.error(f"--only: no check with the name {', '.join(sorted(wanted - known))}")
    if wanted:
        checks = [c for c in checks if c.name in wanted or c.name.split("-")[0] in wanted]
    if args.list:
        for check in checks:
            print(f"{check.name}\t{' '.join(check.command)}\t({check.reason})")
        print(f"scope: {scope}")
        return 0
    results = []
    bad = lock_changes(root) if not wanted or "locks" in wanted else None
    if bad is not None:
        results.append(("locks", ["speclock", "check"], "fail" if bad else "pass", "\n".join(bad), 0, ""))
        print(f"locks: {results[-1][2]}")
    top = git(root, "rev-parse", "--show-toplevel")
    skip, place = set(), ""
    if top:
        place = os.path.relpath(root, pathlib.Path(top.rstrip("\n")).resolve())
    if top and out.is_relative_to(pathlib.Path(top.rstrip("\n")).resolve()):
        skip.add(out.relative_to(pathlib.Path(top.rstrip("\n")).resolve()).as_posix())
    passes = Passes(root)
    first = file_state(root, skip)
    with Base(root, base, prefix) if base else contextlib.nullcontext() as compare:
        runner = Runner(root, compare, prefix, full)
        for check in checks:
            state = file_state(root, skip)
            # A quick build compiles less, so its pass does not count for a full run.
            kinds = [f"{'full' if full else 'quick'} {check.name}", f"full {check.name}", f"quick {check.name}"] if check.kind == "build" else [check.name]
            keys = [pass_key(state, place, k, check.command, globs, b) for k in kinds for b in ("", base)] if state is not None else []
            earlier = next((passes.data[k] for k in keys[:4 if len(kinds) > 1 else 2] if k in passes.data), None)
            if earlier is not None and not args.fresh:
                results.append((*check[:2], "pass", "", None, earlier.get("note", "")))
                print(f"{check.name}: pass (same files as an earlier pass)", flush=True)
                continue
            began = time.monotonic()
            status, text, output = runner.run(check)
            seconds = time.monotonic() - began
            # The list of new faults is enough. The end of the output also has the old ones.
            tail = "\n".join(filter(None, [text, short(root, check.name, output, 0 if text else TAIL_LINES)])) if status == "fail" else ""
            results.append((*check[:2], status, tail, seconds, text))
            print(f"{check.name}: {status} ({round(seconds)} s){' ' + text.splitlines()[0] if text and not tail else ''}", flush=True)
            if status == "fail":
                print(tail, flush=True)
                for key in keys:
                    passes.drop(key)
            elif keys and file_state(root, skip) == state:
                if not runner.gaps:  # a run that could not compare must try again
                    passes.add(keys[1] if text else keys[0], {"note": text})
    gaps = [*([gap] if gap else []), *runner.gaps]
    write_report(out, root, results, ci_declared=ci_commands(root) is not None, scope=". ".join([scope, *(f"NOT COMPLETE: {g}" for g in gaps)]))
    if scope:
        print(f"Scope: {scope}")
    print(f"Wrote {out}")
    failed = [r[0] for r in results if r[2] == "fail"]
    # The last line gives the result, also when an agent reads only the end of the output.
    for reason in gaps:
        print(f"NOT COMPLETE, and no proof for land.py: {reason}")
    print(f"RESULT: {'FAIL: ' + ', '.join(failed) if failed else 'pass, but not complete' if gaps else 'pass' if results else 'no check applies'}", flush=True)
    receipts = Receipts(root)
    if failed:
        if first is not None:
            receipts.drop(content_key(first))
        return 1
    if not wanted and has_checks and not gaps and place == "." and first is not None and file_state(root, skip) == first:
        value = {"full": full or not base, "fresh": all(r[4] is not None for r in results), "base": base}
        old = receipts.data.get(content_key(first), {})
        if (value["full"], value["fresh"]) >= (old.get("full", False), old.get("fresh", False)):
            receipts.add(content_key(first), value)
    return 0


def stopped(*_):
    """The Bash tool stops a command after 2 minutes, unless the agent sets its timeout."""
    print("checks.py: stopped before the end. Run the same command again with a longer timeout of the Bash tool (600000). "
          "The checks that passed count again", flush=True)
    raise SystemExit(1)


if __name__ == "__main__":
    sys.exit(main())
