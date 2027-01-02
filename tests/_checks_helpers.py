"""The test repository of test_checks.py and test_checks_base.py, with a fake dotnet."""
import contextlib
import io
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "shared"))
import checks  # noqa: E402
import checks_affected  # noqa: E402

TEST_PROJECT = '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup><PackageReference Include="MSTest" />{}</ItemGroup></Project>'
PROJECT = '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup>{}</ItemGroup></Project>'


SOLUTION = "<Solution>" + "".join(f'<Project Path="{p}" />' for p in (
    "src/Core/Core.csproj", "src/Shop/Shop.csproj", "src/Mail/Mail.csproj", "tests/Core.Tests/Core.Tests.csproj",
    "tests/Shop.Tests/Shop.Tests.csproj", "tests/Mail.Tests/Mail.Tests.csproj")) + "</Solution>"


def reference(path):
    return f'<ProjectReference Include="{path}" />'


@unittest.skipIf(os.name == "nt", "the fake dotnet is a shell script")
class ChecksCase(unittest.TestCase):
    """A repository Core <- Shop <- Shop.Tests, Core <- Core.Tests, and a separate Mail <- Mail.Tests."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = pathlib.Path(folder.name).resolve()
        self.root, self.calls = base / "repo", base / "calls.txt"
        self.root.mkdir()
        tools = base / "tools"
        tools.mkdir()
        fake = tools / "dotnet"
        fake.write_text(f'#!/bin/sh\necho "$@" >> "{self.calls}"\n[ -e "{base}/fail-$1" ] && echo broken && exit 1\nexit 0\n')
        fake.chmod(0o755)
        self.base = base
        environment = mock.patch.dict(os.environ, {"PATH": f"{tools}{os.pathsep}{os.environ['PATH']}"})
        environment.start()
        self.addCleanup(environment.stop)
        self.put("Shop.slnx", SOLUTION)
        self.put("src/Core/Core.csproj", PROJECT.format(""))
        self.put("src/Core/A.cs", "class A;")
        self.put("src/Shop/Shop.csproj", PROJECT.format(reference(r"..\Core\Core.csproj")))
        self.put("src/Shop/B.cs", "class B;")
        self.put("src/Mail/Mail.csproj", PROJECT.format(""))
        self.put("src/Mail/M.cs", "class M;")
        self.put("tests/Core.Tests/Core.Tests.csproj", TEST_PROJECT.format(reference("../../src/Core/Core.csproj")))
        self.put("tests/Shop.Tests/Shop.Tests.csproj", TEST_PROJECT.format(reference("../../src/Shop/Shop.csproj")))
        self.put("tests/Mail.Tests/Mail.Tests.csproj", TEST_PROJECT.format(reference("../../src/Mail/Mail.csproj")))
        self.put("README.md", "x")
        self.git("init", "-q", "-b", "work")
        self.commit()

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def affected(self):
        _, globs, tests_for = checks.build_facts(self.root)
        tests, reason = checks_affected.affected_tests(self.root, checks.changed_files(self.root, "HEAD"), globs, tests_for)
        return (None if tests is None else [p.stem for p in tests]), reason

    def main(self, *args):
        self.calls.write_text("")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = checks.main(["--root", str(self.root), "--out", str(self.root / "checks.md"), *args])
        calls = [re.sub(r" --logger trx --results-directory \S+", "", line) for line in self.calls.read_text().splitlines()]
        return code, calls, output.getvalue()
