"""The commit where a change starts, and the faults that were there before the change. checks.py uses this module.

A check fails only for a new fault. A fault is old when the base commit has it too:
- A warning of the build: compare with the build of `checks.py --start`. Without it, the full run builds the base one
  time. The quick run then counts only a warning on a changed line as new, and it reports how many it did not compare.
- A failed test: compare with the tests of `checks.py --start`, or run that test on the base commit one time, in
  a temporary worktree. The test is old only when its message is the same too.
- A format fault: run the quick format check on the base version of the file.
Python 3.12 or later, standard library only.
"""
import collections
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ElementTree

from checks_affected import all_staged, git, ignored

FACTS = ".claude/rules/delivery.md"
SNAPSHOTS = ["*.received.*"]  # a failed snapshot test writes these files
FAULT = re.compile(r"^[ \t]*(?P<file>[^\s(:][^\n]*?)?(?:\((?P<line>\d+)[\d,]*\))?[ \t]*: (?P<level>warning|error)"
                   r"(?: (?P<code>[A-Za-z][\w-]*))? ?: (?P<text>.*?)(?: \[(?P<project>[^\]\n]+)\])?[ \t]*$", re.MULTILINE)
WHITESPACE_CODES = {"WHITESPACE", "ENDOFLINE", "FINALNEWLINE", "CHARSET"}  # the codes of `dotnet format whitespace`
VSTEST_FAILED = re.compile(r"^\s*Failed!\s+- Failed:\s+(\d+),", re.MULTILINE)
PLATFORM_FAILED = re.compile(r"^\s+failed: (\d+)\s*$", re.MULTILINE)
PLATFORM_TEST = re.compile(r"^failed (.+) \((?:\d+(?:\.\d+)?(?:ms|s|m|h|d) ?)+\)\n((?:(?!failed ).*\n?)*)", re.MULTILINE)
TEST_RUN = re.compile(r"^\s*(?:Test run for|Running tests from) (.+?)\.(?:dll|exe)\b", re.MULTILINE)
VSTEST_RESULT = re.compile(r"^\s*(?:Passed|Failed|Skipped)!\s+- Failed:|^\s*No test (?:is available|matches)", re.MULTILINE)
NOT_CLEAR = re.compile(r"run (?:was )?aborted|test ?host process .*(?:crashed|exited)|: error (?!TESTERROR)|^\s+error: [1-9]",
                       re.IGNORECASE | re.MULTILINE)
Fault = collections.namedtuple("Fault", "file line code text level")


def execute(command, cwd, timeout):
    """Run one command and its child processes. Return (exit code, output). The exit code is None after a timeout."""
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", MSBUILDDISABLENODEREUSE="1", CI="true",
               DOTNET_CLI_UI_LANGUAGE="en", DOTNET_NOLOGO="1")
    group = os.name != "nt"
    with tempfile.TemporaryFile() as sink:  # not a pipe: a process that stays behind would keep a pipe open
        proc = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT,
                                env=env, start_new_session=group)
        try:
            code = proc.wait(timeout)
        except subprocess.TimeoutExpired:
            code = None
        finally:
            if proc.poll() is None:
                for kind in (signal.SIGTERM, signal.SIGKILL) if group else (None,):
                    try:
                        os.killpg(proc.pid, kind) if group else proc.kill()
                    except ProcessLookupError:
                        break
                    try:
                        proc.wait(5)
                    except subprocess.TimeoutExpired:
                        pass
        sink.seek(0)
        return code, sink.read().decode("utf-8", "replace").strip()


# The base commit
def settings(text):
    """The lines "- Name: value" of the section "## Code workflow", with names in lower case."""
    found = {}
    section = re.search(r"^##[ \t]+Code workflow[ \t]*$(.*?)(?=^##[ \t]|\Z)", text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    for line in (section.group(1).splitlines() if section else []):
        name, separator, value = line.strip().lstrip("-* ").partition(":")
        if separator:
            found[name.strip().lower()] = value.strip().strip("`")
    process = re.search(r"^##[ \t]+Process[ \t]*$(.*?)(?=^##[ \t]|\Z)", text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    found["autonomous"] = bool(process and re.search(r"\bautonomous\b", process.group(1), re.IGNORECASE))
    return found


def trunk_of(root, facts):
    """Return (remote, trunk name, the remote branch as git names it)."""
    remote = facts.get("remote") or "origin"
    name = facts.get("trunk")
    if not name:
        head = git(root, "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD")
        name = head.strip().split("/", 1)[1] if head else "main"
    return remote, name, f"refs/remotes/{remote}/{name}"


def git_path(root, name, shared=False):
    """The path of a file of this script in the git folder of the worktree, or of the repository. None without git."""
    path = git(root, "rev-parse", "--path-format=absolute", *(["--git-common-dir"] if shared else ["--git-path", name]))
    return None if path is None else pathlib.Path(path.rstrip("\n")) / (name if shared else "")


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path, data):
    if path:
        temporary = path.with_suffix(f".{os.getpid()}.tmp")
        temporary.write_text(json.dumps(data), encoding="utf-8")
        os.replace(temporary, path)


def commit_of(root, name):
    return (git(root, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") or "").strip() or None


def older(root, first, second):
    """True when the commit first is an ancestor of the commit second, or the same commit."""
    return git(root, "merge-base", "--is-ancestor", first, second) is not None


def find_base(root, given=None):
    """Return (commit where the change starts, how we know it). The commit is None when it is not known."""
    fork = lambda ref: (git(root, "merge-base", "HEAD", ref) or "").strip() or None  # noqa: E731
    if given:
        commit = commit_of(root, given)
        return (fork(commit) or commit if commit else None), given
    path = root / FACTS
    remote, name, ref = trunk_of(root, settings(path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""))
    current = (git(root, "symbolic-ref", "--short", "-q", "HEAD") or "").strip()
    local = [f"refs/heads/{b}" for b in dict.fromkeys((name, "main", "master")) if b != current]
    for branch in (ref, f"refs/remotes/{remote}/master", *local):
        if commit_of(root, branch) and fork(branch):
            return fork(branch), branch.removeprefix("refs/remotes/").removeprefix("refs/heads/")
    start = read_json(git_path(root, "checks-start.json")).get("commit")  # work on the trunk itself, without a remote
    if start and commit_of(root, start) and older(root, start, "HEAD"):
        return start, "checks.py --start"
    return None, ""


def record_start(root, solution):
    """Write HEAD as the start of this item. A start of the same work branch stays. Return the commit."""
    path = git_path(root, "checks-start.json")
    head, branch = commit_of(root, "HEAD"), (git(root, "symbolic-ref", "--short", "-q", "HEAD") or "").strip()
    if path is None or head is None:
        return None
    old = read_json(path)
    facts = root / FACTS
    trunk = trunk_of(root, settings(facts.read_text(encoding="utf-8", errors="ignore") if facts.is_file() else ""))[1]
    if old.get("branch") == branch and branch not in ("", "main", "master", trunk) and commit_of(root, old["commit"]) \
            and older(root, old["commit"], head):
        head = old["commit"]
    write_json(path, {"commit": head, "branch": branch, "solution": solution or old.get("solution")})
    return head


# The faults in the output of a tool
def top_of(root):
    return pathlib.Path((git(root, "rev-parse", "--show-toplevel") or str(root)).rstrip("\n")).resolve()


def read_faults(output, top, cwd):
    """The warnings and errors of a build or a format check, each one time, with paths from the top folder."""
    seen = {}
    for match in FAULT.finditer(output):
        name = (match["file"] or "").strip()
        full = os.path.normpath(os.path.join(cwd, name.replace("\\", "/"))) if re.search(r"[\\/.]", name) else name
        inside = os.path.isabs(full) and pathlib.Path(full).is_relative_to(top)  # a path outside stays complete
        shown = os.path.relpath(full, top).replace(os.sep, "/") if inside else full
        text = match["text"].replace(f"{top}{os.sep}", "")
        seen.setdefault((match[0].strip()), Fault(shown, int(match["line"] or 0), match["code"] or "", text, match["level"]))
    return list(seen.values())


def count(faults):
    return collections.Counter((f.file, f.code, f.text) for f in faults)


def leftovers(root):
    """The files of failed snapshot tests that git does not track, from the top folder."""
    top = top_of(root)
    names = (git(top, "ls-files", "--others", "--exclude-standard", "-z") or "").split("\0")
    return {name for name in names if name and ignored(name, SNAPSHOTS)}


class Lines:
    """The lines of each file that the change added or changed."""

    OPTIONS = ("--unified=0", "--no-color", "--no-ext-diff", "--no-textconv")

    @staticmethod
    def ranges(diff):
        found = re.findall(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff or "", re.MULTILINE)
        return {n for start, size in found for n in range(int(start), int(start) + int(size or 1))}

    def __init__(self, top, base):
        self.top, self.base, self.known = top, base, {}
        with all_staged(top) as env:
            rows = (git(top, "diff", "--cached", "--name-status", "--find-renames", "--diff-filter=R", "-z", base, "--", env=env) or "").split("\0")
            self.old_name = {new: old for _, old, new in zip(rows[::3], rows[1::3], rows[2::3])}
            for new, old in self.old_name.items():
                self.known[new] = self.ranges(git(top, "diff", "--cached", *self.OPTIONS, "--find-renames", base, "--", old, new, env=env))

    def has(self, fault):
        """True when the fault is on a changed line, or in a new file."""
        if fault.file.startswith("..") or os.path.isabs(fault.file):
            return False  # a file of a package or of the SDK
        if fault.file not in self.known:
            old = git(self.top, "cat-file", "-e", f"{self.base}:{fault.file}") is not None
            self.known[fault.file] = self.ranges(git(self.top, "diff", *self.OPTIONS, "--no-renames", self.base, "--", fault.file)) if old else None
        lines = self.known[fault.file]
        if lines is None:  # not on the base: a new file, and not a file that the build makes
            return (self.top / fault.file).is_file() and git(self.top, "check-ignore", "--quiet", "--", fault.file) is None
        return fault.line in lines


def split(faults, before, lines):
    """Return (new, old, not compared). before: the count of each fault on the base, or None when it is not known."""
    new, old, unclear = [], [], []
    groups = collections.defaultdict(list)
    for fault in faults:
        groups[fault.file, fault.code, fault.text].append(fault)
    for key, group in groups.items():
        group.sort(key=lambda f: not lines.has(f))
        if before is not None:
            extra = max(0, len(group) - before[(lines.old_name.get(key[0], key[0]), *key[1:])])
            new += group[:extra]
            old += group[extra:]
        else:
            for fault in group:
                (new if lines.has(fault) else unclear).append(fault)
    return new, old, unclear


def plain(text, top):
    """A message without paths, IDs, times, and ports, to compare two runs. Only the first line of a long message,
    because a snapshot test shows the complete text."""
    rows = [row.strip() for row in text.splitlines() if row.strip()]
    shown = "\n".join(rows if len(rows) <= 10 else rows[:1]).replace(str(top), "<top>")
    shown = re.sub(r"((?:localhost|\d+\.\d+\.\d+\.\d+|\[[\da-f:]+\]|://[\w.-]+):)\d+\b", r"\1#", shown)
    return re.sub(r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}|\d{4}-\d\d-\d\d[T ][\d:.]+", "#", shown)


def failed_tests(output, results, top):
    """The failed tests as {"assembly|Class.Method|test name": message}, or None when the output is not clear."""
    found = []
    if NOT_CLEAR.search(re.sub(r"^.*TESTERROR.*$", "", output, flags=re.MULTILINE)):
        return None
    for path in sorted(results.glob("**/*.trx")):
        try:
            tree = ElementTree.parse(path).getroot()
        except ElementTree.ParseError:
            return None
        space = tree.tag.partition("}")[0] + "}"
        methods = {}
        for test in tree.iter(f"{space}UnitTest"):
            method = test.find(f"{space}TestMethod")
            if method is not None:
                stem = re.split(r"[\\/]", method.get("codeBase") or test.get("storage") or "")[-1].rsplit(".", 1)[0]
                name = re.split(r"[(,]", method.get("name", ""))[0].split(".")[-1]
                methods[test.get("id")] = f"{stem}|{method.get('className', '').split(',')[0]}.{name}"
        for result in tree.iter(f"{space}UnitTestResult"):
            if result.get("outcome") in ("Failed", "Error", "Timeout", "Aborted"):
                where = methods.get(result.get("testId"), "|")
                found.append((f"{where}|{result.get('testName')}", plain(result.findtext(f".//{space}Message") or "", top)))
    if "Test run for" in output and len(VSTEST_RESULT.findall(output)) < output.count("Test run for"):
        return None  # a test project gave no result
    expected = sum(int(n) for n in VSTEST_FAILED.findall(output))
    if not found:
        for name, block in PLATFORM_TEST.findall(output):
            stem = re.search(r"^\s+from .*?([^\\/]+)\.(?:dll|exe)\b", block, re.MULTILINE)
            method = re.split(r"[ (]", name)[0].split(".")[-1]
            where = re.search(rf"^\s+at ([\w.+`]+)\.{re.escape(method)}\(", block, re.MULTILINE)
            found.append((f"{stem[1] if stem else ''}|{where[1] if where else ''}.{method}|{name}", plain(re.split(r"^\s+(?:from|at) ", block, flags=re.MULTILINE)[0], top)))
        expected = sum(int(n) for n in PLATFORM_FAILED.findall(output))
    return dict(found) if found and len(found) == expected else None


class Base:
    """The faults of the base commit. Each worktree of the repository shares them (checks-old-faults.json)."""

    def __init__(self, root, commit, prefix=()):
        self.root, self.commit, self.prefix = root, commit, list(prefix)
        self.top, self.path = top_of(root), git_path(root, "checks-old-faults.json", shared=True)
        self.lines, self.parent = Lines(self.top, commit), None
        self.data = {"warnings": {}, "tests": {}, "suites": []} | read_json(self.path).get(commit, {})

    def save(self):
        if self.path:
            everything = read_json(self.path)
            kept = dict(list(everything.items())[-9:])  # the last commits only
            kept[self.commit] = self.data
            write_json(self.path, kept)

    def folder(self):
        """A worktree of the base commit, as the folder that matches root, or None when git cannot make it."""
        if self.parent is None:
            place = "/var/tmp" if os.access("/var/tmp", os.W_OK) else None  # /tmp can be in memory, and a build is large
            self.parent = pathlib.Path(tempfile.mkdtemp(prefix="checks-base-", dir=place)).resolve()
            if git(self.top, "-c", f"core.hooksPath={os.devnull}", "worktree", "add", "--quiet", "--detach",
                   str(self.parent / "tree"), self.commit) is None:
                return None
        folder = self.parent / "tree" / self.root.relative_to(self.top)
        return folder if folder.is_dir() else None

    def close(self):
        if self.parent:
            git(self.top, "worktree", "remove", "--force", "--force", str(self.parent / "tree"))
            shutil.rmtree(self.parent, ignore_errors=True)
            self.parent = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def warnings(self, target, output, command=None, timeout=None):
        """(new, old, not compared) warnings in the output of a build of this target. command(base folder) gives the
        folder and the command to build the base, when the warnings there are not known. problem tells why that failed."""
        self.problem = ""
        faults = [f for f in read_faults(output, self.top, self.root) if f.level == "warning"]
        if faults and target not in self.data["warnings"] and command and not (self.folder() and (self.folder() / target).exists()):
            self.problem = f"{target} is not on the base commit, so nothing compared its warnings"
        elif faults and target not in self.data["warnings"] and command:
            print(f"  build the base commit {self.commit[:9]} one time, to compare the warnings", flush=True)
            folder, words = command(self.folder())
            code, text = execute([*self.prefix, *words], folder, timeout)
            if code == 0:
                self.record(target, build=text, top=self.parent / "tree", root=self.folder())
            else:
                last = next((row for row in text.splitlines() if ": error" in row), "it did not end")
                self.problem = f"the base commit does not build in a clean folder, so nothing compared the warnings of {target}: {last.strip()}"
        known = self.data["warnings"].get(target)
        before = None if known is None else collections.Counter({tuple(row[:3]): row[3] for row in known})
        return split(faults, before, self.lines)

    def format_faults(self, output, command, timeout):
        """(new, old, not compared) faults of a format check. command(files) gives the quick format check."""
        faults = read_faults(output, self.top, self.root)
        simple = [f for f in faults if f.code in WHITESPACE_CODES]
        before = collections.Counter()
        files = sorted({self.lines.old_name.get(f.file, f.file) for f in simple})
        files = [name for name in files if git(self.top, "cat-file", "-e", f"{self.commit}:{name}") is not None]
        folder = self.folder() if files else None
        if folder:
            names = [os.path.relpath(self.top / name, self.root).replace(os.sep, "/") for name in files]
            _, text = execute([*self.prefix, *command(names)], folder, timeout)
            before = count(read_faults(text, self.parent / "tree", folder))
        first = split(simple, before, self.lines)
        second = split([f for f in faults if f.code not in WHITESPACE_CODES], None, self.lines)
        return [a + b for a, b in zip(first, second)]

    def tests(self, failed, projects, command, timeout):
        """Split {test: message} into (new, old). Run a test on the base only when its result there is not known.

        projects: the test projects. command(project, tests, results folder) gives the folder and the test command.
        """
        known, ask = self.data["tests"], collections.defaultdict(list)
        by_name = {p.stem.casefold(): p for p in projects}
        for test in failed:
            stem, method, _ = test.split("|", 2)
            project = by_name.get(stem.casefold())
            if test not in known and stem not in self.data["suites"] and project and self.has_test(method):
                ask[project].append(test)
        for project, tests in ask.items():
            folder = self.folder()
            path = folder / project.relative_to(self.root) if folder and project.is_relative_to(self.root) else None
            if path is None or not path.is_file():
                continue
            print(f"  {len(tests)} failed tests of {project.stem}: run them on the base commit {self.commit[:9]}", flush=True)
            results = self.parent / f"results-{project.stem}"
            place, words = command(path, tests, results)
            code, output = execute([*self.prefix, *words], place, timeout)
            before = {} if code == 0 else failed_tests(output, results, self.parent / "tree")
            if before is None:
                print("  the run on the base commit gave no clear result, so these failures count as new", flush=True)
                continue
            known.update({test: before.get(test) for test in tests})
            self.save()
        old = {test: text for test, text in failed.items() if text and known.get(test) == text}
        return {test: text for test, text in failed.items() if test not in old}, old

    def has_test(self, method):
        """True when the class and the method of this test are in the code of the base commit."""
        names = [part for part in re.split(r"[.+`]", method)[-2:] if part and not part.isdigit()]
        return bool(names) and all(git(self.top, "grep", "--quiet", "--word-regexp", "--fixed-strings", "-e", name, self.commit,
                                       "--", "*.cs", "*.fs", "*.vb") is not None for name in names)

    def record(self, target, build=None, tests=None, results=None, top=None, root=None):
        """Keep the warnings and the failed tests of a run on the files of the base commit."""
        if build is not None:
            warnings = [f for f in read_faults(build, top or self.top, root or self.root) if f.level == "warning"]
            self.data["warnings"][target] = [[*key, number] for key, number in count(warnings).items()]
        if tests is not None:
            code, output = tests
            failed = {} if code == 0 else failed_tests(output, results, self.top)
            if failed is not None:
                self.data["tests"].update(failed)
                suites = {re.split(r"[\\/]", name)[-1] for name in TEST_RUN.findall(output)}
                self.data["suites"] = sorted(suites | set(self.data["suites"]))
        self.data["time"] = time.time()
        self.save()
