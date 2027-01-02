"""Tests for shared/land.py: a push to the trunk needs a passed check and a review of the same content."""
import contextlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "shared"))
import checks  # noqa: E402
import land  # noqa: E402

PROJECT = '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup>{}</ItemGroup></Project>'


@unittest.skipIf(os.name == "nt", "the fake dotnet is a shell script")
class LandTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = pathlib.Path(folder.name).resolve()
        tools = self.base / "tools"
        tools.mkdir()
        (tools / "dotnet").write_text(f'#!/bin/sh\n[ -e "{self.base}/fail" ] && exit 1\nexit 0\n')
        (tools / "dotnet").chmod(0o755)
        environment = mock.patch.dict(os.environ, {
            "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})
        environment.start()
        self.addCleanup(environment.stop)
        self.remote, self.root, self.other = self.base / "remote.git", self.base / "mine", self.base / "other"
        self.run_git(self.base, "init", "-q", "--bare", "-b", "main", str(self.remote))
        self.run_git(self.base, "clone", "-q", str(self.remote), str(self.root))
        self.run_git(self.root, "switch", "-q", "-C", "main")
        for name in ("A", "B"):
            self.put(f"src/{name}/{name}.csproj", PROJECT.format(""))
            self.put(f"src/{name}/{name}.cs", f"class {name};\n")
            self.put(f"tests/{name}.Tests/{name}.Tests.csproj", PROJECT.format(f'<ProjectReference Include="../../src/{name}/{name}.csproj" />'))
        self.put("All.slnx", "<Solution />")
        self.settings("- Flow: trunk\n")
        self.commit("start")
        self.run_git(self.root, "push", "-q", "origin", "main")
        self.run_git(self.base, "clone", "-q", str(self.remote), str(self.other))
        self.run_git(self.root, "switch", "-q", "-c", "feat/task")
        self.review = self.base / "review.md"

    def run_git(self, folder, *args):
        return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True).stdout.strip()

    def put(self, name, text, root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def settings(self, text):
        self.put(".claude/rules/delivery.md", f"# Facts\n\n## Code workflow\n{text}\n")

    def commit(self, message="x", root=None):
        self.run_git(root or self.root, "add", "-A")
        self.run_git(root or self.root, "commit", "-qm", message)

    def check(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return checks.main(["--root", str(self.root), "--out", str(self.base / "checks.md"), *args])

    def approve(self, word="approved", commit=None):
        self.review.write_text(f"# Review\n\nLand: {word} {commit or self.run_git(self.root, 'rev-parse', '--short', 'HEAD')}\n")
        return self.land("reviewed", "--file", str(self.review))

    def affected(self):
        return self.check("--base", "origin/main")

    def land(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = land.main(["--root", str(self.root), *args])
        return code, out.getvalue() + err.getvalue()

    def task(self, name="src/A/A.cs", text="class A2;\n"):
        self.put(name, text)
        self.commit("task")

    def ready(self):
        self.task()
        self.assertEqual(self.affected(), 0)
        self.assertEqual(self.approve()[0], 0)

    def trunk(self):
        return self.run_git(self.remote, "rev-parse", "main")

    def refused(self, text, *args):
        before = self.trunk()
        code, output = self.land("push", *args)
        self.assertEqual(code, 1, output)
        self.assertIn(text, output)
        self.assertEqual(self.trunk(), before)

    def other_lands(self, name, text):
        self.put(name, text, self.other)
        self.commit("other", self.other)
        self.run_git(self.other, "push", "-q", "origin", "HEAD:main")

    def test_a_checked_and_reviewed_task_lands(self):
        self.ready()
        self.assertEqual(self.land("push")[0], 0)
        self.assertEqual(self.trunk(), self.run_git(self.root, "rev-parse", "HEAD"))
        self.refused("there is no commit")

    def test_no_check_no_push(self):
        self.task()
        self.approve()
        self.refused("no passed run of checks.py")
        (self.base / "fail").touch()
        self.assertEqual(self.affected(), 1)
        self.refused("no passed run of checks.py")

    def test_a_check_of_one_part_does_not_count(self):
        self.task()
        self.approve()
        self.check("--only", "build")
        self.refused("no passed run of checks.py")

    def test_no_review_no_push(self):
        self.task()
        self.affected()
        self.refused("no review")

    def test_a_change_after_the_review_needs_a_new_review(self):
        self.ready()
        self.task("src/A/A.cs", "class Other;\n")
        self.affected()
        self.refused("no review")

    def test_a_change_after_the_check_needs_a_new_check(self):
        self.ready()
        self.task("src/A/A.cs", "class Other;\n")
        self.approve()
        self.refused("no passed run")

    def test_only_the_exact_line_of_the_reviewer_counts(self):
        self.task()
        head = self.run_git(self.root, "rev-parse", "HEAD")
        for text in ("", "Status: APPROVED\n", "## Verdict BLOCKED\n", f"Land: approved\n", f"Land: approved {head} but one finding is open\n",
                     f"Land: refused {head}\n", f"Land: approved {head}\nLand: refused {head}\n", "Land: approved 1234567\n"):
            with self.subTest(text):
                self.review.write_text(text)
                self.assertEqual(self.land("reviewed", "--file", str(self.review))[0], 1)
        self.review.write_text(f"Land: refused {head}\n\nLand: approved {head}\n")
        self.assertEqual(self.land("reviewed", "--file", str(self.review))[0], 0)
        self.assertEqual(self.land("reviewed", "--file", str(self.base / "gone.md"))[0], 1)

    def test_a_later_refusal_cancels_the_approval(self):
        self.ready()
        self.assertEqual(self.approve("refused")[0], 1)
        self.refused("no review")

    def test_a_refusal_in_the_recorded_file_stops_the_push(self):
        self.ready()
        with self.review.open("a") as file:
            file.write(f"Land: refused {self.run_git(self.root, 'rev-parse', 'HEAD')}\n")
        self.refused("does not say approved any more")

    def test_a_refusal_counts_also_with_an_open_change(self):
        self.ready()
        self.put("src/A/A.cs", "class Open;\n")
        self.assertEqual(self.approve("refused")[0], 1)
        self.run_git(self.root, "checkout", "-q", "--", ".")
        self.refused("no review")

    def test_a_refusal_of_an_earlier_commit_cancels_its_approval(self):
        self.ready()
        first = self.run_git(self.root, "rev-parse", "HEAD")
        self.task("src/A/A.cs", "class Other;\n")
        self.assertEqual(self.approve("refused", first)[0], 1)
        self.run_git(self.root, "reset", "-q", "--hard", first)
        self.refused("no review")

    def test_another_approval_does_not_hide_a_refusal(self):
        self.ready()
        security, head = self.base / "security.md", self.run_git(self.root, "rev-parse", "HEAD")
        security.write_text(f"Land: refused {head}\n")
        self.assertEqual(self.land("reviewed", "--file", str(security))[0], 1)
        code, output = self.approve()
        self.assertEqual(code, 1)
        self.assertIn("security.md refused these changes", output)
        security.write_text(f"Land: refused {head}\nLand: approved {self.run_git(self.root, 'rev-parse', 'main')}\n")
        self.assertEqual(self.land("reviewed", "--file", str(security))[0], 1)
        self.assertEqual(self.approve()[0], 1)  # an approval of another commit does not count for this one
        security.write_text(f"Land: refused {head}\nLand: approved {head}\n")
        self.assertEqual(self.land("reviewed", "--file", str(self.review), "--file", str(security))[0], 0)
        self.assertEqual(self.land("push")[0], 0)

    def test_a_conflict_in_an_open_log_is_not_hidden(self):
        self.put("docs/work/item/log.md", "start\n")
        self.commit("log")
        self.run_git(self.root, "push", "-q", "origin", "HEAD:main")
        self.run_git(self.other, "pull", "-q", "origin", "main")
        self.ready()
        self.put("docs/work/item/log.md", "mine\n")
        self.other_lands("docs/work/item/log.md", "theirs\n")
        self.refused("conflict in docs/work/item/log.md")
        self.affected()
        self.refused("conflict in docs/work/item/log.md")
        self.assertIn("autostash", self.run_git(self.root, "stash", "list"))

    def test_a_rebase_that_cannot_start_shows_the_error_of_git(self):
        self.put("docs/work/item/new.md", "mine")
        self.ready()
        self.run_git(self.root, "rm", "-q", "--cached", "docs/work/item/new.md")
        self.run_git(self.root, "commit", "-qm", "no log")
        self.other_lands("docs/work/item/new.md", "theirs")
        self.refused("untracked")
        self.assertEqual((self.root / "docs/work/item/new.md").read_text(), "mine")

    def test_each_review_file_must_approve(self):
        self.task()
        self.approve()
        security = self.base / "security.md"
        security.write_text(f"Land: refused {self.run_git(self.root, 'rev-parse', 'HEAD')}\n")
        self.assertEqual(self.land("reviewed", "--file", str(self.review), "--file", str(security))[0], 1)

    def test_the_review_of_an_earlier_commit_does_not_count(self):
        self.task()
        earlier = self.run_git(self.root, "rev-parse", "HEAD")
        self.task("src/A/A.cs", "class Other;\n")
        self.assertEqual(self.approve(commit=earlier)[0], 1)

    def test_the_trunk_moves_between_the_check_and_the_push(self):
        self.ready()
        self.other_lands("src/B/B.cs", "class B2;\n")
        before = self.trunk()
        code, output = self.land("push")
        self.assertEqual(code, 3, output)
        self.assertEqual(self.trunk(), before)
        self.refused("no passed run of checks.py")
        self.assertEqual(self.affected(), 0)
        self.assertEqual(self.land("push")[0], 0)  # the same diff: the review still counts
        self.assertEqual(self.run_git(self.remote, "show", "main:src/B/B.cs"), "class B2;")
        self.assertEqual(self.run_git(self.remote, "show", "main:src/A/A.cs"), "class A2;")

    def test_a_rebase_that_moves_the_lines_keeps_the_review(self):
        self.put("src/A/Long.cs", "".join(f"// {n}\n" for n in range(40)))
        self.commit("long")
        self.run_git(self.root, "push", "-q", "origin", "HEAD:main")
        self.run_git(self.other, "pull", "-q", "origin", "main")
        lines = [f"// {n}\n" for n in range(40)]
        self.task("src/A/Long.cs", "".join(lines[:35] + ["// mine\n"] + lines[35:]))
        self.affected()
        self.approve()
        self.other_lands("src/A/Long.cs", "// theirs\n" + "".join(lines))
        self.assertEqual(self.land("push")[0], 3)
        self.affected()
        self.assertEqual(self.land("push")[0], 0)

    def test_a_push_at_the_same_time_asks_for_another_try(self):
        self.ready()
        real = subprocess.run

        def race(command, **options):
            if command[:1] == ["git"] and "push" in command and str(self.root) in command:
                self.assertFalse([a for a in command if a.startswith(("--force", "-f", "+"))])
                with mock.patch.object(subprocess, "run", real):
                    self.other_lands("src/B/B.cs", "class Race;\n")
            return real(command, **options)

        with mock.patch.object(land.subprocess, "run", race):
            self.assertEqual(self.land("push")[0], 3)
        self.assertEqual(self.run_git(self.remote, "show", "main:src/B/B.cs"), "class Race;")
        for text in ("cannot lock ref 'refs/heads/main'", "! [rejected] (fetch first)", "(non-fast-forward)"):
            self.assertRegex(text, land.MOVED)

    def test_a_failed_run_cancels_an_earlier_pass(self):
        self.ready()
        (self.base / "fail").touch()
        self.assertEqual(self.check("--fresh"), 1)
        (self.base / "fail").unlink()
        self.refused("no passed run")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            checks.main(["--root", str(self.root), "--out", str(self.base / "c.md"), "--only", "build"])
        self.assertNotIn("same files", out.getvalue())

    def test_a_file_that_changes_during_the_run_gives_no_pass(self):
        self.task()
        self.approve()
        fake = self.base / "tools" / "dotnet"
        good = fake.read_text()
        fake.write_text(f'#!/bin/sh\necho "class During;" > "{self.root}/src/A/A.cs"\n')
        self.assertEqual(self.affected(), 0)
        fake.write_text(good)
        self.run_git(self.root, "checkout", "-q", "--", ".")
        self.refused("no passed run")

    def test_logs_of_the_flow_can_be_open(self):
        self.put("docs/work/item/commands.jsonl", "1\n")
        self.ready()
        self.put("docs/work/item/commands.jsonl", "1\n2\n")
        self.put("docs/work/item/new.md", "x")
        self.other_lands("src/B/B.cs", "class B2;\n")
        self.assertEqual(self.land("push")[0], 3)
        self.assertEqual((self.root / "docs/work/item/commands.jsonl").read_text(), "1\n2\n")
        self.affected()
        self.assertEqual(self.land("push")[0], 0)
        self.commit("the last logs")
        self.assertEqual(self.land("push")[0], 0)  # work files only

    def test_hidden_changes_are_refused(self):
        self.ready()
        self.run_git(self.root, "config", "status.showUntrackedFiles", "no")
        self.put("src/A/Helper.cs", "class H;")
        self.refused("Helper.cs")
        (self.root / "src/A/Helper.cs").unlink()
        for flag in ("skip-worktree", "assume-unchanged"):
            self.run_git(self.root, "update-index", f"--{flag}", "src/B/B.cs")
            self.put("src/B/B.cs", "class Hidden;")
            self.affected()
            self.refused("git hides changes")
            self.put("src/B/B.cs", "class B;\n")
            self.run_git(self.root, "update-index", f"--no-{flag}", "src/B/B.cs")

    def test_a_submodule_or_a_text_filter_cannot_hide_a_change(self):
        lib = self.base / "lib"
        self.run_git(self.base, "init", "-q", str(lib))
        self.put("f", "1", lib)
        self.commit("1", lib)
        self.run_git(self.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(lib), "lib")
        self.run_git(self.root, "config", "-f", ".gitmodules", "submodule.lib.ignore", "all")
        self.put(".gitattributes", "*.cs diff=flat\n")
        self.run_git(self.root, "config", "diff.flat.textconv", "echo same #")
        self.commit("module")
        self.run_git(self.root, "push", "-q", "origin", "HEAD:main")
        self.task()
        key = land.diff_key(self.root, "origin/main")
        self.task("src/A/A.cs", "class Other;\n")
        second = land.diff_key(self.root, "origin/main")
        self.assertNotEqual(key, second)
        self.put("f", "2", self.root / "lib")
        self.commit("2", self.root / "lib")
        self.run_git(self.root, "add", "-f", "lib")
        self.run_git(self.root, "commit", "-qm", "bump")
        self.assertNotEqual(land.diff_key(self.root, "origin/main"), second)

    def test_work_on_the_local_trunk_keeps_the_risk(self):
        self.run_git(self.root, "switch", "-q", "main")
        self.task("src/A/LoginController.cs", "class LoginController;\n")
        self.run_git(self.root, "switch", "-q", "-c", "feat/next")
        self.task()
        self.affected()
        self.approve()
        self.refused("full checks are necessary (riskcheck.py")

    def test_a_risk_check_that_cannot_run_needs_the_full_checks(self):
        self.ready()
        with mock.patch.object(land.sys, "executable", "/bin/false"):
            self.refused("riskcheck.py could not run")

    def test_a_task_cannot_relax_its_own_push(self):
        self.settings("- Flow: trunk\n- Push deploys: yes\n")
        self.commit("deploys")
        self.run_git(self.root, "push", "-q", "origin", "HEAD:main")
        self.settings("- Flow: trunk\n\n## Build\n- No test reads: `src/**`, `.claude/**`\n")
        self.task()
        self.affected()
        self.approve()
        self.refused("a push deploys")
        self.check("--full", "--only", "build")
        self.check("--full")
        self.refused("--fresh")
        self.check("--fresh")
        self.assertEqual(self.land("push")[0], 0)

    def test_a_full_run_stays_after_a_smaller_run(self):
        self.task("src/A/LoginController.cs", "class LoginController;\n")
        self.check("--full")
        self.affected()
        self.approve()
        self.assertEqual(self.land("push")[0], 0)

    def test_a_check_of_a_subfolder_does_not_count(self):
        self.task()
        self.approve()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(checks.main(["--root", str(self.root / "src/A"), "--out", str(self.base / "c.md")]), 0)
        self.refused("no passed run")

    def test_a_merge_commit_is_refused(self):
        self.task()
        self.run_git(self.root, "switch", "-q", "-c", "side", "main")
        self.task("src/B/B.cs", "class Side;\n")
        self.run_git(self.root, "switch", "-q", "feat/task")
        self.run_git(self.root, "merge", "-q", "--no-ff", "-m", "merge", "side")
        self.affected()
        self.approve()
        self.refused("merge commit")

    def test_a_rebase_of_the_person_stays(self):
        self.ready()
        (self.root / ".git/rebase-merge").mkdir()
        self.refused("is not ready")
        self.assertTrue((self.root / ".git/rebase-merge").is_dir())

    def test_a_conflict_leaves_the_branch_as_it_was(self):
        self.ready()
        head = self.run_git(self.root, "rev-parse", "HEAD")
        self.other_lands("src/A/A.cs", "class Conflict;\n")
        self.refused("conflicts in src/A/A.cs")
        self.assertEqual(self.run_git(self.root, "rev-parse", "HEAD"), head)
        self.assertEqual(self.run_git(self.root, "status", "--porcelain"), "")

    def test_uncommitted_work_is_refused(self):
        self.ready()
        self.put("src/A/New.cs", "class N;")
        self.refused("without a commit")

    def test_a_risk_or_a_deploy_needs_the_full_checks(self):
        self.ready()
        self.refused("full checks are necessary (--full)", "--full")
        self.task("src/A/LoginController.cs", "class LoginController;\n")
        self.affected()
        self.approve()
        self.refused("full checks are necessary (riskcheck.py")
        self.assertEqual(self.check("--full"), 0)
        self.assertEqual(self.land("push")[0], 0)

    def test_a_push_that_deploys_needs_the_full_checks(self):
        self.settings("- Flow: trunk\n- Push deploys: yes, to production\n")
        self.commit("settings")
        self.run_git(self.root, "push", "-q", "origin", "HEAD:main")
        self.task("src/B/B.cs", "class B3;\n")
        self.check("--base", "HEAD")
        self.approve()
        self.refused("a push deploys")

    def test_a_base_that_is_not_on_the_trunk_is_refused(self):
        self.task()
        self.task("src/B/B.cs", "class B2;\n")
        self.check("--base", "HEAD~1")
        self.approve()
        self.refused("not on the trunk")

    def test_work_files_do_not_need_a_new_check_or_review(self):
        self.ready()
        self.task("docs/work/item/log.md", "done")
        self.assertEqual(self.land("push")[0], 0)

    def test_a_change_of_the_lock_file_needs_a_check_and_a_review(self):
        self.ready()
        self.task(".dev-flow/spec-lock.json", '{"files": {}}')
        self.refused("no passed run")
        self.affected()
        self.refused("no review")

    def test_other_flows_are_refused(self):
        for text, reason in (("- Flow: pull request\n", "Flow: trunk"), ("", "Flow: trunk"),
                             ("- Flow: trunk\n\n## Process\n- Work process: Autonomous\n", "Autonomous")):
            with self.subTest(text):
                self.settings(text)
                self.run_git(self.root, "commit", "-qam", "settings", "--allow-empty")
                self.run_git(self.root, "push", "-q", "origin", "HEAD:main")
                self.refused(reason)

    def test_a_repository_without_checks_gets_no_receipt(self):
        for name in ("All.slnx", "src/A/A.csproj", "src/B/B.csproj", "tests/A.Tests/A.Tests.csproj", "tests/B.Tests/B.Tests.csproj"):
            (self.root / name).unlink()
        self.commit()
        self.check("--full")
        self.approve()
        self.refused("no passed run", "--full")

    def test_another_trunk_and_remote(self):
        self.run_git(self.root, "remote", "rename", "origin", "company")
        self.settings("- Flow: trunk\n- Trunk: `develop`\n- Remote: company\n")
        self.commit("settings")
        self.run_git(self.root, "push", "-q", "company", "HEAD:develop")
        self.task()
        self.check("--base", "company/develop")
        self.approve()
        before = self.trunk()
        self.assertEqual(self.land("push")[0], 0)
        self.assertEqual(self.trunk(), before)
        self.assertEqual(self.run_git(self.remote, "rev-parse", "develop"), self.run_git(self.root, "rev-parse", "HEAD"))

    def test_the_default_trunk_is_the_default_branch_of_the_remote(self):
        self.run_git(self.root, "push", "-q", "origin", "main:master")
        self.run_git(self.remote, "symbolic-ref", "HEAD", "refs/heads/master")
        self.run_git(self.root, "remote", "set-head", "origin", "-a")
        self.assertEqual(land.trunk_of(self.root, {})[1], "master")

    def test_a_task_cannot_choose_another_trunk(self):
        self.run_git(self.root, "push", "-q", "origin", "main:release")
        self.settings("- Flow: trunk\n- Trunk: release\n")
        self.task()
        self.check("--fresh")
        self.refused("names another trunk")


if __name__ == "__main__":
    unittest.main()
