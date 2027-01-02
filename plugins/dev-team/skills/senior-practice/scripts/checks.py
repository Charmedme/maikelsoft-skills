#!/usr/bin/env python3
"""Find the build, test, format, and lint tools of a repository, run them, and write one checks file.

    python3 checks.py                         # the current folder, write checks.md
    python3 checks.py --root <repo> --out <file>
    python3 checks.py --only build,test       # run some checks only
    python3 checks.py --list                  # show the checks that apply, run nothing
    python3 checks.py --affected --base <ref> # only the test projects that the change since <ref> can break
    python3 checks.py --fresh                 # do not count an earlier pass again

Checks (each runs only when the repository has the tool):
    locks    the locked test files of .dev-flow/spec-lock.json did not change
    build    dotnet build -warnaserror (a .sln, .slnx, or .csproj file)
    test     dotnet test
    format   dotnet format --verify-no-changes
    npm      npm run build, npm test, npm run lint (scripts in package.json that exist)
    tsc      npx tsc --noEmit (a tsconfig.json file)
    docker   hadolint (a Dockerfile, when hadolint is installed)
    k8s      kubeconform (Kubernetes manifests, when kubeconform is installed)
    ci-N     each command in the section "## CI checks" of docs/dev-team/conventions.md. A bullet
             with the command in backticks is one command. The project lists here what its pipeline
             runs beyond the checks above (for example an analyzer step). This script names no
             analyzer. Without the section, the output file says that the parity with the pipeline
             is not known.

--affected follows the project references of .NET from each changed file (also uncommitted and new
files) to the test projects. It runs all tests when it cannot be sure: a changed file outside each
project, a shared build file, a submodule, or a reference with a variable. The format check reads the changed C#
files only. The other checks do not change. The full suite must still run at the end of an item.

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
Exit code: 1 when a check fails or its tool is missing, 2 for a wrong option, else 0. Do not send the output through another
command such as tail: then the shell gives the exit code of that command.

Python 3.12 or later, standard library only.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

from checks_affected import affected_tests, changed_files, git, ignored

SKIP_DIRS = {".git", "bin", "obj", "node_modules", "dist", ".angular", "TestResults", "coverage"}
TAIL_LINES = 15
TIMEOUT_SECONDS = {"build": 900, "test": 1800, "format": 600}
DEFAULT_TIMEOUT = 900
QUEUE_FACTOR = 3  # the wait in a queue counts in the time limit
PASS_HOURS = 24
# Work files of the flows. No build and no test reads them.
NO_TEST_READS = ["docs/work/**", ".dev-team/**", ".dev-flow/**", "docs/dev-team/**"]


def find(root, patterns, max_depth=4):
    """Return the files below root that match one of the glob patterns, skipping build folders."""
    hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = pathlib.Path(dirpath).relative_to(root)
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        if len(rel.parts) >= max_depth:
            dirnames[:] = []
        for name in filenames:
            if any(pathlib.PurePath(name).match(p) for p in patterns):
                hits.append(pathlib.Path(dirpath) / name)
    return sorted(hits)


def dotnet_target(root):
    """Return the solution or project file to build, or None. One solution at the top wins."""
    top = sorted(list(root.glob("*.slnx")) + list(root.glob("*.sln")))
    if len(top) == 1:
        return top[0]
    if top:
        return None  # more than one solution: let the human choose
    projects = find(root, ["*.csproj"])
    return projects[0] if len(projects) == 1 else None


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


def testing_platform(root):
    """True when global.json selects Microsoft.Testing.Platform: dotnet test then needs --project or --solution."""
    path = root / "global.json"
    if not path.is_file():
        return False
    return bool(re.search(r'"runner"\s*:\s*"Microsoft\.Testing\.Platform"', path.read_text(encoding="utf-8-sig", errors="ignore")))


def test_command(root, target):
    if target is None:
        return ["dotnet", "test"]
    name = str(target.relative_to(root))
    if not testing_platform(root):
        return ["dotnet", "test", name]
    return ["dotnet", "test", "--solution" if target.suffix in (".sln", ".slnx") else "--project", name]


def narrow(root, checks, base, globs, tests_for=(), out=None):
    """Replace the .NET test and format checks by checks of the change. Return (checks, reason)."""
    changed = changed_files(root, base)
    if changed is None:
        print(f"checks.py: git cannot compare with the base {base!r}", file=sys.stderr)
        raise SystemExit(2)
    changed = [p for p in changed if p != out]  # the report of an earlier run
    tests, reason = affected_tests(root, changed, globs, tests_for)
    result = []
    for name, command, why in checks:
        if name == "test" and tests is not None:
            result += [(f"test-{p.stem}", test_command(root, p), "affected") for p in tests]
        elif name == "format" and tests is not None:
            sources = [p.relative_to(root).as_posix() for p in changed if p.suffix == ".cs" and p.is_file() and p.is_relative_to(root)]
            if sources:
                result.append((name, [*command, "--include", *sources], "changed files"))
        else:
            result.append((name, command, why))
    return result, reason if tests is not None else f"all tests: {reason}"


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
    index = git(root, "rev-parse", "--path-format=absolute", "--git-path", "index")
    if index is None:
        return None
    with tempfile.TemporaryDirectory() as folder:
        copy = pathlib.Path(folder) / "index"
        source = pathlib.Path(index.rstrip("\n"))
        if source.is_file():
            shutil.copyfile(source, copy)
            shutil.copystat(source, copy)  # git compares this time with the files to find a quick edit
        env = dict(os.environ, GIT_INDEX_FILE=str(copy))
        top = git(root, "rev-parse", "--show-toplevel")
        if top is None or git(top.rstrip("\n"), "add", "--all", env=env) is None:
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
    return [row for row in listing.split("\0") if row and row.split("\t", 1)[1] not in skip]


def pass_key(state, place, name, command, globs):
    """The fingerprint of one check. A command of the project can read each file, so it gets the full list."""
    rows = state if name.startswith("ci-") else [r for r in state if not ignored(r.split("\t", 1)[1], globs)]
    data = json.dumps([place, name, command, rows])
    return hashlib.sha256(data.encode("utf-8", "surrogateescape")).hexdigest()


def content_key(state):
    """The fingerprint of all files, without the logs of the flows. The settings of the project do not change it."""
    rows = [r for r in state if not ignored(r.split("\t", 1)[1], ["docs/work/**", ".dev-team/**"])]
    return hashlib.sha256("\0".join(rows).encode("utf-8", "surrogateescape")).hexdigest()


class Passes:
    """The earlier passes of this worktree."""

    name = "checks-passes.json"

    def __init__(self, root):
        path = git(root, "rev-parse", "--path-format=absolute", "--git-path", self.name)
        self.path = pathlib.Path(path.rstrip("\n")) if path else None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8")) if self.path else {}
        except (OSError, ValueError):
            data = {}
        limit = time.time() - PASS_HOURS * 3600
        self.data = {k: v for k, v in data.items() if (v["time"] if isinstance(v, dict) else v) > limit}

    def add(self, key, value=None):
        self.data[key] = time.time() if value is None else dict(value, time=time.time())
        self.save()

    def drop(self, key):
        if self.data.pop(key, None) is not None:
            self.save()

    def save(self):
        if self.path:
            temporary = self.path.with_suffix(f".{os.getpid()}.tmp")
            temporary.write_text(json.dumps(self.data), encoding="utf-8")
            os.replace(temporary, self.path)


class Receipts(Passes):
    """The runs where each check passed, by content_key. land.py reads them."""

    name = "checks-receipts.json"


def plan(root):
    """Return the list of (name, command, reason) for the checks that apply to this repository."""
    checks = []
    has_dotnet = bool(find(root, ["*.csproj", "*.sln", "*.slnx"]))
    if has_dotnet:
        target = dotnet_target(root)
        arg = [str(target.relative_to(root))] if target else []
        checks.append(("build", ["dotnet", "build", *arg, "-warnaserror", "--nologo"], ".NET project"))
        checks.append(("test", test_command(root, target), ".NET project"))
        checks.append(("format", ["dotnet", "format", *arg, "--verify-no-changes"], ".NET project"))
    package_json = root / "package.json"
    if package_json.is_file():
        try:
            scripts = json.loads(package_json.read_text(encoding="utf-8")).get("scripts", {})
        except ValueError:
            scripts = {}
        for script in ("build", "test", "lint"):
            if script in scripts:
                cmd = ["npm", "run", script] if script != "test" else ["npm", "test", "--", "--watch=false"]
                checks.append((f"npm-{script}", cmd, "package.json script"))
        if (root / "tsconfig.json").is_file():
            checks.append(("tsc", ["npx", "--no-install", "tsc", "--noEmit"], "tsconfig.json"))
    dockerfiles = find(root, ["Dockerfile", "*.Dockerfile"])
    if dockerfiles and shutil.which("hadolint"):
        checks.append(("docker", ["hadolint", *[str(p.relative_to(root)) for p in dockerfiles]], "Dockerfile"))
    manifests = [p for p in find(root, ["*.yaml", "*.yml"]) if "kind:" in p.read_text(encoding="utf-8", errors="ignore")
                 and "apiVersion:" in p.read_text(encoding="utf-8", errors="ignore")]
    if manifests and shutil.which("kubeconform"):
        checks.append(("k8s", ["kubeconform", "-strict", "-summary", *[str(p.relative_to(root)) for p in manifests]],
                       "Kubernetes manifests"))
    for number, command in enumerate(ci_commands(root) or [], start=1):
        checks.append((f"ci-{number}", command, 'section "CI checks" of conventions.md'))
    return checks


def run(root, name, command, prefix=()):
    """Run one check. Return (status, output)."""
    timeout = TIMEOUT_SECONDS.get(name.split("-")[0], DEFAULT_TIMEOUT) * (QUEUE_FACTOR if prefix else 1)
    if shutil.which(command[0]) is None and not (root / command[0]).exists():
        return "fail", f"{command[0]} is not installed, so this check did not run"
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", MSBUILDDISABLENODEREUSE="1", CI="true")
    try:
        proc = subprocess.run([*prefix, *command], cwd=root, capture_output=True, text=True, timeout=timeout, env=env)
    except OSError as error:
        return "fail", f"cannot start: {error}"
    except subprocess.TimeoutExpired:
        return "fail", f"timeout after {timeout} s"
    return ("pass" if proc.returncode == 0 else "fail"), (proc.stdout + proc.stderr).strip()


def short(root, name, output):
    """The last lines of the output. The full output of a failure goes to a log in the git folder."""
    lines = output.splitlines()
    if len(lines) <= TAIL_LINES:
        return output
    folder = git(root, "rev-parse", "--path-format=absolute", "--git-path", "checks-logs")
    note = f"({len(lines) - TAIL_LINES} earlier lines are not shown)"
    if folder:
        log = pathlib.Path(folder.rstrip("\n")) / f"{re.sub(r'[^A-Za-z0-9._-]', '_', name)}.log"
        log.parent.mkdir(exist_ok=True)
        log.write_text(output + "\n", encoding="utf-8")
        note = f"Full output: {log}"
    return "\n".join([note, *lines[-TAIL_LINES:]])


def write_report(out, root, results, ci_declared=True, scope=""):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        "# Checks",
        "",
        f"Run at {now} by `checks.py` in `{root}`.",
        "",
    ]
    if scope:
        lines += [f"Scope: {scope}.", ""]
    lines += [
        "| Check | Result | Seconds | Command |",
        "|-------|--------|---------|---------|",
    ]
    for name, command, status, _, seconds in results:
        shown = "same files as an earlier pass" if seconds is None else str(round(seconds))
        lines.append(f"| {name} | {status} | {shown} | `{' '.join(command)}` |")
    if not results:
        lines.append("| - | skipped | 0 | No build, test, or lint tool found. |")
    if not ci_declared:
        lines += ["", "CI parity: not known. `docs/dev-team/conventions.md` has no section `## CI checks`. "
                  "The pipeline can run checks that this file does not."]
    for name, _, status, tail, _ in results:
        if status != "pass" and tail:
            lines += ["", f"## {name}: {status}", "", "```", tail, "```"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd())
    parser.add_argument("--out", type=pathlib.Path, default=None, help="default: <root>/checks.md")
    parser.add_argument("--only", default="", help="comma-separated check names")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--affected", action="store_true", help="only the tests that the change can break")
    parser.add_argument("--base", help="with --affected: the commit to compare with, for example origin/main")
    parser.add_argument("--fresh", action="store_true", help="do not count an earlier pass again")
    args = parser.parse_args(argv)
    if args.affected != bool(args.base):
        parser.error("--affected and --base go together")
    root = args.root.resolve()
    out = (args.out or (root / "checks.md")).resolve()
    prefix, globs, tests_for = build_facts(root)
    checks, scope = plan(root), ""
    wanted = {w.strip() for w in args.only.split(",") if w.strip()}
    known = {"locks"} | {c[0] for c in checks} | {c[0].split("-")[0] for c in checks}
    if wanted - known:
        parser.error(f"--only: no check with the name {', '.join(sorted(wanted - known))}")
    if args.affected:
        checks, scope = narrow(root, checks, args.base, globs, tests_for, out)
    if wanted:
        checks = [c for c in checks if c[0] in wanted or c[0].split("-")[0] in wanted]
    if args.list:
        for name, command, reason in checks:
            print(f"{name}\t{' '.join(command)}\t({reason})")
        if scope:
            print(f"scope: {scope}")
        return 0
    results = []
    bad = lock_changes(root) if not wanted or "locks" in wanted else None
    if bad is not None:
        results.append(("locks", ["speclock", "check"], "fail" if bad else "pass", "\n".join(bad), 0))
        print(f"locks: {results[-1][2]}")
    top = git(root, "rev-parse", "--show-toplevel")
    skip, place = set(), ""
    if top:
        place = os.path.relpath(root, pathlib.Path(top.rstrip("\n")).resolve())
    if top and out.is_relative_to(pathlib.Path(top.rstrip("\n")).resolve()):
        skip.add(out.relative_to(pathlib.Path(top.rstrip("\n")).resolve()).as_posix())
    passes = Passes(root)
    first = file_state(root, skip)
    for name, command, _ in checks:
        state = file_state(root, skip)
        key = pass_key(state, place, name, command, globs) if state is not None else None
        if key and not args.fresh and key in passes.data:
            results.append((name, command, "pass", "", None))
            print(f"{name}: pass (same files as an earlier pass)")
            continue
        start = time.monotonic()
        status, output = run(root, name, command, prefix)
        seconds = time.monotonic() - start
        tail = short(root, name, output) if status == "fail" else ""
        results.append((name, command, status, tail, seconds))
        print(f"{name}: {status} ({round(seconds)} s)")
        if status == "pass" and key and file_state(root, skip) == state:
            passes.add(key)
        elif status == "fail":
            print(tail)
            if key:
                passes.drop(key)
    write_report(out, root, results, ci_declared=ci_commands(root) is not None, scope=scope)
    if scope:
        print(f"Scope: {scope}")
    print(f"Wrote {out}")
    receipts = Receipts(root)
    if any(r[2] == "fail" for r in results):
        if first is not None:
            receipts.drop(content_key(first))
        return 1
    if not wanted and known != {"locks"} and place == "." and first is not None and file_state(root, skip) == first:
        full = not args.affected or scope.startswith("all tests")
        base = None if full else (git(root, "rev-parse", f"{args.base}^{{commit}}") or "").strip()
        fresh = all(r[4] is not None for r in results)
        old = receipts.data.get(content_key(first), {})
        if (full, fresh) >= (old.get("full", False), old.get("fresh", False)):
            receipts.add(content_key(first), {"full": full, "fresh": fresh, "base": base})
    return 0


if __name__ == "__main__":
    sys.exit(main())
