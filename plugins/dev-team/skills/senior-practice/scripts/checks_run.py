"""Run one check of checks.py, and compare a failure with the base commit.

Python 3.12 or later, standard library only.
"""
import os
import pathlib
import re
import shutil
import tempfile

from checks_base import execute, failed_tests
from checks_dotnet import QUICK_FORMAT, home, is_test, members, relative, test_command

TIMEOUT_SECONDS = {"build": 900, "test": 1800, "format": 600}
DEFAULT_TIMEOUT = 900
QUEUE_FACTOR = 3  # the wait in a queue counts in the time limit
NO_SERVICE = re.compile(r"connection refused|failed to connect|docker is (?:either )?not running|name or service not known|"
                        r"unable to connect|network-related", re.IGNORECASE)
STYLE = re.compile(r"(?:SA|SX|IDE)\d+")  # StyleCop and the code style rules of .NET
SHOWN = 20  # the new faults of one check in the report


def time_limit(name, prefix=()):
    return TIMEOUT_SECONDS.get(name.split("-")[0], DEFAULT_TIMEOUT) * (QUEUE_FACTOR if prefix else 1)


def run(folder, name, command, prefix=(), limit=None):
    """Run one check. Return (exit code, output). The exit code is None when the check did not end."""
    limit = limit or time_limit(name, prefix)
    if shutil.which(command[0]) is None and not (folder / command[0]).exists():
        return None, f"{command[0]} is not installed, so this check did not run"
    try:
        code, output = execute([*prefix, *command], folder, limit)
    except OSError as error:
        return None, f"cannot start: {error}"
    return code, output if code is not None else f"{output}\ntimeout after {limit} s".strip()


class Runner:
    """Runs the checks one by one, and compares a failure with the base commit."""

    def __init__(self, root, base, prefix, full=False):
        self.root, self.base, self.prefix, self.full = root, base, prefix, full
        self.built = ""  # the output of the builds of this run
        self.broken = False  # a build of this run gave an error
        self.gaps = []  # what this run could not compare

    def test_options(self, check, folder, results, tests=()):
        """The options that a test command gets, and that the report does not show."""
        if "--project" in check.command or "--solution" in check.command:
            return []  # Microsoft.Testing.Platform: read the failures from the text
        names = sorted({t.split("|")[1] for t in tests})
        some = ["--filter", "|".join(f"FullyQualifiedName~{n}" for n in names)]
        return ["--logger", "trx", "--results-directory", str(results), *(some if 0 < len(names) <= 50 else [])]

    def is_built(self, check):
        """True when a build of this run made each test project of this check."""
        needed = members(check.target) & set(check.projects) if check.target.suffix in (".sln", ".slnx") else {check.target}
        stems = [p.stem for p in check.projects]
        return bool(needed) and all(stems.count(p.stem) == 1 and re.search(rf"^\s*{re.escape(p.stem)} -> ", self.built, re.MULTILINE) for p in needed)

    def limit(self, check):
        """The time limit. A solution runs its test projects one by one, so each test project gets the time of one."""
        solution = check.kind == "test" and check.target.suffix in (".sln", ".slnx")
        count = sum(is_test(p) for p in members(check.target) if p.is_file()) if solution else 1
        return time_limit(check.name, self.prefix) * max(count, 1)

    def run(self, check):
        """Return (status, text for the report, output)."""
        folder = check.folder or self.root
        if not check.kind:
            code, output = run(folder, check.name, check.command, self.prefix)
            return ("pass" if code == 0 else "fail"), "", output
        if check.kind == "test" and self.broken:
            return "fail", "", "not run, because the build failed"
        if check.kind == "build" and self.base:
            for project in check.compile:
                if project.is_file():
                    os.utime(project)  # the compiler shows a warning only when it compiles the project again
        with tempfile.TemporaryDirectory(prefix="checks-results-") as results:
            extra = []
            if check.kind == "test":
                extra = self.test_options(check, folder, results) + (["--no-build"] if self.is_built(check) else [])
            code, output = run(folder, check.name, [*check.command, *extra], self.prefix, self.limit(check))
            if check.kind == "build":
                self.built += output + "\n" if code == 0 else ""
                self.broken = self.broken or code != 0
            if not self.base or code is None or (code == 0 and check.kind != "build"):
                return ("pass" if code == 0 else "fail"), "", output
            if check.kind == "test":
                failed = failed_tests(output, pathlib.Path(results), self.base.top)
                if failed is None:
                    return "fail", "", output
                new, old = self.base.tests(failed, check.projects, self.base_test(check), time_limit(check.name, self.prefix))
                shown = [f"{t.split('|')[2]}: {text}" for t, text in new.items()]
                text = note(shown, old, (), "failed test")
                if any(NO_SERVICE.search(message) for message in old.values()):
                    text = text.replace("also on the base", "also on the base, and some cannot reach a service: start it to test them", 1)
                return ("fail" if new else "pass"), text, output
        if code != 0 and check.kind == "build":
            return "fail", "", output
        if check.kind == "build":
            build = (lambda f: (home(f, f / relative(check.target, self.root)), check.command)) if self.full else None
            groups = self.base.warnings(relative(check.target, self.root), output, build, time_limit("build", self.prefix))
            if groups[2] and self.base.problem:
                self.gaps.append(self.base.problem)
            again = {m for f in groups[0] for m in re.findall(rf"{re.escape(f.text)} \[([^\]\n]+?proj)(?:::[^\]\n]*)?\]", output)}
            for name in again:
                if os.path.isfile(name):
                    os.utime(name)  # the next build must show the new warning again
        else:
            quick = lambda files: [*QUICK_FORMAT, *files]  # noqa: E731
            groups = self.base.format_faults(output, quick, time_limit("format", self.prefix))
            if not any(groups):
                return "fail", "", output
        # A style rule that the project sets to a warning does not fail the check. As an error, it does.
        rows = [(f.level == "warning" and bool(STYLE.fullmatch(f.code)), f"{f.file}({f.line}): {f.level} {f.code}: {f.text}") for f in groups[0]]
        new, style = [text for light, text in rows if not light], [text for light, text in rows if light]
        return ("fail" if new else "pass"), note(new, *groups[1:], "warning" if check.kind == "build" else "fault", style), output

    def base_test(self, check):
        def command(project, tests, results):
            folder = self.base.folder() / (check.folder or self.root).relative_to(self.root)
            words = test_command(folder, project)
            return folder, words + self.test_options(check._replace(command=words), folder, results, tests)
        return command


def note(new, old, unclear, word, style=()):
    """The lines of the report about new and old faults. The first line is for the table."""
    parts = [f"{len(new)} new {word}(s)"] if new else []
    parts += [f"{len(old)} old {word}(s), also on the base"] if old else []
    parts += [f"{len(unclear)} {word}(s) on lines that did not change, not compared"] if unclear else []
    parts += [f"{len(style)} new style warning(s), only reported"] if style else []
    shown = [*new, *style]
    return "\n".join(["; ".join(parts), *shown[:SHOWN], *([f"... and {len(shown) - SHOWN} more"] if len(shown) > SHOWN else [])])
