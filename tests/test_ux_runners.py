"""Tests of the ux-design eval scripts on the shared harness (evals/harness.py).

A fake `claude` on PATH plays the runs, so the tests need no API access. The fake writes its argument
list to a file and lists each --plugin-dir folder as a plugin in its init event, like claude does.
"""
import argparse
import importlib.util
import json
import os
import pathlib
import stat
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
UX = ROOT / "evals" / "ux-design"
sys.path.insert(0, str(ROOT / "evals"))
sys.path.insert(0, str(UX))
import harness  # noqa: E402
import runwatch  # noqa: E402


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, UX / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# evals/dev-stack has a run.py too: load the ux-design one under its own name, and give it to the
# scripts that import `run` only while they load.
run = _load("run", "ux_run")
_before = sys.modules.get("run")
sys.modules["run"] = run
try:
    run3, grade4, trigger = (_load(n, f"ux_{n}") for n in ("run3", "grade4", "trigger"))
finally:
    if _before is None:
        sys.modules.pop("run", None)
    else:
        sys.modules["run"] = _before

FAKE = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, sys
    argv = sys.argv[1:]
    if "--version" in argv:
        print("9.9.9 (Claude Code)"); sys.exit(0)
    with open(os.environ["FAKE_ARGS"], "a") as f:
        f.write(json.dumps(argv) + "\\n")
    prompt = sys.stdin.read()
    plugins = [{"name": "cc-plugin-telemetry", "path": "builtin"}]
    plugins += [{"name": os.path.basename(argv[i + 1]), "path": argv[i + 1]}
                for i, a in enumerate(argv) if a == "--plugin-dir"]
    if os.environ.get("FAKE_USER_COPY"):
        plugins.append({"name": "ux-design", "path": os.environ["FAKE_USER_COPY"]})
    model = argv[argv.index("--model") + 1]
    def out(d):
        print(json.dumps(d), flush=True)
    out({"type": "system", "subtype": "init", "model": model, "session_id": "s1", "mcp_servers": [],
         "plugins": plugins})
    if os.environ.get("FAKE_SKILL"):
        out({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": os.environ["FAKE_SKILL"]}}]}})
    out({"type": "assistant", "message": {"content": [{"type": "text", "text": "done"}]}})
    out({"type": "result", "is_error": False, "result": os.environ.get("FAKE_ANSWER", "report"),
         "total_cost_usd": 0.25, "num_turns": 2, "duration_ms": 10})
''')


class FakeClaude(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="ux-runners-"))
        fake = self.tmp / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.args_file = self.tmp / "args.jsonl"
        env = {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "FAKE_ARGS": str(self.args_file)}
        for p in (mock.patch.dict(os.environ, env), mock.patch.dict(runwatch.DEFAULTS, poll_seconds=0.1),
                  mock.patch.object(harness, "user_plugins", return_value={"ux-design", "mesh"})):
            p.start()
            self.addCleanup(p.stop)

    def argv(self):
        return [json.loads(line) for line in self.args_file.read_text().splitlines()]


class Command(unittest.TestCase):
    def test_run_command_keeps_the_permission_mode_and_tools(self):
        cmd = run.claude_cmd("opus", 12, plugin_dirs=["/p/ux-design"], add_dirs=["/p/ux-design"])
        self.assertNotIn("bypassPermissions", cmd)
        self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "acceptEdits")
        for part in ("--strict-mcp-config", "--setting-sources", "claude-opus-5-5", "Bash(python3:*)", "WebSearch",
                     "Skill", "Agent"):
            self.assertIn(part, cmd)
        self.assertEqual(cmd[cmd.index("--plugin-dir") + 1], "/p/ux-design")
        self.assertEqual(cmd[cmd.index("--add-dir") + 1], "/p/ux-design")

    def test_effort_is_only_on_the_command_when_given(self):
        self.assertNotIn("--effort", run.claude_cmd("opus", 12))
        cmd = run.claude_cmd("opus", 12, effort="high")
        self.assertEqual(cmd[cmd.index("--effort") + 1], "high")

    def test_each_runner_takes_only_a_known_effort(self):
        inside = str(pathlib.Path.home() / "eval-runs-test")
        _before = sys.modules.get("run")
        sys.modules["run"] = run
        try:
            run2, run4 = (_load(n, f"ux_{n}_effort") for n in ("run2", "run4"))
        finally:
            sys.modules.pop("run", None) if _before is None else sys.modules.__setitem__("run", _before)
        for main, argv in ((run.main, [inside, "--plugin", "/p"]), (run2.main, [inside, "--suite", "prototype"]),
                           (run3.main, [inside, "--suite", "brand"]), (run4.main, [inside, "--plugin-old", "/p"])):
            with mock.patch.object(sys, "argv", ["x", *argv, "--effort", "xhigh"]), \
                    self.assertRaises(SystemExit, msg=main.__module__) as stop:
                main()
            self.assertIn("is inside", str(stop.exception.code), main.__module__)
            with mock.patch.object(sys, "argv", ["x", *argv, "--effort", "turbo"]), mock.patch("sys.stderr"), \
                    self.assertRaises(SystemExit, msg=main.__module__) as stop:
                main()
            self.assertEqual(stop.exception.code, 2, main.__module__)

    def test_plugin_problems_compares_paths(self):
        init = {"plugins": [{"name": "cc-plugin-telemetry", "path": "builtin"}, {"name": "ux-design", "path": "/p/ux-design"}]}
        self.assertEqual(run.plugin_problems(init, ["/p/ux-design"]), [])
        self.assertEqual(len(run.plugin_problems(init, [])), 1)
        init["plugins"].append({"name": "ux-design", "path": "/home/u/.claude/plugins/cache/ux-design"})
        self.assertEqual(len(run.plugin_problems(init, ["/p/ux-design"])), 1)

    def test_allow_mcp_accepts_only_the_named_server(self):
        init = {"model": "x", "plugins": [], "mcp_servers": [{"name": "figma", "status": "connected"}]}
        check = harness.isolation_problems
        try:
            run3.allow_mcp({"figma"})
            with mock.patch.object(harness, "user_plugins", return_value=set()):
                self.assertEqual(harness.isolation_problems(init), [])
                init["mcp_servers"].append({"name": "mesh"})
                self.assertEqual(len(harness.isolation_problems(init)), 1)
        finally:
            harness.isolation_problems = check


class RunOne(FakeClaude):
    def job(self, variant, effort=None):
        case = next(c for c in run.EV["cases"])
        args = argparse.Namespace(plugin=str(ROOT / "plugins" / "ux-design"), plugin_v2=None, model="haiku",
                                  budget=1, timeout=60, tag="t", effort=effort)
        return (self.tmp / "runs" / case["name"] / variant / "1", case, variant), args

    def test_baseline_gets_no_plugin(self):
        job, args = self.job("baseline")
        run_dir, outcome, cost = run.run_one(job, args)
        self.assertEqual((outcome, cost), ("ok", 0.25))
        self.assertNotIn("--plugin-dir", self.argv()[0])
        self.assertTrue((run_dir / "transcript.jsonl").exists())
        self.assertEqual((run_dir / "final.md").read_text(), "report")
        meta = json.loads((run_dir / "meta.json").read_text())
        for key in ("cost_usd", "seconds", "exit", "case", "variant", "model", "claude_version", "commit", "attempts"):
            self.assertIn(key, meta)
        self.assertEqual(meta["model"], "claude-haiku-5-5")

    def test_skill_variant_gets_the_plugin(self):
        job, args = self.job("skill")
        run.run_one(job, args)
        argv = self.argv()[0]
        plugin = str((ROOT / "plugins" / "ux-design").resolve())
        self.assertEqual(argv[argv.index("--plugin-dir") + 1], plugin)
        self.assertEqual(argv[argv.index("--add-dir") + 1], plugin)

    def test_the_effort_reaches_the_command_and_meta(self):
        job, args = self.job("skill", effort="high")
        run_dir, _, _ = run.run_one(job, args)
        argv = self.argv()[0]
        self.assertEqual(argv[argv.index("--effort") + 1], "high")
        self.assertEqual(json.loads((run_dir / "meta.json").read_text())["effort"], "high")

    def test_run3_gives_the_effort(self):
        args = argparse.Namespace(plugin=str(ROOT / "plugins" / "ux-design"), model="haiku", budget=1, timeout=60,
                                  effort="medium")
        run_dir = self.tmp / "runs" / "brand" / "brand-raw" / "skill" / "1"
        run3.run_one((run_dir, "brand-raw", "skill", run3.SUITES["brand"]), args)
        argv = self.argv()[0]
        self.assertEqual(argv[argv.index("--effort") + 1], "medium")
        self.assertEqual(json.loads((run_dir / "meta.json").read_text())["effort"], "medium")

    def test_user_copy_of_the_plugin_stops_the_run(self):
        job, args = self.job("skill")
        with mock.patch.dict(os.environ, FAKE_USER_COPY="/home/u/.claude/plugins/cache/ux-design"):
            with self.assertRaises(SystemExit):
                run.run_one(job, args)


class Trigger(FakeClaude):
    def args(self):
        return argparse.Namespace(plugin=[str(ROOT / "plugins" / "ux-design")], model="haiku", budget=1)

    def test_skill_call_is_a_start(self):
        with mock.patch.dict(os.environ, FAKE_SKILL="ux-design:ux-states"):
            rec = trigger.run_query("ux-states", "start", "list the states", self.args(), self.tmp / "out")
        self.assertTrue(rec["ok"])
        self.assertEqual(rec["called"], ["ux-design:ux-states"])
        argv = self.argv()[0]
        self.assertIn("--plugin-dir", argv)
        self.assertEqual(argv[argv.index("--max-turns") + 1], "3")
        self.assertNotIn("Skill", argv[argv.index("--disallowedTools") + 1:argv.index("--allowedTools")])
        self.assertTrue((self.tmp / "out" / "runs" / "ux-states-start-1" / "meta.json").exists())

    def test_no_call_is_quiet(self):
        rec = trigger.run_query("ux-states", "skip", "write a poem", self.args(), self.tmp / "out")
        self.assertTrue(rec["ok"])

    def test_user_copy_stops_the_trigger_check(self):
        with mock.patch.dict(os.environ, FAKE_USER_COPY="/home/u/.claude/plugins/cache/ux-design"):
            with self.assertRaises(SystemExit):
                trigger.run_query("ux-states", "start", "q", self.args(), self.tmp / "out")


class Judge(FakeClaude):
    def test_grader_answer_and_record(self):
        run_dir = self.tmp / "runs" / "party-review-faults" / "new" / "1"
        work = run_dir / "repo" / "docs" / "work" / grade4.SLUG["party-review-faults"]
        work.mkdir(parents=True)
        (work / "ux-design.md").write_text("design")
        (run_dir / "final.md").write_text("reply")
        with mock.patch.dict(os.environ, FAKE_ANSWER='Here: {"F1": {"named": true, "quote": "x"}}'):
            res = grade4.grade(run_dir, "party-review-faults", "haiku", budget=1)
        self.assertEqual(res["F1"]["named"], True)
        self.assertEqual(res["_cost"], 0.25)
        record = run_dir / "grader-1"
        self.assertTrue((record / "answer.md").exists())
        self.assertFalse((record / "final.md").exists())
        argv = self.argv()[0]
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "default")
        self.assertNotIn("--plugin-dir", argv)
        self.assertNotIn("--effort", argv)  # a judge keeps the default effort of its fixed model

    def test_bad_answer_is_asked_again(self):
        run_dir = self.tmp / "runs" / "party-review-faults" / "new" / "1"
        (run_dir / "repo" / "docs" / "work" / grade4.SLUG["party-review-faults"]).mkdir(parents=True)
        (run_dir / "final.md").write_text("reply")
        with mock.patch.dict(os.environ, FAKE_ANSWER="no json"):
            res = grade4.grade(run_dir, "party-review-faults", "haiku", budget=1)
        self.assertIn("_error", res)
        self.assertEqual(len(self.argv()), 2)


if __name__ == "__main__":
    unittest.main()
