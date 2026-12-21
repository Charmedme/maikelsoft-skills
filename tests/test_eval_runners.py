"""Tests of the eval runners that go through the shared harness (evals/harness.py).

A fake `claude` on PATH records each call (arguments, standard input, working folder, environment) and
writes a stream with an init event, so the tests need no API access, no Docker, and no dotnet. They check
that each runner starts claude isolated (project settings, no MCP servers, the plugins of the variant
through --plugin-dir), gives the prompt on standard input, and writes the files that the scorers read.
"""
import argparse
import importlib.util
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(EVALS / "delivery"))
import harness  # noqa: E402
import runwatch  # noqa: E402
import suite  # noqa: E402


def load(name, path):
    """Several eval folders have a module named run, so load each one by its path."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


devsetup = load("devsetup_run", EVALS / "dev-setup" / "run.py")
productflow = load("productflow_v2_run", EVALS / "product-flow" / "v2" / "run.py")
devteam = load("devteam_run_h", EVALS / "dev-team" / "run.py")
reviewflow = load("reviewflow_run_h", EVALS / "review-flow" / "run.py")
hard = load("reviewflow_hard_h", EVALS / "review-flow" / "hard.py")
bugfind = load("reviewflow_bugfind_h", EVALS / "review-flow" / "bugfind.py")

FAKE = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, pathlib, sys
    args = sys.argv[1:]
    if "--version" in args:
        print("9.9.9 (Claude Code)")
        sys.exit(0)
    stdin = sys.stdin.read()
    log = pathlib.Path(os.environ["FAKE_LOG"])
    n = len(log.read_text().splitlines()) + 1 if log.exists() else 1
    def opt(name):
        return args[args.index(name) + 1] if name in args else None
    dirs = [args[i + 1] for i, a in enumerate(args) if a == "--plugin-dir"]
    names = ["DEV_TEAM_PROFILE", "DEV_FLOW_HELDBACK", "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH",
             "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT",
             "HOME", "PATH"]
    with log.open("a") as f:
        f.write(json.dumps({"argv": args, "cwd": os.getcwd(), "stdin": stdin,
                            "env": {k: os.environ.get(k) for k in names}}) + "\\n")
    session = opt("--resume") or "s%d" % n
    unloaded = os.environ.get("FAKE_UNLOADED", "")
    plugins = [{"name": pathlib.Path(d).name} for d in dirs if pathlib.Path(d).name != unloaded]
    plugins += [{"name": p} for p in os.environ.get("FAKE_LEAK", "").split(",") if p]
    errors = [{"plugin": unloaded + "@inline", "type": "dependency-unsatisfied"}] if unloaded else []
    for event in ({"type": "system", "subtype": "init", "model": opt("--model"), "session_id": session,
                   "mcp_servers": [], "plugins": plugins, "plugin_errors": errors},
                  {"type": "assistant", "message": {"content": []}},
                  {"type": "result", "is_error": False, "result": "answer %d" % n, "total_cost_usd": 0.25,
                   "num_turns": 1, "duration_ms": 5, "session_id": session}):
        print(json.dumps(event), flush=True)
''')


class FakeClaude(unittest.TestCase):
    """Puts the fake claude on PATH, with parent session variables that a run must not get."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="runner-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fake = self.tmp / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "calls.jsonl"
        env = {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "FAKE_LOG": str(self.log),
               "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "parent", "CLAUDE_PLUGIN_ROOT": "/parent/plugin"}
        for patch in (mock.patch.dict(os.environ, env),
                      mock.patch.dict(runwatch.DEFAULTS, {"poll_seconds": 0.05}),
                      mock.patch.object(harness, "user_plugins",
                                        return_value={"dev-stack", "dev-team", "dev-flow", "product-flow", "mesh"})):
            patch.start()
            self.addCleanup(patch.stop)
        self.runs = self.tmp / "runs"

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def assert_isolated(self, call, plugins=(), allowed=()):
        argv = call["argv"]
        for part in ("--strict-mcp-config", "--setting-sources", "project,local", "--max-budget-usd"):
            self.assertIn(part, argv)
        self.assertEqual(argv[argv.index("--model") + 1], "claude-haiku-5-5")
        blocked = argv[argv.index("--disallowedTools") + 1:]
        for tool in ("Agent", "Skill", "Monitor"):
            self.assertEqual(tool in blocked, tool not in allowed, tool)
        self.assertEqual([pathlib.Path(argv[i + 1]).name for i, a in enumerate(argv) if a == "--plugin-dir"], list(plugins))
        for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT"):
            self.assertIsNone(call["env"][name], name)
        self.assertEqual(call["env"]["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"], "1")

    def meta(self, run):
        return json.loads((run / "meta.json").read_text(encoding="utf-8"))


class MultiTurnRunners(FakeClaude):
    """dev-setup and product-flow v2: one harness run for each turn, resumed with the next reply."""

    def check(self, module, ev, variant, effort=None):
        args = argparse.Namespace(model="haiku", budget=1.0, timeout=60, max_turns=2, runs=self.runs, effort=effort)
        run = self.runs / ev["name"] / variant / "1"
        line = module.start(run, ev, variant, args)
        self.assertIn("turns 2", line)
        first, second = self.calls()
        for call in (first, second):
            self.assert_isolated(call)
            self.assertNotIn("--no-session-persistence", call["argv"])
            self.assertEqual(call["env"]["HOME"], str(run / "home"))
            self.assertEqual(pathlib.Path(call["cwd"]), (run / "repo").resolve())
        self.assertNotIn("--resume", first["argv"])
        self.assertEqual(second["argv"][second["argv"].index("--resume") + 1], "s1")
        self.assertIn(ev["request"], first["stdin"])
        self.assertEqual(second["stdin"], module.replies(ev)[0])
        for n in (1, 2):
            self.assertTrue((run / f"turn-{n}.jsonl").is_file())
            self.assertTrue((run / "logs" / f"turn-{n}" / "meta.json").is_file())
        transcript = (run / "transcript.md").read_text(encoding="utf-8")
        self.assertIn("answer 1", transcript)
        self.assertIn("answer 2", transcript)
        meta = self.meta(run)
        self.assertEqual((meta["cost_usd"], len(meta["per_turn"]), meta["variant"]), (0.5, 2, variant))
        self.assertEqual(meta["effort"], effort)
        for call in (first, second):
            self.assertEqual(call["argv"][call["argv"].index("--effort") + 1] if "--effort" in call["argv"] else None, effort)
        return first

    def test_dev_setup(self):
        ev = json.loads((EVALS / "dev-setup" / "evals.json").read_text(encoding="utf-8"))["evals"][0]
        first = self.check(devsetup, ev, "skill")
        self.assertIn(str(devsetup.SKILL), first["stdin"])

    def test_product_flow_v2(self):
        ev = json.loads((EVALS / "product-flow" / "v2" / "evals.json").read_text(encoding="utf-8"))["evals"][0]
        first = self.check(productflow, ev, "skill")
        self.assertIn(str(productflow.PLUGIN), first["stdin"])

    def test_each_turn_gets_the_effort(self):
        for module, folder in ((devsetup, EVALS / "dev-setup"), (productflow, EVALS / "product-flow" / "v2")):
            with self.subTest(module=module.__name__):
                self.log.unlink(missing_ok=True)
                ev = json.loads((folder / "evals.json").read_text(encoding="utf-8"))["evals"][0]
                self.check(module, ev, "baseline", effort="high")

    def test_a_finished_run_is_skipped(self):
        ev = json.loads((EVALS / "dev-setup" / "evals.json").read_text(encoding="utf-8"))["evals"][0]
        done = self.runs / ev["name"] / "baseline" / "1"
        done.mkdir(parents=True)
        (done / "final.md").write_text("old answer", encoding="utf-8")
        with mock.patch.object(devsetup, "start", return_value="started") as start, \
                mock.patch.object(harness, "check_run_dir", side_effect=lambda p: pathlib.Path(p).resolve()):
            devsetup.main([str(self.runs), "--eval", ev["name"], "--variant", "baseline", "--runs-per-variant", "2"])
        self.assertEqual([c.args[0] for c in start.call_args_list], [self.runs.resolve() / ev["name"] / "baseline" / "2"])


class SingleRunRunners(FakeClaude):
    """dev-team, review-flow (run, hard, bugfind), and the delivery suite: one run with the plugins of the arm."""

    def args(self, **extra):
        return argparse.Namespace(model="haiku", budget=1.0, max_minutes=1, stall_minutes=1, runs=self.runs, **extra)

    def finished(self, run, labels, effort=None):
        self.assertEqual((run / "final.md").read_text(encoding="utf-8"), "answer 1")
        meta = self.meta(run)
        self.assertEqual(meta["outcome"], "ok")
        self.assertEqual(meta["model"], "claude-haiku-5-5")
        self.assertEqual(meta["effort"], effort)
        for key, value in labels.items():
            self.assertEqual(meta[key], value)

    def test_dev_team(self):
        cfg = json.loads((EVALS / "dev-team" / "evals.json").read_text(encoding="utf-8"))
        ev = cfg["evals"][0]
        run = self.runs / ev["name"] / "team" / "1"
        run.mkdir(parents=True)
        devteam.start(run, ev, "team", cfg, self.args())
        (call,) = self.calls()
        self.assert_isolated(call, ["dev-flow", "dev-team", "dev-stack"], allowed=("Agent", "Skill"))
        self.assertEqual(call["stdin"], devteam.prompt_for(ev, "team", cfg))
        self.assertEqual(call["env"]["DEV_TEAM_PROFILE"], str(run.resolve() / "profile.md"))
        self.assertEqual(call["env"]["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"], "3")
        self.finished(run, {"eval": ev["name"], "arm": "team"})

    def test_a_leaked_user_plugin_stops_the_run(self):
        cfg = json.loads((EVALS / "dev-team" / "evals.json").read_text(encoding="utf-8"))
        run = self.runs / "leak" / "baseline" / "1"
        run.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"FAKE_LEAK": "mesh"}), self.assertRaises(SystemExit):
            devteam.start(run, cfg["evals"][0], "baseline", cfg, self.args())

    def test_a_plugin_that_did_not_load_stops_the_run(self):
        cfg = json.loads((EVALS / "dev-team" / "evals.json").read_text(encoding="utf-8"))
        run = self.runs / "unloaded" / "team" / "1"
        run.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"FAKE_UNLOADED": "dev-team"}), self.assertRaises(SystemExit) as stop:
            devteam.start(run, cfg["evals"][0], "team", cfg, self.args())
        self.assertIn("dev-team", str(stop.exception.code))
        self.assertFalse((run / "final.md").exists())
        self.assertIn("plugin_problems", self.meta(run))

    def test_review_flow_stops_when_a_plugin_did_not_load(self):
        run = self.runs / "order-summary" / "team" / "1"
        run.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"FAKE_UNLOADED": "dev-team"}), self.assertRaises(SystemExit):
            hard.one(run, "order-summary", "team", self.args())
        self.assertFalse((run / "final.md").exists())

    def check_review_run(self, run, plugins):
        (call,) = self.calls()
        self.assert_isolated(call, plugins, allowed=("Agent", "Skill"))
        self.assertEqual(call["env"]["DEV_TEAM_PROFILE"], str(run.resolve() / "profile.md"))
        self.assertTrue(call["env"]["PATH"].startswith(str(pathlib.Path.home() / ".dotnet")))
        for folder in call["argv"][1:]:
            if folder.startswith(str(self.runs)):
                agents = list(pathlib.Path(folder).glob("agents/*.md"))
                for agent in agents:
                    self.assertNotRegex(agent.read_text(encoding="utf-8"), r"(?m)^model: (?!haiku)\\S+$")
        return call

    def test_review_flow_run(self):
        run = self.runs / "story" / "baseline"
        run.mkdir(parents=True)
        reviewflow.start(run, "story", "baseline", self.args(current_root=ROOT))
        call = self.check_review_run(run, ["dev-stack"])
        self.assertIn(str(run.resolve() / "input"), call["stdin"])
        self.finished(run, {"scenario": "story", "arm": "baseline"})

    def test_review_flow_hard(self):
        run = self.runs / "order-summary" / "team" / "1"
        run.mkdir(parents=True)
        hard.one(run, "order-summary", "team", self.args())
        call = self.check_review_run(run, ["dev-flow", "dev-team", "dev-stack"])
        self.assertTrue(call["stdin"].startswith("Use the dev-team:deliver-story skill"))
        self.finished(run, {"story": "order-summary", "arm": "team"})

    def test_review_flow_bugfind(self):
        case = next(iter(bugfind.bugcases.CASES))
        run = self.runs / case / "trimmed" / "1"
        run.mkdir(parents=True)
        with mock.patch.object(bugfind.bugcases, "prepare_case", side_effect=lambda c, repo: repo.mkdir()):
            bugfind.one(run, case, "trimmed", self.args(bundle_root=ROOT))
        call = self.check_review_run(run, ["dev-flow", "dev-team", "dev-stack"])
        self.assertIn("mode: review-core", call["stdin"])
        self.finished(run, {"case": case, "version": "trimmed"})

    def test_the_effort_reaches_each_single_run(self):
        """--effort of each runner reaches the claude command line and meta.json; the start folder is new."""
        cfg = json.loads((EVALS / "dev-team" / "evals.json").read_text(encoding="utf-8"))
        case = next(iter(bugfind.bugcases.CASES))
        story = suite.all_stories()[0]
        starts = {
            "dev-team": lambda run, a: devteam.start(run, cfg["evals"][0], "team", cfg, a),
            "review-flow run": lambda run, a: reviewflow.start(run, "story", "baseline", a),
            "review-flow hard": lambda run, a: hard.one(run, "order-summary", "team", a),
            "review-flow bugfind": lambda run, a: bugfind.one(run, case, "trimmed", a),
            "delivery": lambda run, a: suite.one(run, story, "baseline", a),
        }
        made = lambda c, repo: repo.mkdir(exist_ok=True)
        with mock.patch.object(bugfind.bugcases, "prepare_case", side_effect=made), \
                mock.patch.object(suite, "make_workspace", side_effect=lambda s, repo: repo.mkdir(exist_ok=True)):
            for name, start in starts.items():
                with self.subTest(runner=name):
                    self.log.unlink(missing_ok=True)
                    run = self.runs / name.replace(" ", "-") / "arm" / "1"
                    (run / "repo").mkdir(parents=True)
                    (run / "repo" / "left-over.txt").write_text("from an interrupted run", encoding="utf-8")
                    start(run, self.args(effort="xhigh", current_root=ROOT, bundle_root=ROOT))
                    (call,) = self.calls()
                    self.assertEqual(call["argv"][call["argv"].index("--effort") + 1], "xhigh")
                    self.assertEqual(self.meta(run)["effort"], "xhigh")
                    if name != "delivery":  # the mock of make_workspace keeps the folder
                        self.assertFalse((run / "repo" / "left-over.txt").exists())

    def test_without_effort_the_command_has_none(self):
        run = self.runs / "order-summary" / "baseline" / "1"
        run.mkdir(parents=True)
        hard.one(run, "order-summary", "baseline", self.args())
        (call,) = self.calls()
        self.assertNotIn("--effort", call["argv"])
        self.assertIsNone(self.meta(run)["effort"])

    def test_delivery_suite(self):
        story = suite.all_stories()[0]
        run = self.runs / story / "baseline" / "1"
        run.mkdir(parents=True)
        with mock.patch.object(suite, "make_workspace", side_effect=lambda s, repo: repo.mkdir(exist_ok=True)):
            suite.one(run, story, "baseline", self.args())
        call = self.check_review_run(run, ["dev-stack"])
        self.assertEqual(call["env"]["DEV_FLOW_HELDBACK"], str(run / "heldback"))
        self.assertIn(str(run / "input" / "story.md"), call["stdin"])
        self.finished(run, {"story": story, "arm": "baseline"})


class PluginDependencies(unittest.TestCase):
    def test_a_variant_gets_the_plugins_that_its_plugins_need(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, deps in (("dev-team", ["dev-flow"]), ("dev-flow", []), ("dev-stack", [])):
                meta = pathlib.Path(tmp, "plugins", name, ".claude-plugin", "plugin.json")
                meta.parent.mkdir(parents=True)
                meta.write_text(json.dumps({"name": name, "dependencies": deps}), encoding="utf-8")
            self.assertEqual(reviewflow.with_dependencies(tmp, ["dev-team", "dev-stack"]),
                             ["dev-flow", "dev-team", "dev-stack"])
            self.assertEqual(reviewflow.with_dependencies(tmp, ["dev-flow", "dev-team"]), ["dev-flow", "dev-team"])

    def test_the_team_arms_load_dev_flow(self):
        self.assertIn("dev-flow", reviewflow.with_dependencies(ROOT, hard.ARMS["team"]))


class RunFolders(unittest.TestCase):
    def test_each_runner_refuses_a_run_folder_in_home(self):
        inside = str(pathlib.Path.home() / "eval-runs-test")
        for main, argv in ((devsetup.main, [inside]), (productflow.main, [inside]), (devteam.main, [inside]),
                           (reviewflow.main, [inside, "--current-root", str(ROOT)]),
                           (hard.main, ["run", inside]), (bugfind.main, ["run", inside, "--bundle-root", str(ROOT)]),
                           (suite.main, ["run", inside])):
            with self.assertRaises(SystemExit, msg=main.__module__) as stop:
                main(argv)
            self.assertIn("is inside", str(stop.exception.code), main.__module__)
        self.assertFalse(pathlib.Path(inside).exists())

    def test_each_runner_takes_only_a_known_effort(self):
        inside = str(pathlib.Path.home() / "eval-runs-test")
        for main, argv in ((devsetup.main, [inside]), (productflow.main, [inside]), (devteam.main, [inside]),
                           (reviewflow.main, [inside, "--current-root", str(ROOT)]),
                           (hard.main, ["run", inside]), (bugfind.main, ["run", inside, "--bundle-root", str(ROOT)]),
                           (suite.main, ["run", inside])):
            with self.assertRaises(SystemExit, msg=main.__module__) as stop:
                main(argv + ["--effort", "max"])
            self.assertIn("is inside", str(stop.exception.code), main.__module__)
            with mock.patch("sys.stderr"), self.assertRaises(SystemExit, msg=main.__module__) as stop:
                main(argv + ["--effort", "turbo"])
            self.assertEqual(stop.exception.code, 2, main.__module__)


score = load("devdocs_score", EVALS / "dev-docs" / "score.py")
FIXTURES = EVALS / "dev-docs" / "fixtures"


class DevDocsScore(unittest.TestCase):
    """The check kinds of evals/dev-docs/score.py for the manual cases 23-27, on a run folder in a temp folder."""

    def setUp(self):
        self.run = pathlib.Path(tempfile.mkdtemp(prefix="devdocs-score-"))
        self.addCleanup(shutil.rmtree, self.run, True)

    def check(self, kind, value, out=None):
        ev = {"assertions": [{"check": kind, "value": value}]}
        result = score.score_run(ev, out, {"fixtures": str(FIXTURES)}, self.run)["checks"][0]
        return result["passed"], result["got"]

    def write(self, rel, text):
        (self.run / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.run / rel).write_text(text, encoding="utf-8")

    def test_an_output_folder_adds_the_errors_of_each_page(self):
        ev = {"output": "docs/", "assertions": [{"check": "errors_max", "value": 0}]}
        self.assertIs(score.find_output(ev, self.run), False)
        self.write("docs/a.md", "# A\n\nThe tool reads the file.\n")
        self.write("docs/sub/b.md", "# B\n\nThe tool writes the file.\n")
        self.assertEqual(score.find_output(ev, self.run), self.run / "docs")
        result = score.score_run(ev, self.run / "docs", {}, self.run)
        self.assertEqual(result["metrics"]["files"], 2)
        self.assertTrue(result["checks"][0]["passed"])

    def test_a_case_without_output_runs_the_folder_checks_only(self):
        self.write("tools.md", "- Skill dev-docs:doc-manual\n")
        self.assertEqual(self.check("tool_ran", r"Skill .*doc-manual"), (True, True))
        self.assertEqual(self.check("tool_ran", r"oascheck"), (False, False))
        self.assertEqual(self.check("errors_max", 0), (False, "no output"))

    def test_no_change_compares_with_the_sources_in_order(self):
        value = {"dir": "repo", "from": ["<fixtures>/planbord-app", "<fixtures>/planbord-manual-faulty"]}
        shutil.copytree(FIXTURES / "planbord-app", self.run / "repo")
        shutil.copytree(FIXTURES / "planbord-manual-faulty", self.run / "repo", dirs_exist_ok=True)
        self.assertEqual(self.check("no_change", value), (True, []))
        self.write("repo/docs/manual/index.md", "changed\n")
        self.write("repo/docs/_meta/manual/verify.md", "new\n")
        self.assertEqual(self.check("no_change", value), (False, ["docs/_meta/manual/verify.md", "docs/manual/index.md"]))
        self.assertEqual(self.check("no_change", {**value, "allow": ["docs/_meta/*", "docs/manual/*"]}), (True, []))

    def test_file_exists_and_file_contains_each(self):
        self.write("docs/a.md", "---\nstatus: draft\n---\n")
        self.write("docs/b.md", "---\nstatus: ready\n---\n")
        self.assertEqual(self.check("file_exists", ["docs/a.md"]), (True, []))
        self.assertEqual(self.check("file_exists", "docs/c.md"), (False, ["docs/c.md"]))
        each = {"file": "docs/*.md", "pattern": "^status: draft$", "each": True}
        self.assertEqual(self.check("file_contains", each), (False, ["docs/b.md"]))
        self.assertEqual(self.check("file_contains", {**each, "each": False}), (True, True))
        self.assertEqual(self.check("file_contains", {**each, "file": "none/*.md"}), (False, "none/*.md"))

    def test_pins_exact(self):
        self.write("site/package.json", json.dumps({"dependencies": {"astro": "6.1.2"},
                                                    "devDependencies": {"sharp": "^0.34.1"}}))
        self.assertEqual(self.check("pins_exact", "site/package.json"), (False, ["sharp@^0.34.1"]))
        self.write("site/package.json", json.dumps({"dependencies": {"astro": "6.1.2"}}))
        self.write("versions.json", json.dumps({"packages": {"astro": {"version": "6.1.3"}}}))
        value = {"file": "site/package.json", "versions": str(self.run / "versions.json")}
        self.assertEqual(self.check("pins_exact", value), (False, ["astro@6.1.2"]))
        self.write("versions.json", json.dumps({"packages": {"astro": {"version": "6.1.2"}}}))
        self.assertEqual(self.check("pins_exact", value), (True, []))

    def test_pagecheck_errors_max_on_the_fixtures(self):
        shutil.copytree(FIXTURES / "mergeguard-dev", self.run / "good")
        shutil.copytree(FIXTURES / "planbord-manual-faulty", self.run / "bad")
        good = {"profile": "developer", "meta": "good/docs/_meta/developer", "content": "good/docs/developer", "max": 0}
        self.assertEqual(self.check("pagecheck_errors_max", good), (True, 0))
        bad = {"profile": "end-user", "meta": "bad/docs/_meta/manual", "content": "bad/docs/manual", "max": 0}
        passed, errors = self.check("pagecheck_errors_max", bad)
        self.assertFalse(passed)
        self.assertGreater(errors, 0)
        passed, got = self.check("pagecheck_errors_max", {**good, "meta": "good/none"})
        self.assertFalse(passed)
        self.assertTrue(got.startswith("exit 2"))

    def test_the_faulty_manual_has_its_planted_faults(self):
        """Case 25: pagecheck finds the planted faults that a script can find (the reviewers find the others)."""
        out = subprocess.run([sys.executable, str(score.PAGECHECK), "--profile", "end-user", "--meta",
                              "docs/_meta/manual", "--content", "docs/manual", "--format", "json"],
                             cwd=FIXTURES / "planbord-manual-faulty", capture_output=True, text=True)
        rules = {f["rule"] for f in json.loads(out.stdout) if f["severity"] == "error"}
        self.assertTrue({"PC-TITLE-CODE", "PC-NL", "PC-TERMS", "PC-IMG", "PC-LEAK"} <= rules, rules)
        plan = subprocess.run([sys.executable, str(score.PAGECHECK), "--profile", "end-user", "--meta",
                               "docs/_meta/manual", "--plan", "--format", "json"],
                              cwd=FIXTURES / "planbord-manual-faulty", capture_output=True, text=True)
        self.assertIn("PC-PLAN-ORDER", {f["rule"] for f in json.loads(plan.stdout)})


if __name__ == "__main__":
    unittest.main()
