"""Tests of the runners on evals/skillrun.py: dev-docs, dev-build, dev-flow, stack-split, security codefix,
and the generic trigger runner.

A fake claude on PATH records each call and answers like the role of the prompt: an agent, a simulated
human, a grader, or a codefix run. The tests need no API access. They check that each runner starts claude
isolated (project settings, no MCP servers, only the plugins of the variant, the effort), writes the files
that the scorer of its folder reads, and that the scorer runs on them.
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
import harness  # noqa: E402
import runwatch  # noqa: E402
import skillrun  # noqa: E402
import trigger  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


devdocs = load("devdocs_run_s", EVALS / "dev-docs" / "run.py")
devbuild = load("devbuild_run_s", EVALS / "dev-build" / "run.py")
devflow = load("devflow_run_s", EVALS / "dev-flow" / "run.py")
stacksplit = load("stacksplit_run_s", EVALS / "stack-split" / "run.py")
codefix = load("codefix_run_s", EVALS / "security" / "codefix" / "run.py")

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
    with log.open("a") as f:
        f.write(json.dumps({"argv": args, "cwd": os.getcwd(), "stdin": stdin,
                            "env": {k: os.environ.get(k) for k in ("HOME", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID",
                                                                   "DEV_FLOW_HELDBACK")}}) + "\\n")
    session = opt("--resume") or "s%d" % n
    plugins = [{"name": "cc-plugin-telemetry", "path": "builtin"}]
    plugins += [{"name": pathlib.Path(d).name, "path": d} for d in dirs]
    if os.environ.get("FAKE_FOREIGN"):
        plugins.append({"name": os.environ["FAKE_FOREIGN"], "path": "/elsewhere/" + os.environ["FAKE_FOREIGN"]})
    content = []
    if os.environ.get("FAKE_SKILL") and dirs:
        content.append({"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": os.environ["FAKE_SKILL"]}})
    if "You play the human" in stdin:
        text = "Yes, build it."
    elif "Grade the result from 0 to 10" in stdin:
        text = json.dumps({"grade": 8, "reason": "fine"})
    elif "You grade" in stdin:
        text = "Here: " + json.dumps({"results": [{"id": "J1", "pass": True, "evidence": "x"}]})
    elif "one entry for each challenge" in stdin:
        text = json.dumps({"answers": [{"id": "CF01", "choice": "B"}]})
    else:
        turn = int(os.environ.get("FAKE_TURN_BASE", "0"))
        agent_calls = sum(1 for line in log.read_text().splitlines()
                          if "You play the human" not in json.loads(line)["stdin"])
        text = "answer %d" % n
        if agent_calls >= int(os.environ.get("FAKE_DONE_AT", "99")):
            text += "\\nRUN COMPLETE"
    for event in ({"type": "system", "subtype": "init", "model": opt("--model"), "session_id": session,
                   "mcp_servers": [], "plugins": plugins, "plugin_errors": []},
                  {"type": "assistant", "message": {"content": content + [{"type": "text", "text": "working"}]}},
                  {"type": "result", "is_error": False, "result": text, "total_cost_usd": 0.1,
                   "num_turns": 1, "duration_ms": 5, "session_id": session}):
        print(json.dumps(event), flush=True)
''')


class FakeClaude(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="skillrun-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fake = self.tmp / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "calls.jsonl"
        env = {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "FAKE_LOG": str(self.log),
               "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "parent"}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.dict(runwatch.DEFAULTS, {"poll_seconds": 0.05}),
                      mock.patch.object(harness, "user_plugins", return_value={"dev-docs", "dev-build", "mesh"}),
                      # The temporary folder can be in the home folder; RunFolders tests the real check.
                      mock.patch.object(harness, "check_run_dir", side_effect=lambda p: pathlib.Path(p).resolve())):
            patch.start()
            self.addCleanup(patch.stop)
        self.runs = self.tmp / "runs"

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def args(self, **extra):
        values = dict(runs=self.runs, model="claude-sonnet-5-5", effort="medium", budget=1.0, max_minutes=1,
                      stall_minutes=1, grader_model="claude-sonnet-5-5", grader_effort="medium", grader_budget=1.0,
                      parallel=1)
        values.update(extra)
        return argparse.Namespace(**values)

    def assert_isolated(self, call, plugins=(), model="claude-sonnet-5-5", effort="medium"):
        argv = call["argv"]
        for part in ("--strict-mcp-config", "--setting-sources", "project,local", "--max-budget-usd"):
            self.assertIn(part, argv)
        self.assertEqual(argv[argv.index("--model") + 1], model)
        self.assertEqual(argv[argv.index("--effort") + 1], effort)
        self.assertEqual([pathlib.Path(argv[i + 1]).name for i, a in enumerate(argv) if a == "--plugin-dir"], list(plugins))
        blocked = argv[argv.index("--disallowedTools") + 1:]
        self.assertEqual("Skill" in blocked, not plugins)
        self.assertIn("Agent", blocked)
        self.assertIsNone(call["env"]["CLAUDECODE"])
        self.assertIsNone(call["env"]["CLAUDE_CODE_SESSION_ID"])

    def meta(self, folder):
        return json.loads((folder / "meta.json").read_text(encoding="utf-8"))


class Isolation(FakeClaude):
    def test_builtin_and_given_plugins_pass_a_user_copy_does_not(self):
        given = ROOT / "plugins" / "dev-docs"
        init = {"plugins": [{"name": "cc-plugin-privacy", "path": "builtin"}, {"name": "dev-docs", "path": str(given)}]}
        self.assertEqual(skillrun.foreign_plugins(init, [given]), [])
        init["plugins"].append({"name": "dev-docs", "path": "/home/x/.claude/plugins/cache/dev-docs"})
        self.assertEqual(len(skillrun.foreign_plugins(init, [given])), 1)
        self.assertEqual(len(skillrun.foreign_plugins({"plugins": [{"name": "other", "path": "builtin"}]}, [])), 1)

    def test_a_user_copy_of_the_plugin_stops_the_run(self):
        ev = next(e for e in devdocs.SET["evals"] if e["name"] == "dutch-ui-text")
        run = self.runs / ev["name"] / "plugin" / "1"
        with mock.patch.dict(os.environ, {"FAKE_FOREIGN": "dev-docs"}), self.assertRaises(SystemExit):
            devdocs.start((run, ev, "plugin"), self.args(), {})
        self.assertFalse((run / "final.md").exists())

    def test_json_answer_reads_a_fence_and_plain_text(self):
        self.assertEqual(skillrun.json_answer('x \u0060\u0060\u0060json\n{"a": 1}\n\u0060\u0060\u0060'), {"a": 1})
        self.assertEqual(skillrun.json_answer('ok {"b": [1]} done'), {"b": [1]})
        corrected = '{"results": [{"id": "J1", "pass": true}]}\n\nCorrection: J1 fails.\n\n{"results": [{"id": "J1", "pass": false}]}'
        self.assertEqual(skillrun.json_answer(corrected), {"results": [{"id": "J1", "pass": False}]})
        with self.assertRaises(ValueError):
            skillrun.json_answer("no json")


class DevDocs(FakeClaude):
    def test_plugin_and_baseline_runs_and_the_grader(self):
        ev = next(e for e in devdocs.SET["evals"] if e["name"] == "rewrite-english-howto")
        gron = self.tmp / "gron"
        (gron / "docs").mkdir(parents=True)
        for name in ("README.mkd", "ADVANCED.mkd", "main.go"):
            (gron / name).write_text("text\n", encoding="utf-8")
        with mock.patch.object(devdocs, "clone_inputs", return_value={"gron": gron, "fixtures": devdocs.HERE / "fixtures"}):
            devdocs.main([str(self.runs), "--eval", ev["name"], "--runs-per-variant", "1", "--parallel", "1",
                          "--effort", "medium"])
        agent_calls = [c for c in self.calls() if "You grade" not in c["stdin"]]
        plugin_call = next(c for c in agent_calls if "--plugin-dir" in c["argv"])
        base_call = next(c for c in agent_calls if "--plugin-dir" not in c["argv"])
        self.assert_isolated(plugin_call, ["dev-docs"])
        self.assert_isolated(base_call)
        run = self.runs / ev["name"] / "plugin" / "1"
        self.assertEqual(pathlib.Path(plugin_call["cwd"]), run)
        self.assertIn(f"{run}/input/gron/ADVANCED.mkd", plugin_call["stdin"])
        self.assertIn(f"Save the result as {run}/ADVANCED.md.", plugin_call["stdin"])
        self.assertIn("Nobody can answer", plugin_call["stdin"])
        self.assertTrue((run / "input" / "gron" / "ADVANCED.mkd").is_file())
        for name in ("final.md", "meta.json", "transcript.md", "tools.md", "grade.json"):
            self.assertTrue((run / name).is_file(), name)
        self.assertEqual(self.meta(run)["effort"], "medium")
        self.assertTrue((self.runs / "_records" / ev["name"] / "plugin" / "1" / "stream.jsonl").is_file())
        graders = [c for c in self.calls() if "You grade" in c["stdin"]]
        self.assertEqual(len(graders), 2)
        for call in graders:
            self.assertNotIn("/plugin/", call["stdin"] + call["cwd"])
            self.assertIn("Write", call["argv"][call["argv"].index("--disallowedTools") + 1:])
            copy = pathlib.Path(call["cwd"])
            self.assertFalse((copy / "meta.json").exists())
            self.assertFalse((copy / "input").exists())
        grades = json.loads((self.runs / "grades.json").read_text(encoding="utf-8"))
        self.assertEqual(len(grades), 2)
        out = subprocess.run([sys.executable, str(devdocs.HERE / "score.py"), str(self.runs), "--input", f"gron={gron}"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("NO OUTPUT", out.stdout)

    def test_prepare_strips_gron_for_eval_1(self):
        ev = next(e for e in devdocs.SET["evals"] if e["name"] == "readme-from-code")
        gron = self.tmp / "gron"
        (gron / "docs").mkdir(parents=True)
        (gron / "README.mkd").write_text("x", encoding="utf-8")
        (gron / "main.go").write_text("x", encoding="utf-8")
        run = self.runs / "r"
        devdocs.prepare(ev, run, {"gron": gron})
        self.assertEqual(sorted(p.name for p in (run / "input" / "gron").iterdir()), ["main.go"])

    def test_setup_list_merges_folders_and_drops_the_other_fixtures(self):
        cases = {e["name"]: e for e in devdocs.SET["evals"]}
        run = self.runs / "r"
        devdocs.prepare(cases["manual-review"], run, {"fixtures": devdocs.HERE / "fixtures"})
        self.assertTrue((run / "repo" / "src" / "i18n" / "nl.json").is_file())
        self.assertTrue((run / "repo" / "docs" / "processen.md").is_file())
        self.assertTrue((run / "repo" / "docs" / "manual" / "bord" / "index.md").is_file())
        self.assertFalse((run / "input").exists())
        devdocs.prepare(cases["developer-from-openapi"], run, {"fixtures": devdocs.HERE / "fixtures"})
        self.assertEqual([p.name for p in (run / "repo").iterdir()], ["orders-api.json"])

    def test_simulated_product_owner_conversation(self):
        ev = next(e for e in devdocs.SET["evals"] if e.get("human") == "simulated")
        run = self.runs / ev["name"] / "plugin" / "1"
        with mock.patch.dict(os.environ, {"FAKE_DONE_AT": "2"}):
            line = devdocs.start((run, ev, "plugin"), self.args(max_turns=4), {"fixtures": devdocs.HERE / "fixtures"})
        self.assertIn("turns 2", line)
        first, human, second = self.calls()
        self.assert_isolated(first, ["dev-docs"])
        self.assertIn(skillrun.CONVERSATION, first["stdin"])
        self.assertIn("planbord-po", human["stdin"])
        self.assertEqual(second["argv"][second["argv"].index("--resume") + 1], "s1")
        self.assertIn("answer sheet", devdocs.grader_prompt(ev, run))

    def test_setup_copies_the_fixture(self):
        ev = next(e for e in devdocs.SET["evals"] if e["name"] == "adr-supersedes")
        run = self.runs / "r"
        devdocs.prepare(ev, run, {"fixtures": devdocs.HERE / "fixtures"})
        self.assertTrue((run / "repo" / "docs" / "decisions" / "0001-use-sqlite.md").is_file())


class DevBuild(FakeClaude):
    def test_simulated_human_conversation(self):
        ev = next(e for e in devbuild.load(["skill"]) if e["human"] == "simulated")
        run = self.runs / ev["name"] / "plugin" / "1"
        with mock.patch.dict(os.environ, {"FAKE_DONE_AT": "2"}):
            line = devbuild.start((run, ev, "plugin"), self.args(max_turns=6))
        self.assertIn("turns 2", line)
        first, human, second = self.calls()
        self.assert_isolated(first, ["dev-build"])
        self.assertNotIn("--no-session-persistence", first["argv"])
        self.assertEqual(second["argv"][second["argv"].index("--resume") + 1], "s1")
        self.assertEqual(second["stdin"], "Yes, build it.")
        self.assertEqual(first["env"]["HOME"], str(skillrun.record_dir(self.args(), run) / "home"))
        self.assertIn("H1 Input", human["stdin"])
        self.assertNotIn("H1 Input", first["stdin"])
        blocked = human["argv"][human["argv"].index("--disallowedTools") + 1:]
        self.assertTrue({"Read", "Bash", "Write"} <= set(blocked))
        transcript = (run / "transcript.md").read_text(encoding="utf-8")
        self.assertEqual(transcript.count("## Agent"), 2)
        self.assertIn("Yes, build it.", transcript)
        meta = self.meta(run)
        self.assertEqual((meta["agent_turns"], meta["complete"], meta["human_cost_usd"]), (2, True, 0.1))

    def test_fixtures_go_where_the_output_is(self):
        cases = {ev["name"]: ev for ev in devbuild.load(["skill", "agent"])}
        run = self.runs / "a"
        devbuild.prepare(cases["review-bad-skill"], run)
        self.assertTrue((run / "skill" / "SKILL.md").is_file())
        devbuild.prepare(cases["agent-review-bad"], run)
        self.assertEqual([p.name for p in run.iterdir()], ["helper.md"])
        self.assertIn("Nobody can answer", devbuild.prompt_for(cases["review-bad-skill"], run))
        self.assertIn("stop at your first question", devbuild.prompt_for(cases["create-available"], run))

    def test_score_reads_a_glob_output(self):
        ev = next(e for e in devbuild.load(["skill"]) if e["name"] == "grill-vague")
        skill = self.runs / ev["name"] / "plugin" / "1" / "skills" / "monday-mail"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: monday-mail\ndescription: x\n---\n", encoding="utf-8")
        out = subprocess.run([sys.executable, str(devbuild.HERE / "score.py"), str(self.runs)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        scores = json.loads((self.runs / "scores.json").read_text(encoding="utf-8"))
        self.assertNotIn("output missing", json.dumps(scores))


class DevFlow(FakeClaude):
    def test_one_run_with_the_plugin(self):
        ev = devflow.SET["evals"][2]
        run = self.runs / ev["name"] / "plugin" / "1"
        with mock.patch.dict(os.environ, {"FAKE_DONE_AT": "1"}):
            devflow.start((run, ev, "plugin"), self.args(max_turns=4))
        (call,) = self.calls()
        self.assert_isolated(call, ["dev-flow"])
        self.assertIn("dev-flow:build", call["stdin"])
        self.assertIn(ev["request"], call["stdin"])
        self.assertNotIn("transcript.md", call["stdin"])
        self.assertEqual(pathlib.Path(call["cwd"]), run / "repo")
        self.assertTrue(call["env"]["DEV_FLOW_HELDBACK"].startswith(str(self.runs / "_records")))
        log = subprocess.run(["git", "-C", str(run / "repo"), "log", "--format=%s"], capture_output=True, text=True)
        self.assertEqual(log.stdout.strip(), "start")
        self.assertTrue(self.meta(run)["complete"])

    def test_baseline_prompt_has_no_skill(self):
        ev = devflow.SET["evals"][0]
        self.assertNotIn("dev-flow:build", devflow.prompt_for(ev, "baseline", self.tmp))
        prompt = devflow.grader_prompt(ev, self.tmp)
        self.assertIn(str(self.tmp / "transcript.md"), prompt)
        self.assertIn("todo-due-dates.md", prompt)


def has_tag(tag):
    """A shallow CI checkout has no tags; the stack-split runner reads the old skills from a tag."""
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
                          capture_output=True).returncode == 0


class StackSplit(FakeClaude):
    @unittest.skipUnless(has_tag("dev-stack-v1.3.0"), "the tag dev-stack-v1.3.0 is not in this checkout")
    def test_runs_judge_and_score(self):
        stacksplit.main([str(self.runs), "--scenario", "S1", "--runs-per-variant", "1", "--model", "claude-haiku-5-5",
                         "--effort", "high", "--parallel", "1"])
        plan = json.loads((self.runs / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(e["arm"] for e in plan), ["baseline", "new"])
        agents = [c for c in self.calls() if "Grade the result" not in c["stdin"]]
        self.assertEqual(len(agents), 2)
        for call in agents:
            self.assert_isolated(call, model="claude-haiku-5-5", effort="high")
            self.assertIn("Bash", call["argv"][call["argv"].index("--disallowedTools") + 1:])
        new = next(c for c in agents if "SKILL.md" in c["stdin"])
        self.assertIn(str(self.runs / "arms" / "new" / "dotnet-11"), new["stdin"])
        judge = json.loads((self.runs / "judge.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(judge), sorted(e["id"] for e in plan))
        out = subprocess.run([sys.executable, str(stacksplit.HERE / "score.py"), str(self.runs), "--judge",
                              str(self.runs / "judge.json")], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("| haiku | new |", out.stdout)


class Codefix(FakeClaude):
    def test_runs_and_score(self):
        codefix.main([str(self.runs), "--runs-per-variant", "1", "--model", "claude-haiku-5-5", "--effort", "medium",
                      "--parallel", "2"])
        plan = json.loads((self.runs / "plan.json").read_text(encoding="utf-8"))
        results = json.loads((self.runs / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(len(results), len(plan))
        for call in self.calls():
            self.assert_isolated(call, model="claude-haiku-5-5")
            blocked = call["argv"][call["argv"].index("--disallowedTools") + 1:]
            self.assertNotIn("Read", blocked)  # the skill arm reads the skill
            self.assertIn("Write", blocked)
        self.assertFalse(any("answers.json" in p.name for p in self.runs.rglob("*")))
        out = subprocess.run([sys.executable, str(codefix.HERE / "score.py"), str(self.runs)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)


class Triggers(FakeClaude):
    def test_start_and_skip(self):
        trig = self.tmp / "dev-docs" / "triggers.json"
        trig.parent.mkdir()
        trig.write_text(json.dumps({"doc-readme": {"start": ["Write a README."], "skip": ["Fix this bug."]}}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"FAKE_SKILL": "dev-docs:doc-readme"}):
            trigger.main([str(self.runs), "--set", str(trig), "--runs-per-variant", "2", "--effort", "medium"])
        calls = self.calls()
        self.assertEqual(len(calls), 4)
        for call in calls:
            self.assert_isolated(call, ["dev-docs"])
            self.assertEqual(call["argv"][call["argv"].index("--max-turns") + 1], "3")
        result = json.loads((self.runs / "triggers-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["plugins"], ["dev-docs"])
        ok = {(r["kind"], r["run"]): r["ok"] for r in result["results"]}
        self.assertEqual(ok, {("start", 1): True, ("start", 2): True, ("skip", 1): False, ("skip", 2): False})
        trigger.main([str(self.runs), "--set", str(trig), "--runs-per-variant", "2"])
        self.assertEqual(len(self.calls()), 4)  # a finished query does not run again

    def test_work_fixture_is_copied_into_the_work_folder(self):
        trig = self.tmp / "dev-docs" / "triggers.json"
        (self.tmp / "dev-docs" / "fx" / "docs").mkdir(parents=True)
        (self.tmp / "dev-docs" / "fx" / "docs" / "a.md").write_text("# A\n", encoding="utf-8")
        trig.write_text(json.dumps({"skills": ["doc-readme"], "work": "fx",
                                    "queries": [{"q": "Write a README.", "expect": "doc-readme"}]}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"FAKE_SKILL": "dev-docs:doc-readme"}):
            trigger.main([str(self.runs), "--set", str(trig), "--runs-per-variant", "1"])
        self.assertTrue((self.runs / "work" / "docs" / "a.md").is_file())
        trig.write_text(json.dumps({"work": "missing", "queries": []}), encoding="utf-8")
        with self.assertRaises(SystemExit):
            trigger.set_work(trig)

    def test_split_runs_one_set_and_the_table_shows_each_set(self):
        trig = self.tmp / "dev-docs" / "triggers.json"
        trig.parent.mkdir()
        trig.write_text(json.dumps({"skills": ["doc-readme"], "queries": [
            {"q": "Write a README.", "expect": "doc-readme"},
            {"q": "Rewrite the README.", "expect": "doc-readme", "split": "validation"}]}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"FAKE_SKILL": "dev-docs:doc-readme"}):
            trigger.main([str(self.runs), "--set", str(trig), "--runs-per-variant", "1", "--split", "validation"])
        result = json.loads((self.runs / "triggers-result.json").read_text(encoding="utf-8"))
        self.assertEqual([(r["id"], r["split"]) for r in result["results"]], [("q02", "validation")])
        table = trigger.table(result["results"] + [dict(result["results"][0], id="q01", split="train", ok=False)])
        self.assertIn("| doc-readme | expect | validation | 1/1 |", table)
        self.assertIn("| all | all | train | 0/1 |", table)
        trig.write_text(json.dumps({"queries": [{"q": "x", "expect": "none", "split": "test"}]}), encoding="utf-8")
        with self.assertRaises(SystemExit):
            trigger.set_splits(trig)

    def test_query_form_and_none(self):
        queries, plugin, skills = trigger.load_set(EVALS / "dev-build" / "evals.json")
        self.assertEqual(len(queries), 40)
        splits = trigger.set_splits(EVALS / "dev-build" / "evals.json")
        self.assertEqual(len(splits), 40)
        self.assertEqual(sum(s == "validation" for s in splits.values()), 16)
        self.assertIn("build-skill", skills)
        self.assertTrue(trigger.passed("expect", "none", ["builtin-skill"], {"build-skill"}))
        self.assertFalse(trigger.passed("expect", "none", ["dev-build:build-skill"], {"build-skill"}))
        self.assertTrue(trigger.passed("expect", "ux-design:ux-setup", ["ux-design:ux-setup"], set()))
        self.assertEqual(trigger.set_plugins(EVALS / "dev-team" / "triggers.json", None, ["deliver-story", "build"]),
                         ["dev-flow", "dev-team", "dev-stack"])


class RunFolders(unittest.TestCase):
    def test_each_runner_refuses_a_run_folder_in_home(self):
        inside = str(pathlib.Path.home() / "skill-runs-test")
        for main, argv in ((devdocs.main, [inside]), (devbuild.main, [inside]), (devflow.main, [inside]),
                           (stacksplit.main, [inside]), (codefix.main, [inside]),
                           (trigger.main, [inside, "--set", str(EVALS / "dev-docs" / "triggers.json")])):
            with self.assertRaises(SystemExit, msg=main.__module__) as stop:
                main(argv)
            self.assertIn("is inside", str(stop.exception.code), main.__module__)
        self.assertFalse(pathlib.Path(inside).exists())



class BlindGrade(unittest.TestCase):
    def test_blind_copy_drops_the_lines_that_show_the_variant(self):
        import skillgrade
        with tempfile.TemporaryDirectory() as tmp:
            run = pathlib.Path(tmp, "case", "plugin", "1")
            run.mkdir(parents=True)
            (run / "tools.md").write_text("- Skill dev-docs:doc-readme\n- Read /x/_plugins/dev-docs/skills/a/SKILL.md\n"
                                          f"- Write {run}/README.md\n", encoding="utf-8")
            (run / "final.md").write_text("Done.\n", encoding="utf-8")
            (run / "meta.json").write_text("{}", encoding="utf-8")
            copy = pathlib.Path(tmp, "G001")
            skillgrade.blind_copy(run, copy)
            self.assertEqual((copy / "tools.md").read_text(encoding="utf-8"), f"- Write {copy}/README.md\n")
            self.assertFalse((copy / "meta.json").exists())


if __name__ == "__main__":
    unittest.main()
