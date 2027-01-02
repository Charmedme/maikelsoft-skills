"""Tests for the base commit and the old faults of shared/checks.py, and for the choice of the solution."""
import os
import pathlib
import subprocess
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _checks_helpers import PROJECT, SOLUTION, TEST_PROJECT, ChecksCase, checks, reference  # noqa: E402
import checks_base  # noqa: E402
import checks_dotnet  # noqa: E402

# A dotnet that reads its faults from the files of the folder: "warn:<text>" and "fail:<test>:<message>" in a .cs file,
# and a tab at the start of a line as a format fault. It writes a TRX file like VSTest.
FAKE = r'''#!{python}
import os, pathlib, re, sys
args = sys.argv[1:]
with open("{calls}", "a") as log:
    log.write(" ".join(args) + "\n")
here = pathlib.Path.cwd()
files = [p for p in sorted(here.rglob("*.cs")) if ".git" not in p.parts]
code = 0
if args[0] == "build":
    for path in files:
        for number, line in enumerate(path.read_text().splitlines(), 1):
            for kind, level in (("warn:", "warning"), ("err:", "error"), ("style:", "warning")):
                if kind in line:
                    project = next((c for d in path.parents for c in d.glob("*.csproj")), here / "x.csproj")
                    print(f"{{path}}({{number}},1): {{level}} {{"SA1000" if kind == "style:" else "CA1"}}: {{line.split(kind)[1]}} [{{project}}::TargetFramework=net11.0]")
                    code = code or int(level == "error")
    for project in here.rglob("*.csproj"):
        print(f"  {{project.stem}} -> {{project.parent}}/bin/{{project.stem}}.dll")
elif args[0] == "format":
    wanted = [here / a for a in args[args.index("--include") + 1:]] if "--include" in args else files
    for path in wanted:
        for number, line in enumerate(path.read_text().splitlines(), 1) if path.is_file() else ():
            if line.startswith("\t"):
                print(f"{{path}}({{number}},1): error WHITESPACE: Fix whitespace formatting. [.]")
                code = 2
elif args[0] == "test":
    target = here / args[1]
    folders = [target.parent] if target.suffix == ".csproj" else [p.parent for p in here.rglob("*.Tests.csproj")]
    results = pathlib.Path(args[args.index("--results-directory") + 1])
    results.mkdir(parents=True, exist_ok=True)
    asked = args[args.index("--filter") + 1] if "--filter" in args else ""
    for folder in folders:
        failed = [m for p in sorted(folder.rglob("*.cs")) for m in re.findall(r"class (\w+) void (\w+) fail:(.*)", p.read_text())]
        failed = [(k, t, m) for k, t, m in failed if not asked or f"{{k}}.{{t}}" in asked]
        print(f"Test run for {{folder}}/bin/{{folder.name}}.dll (.NETCoreApp,Version=v11.0)")
        rows = "".join(f'<UnitTestResult testId="{{i}}" testName="{{t}}" outcome="Failed"><Output><ErrorInfo><Message>{{m}} at {{folder}} 12</Message>'
                       f'</ErrorInfo></Output></UnitTestResult>' for i, (k, t, m) in enumerate(failed))
        tests = "".join(f'<UnitTest id="{{i}}"><TestMethod codeBase="{{folder}}/bin/{{folder.name}}.dll" className="N.{{k}}" name="{{t}}" /></UnitTest>'
                        for i, (k, t, m) in enumerate(failed))
        (results / f"{{folder.name}}.trx").write_text(f'<TestRun xmlns="http://x"><Results>{{rows}}</Results><TestDefinitions>{{tests}}</TestDefinitions></TestRun>')
        code = code or int(bool(failed))
        if not (here / "no-host").exists():
            print(f"{{'Failed' if failed else 'Passed'}}!  - Failed:     {{len(failed)}}, Passed:     1, Skipped: 0, Total: 2, Duration: 1 s - {{folder.name}}.dll (net11.0)")
sys.exit(code)
'''


class BaseCase(ChecksCase):
    def setUp(self):
        super().setUp()
        (self.base / "tools" / "dotnet").write_text(FAKE.format(python=sys.executable, calls=self.calls))

    def report(self):
        return (self.root / "checks.md").read_text()


class OldFaults(BaseCase):
    def setUp(self):
        super().setUp()
        self.put("src/Mail/Old.cs", "// warn:old one\n// warn:old two\n")
        self.put("src/Mail/Tab.cs", "class Tab;\n\tint a;\n")
        self.put("tests/Mail.Tests/T.cs", "class Mails void Sends fail:no server\nclass Mails void Reads ok\n")
        self.commit()

    def test_start_keeps_the_old_faults_and_the_next_run_passes(self):
        code, calls, output = self.main("--start")
        self.assertEqual(code, 0, output)
        self.assertEqual(calls, ["build Shop.slnx --nologo", "test Shop.slnx -m:1 --no-build"])
        self.assertIn("1 tests fail before the change", output)
        self.put("src/Mail/M.cs", "class M2;")
        code, calls, output = self.main()
        self.assertEqual(code, 0, output)
        self.assertEqual(calls, ["build Shop.slnx --nologo", "test tests/Mail.Tests/Mail.Tests.csproj --no-build",
                                 "format whitespace . --folder --verify-no-changes --include src/Mail/M.cs"])
        self.assertIn("2 old warning(s), also on the base", self.report())
        self.assertIn("1 old failed test(s)", self.report())

    def test_a_new_warning_fails_also_when_its_line_moved_or_did_not_change(self):
        self.main("--start")
        self.put("src/Mail/Old.cs", "// x\n// warn:old one\n// warn:old two\n")
        self.assertEqual(self.main()[0], 0)
        self.put("src/Mail/Old.cs", "// x\n// warn:old one\n// warn:old two\n// warn:old two\n")
        code, _, output = self.main()
        self.assertEqual(code, 1)
        self.assertIn("src/Mail/Old.cs(4): warning CA1: old two", output)
        self.assertNotIn("old one", output)

    def test_without_start_only_a_warning_on_a_changed_line_is_new(self):
        self.put("src/Mail/Old.cs", "// warn:old one\n// warn:changed\n")
        code, _, output = self.main("--base", "HEAD")
        self.assertEqual(code, 1)
        self.assertIn("1 new warning(s); 1 warning(s) on lines that did not change, not compared", output)
        self.put("src/Mail/Old.cs", "// warn:old one\n")
        self.put("src/Mail/New.cs", "// warn:new\n")
        self.assertIn("New.cs(1)", self.main("--base", "HEAD")[2])
        self.put(".gitignore", "New.cs\n")  # a file that the build makes
        self.assertEqual(self.main("--base", "HEAD")[0], 0)

    def test_a_new_style_warning_is_only_reported(self):
        self.put("src/Mail/M.cs", "// style:a space\n")
        code, _, output = self.main("--base", "HEAD", "--only", "build")
        self.assertEqual(code, 0, output)
        self.assertIn("1 new style warning(s), only reported", output)
        self.assertIn("src/Mail/M.cs(1): warning SA1000: a space", self.report())
        self.put("src/Mail/M.cs", "// style:a space\n// warn:null\n")
        self.assertEqual(self.main("--base", "HEAD", "--only", "build")[0], 1)

    def test_an_error_of_the_build_always_fails_and_the_tests_do_not_run(self):
        self.put("src/Mail/M.cs", "// err:x\n")
        code, calls, _ = self.main("--base", "HEAD")
        self.assertEqual((code, [c.split()[0] for c in calls]), (1, ["build", "format"]))

    def test_an_old_failed_test_runs_on_the_base_one_time(self):
        self.put("src/Mail/M.cs", "class M2;")
        code, calls, output = self.main("--base", "HEAD")
        self.assertEqual(code, 0, output)
        self.assertEqual([c for c in calls if "--filter" in c],
                         ["test tests/Mail.Tests/Mail.Tests.csproj --filter FullyQualifiedName~N.Mails.Sends"])
        self.put("src/Mail/M.cs", "class M3;")
        code, calls, _ = self.main("--base", "HEAD")
        self.assertEqual((code, [c for c in calls if "--filter" in c]), (0, []))
        listing = subprocess.run(["git", "-C", str(self.root), "worktree", "list"], capture_output=True, text=True).stdout
        self.assertEqual(len(listing.splitlines()), 1)

    def test_a_test_that_the_change_breaks_is_new(self):
        self.put("tests/Mail.Tests/T.cs", "class Mails void Sends fail:no server\nclass Mails void Reads fail:wrong\n")
        code, _, output = self.main("--base", "HEAD")
        self.assertEqual(code, 1)
        self.assertIn("1 new failed test(s); 1 old failed test(s)", output)
        self.assertIn("Reads: wrong", output)

    def test_an_old_test_with_another_message_is_new(self):
        self.put("tests/Mail.Tests/T.cs", "class Mails void Sends fail:null reference\n")
        self.assertEqual(self.main("--base", "HEAD")[0], 1)

    def test_the_full_run_builds_the_base_to_compare_the_warnings(self):
        self.put("src/Mail/Old.cs", "// warn:old one\n// warn:old two\n// warn:old two\n")
        code, calls, output = self.main("--base", "HEAD", "--full", "--only", "build")
        self.assertEqual((code, calls), (1, ["build Shop.slnx --nologo"] * 2))
        self.assertIn("1 new warning(s); 2 old warning(s)", output)
        self.assertEqual(len(self.main("--base", "HEAD", "--full", "--only", "build")[1]), 1)

    def test_a_base_that_does_not_build_gives_no_proof(self):
        self.put("src/Mail/Bad.cs", "// err:broken\n")
        self.commit()
        self.put("src/Mail/Bad.cs", "")
        for _ in range(2):  # the second run tries again
            code, _, output = self.main("--base", "HEAD", "--full", "--only", "build")
            self.assertIn("the base commit does not build in a clean folder", output)
            self.assertEqual((code, output.splitlines()[-1]), (0, "RESULT: pass, but not complete"))
        self.main("--base", "HEAD", "--full")
        self.assertEqual(checks.Receipts(self.root).data, {})

    def test_the_project_of_a_new_warning_compiles_again_in_the_next_run(self):
        old, shop = 1_000_000_000, self.root / "src/Shop/Shop.csproj"
        self.put("src/Mail/M.cs", "class M2;")
        self.put("src/Shop/New.cs", "// warn:new\n")
        runner = checks.Runner(self.root, checks_base.Base(self.root, checks_base.commit_of(self.root, "HEAD")), ())
        check = checks.Check("build", ["dotnet", "build"], "", "build", self.root / "Shop.slnx", (), self.root)
        os.utime(shop, (old, old))
        self.assertEqual(runner.run(check)[0], "fail")
        self.assertGreater(shop.stat().st_mtime, old)

    def test_the_build_compiles_the_projects_of_a_new_warning_again(self):
        old = 1_000_000_000
        projects = {name: self.root / f"src/{name}/{name}.csproj" for name in ("Core", "Shop", "Mail")}

        def compiled(*args):
            for path in projects.values():
                os.utime(path, (old, old))
            self.main("--base", "HEAD", "--only", "build", *args)
            return sorted(name for name, path in projects.items() if path.stat().st_mtime > old)
        self.put("src/Core/A.cs", "class A2;")
        self.assertEqual(compiled(), ["Core"])
        self.assertEqual(compiled("--full"), ["Core", "Shop"])

    def test_a_test_project_without_a_result_is_not_clear(self):
        self.main("--start")
        fake = self.base / "tools" / "dotnet"
        fake.write_text(fake.read_text().replace("if not (here / \"no-host\").exists():", "if folder.name != 'Core.Tests':"))
        self.put("src/Mail/M.cs", "class M2;")
        code, _, output = self.main("--full", "--only", "test")
        self.assertEqual(code, 1, output)

    def test_an_old_test_that_cannot_reach_a_service_is_named(self):
        self.put("tests/Mail.Tests/T.cs", "class Mails void Sends fail:Connection refused\n")
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        self.assertIn("some cannot reach a service", self.main("--base", "HEAD")[2])

    def test_a_moved_file_keeps_its_old_faults(self):
        self.main("--start")
        self.git("mv", "src/Mail/Old.cs", "src/Mail/Moved.cs")
        self.git("mv", "src/Mail/Tab.cs", "src/Mail/Tab2.cs")
        code, _, output = self.main()
        self.assertEqual(code, 0, output)
        self.git("reset", "-q")  # a move without git
        code, _, output = self.main("--fresh")
        self.assertEqual(code, 0, output)
        self.git("add", "-A")
        self.git("commit", "-qm", "moved")
        self.git("switch", "-q", "-c", "next")
        self.assertEqual(self.main("--base", "HEAD~1", "--only", "format")[0], 0)

    def test_a_worktree_of_the_person_stays(self):
        other = self.base / "other"
        self.git("worktree", "add", "-q", str(other), "-b", "other")
        other.rename(self.base / "away")
        self.put("src/Mail/M.cs", "class M2;")
        self.main("--base", "HEAD")
        (self.base / "away").rename(other)
        self.assertEqual(subprocess.run(["git", "-C", str(other), "status"], capture_output=True).returncode, 0)

    def test_a_new_test_does_not_run_on_the_base(self):
        self.put("tests/Mail.Tests/New.cs", "class Brand void Fresh fail:red\n")
        self.put("tests/Mail.Tests/T.cs", "")
        code, calls, _ = self.main("--base", "HEAD")
        self.assertEqual((code, [c for c in calls if "--filter" in c]), (1, []))

    def test_a_failure_without_a_clear_result_fails(self):
        fake = self.base / "tools" / "dotnet"
        fake.write_text("#!/bin/sh\n[ $1 = test ] && echo 'The active test run was aborted.' && exit 1\nexit 0\n")
        self.put("src/Mail/M.cs", "class M2;")
        self.assertEqual(self.main("--base", "HEAD")[0], 1)

    def test_an_old_format_fault_in_a_changed_file_passes(self):
        self.put("src/Mail/Tab.cs", "// x\nclass Tab;\n\tint a;\n")
        self.assertEqual(self.main("--base", "HEAD", "--only", "format")[0], 0)
        self.put("src/Mail/Tab.cs", "// x\nclass Tab;\n\tint a;\n\tint b;\n")
        code, _, output = self.main("--base", "HEAD", "--only", "format")
        self.assertEqual(code, 1)
        self.assertIn("Tab.cs(4): error WHITESPACE", output)

    def test_a_pass_with_old_faults_counts_only_for_its_base(self):
        self.put("src/Mail/M.cs", "class M2;")
        self.commit()
        self.assertEqual(self.main("--base", "HEAD~1")[0], 0)
        self.assertIn("same files", self.main("--base", "HEAD~1")[2])
        self.put("src/Mail/Old.cs", "// warn:old one\n// warn:old two\n// warn:third\n")
        self.commit()
        self.assertEqual(self.main("--base", "HEAD", "--only", "build")[0], 0)
        self.assertEqual(self.main("--base", "HEAD~1", "--only", "build")[0], 1)

    def test_start_with_changes_records_only_the_commit(self):
        self.put("src/Mail/M.cs", "class M2;")
        code, calls, output = self.main("--start")
        self.assertEqual((code, calls), (0, []))
        self.assertIn("changes since the base already", output)

    def test_start_does_not_trust_a_build_of_old_output(self):
        self.put(".gitignore", "obj/\n")
        self.commit()
        self.put("src/Mail/obj/Debug/Mail.dll", "x")
        self.assertIn("build Shop.slnx --nologo --no-incremental", self.main("--start")[1])
        self.put("src/Mail/M.cs", "class M2;")
        self.main()
        self.assertIn("2 old warning(s), also on the base", self.report())

    def test_the_files_of_a_failed_snapshot_test_do_not_change_the_result(self):
        self.main("--start")
        self.put("src/Mail/M.cs", "class M2;")
        self.main()
        self.put("tests/Core.Tests/A.received.txt", "x")
        self.assertEqual(self.main()[1], [])
        self.git("add", "-A")  # a file that git tracks is a part of the change
        self.assertNotEqual(self.main()[1], [])


class FindBase(ChecksCase):
    def head(self, name="HEAD"):
        return checks_base.commit_of(self.root, name)

    def test_no_base_runs_all(self):
        code, calls, output = self.main()
        self.assertEqual(calls[0], "build Shop.slnx --nologo -warnaserror")
        self.assertIn("no base commit is known", output)

    def test_the_branch_of_the_trunk(self):
        fork = self.head()
        self.git("branch", "main")
        self.put("src/Mail/M.cs", "class M2;")
        self.commit()
        self.assertEqual(checks_base.find_base(self.root), (fork, "main"))
        self.assertIn("test tests/Mail.Tests/Mail.Tests.csproj", self.main()[1])
        self.git("switch", "-q", "main")
        self.assertIsNone(checks_base.find_base(self.root)[0])  # work on the trunk itself: not known

    def test_a_late_start_does_not_hide_a_commit(self):
        fork = self.head()
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.put("src/Mail/M.cs", "class M2;")
        self.commit()
        code, calls, output = self.main("--start")
        self.assertEqual((code, calls), (0, []))
        self.assertIn("changes since the base already", output)
        self.assertEqual(checks_base.find_base(self.root), (fork, "origin/main"))
        self.assertIn("test tests/Mail.Tests/Mail.Tests.csproj", self.main()[1])

    def test_a_second_start_on_a_work_branch_keeps_the_base(self):
        first = self.head()
        checks_base.record_start(self.root, None)
        self.put("a.txt", "1")
        self.commit()
        self.assertEqual(checks_base.record_start(self.root, None), first)
        self.git("switch", "-q", "-c", "other")
        self.assertEqual(checks_base.record_start(self.root, None), self.head())

    def test_a_base_that_moved_on_counts_from_the_fork(self):
        fork = self.head()
        self.git("switch", "-q", "-c", "trunk")
        self.put("src/Shop/B.cs", "class B2;")
        self.commit()
        self.git("switch", "-q", "work")
        self.assertEqual(checks_base.find_base(self.root, "trunk")[0], fork)


class Solutions(ChecksCase):
    def setUp(self):
        super().setUp()
        (self.root / "Shop.slnx").unlink()
        self.put("src/App/App.sln", 'Project("{F}") = "Mail", "..\\Mail\\Mail.csproj", "{1}"\nEndProject\n'
                 'Project("{F}") = "Mail.Tests", "..\\..\\tests\\Mail.Tests\\Mail.Tests.csproj", "{2}"\nEndProject\n')
        self.put("src/Mail/Mail.slnx", '<Solution><Project Path="Mail.csproj" /></Solution>')
        self.put("src/Shop.slnx", SOLUTION.replace("src/", "").replace("tests/", "../tests/"))
        self.commit()

    def test_the_nearest_solution_that_holds_the_changed_projects(self):
        self.put("src/Mail/M.cs", "class M2;")
        self.assertIn("build src/App/App.sln --nologo", self.main("--base", "HEAD")[1])  # Mail and its tests, near and small
        self.put("src/Core/A.cs", "class A2;")
        self.assertIn("build src/Shop.slnx --nologo", self.main("--base", "HEAD")[1])

    def test_the_full_run_also_tests_a_project_outside_the_solution(self):
        self.put("tests/More.Tests/More.Tests.csproj", TEST_PROJECT.format(reference("../../src/Mail/Mail.csproj")))
        self.commit()
        self.put("src/Mail/M.cs", "class M2;")
        calls = self.main("--base", "HEAD", "--full")[1]
        self.assertIn("test src/App/App.sln -m:1", calls)
        self.assertIn("test tests/More.Tests/More.Tests.csproj", calls)

    def test_a_project_outside_each_solution(self):
        self.put("tools/T/T.csproj", PROJECT.format(""))
        self.commit()
        self.put("tools/T/T.cs", "class T;")
        self.assertIn("build tools/T/T.csproj --nologo", self.main("--base", "HEAD")[1])

    def test_no_choice_names_the_solutions(self):
        with self.assertRaises(SystemExit) as stop, mock.patch("sys.stderr") as error:
            self.main("--start")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("src/Shop.slnx", "".join(str(c.args[0]) for c in error.write.call_args_list))
        self.assertEqual(self.main("--start", "--solution", "src/Shop.slnx")[0], 0)

    def receipts(self):
        return checks.Receipts(self.root).data

    def test_a_change_outside_each_project_is_no_proof(self):
        self.put("web/app.ts", "1")
        code, calls, output = self.main("--base", "HEAD")
        self.assertEqual((code, calls, self.receipts()), (0, [], {}))
        self.assertIn("no .NET check", output)
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            self.main("--base", "HEAD", "--full")
        self.put("src/Mail/M.cs", "class M2;")
        code, calls, output = self.main("--base", "HEAD")
        self.assertIn("test src/App/App.sln -m:1", calls)
        self.assertIn("2 test projects in other solutions did not run", output)
        self.assertEqual(output.splitlines()[-1], "RESULT: pass, but not complete")
        self.assertEqual(self.receipts(), {})
        self.put(".claude/rules/delivery.md", "## Build\n- Tests for `web/**`: `Core.Tests`\n")
        self.assertIn("test tests/Core.Tests/Core.Tests.csproj", self.main("--base", "HEAD")[1])
        self.assertEqual(len(self.receipts()), 1)

    def test_the_full_run_of_a_text_asks_for_a_solution(self):
        self.put("docs/readme.md", "x")
        self.assertEqual(self.main("--base", "HEAD")[0], 0)
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            self.main("--base", "HEAD", "--full")
        self.assertIn("test src/Shop.slnx -m:1", self.main("--base", "HEAD", "--full", "--solution", "src/Shop.slnx")[1])

    def test_a_target_without_tests_gets_no_test_check(self):
        self.put("tools/T/T.csproj", PROJECT.format(""))
        self.commit()
        self.put("tools/T/T.cs", "class T;")
        self.assertEqual([c for c in self.main("--base", "HEAD", "--full")[1] if c.startswith("test")], [])

    def test_a_test_project_of_a_props_file_runs(self):
        for name in ("src/App/App.sln", "src/Mail/Mail.slnx"):
            (self.root / name).unlink()
        self.put("specs/Directory.Build.props", '<Project><ItemGroup><PackageReference Include="MSTest" /></ItemGroup></Project>')
        self.put("specs/Mail.Specs/Mail.Specs.csproj", PROJECT.format(reference("../../src/Mail/Mail.csproj")))
        self.commit()
        self.put("web/app.ts", "1")
        self.assertIn("test specs/Mail.Specs/Mail.Specs.csproj", self.main("--base", "HEAD", "--full")[1])

    def test_an_unclear_reference_never_hides_a_test_project(self):
        for name in ("src/App/App.sln", "src/Mail/Mail.slnx"):
            (self.root / name).unlink()
        for name in ("Core", "Shop", "Mail"):
            (self.root / f"tests/{name}.Tests/{name}.Tests.csproj").unlink()
        self.put("src/Shop/Shop.csproj", PROJECT.format(reference("$(Here)../Core/Core.csproj")))
        self.put("tests/Directory.Build.props", '<Project><ItemGroup><PackageReference Include="MSTest" /></ItemGroup></Project>')
        self.put("tests/In.Specs/In.Specs.csproj", PROJECT.format(""))
        self.put("src/Shop.slnx", '<Solution><Project Path="Shop/Shop.csproj" /><Project Path="Core/Core.csproj" />'
                 '<Project Path="Mail/Mail.csproj" /><Project Path="../tests/In.Specs/In.Specs.csproj" /></Solution>')
        self.commit()
        self.put("src/Core/A.cs", "class A2;")
        for mode in ((), ("--fresh",)):
            _, calls, output = self.main("--base", "HEAD", *mode)
            self.assertTrue([c for c in calls if c.startswith("test src/Shop.slnx -m:1")], calls)
            self.assertEqual(output.splitlines()[-1], "RESULT: pass")
        self.put("tests/Out.Specs/Out.Specs.csproj", PROJECT.format(""))  # in no solution
        output = self.main("--base", "HEAD", "--full")[2]
        self.assertIn("not known if these projects hold tests: Out.Specs", output)
        self.assertEqual(output.splitlines()[-1], "RESULT: pass, but not complete")
        for text in ("<Project><PropertyGroup><IsTestProject>true</IsTestProject></PropertyGroup></Project>",
                     TEST_PROJECT.format(reference("$(Here)../../src/Core/Core.csproj"))):
            self.put("tests/Out.Specs/Out.Specs.csproj", text)
            self.assertIn("test tests/Out.Specs/Out.Specs.csproj", self.main("--base", "HEAD", "--full")[1])

    def test_a_deleted_project_builds_its_solution(self):
        (self.root / "src/Mail/Mail.csproj").unlink()
        self.assertTrue([c for c in self.main("--base", "HEAD")[1] if c.startswith("build")])

    def test_the_solution_also_holds_the_projects_that_use_the_change(self):
        self.put("src/Core/Core.slnx", '<Solution><Project Path="Core.csproj" /></Solution>')
        self.commit()
        self.put("src/Core/A.cs", "class A2;")
        self.assertEqual([c for c in self.main("--base", "HEAD")[1] if c.startswith("build")], ["build src/Shop.slnx --nologo"])

    def test_the_folder_with_global_json_runs_the_command(self):
        self.put("src/global.json", '{"test": {"runner": "Microsoft.Testing.Platform"}}')
        self.commit()
        self.put("src/Core/A.cs", "class A2;")
        calls = self.main("--base", "HEAD")[1]
        self.assertIn("build Shop.slnx --nologo", calls)
        self.assertIn("test tests/Core.Tests/Core.Tests.csproj", calls)  # outside src: this global.json does not count
        self.assertEqual(checks_dotnet.home(self.root, self.root / "src/Mail/Mail.slnx"), self.root / "src")


class Output(unittest.TestCase):
    def test_the_failures_of_microsoft_testing_platform(self):
        text = ("failed Same (44ms)\n  Assert.AreEqual failed. Expected:<1>.\n  from /r/A.Tests/bin/A.Tests.dll (net10.0|x64)\n"
                "    at N.One.Same() in /r/T.cs:3\nfailed Rows (1) (1s 002ms)\n  row 1\n  from /r/A.Tests/bin/A.Tests.dll (net10.0|x64)\n"
                "    at N.One.Rows(Int32 x) in /r/T.cs:3\n\nTest run summary: Failed!\n  total: 5\n  failed: 2\n")
        found = checks_base.failed_tests(text, pathlib.Path("/no/such"), "/r")
        self.assertEqual(found, {"A.Tests|N.One.Same|Same": "Assert.AreEqual failed. Expected:<1>.", "A.Tests|N.One.Rows|Rows (1)": "row 1"})
        self.assertIsNone(checks_base.failed_tests(text.replace("failed: 2", "failed: 3"), pathlib.Path("/no/such"), "/r"))

    def test_the_forms_of_a_fault(self):
        text = ("/r/a/X.cs(3,5): warning CS0168: not used [/r/a/P.csproj]\n  /r/a/X.cs(3,5): warning CS0168: not used [/r/a/P.csproj]\n"
                "/r/a/P.csproj : warning NU1903: bad package [/r/S.slnx]\nCSC : warning CS1030: x [/r/a/P.csproj::TargetFramework=net10.0]\n"
                "    2 Warning(s)\nMSBUILD : error MSB1009: Project file does not exist.\n")
        faults = checks_base.read_faults(text, pathlib.Path("/r"), pathlib.Path("/r"))
        self.assertEqual([(f.file, f.line, f.code, f.level) for f in faults], [
            ("a/X.cs", 3, "CS0168", "warning"), ("a/P.csproj", 0, "NU1903", "warning"), ("CSC", 0, "CS1030", "warning"),
            ("MSBUILD", 0, "MSB1009", "error")])
        faults = checks_base.read_faults("/r/a (b)/X.cs(3,5): warning CS1: x\nCSC : warning : no code\n/home/u/p.targets(5,5): warning MSB3277: y\n",
                                         pathlib.Path("/r"), pathlib.Path("/r"))
        self.assertEqual([(f.file, f.line, f.code) for f in faults], [("a (b)/X.cs", 3, "CS1"), ("CSC", 0, ""), ("/home/u/p.targets", 5, "MSB3277")])
        self.assertFalse(checks_base.Lines(pathlib.Path("/r"), "HEAD").has(faults[2]))

    def test_the_values_of_a_message_count(self):
        one, two, long = "Differ\nExpected: 5\nActual: 7", "Differ\nExpected: 5\nActual: 0", "Differ\n" + "x\n" * 20
        self.assertNotEqual(checks_base.plain(one, "/r"), checks_base.plain(two, "/r"))
        self.assertEqual(checks_base.plain(long, "/r"), "Differ")
        self.assertNotEqual(checks_base.plain('{"total":1500}', "/r"), checks_base.plain('{"total":9900}', "/r"))
        self.assertEqual(checks_base.plain("no /r/a.txt on 127.0.0.1:41234", "/r"), checks_base.plain("no /b/a.txt on 127.0.0.1:51234", "/b"))

    def test_a_test_host_that_cannot_start_is_not_clear(self):
        text = "Test run for /r/A.dll (x)\nFailed!  - Failed:     1, Passed:     1, x\n"
        for more in ("Testhost process for source(s) '/r/B.dll' exited with error: x", "Test Run Aborted.", "Test run for /r/B.dll (x)"):
            self.assertIsNone(checks_base.failed_tests(text + more, pathlib.Path("/no/such"), "/r"))

    @unittest.skipIf(os.name == "nt", "a shell script")
    def test_a_time_limit_also_stops_the_child_processes(self):
        began = time.monotonic()
        code, output = checks_base.execute(["sh", "-c", "echo a; sleep 30 & sleep 30"], "/", 1)
        self.assertEqual((code, output), (None, "a"))
        self.assertLess(time.monotonic() - began, 10)


if __name__ == "__main__":
    unittest.main()
