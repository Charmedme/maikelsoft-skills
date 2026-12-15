"""Tests of evals/harness.py and the process-group stop of evals/runwatch.py.

A fake `claude` script plays each case (a normal run, an API error, a stall, a child process that
outlives the run), so the tests need no API access.
"""
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals"))
import harness  # noqa: E402
import runwatch  # noqa: E402

INIT = {"type": "system", "subtype": "init", "model": "claude-haiku-5-5", "session_id": "s1",
        "mcp_servers": [], "plugins": [{"name": "cc-plugin-telemetry"}]}


def result(text, is_error=False, status=None, cost=0.01):
    return {"type": "result", "subtype": "error" if is_error else "success", "is_error": is_error,
            "result": text, "total_cost_usd": cost, "num_turns": 2, "duration_ms": 1000,
            "api_error_status": status}


def stream(*events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


class ParseStream(unittest.TestCase):
    def write(self, text):
        f = pathlib.Path(tempfile.mkdtemp()) / "stream.jsonl"
        f.write_text(text, encoding="utf-8")
        return f

    def test_keeps_longest_result_and_sums_cost(self):
        f = self.write(stream(INIT, {"type": "assistant"}, result("the full report " * 10), result("ok")))
        facts = harness.parse_stream(f)
        self.assertTrue(facts["final"].startswith("the full report"))
        self.assertEqual(facts["results"], 2)
        self.assertAlmostEqual(facts["cost_usd"], 0.02)
        self.assertEqual(facts["session_id"], "s1")

    def test_broken_lines_and_missing_file(self):
        f = self.write("not json\n{broken\n" + stream(INIT))
        self.assertIsNotNone(harness.parse_stream(f)["init"])
        self.assertIsNone(harness.parse_stream(f.parent / "none.jsonl")["init"])


class Classify(unittest.TestCase):
    def facts(self, *events):
        d = tempfile.mkdtemp()
        pathlib.Path(d, "stream.jsonl").write_text(stream(*events), encoding="utf-8")
        return harness.parse_stream(pathlib.Path(d, "stream.jsonl")), d

    def test_outcomes(self):
        cases = [
            ((INIT, {"type": "assistant"}, result("done")), 0, "ok"),
            ((), 1, "infra"),
            ((INIT, result("API Error: 529 overloaded", True)), 1, "infra"),
            ((INIT, result("API Error", True, status=500)), 1, "infra"),
            ((INIT, {"type": "assistant"}, result("Exceeded max budget", True)), 1, "budget"),
            ((INIT, result("Opus 5.5's safeguards flagged this session", True)), 1, "refused"),
            ((INIT, {"type": "assistant"}), "stopped: wall time over 25 min", "stopped"),
            ((INIT,), "stopped: no output for 6 min", "infra"),
            ((INIT, {"type": "assistant"}), 1, "model_error"),
        ]
        for events, code, want in cases:
            facts, d = self.facts(*events)
            self.assertEqual(harness.classify(code, facts, d), want, (events, code))


class Isolation(unittest.TestCase):
    def test_clean_init_passes(self):
        with mock.patch.object(harness, "user_plugins", return_value={"dev-stack", "mesh"}):
            self.assertEqual(harness.isolation_problems(INIT, (), "haiku"), [])

    def test_leaks_are_found(self):
        init = dict(INIT, mcp_servers=[{"name": "mesh"}], plugins=[{"name": "dev-stack"}], model="claude-opus-5-5")
        with mock.patch.object(harness, "user_plugins", return_value={"dev-stack"}):
            problems = harness.isolation_problems(init, (), "haiku")
        self.assertEqual(len(problems), 3)

    def test_given_plugin_dir_is_allowed(self):
        init = dict(INIT, plugins=[{"name": "dev-stack"}])
        with mock.patch.object(harness, "user_plugins", return_value={"dev-stack"}):
            self.assertEqual(harness.isolation_problems(init, ["/x/plugins/dev-stack"]), [])

    def test_a_plugin_of_the_variant_that_did_not_load_is_a_problem(self):
        init = dict(INIT, plugins=[{"name": "dev-stack"}],
                    plugin_errors=[{"plugin": "dev-team", "message": "Dependency dev-flow is not installed"}])
        problems = harness.load_problems(init, ["/x/dev-team", "/x/dev-stack"])
        self.assertEqual(len(problems), 2)
        self.assertEqual(harness.load_problems(init, ["/x/dev-stack"]), [])
        self.assertIn("dev-team", problems[0])
        self.assertIn("dev-flow", problems[1])


class CommandAndDirs(unittest.TestCase):
    def test_command_is_isolated(self):
        cmd = harness.command("sonnet", 5, disallowed=("WebFetch",), plugin_dirs=["/p/dev-stack"])
        for part in ("claude-sonnet-5-5", "--setting-sources", "project,local", "--strict-mcp-config",
                     "--no-session-persistence", "Agent", "Skill", "Monitor", "WebFetch", "/p/dev-stack"):
            self.assertIn(part, cmd)

    def test_resume_keeps_session_files(self):
        cmd = harness.command("haiku", 1, resume="abc")
        self.assertNotIn("--no-session-persistence", cmd)
        self.assertEqual(cmd[-2:], ["--resume", "abc"])

    def test_keep_session_for_a_first_turn(self):
        self.assertNotIn("--no-session-persistence", harness.command("haiku", 1, keep_session=True))

    def test_allow_tools(self):
        self.assertNotIn("Skill", harness.command("haiku", 1, allow_tools=("Skill",)))

    def test_run_dir_in_home_is_refused(self):
        with self.assertRaises(SystemExit):
            harness.check_run_dir(pathlib.Path.home() / "eval-runs" / "x")
        self.assertEqual(harness.check_run_dir("/var/tmp/x"), pathlib.Path("/var/tmp/x").resolve())

    def test_child_env_drops_parent_vars(self):
        with mock.patch.dict(os.environ, {"CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "p"}):
            env = harness.child_env()
        self.assertNotIn("CLAUDECODE", env)
        self.assertEqual(env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"], "1")

    def test_child_env_puts_the_user_dotnet_first(self):
        dotnet = str(pathlib.Path.home() / ".dotnet")
        with mock.patch.dict(os.environ, {"PATH": os.pathsep.join(["/usr/bin", dotnet]), "CLAUDE_PLUGIN_ROOT": "/p"}):
            env = harness.child_env()
        self.assertEqual(env["PATH"].split(os.pathsep), [dotnet, "/usr/bin"])
        self.assertNotIn("CLAUDE_PLUGIN_ROOT", env)


FAKE = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, pathlib, subprocess, sys, time
    state = pathlib.Path(os.environ["FAKE_STATE"])
    n = int(state.read_text()) + 1 if state.exists() else 1
    state.write_text(str(n))
    mode = os.environ["FAKE_MODE"].split(",")[min(n, len(os.environ["FAKE_MODE"].split(","))) - 1]
    sys.stdin.read()
    init = {"type": "system", "subtype": "init", "model": "claude-haiku-5-5", "session_id": "s%d" % n,
            "mcp_servers": [], "plugins": []}
    def out(d):
        print(json.dumps(d), flush=True)
    if mode == "nostart":
        sys.stderr.write("Connection error\\n"); sys.exit(1)
    out(init)
    if mode == "overloaded":
        out({"type": "result", "is_error": True, "result": "API Error: 529 overloaded", "api_error_status": 529})
        sys.exit(1)
    if mode == "child":
        child = subprocess.Popen(["sleep", "600"])
        pathlib.Path(os.environ["FAKE_CHILD"]).write_text(str(child.pid))
        out({"type": "assistant"})
        time.sleep(600)
    out({"type": "assistant"})
    out({"type": "result", "is_error": False, "result": "report " + str(n), "total_cost_usd": 0.5,
         "num_turns": 3, "duration_ms": 10})
''')


class FakeClaudeRuns(unittest.TestCase):
    """End-to-end runs of run_claude with a fake claude on PATH."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="harness-test-"))
        fake = self.tmp / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.env = dict(os.environ, PATH=f"{fake.parent}{os.pathsep}{os.environ['PATH']}",
                        FAKE_STATE=str(self.tmp / "state"), FAKE_CHILD=str(self.tmp / "child"))
        self.patch = mock.patch.object(harness, "user_plugins", return_value=set())
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def run_fake(self, mode, limits=None, retries=2):
        env = dict(self.env, FAKE_MODE=mode)
        run_dir = self.tmp / "run"
        meta = harness.run_claude(["claude", "-p"], self.tmp, run_dir, "prompt", limits=dict(
            {"poll_seconds": 0.2}, **(limits or {})), retries=retries, env=env, model="haiku",
            backoff=(0,), log=lambda *a: None)
        return meta, run_dir

    def test_ok_first_time(self):
        meta, run_dir = self.run_fake("ok")
        self.assertEqual((meta["outcome"], len(meta["attempts"]), meta["final"]), ("ok", 1, "report 1"))
        self.assertEqual(meta["model"], "claude-haiku-5-5")

    def test_infra_then_ok_is_retried(self):
        meta, run_dir = self.run_fake("nostart,overloaded,ok")
        self.assertEqual([a["outcome"] for a in meta["attempts"]], ["infra", "infra", "ok"])
        self.assertEqual(meta["final"], "report 3")
        self.assertTrue((run_dir / "attempt-1" / "stderr.log").exists())

    def test_retries_are_bounded(self):
        meta, _ = self.run_fake("overloaded", retries=1)
        self.assertEqual((meta["outcome"], len(meta["attempts"])), ("infra", 2))

    def test_stop_ends_the_children(self):
        meta, _ = self.run_fake("child", limits={"max_minutes": 0.05}, retries=0)
        self.assertEqual(meta["outcome"], "stopped")
        pid = int((self.tmp / "child").read_text())
        for _ in range(100):  # wait up to 10 s: a busy machine can be slow to end the process
            alive = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
            if alive == "" or alive.startswith("Z"):
                break
            time.sleep(0.1)
        self.assertTrue(alive == "" or alive.startswith("Z"), f"child {pid} still runs: {alive}")

    def test_write_run(self):
        meta, run_dir = self.run_fake("ok")
        harness.write_run(run_dir, meta)
        self.assertEqual((run_dir / "final.md").read_text(), "report 1")
        self.assertNotIn("final", json.loads((run_dir / "meta.json").read_text()))



class StopOnSignal(unittest.TestCase):
    """A stopped runner stops its runs too (each run has a process group of its own)."""

    def test_sigterm_to_the_runner_ends_the_live_runs(self):
        import signal
        import subprocess
        import time
        with tempfile.TemporaryDirectory() as tmp:
            runner = pathlib.Path(tmp, "runner.py")
            runner.write_text(textwrap.dedent(f'''\
                import sys, threading, pathlib
                sys.path.insert(0, {str(ROOT / "evals")!r})
                import runwatch
                def one(n):
                    d = pathlib.Path({tmp!r}, str(n)); d.mkdir()
                    runwatch.run_watched(["sh", "-c", "echo $$ > pid; exec sleep 300"], d, None, d,
                                         {{"poll_seconds": 1}}, log=lambda *a: None)
                ts = [threading.Thread(target=one, args=(n,)) for n in (1, 2)]
                [t.start() for t in ts]; [t.join() for t in ts]
                '''), encoding="utf-8")
            proc = subprocess.Popen([sys.executable, str(runner)])
            pids = []
            for _ in range(150):  # up to 30 s for the processes to start
                files = [pathlib.Path(tmp, str(n), "pid") for n in (1, 2)]
                if all(f.is_file() and f.read_text().strip() for f in files):
                    pids = [int(f.read_text()) for f in files]
                    break
                time.sleep(0.2)
            self.assertEqual(len(pids), 2)
            proc.send_signal(signal.SIGTERM)
            proc.wait(30)
            for pid in pids:
                for _ in range(100):  # wait up to 10 s: a busy machine can be slow to end the process
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    time.sleep(0.1)
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)


class DriverStop(unittest.TestCase):
    """A stopped measure driver starts no new runner while it waits for the runners that it stopped."""

    def test_sigterm_to_the_driver_starts_no_new_runner(self):
        import signal
        import subprocess
        import time
        with tempfile.TemporaryDirectory() as tmp:
            pids = pathlib.Path(tmp, "pids")
            driver = pathlib.Path(tmp, "driver.py")
            driver.write_text(textwrap.dedent(f'''\
                import sys, threading, pathlib
                sys.path.insert(0, {str(ROOT / "evals")!r})
                import measure
                measure.own_process_group()
                cmd = ["sh", "-c", "echo $$ >> " + {str(pids)!r} + "; exec sleep 300"]
                def worker():
                    for _ in range(5):
                        measure.execute(cmd, pathlib.Path({tmp!r}, "log.txt"))
                ts = [threading.Thread(target=worker) for _ in range(2)]
                [t.start() for t in ts]; [t.join() for t in ts]
                '''), encoding="utf-8")
            proc = subprocess.Popen([sys.executable, str(driver)])
            for _ in range(150):  # up to 30 s for the processes to start
                if pids.is_file() and len(pids.read_text().split()) == 2:
                    break
                time.sleep(0.2)
            self.assertEqual(len(pids.read_text().split()), 2)
            proc.send_signal(signal.SIGTERM)
            proc.wait(40)
            started = [int(p) for p in pids.read_text().split()]
            self.assertEqual(len(started), 2, "the driver started a runner after the stop")
            for pid in started:
                for _ in range(100):  # wait up to 10 s: a busy machine can be slow to end the process
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    time.sleep(0.1)
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)


class UsageLimit(unittest.TestCase):
    """A usage limit of the account stops the measure run; a run that did not get a fair chance does not count."""

    def test_the_limit_text_is_its_own_outcome(self):
        facts = {"error_text": "You've hit your weekly limit · resets Dec 4, 6pm (Europe/Amsterdam)", "init": {},
                 "is_error": True, "api_error_status": None, "results": 1, "assistant_events": 0}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(harness.classify(1, facts, tmp), "limit")
            self.assertEqual(harness.classify(1, dict(facts, error_text="Overloaded"), tmp), "infra")

    def test_an_infra_or_limit_run_gets_no_final_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            for outcome in ("infra", "limit"):
                run = pathlib.Path(tmp, outcome)
                run.mkdir()
                harness.write_run(run, {"outcome": outcome, "final": "x"})
                self.assertFalse((run / "final.md").exists())
                self.assertTrue((run / "meta.json").exists())
            harness.write_run(pathlib.Path(tmp), {"outcome": "ok", "final": "x"})
            self.assertTrue(pathlib.Path(tmp, "final.md").exists())

    def test_the_measure_driver_stops_when_a_runner_ends_with_the_limit_exit(self):
        import measure
        self.addCleanup(measure.STOPPING.clear)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(measure, "stop_self") as stop:
            code = measure.execute([sys.executable, "-c", f"raise SystemExit({harness.LIMIT_EXIT})"],
                                   pathlib.Path(tmp, "log.txt"))
            self.assertEqual(code, harness.LIMIT_EXIT)
            self.assertTrue(measure.STOPPING.is_set())
            stop.assert_called_once()
            self.assertEqual(measure.execute([sys.executable, "-c", "pass"], pathlib.Path(tmp, "log.txt")), 143)


if __name__ == "__main__":
    unittest.main()
