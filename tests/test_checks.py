"""Tests for shared/checks.py: the affected tests, the reuse of a pass, the lock check, and the exit code."""
import contextlib
import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "shared"))
import checks  # noqa: E402

TEST_PROJECT = '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup><PackageReference Include="MSTest" />{}</ItemGroup></Project>'
PROJECT = '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup>{}</ItemGroup></Project>'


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
        self.put("Shop.slnx", "<Solution />")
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
        self.git("init", "-q")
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
        tests, reason = checks.affected_tests(self.root, checks.changed_files(self.root, "HEAD"), globs, tests_for)
        return (None if tests is None else [p.stem for p in tests]), reason

    def main(self, *args):
        self.calls.write_text("")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = checks.main(["--root", str(self.root), "--out", str(self.root / "checks.md"), *args])
        return code, self.calls.read_text().splitlines(), output.getvalue()


class AffectedTests(ChecksCase):
    def test_a_leaf_change_selects_its_own_tests(self):
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(self.affected()[0], ["Mail.Tests"])

    def test_a_shared_project_selects_the_tests_of_each_user(self):
        self.put("src/Core/A.cs", "class A2;")
        self.assertEqual(self.affected()[0], ["Core.Tests", "Shop.Tests"])

    def test_a_new_file_and_a_deleted_file_count(self):
        self.put("src/Shop/New.cs", "class N;")
        self.assertEqual(self.affected()[0], ["Shop.Tests"])
        (self.root / "src/Mail/M.cs").unlink()
        self.assertEqual(self.affected()[0], ["Mail.Tests", "Shop.Tests"])

    def test_a_moved_file_counts_in_both_projects(self):
        self.git("mv", "src/Mail/M.cs", "src/Shop/M.cs")
        self.assertEqual(self.affected()[0], ["Mail.Tests", "Shop.Tests"])

    def test_a_committed_change_counts(self):
        self.put("src/Mail/M.cs", "class M2;")
        self.commit()
        changed = checks.changed_files(self.root, "HEAD~1")
        self.assertEqual([p.name for p in changed], ["M.cs"])

    def test_a_change_in_a_test_project_selects_that_project(self):
        self.put("tests/Mail.Tests/T.cs", "class T;")
        self.assertEqual(self.affected()[0], ["Mail.Tests"])

    def test_unsure_cases_run_all_tests(self):
        for name in ("Directory.Build.props", "src/Directory.Packages.props", "global.json", "README.md", "seed/data.json"):
            with self.subTest(name):
                self.put(name, "changed")
                self.assertIsNone(self.affected()[0])
                self.git("add", "-A")
                self.git("reset", "-q", "--hard")

    def test_a_reference_with_a_variable_runs_all_tests(self):
        self.put("src/Shop/Shop.csproj", PROJECT.format(reference("$(Core)/Core.csproj")))
        self.assertIsNone(self.affected()[0])

    def test_a_linked_file_selects_the_project_that_links_it(self):
        self.put("src/Mail/Mail.csproj", PROJECT.format(r'<Compile Include="..\Common\**\*.cs" />'))
        self.commit()
        self.put("src/Common/C.cs", "class C;")
        self.assertEqual(self.affected()[0], ["Mail.Tests"])

    def test_work_files_and_declared_files_select_nothing(self):
        self.put("docs/work/shop-1/log.md", "x")
        self.assertEqual(self.affected()[0], [])
        self.put("README.md", "y")
        self.put(".claude/rules/delivery.md", "## Build\n- No test reads: `*.md`\n")
        self.assertEqual(self.affected()[0], [])

    def test_a_reference_or_a_test_package_in_a_props_file(self):
        self.put("tests/Directory.Build.props", f"<Project><ItemGroup>{reference('../src/Core/Core.csproj')}</ItemGroup></Project>")
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        self.assertIsNone(self.affected()[0])
        self.put("tests/Directory.Build.props", '<Project><ItemGroup><PackageReference Include="MSTest" /></ItemGroup></Project>')
        self.put("tests/Mail.Specs/Mail.Specs.csproj", PROJECT.format(reference("../../src/Mail/Mail.csproj")))
        self.commit()
        self.put("src/Mail/M.cs", "class M3;")
        self.assertEqual(self.affected()[0], ["Mail.Specs", "Mail.Tests"])

    def test_a_shared_file_that_is_not_a_props_file_of_the_project_runs_all(self):
        self.put("src/Mail/local.runsettings", "<RunSettings />")
        self.assertIsNone(self.affected()[0])

    def test_other_forms_of_a_reference(self):
        for form in ("<ProjectReference Include='../../src/Mail/Mail.csproj' />",
                     '<ProjectReference Condition="1 > 0"\n Include = "../../src/Mail/Mail.csproj" />',
                     '<ProjectReference Include="../../src/Core/Core.csproj;../../src/Mail/Mail.csproj" />'):
            with self.subTest(form):
                self.put("tests/Shop.Tests/Shop.Tests.csproj", TEST_PROJECT.format(form))
                self.commit()
                self.put("src/Mail/M.cs", "class Changed;")
                self.assertEqual(self.affected()[0], ["Mail.Tests", "Shop.Tests"])
                self.git("checkout", "-q", "--", ".")

    def test_a_project_that_is_not_xml_runs_all_tests(self):
        self.put("src/Shop/Shop.csproj", "<Project>")
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        self.assertIsNone(self.affected()[0])

    def test_each_kind_of_test_project_is_found(self):
        kinds = {"Specs1": PROJECT.format('<PackageReference Include="xunit.v3.mtp-v2" />{}'),
                 "Specs2": '<Project Sdk="MSTest.Sdk/4.0.0"><ItemGroup>{}</ItemGroup></Project>',
                 "Specs3": '<Project><PropertyGroup><IsTestProject>true</IsTestProject></PropertyGroup><ItemGroup>{}</ItemGroup></Project>'}
        for name, text in kinds.items():
            self.put(f"coverage/{name}/{name}.csproj", text.format(reference("../../src/Mail/Mail.csproj")))
        self.put("tests/Help.Tests/Help.Tests.csproj", "<Project><PropertyGroup><IsTestProject>false</IsTestProject></PropertyGroup>"
                 f"<ItemGroup>{reference('../../src/Mail/Mail.csproj')}</ItemGroup></Project>")
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(self.affected()[0], ["Specs1", "Specs2", "Specs3", "Mail.Tests"])

    def test_a_nested_project_also_belongs_to_the_project_above(self):
        self.put("src/Core/Sub/Sub.csproj", PROJECT.format(""))
        self.commit()
        self.put("src/Core/Sub/S.cs", "class S;")
        self.assertEqual(self.affected()[0], ["Core.Tests", "Shop.Tests"])

    def test_a_symbolic_link_reads_its_target(self):
        (self.root / "src/Shop/linked").symlink_to("../Mail")
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(self.affected()[0], ["Mail.Tests", "Shop.Tests"])

    def test_the_setting_tests_for(self):
        self.put("web/app.ts", "1")
        self.put(".claude/rules/delivery.md", "## Build\n- Tests for `web/**`: `Mail.Tests`\n")
        self.commit()
        self.put("web/app.ts", "2")
        self.assertEqual(self.affected()[0], ["Mail.Tests"])
        self.put(".claude/rules/delivery.md", "## Build\n- Tests for `web/**`: `Gone.Tests`\n- No test reads: `.claude/**`\n")
        self.assertIsNone(self.affected()[0])
        self.assertIn("does not exist", self.affected()[1])

    def test_an_item_of_a_tool_is_a_linked_file(self):
        self.put("src/Mail/Mail.csproj", PROJECT.format(r'<Protobuf Include="..\Core\p\a.proto" />'))
        self.commit()
        self.put("src/Core/p/a.proto", "x")
        self.assertIsNone(self.affected()[0])  # each test project: Core, Shop, and Mail
        self.assertEqual(self.affected()[1], "the change can break each test project")

    def test_paths_that_are_not_clear_run_all_tests(self):
        for item in ('<Compile Include="$(Common)a.cs" />', '<Protobuf Include="$(Common)/a.proto" />',
                     reference("../../lib/Gone/Gone.csproj"), '<Import Project="refs.items" />'):
            with self.subTest(item):
                self.put("src/Shop/refs.items", f"<Project><ItemGroup>{reference('../Mail/Mail.csproj')}</ItemGroup></Project>")
                self.put("src/Shop/Shop.csproj", PROJECT.format(item))
                self.commit()
                self.put("src/Mail/M.cs", "class Changed;")
                self.assertIsNone(self.affected()[0])
                self.git("checkout", "-q", "--", ".")

    def test_clear_imports_and_names_stay_exact(self):
        self.put("Directory.Build.props", '<Project><Import Project="$(MSBuildThisFileDirectory)eng/v.props" /></Project>')
        self.put("eng/v.props", "<Project><PropertyGroup><Version>1</Version></PropertyGroup></Project>")
        self.put("src/Directory.Build.props", "<Project><Import Project=\"$([MSBuild]::GetPathOfFileAbove('Directory.Build.props', '../'))\" /></Project>")
        self.put("src/Mail/Mail.csproj", PROJECT.format('<InternalsVisibleTo Include="$(AssemblyName).Tests" />'))
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(self.affected()[0], ["Mail.Tests"])

    def test_test_packages_for_all_projects(self):
        for name, text in (("tests/Directory.Build.props", '<PropertyGroup><IsTestProject>false</IsTestProject></PropertyGroup>'
                            '<ItemGroup><PackageReference Include="xunit" /></ItemGroup>'),
                           ("tests/Directory.Packages.props", '<ItemGroup><GlobalPackageReference Include="xunit" /></ItemGroup>')):
            with self.subTest(name):
                self.put(name, f"<Project>{text}</Project>")
                self.put("tests/Mail.Specs/Mail.Specs.csproj", PROJECT.format(reference("../../src/Mail/Mail.csproj")))
                self.commit()
                self.put("src/Mail/M.cs", "class Changed;")
                self.assertEqual(self.affected()[0], ["Mail.Specs", "Mail.Tests"])
                self.git("rm", "-qf", name)
                self.git("checkout", "-q", "--", "src")

    def test_a_props_file_above_the_root_counts(self):
        self.put("Directory.Build.props", f"<Project><ItemGroup>{reference('$(X)')}</ItemGroup></Project>")
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        changed = checks.changed_files(self.root / "src", "HEAD")
        self.assertIsNone(checks.affected_tests(self.root / "src", changed, [])[0])

    def test_an_sdk_element_and_a_new_project_count(self):
        self.put("tests/New/New.csproj", '<Project><Sdk Name="MSTest.Sdk" /><ItemGroup>'
                 + reference("../../src/Mail/Mail.csproj") + "</ItemGroup></Project>")
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(self.affected()[0], ["Mail.Tests", "New"])

    def test_a_folder_as_a_change_runs_all_tests(self):
        self.assertIsNone(checks.affected_tests(self.root, [self.root / "src/Mail"], [])[0])

    def test_the_command_runs_only_the_affected_tests(self):
        self.put("src/Mail/M.cs", "class M2;")
        code, calls, _ = self.main("--affected", "--base", "HEAD")
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["build Shop.slnx -warnaserror --nologo", "test tests/Mail.Tests/Mail.Tests.csproj",
                                 "format Shop.slnx --verify-no-changes --include src/Mail/M.cs"])

    def test_testing_platform_uses_named_options(self):
        self.put("global.json", '{"test": {"runner": "Microsoft.Testing.Platform"}}')
        self.commit()
        self.assertIn("test --solution Shop.slnx", self.main()[1])
        self.put("src/Mail/M.cs", "class M2;")
        self.assertIn("test --project tests/Mail.Tests/Mail.Tests.csproj", self.main("--affected", "--base", "HEAD")[1])

    def test_a_wrong_base_is_an_error(self):
        with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()):
            self.main("--affected", "--base", "no-such-commit")
        self.assertEqual(stop.exception.code, 2)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.main("--affected")


class ReuseTests(ChecksCase):
    def test_a_pass_counts_again_until_a_file_changes(self):
        self.assertEqual(len(self.main()[1]), 3)
        code, calls, output = self.main()
        self.assertEqual((code, calls), (0, []))
        self.assertIn("same files as an earlier pass", output)
        self.assertIn("same files as an earlier pass", (self.root / "checks.md").read_text())
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(len(self.main()[1]), 3)

    def test_a_commit_of_the_same_files_keeps_the_pass(self):
        self.put("src/Mail/New.cs", "class N;")
        self.main()
        self.git("add", "src")
        self.git("commit", "-qm", "y")
        self.assertEqual(self.main()[1], [])

    def test_fresh_runs_all(self):
        self.main()
        self.assertEqual(len(self.main("--fresh")[1]), 3)

    def test_a_failure_never_counts_again(self):
        (self.base / "fail-test").touch()
        for _ in range(2):
            code, calls, output = self.main()
            self.assertEqual(code, 1)
            self.assertIn("test Shop.slnx", calls)
            self.assertIn("broken", output)

    def test_an_old_pass_does_not_count(self):
        self.main()
        with mock.patch.object(checks, "PASS_HOURS", 0):
            self.assertEqual(len(self.main()[1]), 3)

    def test_a_command_of_the_project_sees_the_work_files(self):
        self.put("docs/dev-team/conventions.md", "## CI checks\n- `dotnet tool run x`\n")
        self.main()
        self.put("docs/work/a/log.md", "x")
        self.assertEqual(self.main()[1], ["tool run x"])

    def test_a_pass_of_another_folder_does_not_count(self):
        for name in ("a", "b"):
            self.put(f"{name}/{name}.csproj", PROJECT.format(""))
        self.put("a/x.csproj", PROJECT.format(""))
        self.put("b/x.csproj", PROJECT.format(""))
        self.commit()
        with contextlib.redirect_stdout(io.StringIO()):
            checks.main(["--root", str(self.root / "a"), "--only", "test", "--out", str(self.base / "a.md")])
            self.calls.write_text("")
            checks.main(["--root", str(self.root / "b"), "--only", "test", "--out", str(self.base / "b.md")])
        self.assertEqual(self.calls.read_text().splitlines(), ["test"])

    def test_edits_in_a_submodule_are_not_reused(self):
        other = self.base / "other"
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        (other / "f.txt").write_text("1")
        for args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(other), *args], check=True)
        self.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(other), "lib")
        self.commit()
        self.main()
        self.assertEqual(self.main()[1], [])
        self.put("lib/f.txt", "2")
        self.assertEqual(len(self.main()[1]), 3)
        self.assertEqual(len(self.main()[1]), 3)
        self.assertIsNone(self.affected()[0])

    def test_a_quick_edit_of_the_same_size_counts(self):
        self.git("config", "core.trustctime", "false")
        path, index, moment = self.root / "src/Mail/M.cs", self.root / ".git/index", (1_700_000_000, 1_700_000_000)
        path.write_text("class 1;")
        os.utime(path, moment)
        self.git("add", "-A")
        os.utime(index, moment)
        before = checks.file_state(self.root, set())
        path.write_text("class 2;")
        os.utime(path, moment)
        self.assertNotEqual(checks.file_state(self.root, set()), before)

    def test_a_separate_repository_in_the_folder_is_not_reused(self):
        subprocess.run(["git", "init", "-q", str(self.root / "nested")], check=True)
        self.put("nested/f.txt", "1")
        for args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(self.root / "nested"), *args], check=True)
        self.main()
        self.assertEqual(len(self.main()[1]), 3)

    def test_another_command_or_a_file_that_changes_during_the_run(self):
        self.main()
        (self.root / "Shop.slnx").rename(self.root / "Other.slnx")
        self.assertIn("test Other.slnx", self.main()[1])
        state = checks.file_state(self.root, set())
        self.assertNotEqual(checks.pass_key(state, ".", "test", ["a"], []), checks.pass_key(state, ".", "test", ["b"], []))
        fake = self.base / "tools" / "dotnet"
        good = fake.read_text()
        self.put("src/Mail/M.cs", "class Before;")
        fake.write_text(good.replace("\nexit 0", f'\necho "class During;" > "{self.root}/src/Mail/M.cs"\nexit 0'))
        self.main("--only", "test")
        fake.write_text(good)
        self.put("src/Mail/M.cs", "class Before;")
        self.assertEqual(self.main("--only", "test")[1], ["test Other.slnx"])

    def test_the_index_of_the_person_does_not_change(self):
        self.put("src/Mail/New.cs", "class N;")
        self.main()
        status = subprocess.run(["git", "-C", str(self.root), "status", "--short"], capture_output=True, text=True).stdout
        self.assertIn("?? src/Mail/New.cs", status)

    def test_without_git_nothing_is_reused(self):
        with mock.patch.object(checks, "git", return_value=None):
            self.assertEqual(len(self.main()[1]), 3)
            self.assertEqual(len(self.main()[1]), 3)


class LockAndQueueTests(ChecksCase):
    def test_a_changed_locked_file_fails(self):
        digest = hashlib.sha256((self.root / "src/Mail/M.cs").read_bytes()).hexdigest()
        self.put(".dev-flow/spec-lock.json", json.dumps({"files": {"src/Mail/M.cs": {"sha256": digest}}}))
        self.assertEqual(self.main()[0], 0)
        self.put("src/Mail/M.cs", "class Weaker;")
        code, _, output = self.main()
        self.assertEqual(code, 1)
        self.assertIn("locks: fail", output)
        self.assertIn("M.cs: changed", (self.root / "checks.md").read_text())

    def test_a_deleted_locked_file_fails(self):
        self.put(".dev-flow/spec-lock.json", json.dumps({"files": {"src/Gone.cs": {"sha256": "0"}}}))
        self.assertEqual(self.main()[0], 1)
        self.assertEqual(self.main("--only", "locks")[0], 1)
        self.assertEqual(self.main("--only", "test")[0], 0)

    def test_the_time_limit_is_longer_with_a_queue(self):
        with mock.patch.object(checks.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)):
            self.assertIn("timeout after 1800 s", checks.run(self.root, "test-Mail.Tests", ["dotnet"])[1])
            self.assertIn("timeout after 5400 s", checks.run(self.root, "test", ["dotnet"], ["sh"])[1])

    def test_a_missing_tool_fails(self):
        self.put("docs/dev-team/conventions.md", "## CI checks\n- `no-such-tool --all`\n")
        code, _, output = self.main()
        self.assertEqual(code, 1)
        self.assertIn("ci-1: fail", output)

    def test_an_unknown_name_is_an_error(self):
        with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()):
            self.main("--only", "tests")
        self.assertEqual(stop.exception.code, 2)

    def test_the_full_output_of_a_failure_is_in_a_log(self):
        fake = self.base / "tools" / "dotnet"
        fake.write_text("#!/bin/sh\necho FIRST-FAILURE\nseq 1 50\nexit 1\n")
        self.main("--only", "test")
        report = (self.root / "checks.md").read_text()
        self.assertNotIn("FIRST-FAILURE", report)
        self.assertIn("FIRST-FAILURE", pathlib.Path(report.split("Full output: ")[1].splitlines()[0]).read_text())

    def test_the_queue_command_goes_first_and_keeps_the_exit_code(self):
        queue = self.base / "queue.sh"
        queue.write_text(f'#!/bin/sh\necho queued >> "{self.calls}"\n"$@"\n')
        self.put(".claude/rules/delivery.md", f"## Build\n- Run checks with: `sh {queue}`\n")
        code, calls, _ = self.main("--only", "test")
        self.assertEqual((code, calls), (0, ["queued", "test Shop.slnx"]))
        (self.base / "fail-test").touch()
        self.assertEqual(self.main("--only", "test", "--fresh")[0], 1)

    def test_a_missing_queue_command_fails(self):
        self.put(".claude/rules/delivery.md", "## Build\n- Run checks with: `no-such-queue`\n")
        self.assertEqual(self.main("--only", "test")[0], 1)


if __name__ == "__main__":
    unittest.main()
