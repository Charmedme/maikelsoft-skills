"""Tests of the measure driver (evals/measure.py), its report (evals/measure_report.py), and the generic
grader (evals/measure_grade.py).

A fake runner and a fake scorer play the eval scripts, and a fake claude plays the grader, so the tests need
no API access, no Docker, and no dotnet.
"""
import io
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
from contextlib import redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals"))
import harness  # noqa: E402
import measure  # noqa: E402
import measure_cases  # noqa: E402
import measure_grade  # noqa: E402
import measure_plan  # noqa: E402
import measure_report  # noqa: E402
import runwatch  # noqa: E402

RUNNER = textwrap.dedent('''\
    import json, pathlib, sys
    args = sys.argv[1:]
    runs = pathlib.Path(args[0])
    opt = lambda name: args[args.index(name) + 1]
    case, variant, n = opt("--eval"), opt("--variant"), int(opt("--n"))
    for i in range(1, n + 1):
        run = runs / case / variant / str(i)
        if (run / "final.md").exists():
            continue
        (run / "repo").mkdir(parents=True, exist_ok=True)
        (run / "final.md").write_text("done")
        attempts = [{"outcome": "infra"}, {"outcome": "ok"}] if i == 1 else [{"outcome": "ok"}]
        (run / "meta.json").write_text(json.dumps({"model": opt("--model"), "model_requested": opt("--model"),
            "effort": opt("--effort"), "outcome": "ok", "attempts": attempts, "cost_usd": 0.5 if variant == "skill" else 0.25,
            "duration_ms": 120000, "claude_version": "9.9.9", "commit": "abc123", "dirty": False}))
    ''')
SCORER = textwrap.dedent('''\
    import json, pathlib, sys
    for repo in pathlib.Path(sys.argv[1]).glob("*/*/*/repo"):
        run = repo.parent
        ok = run.parts[-2] == "skill" or run.name == "1"
        (run / "checks.json").write_text(json.dumps([{"id": "C1", "ok": ok}, {"id": "C2", "ok": True}]))
    ''')


def manifest(tmp, n=2):
    py = ["python3"]
    return {"date": "2030-01-01", "root": str(tmp / "measure"), "report_dir": str(tmp / "report"),
            "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "efforts": ["medium"], "runs_per_variant": n,
            "grader_model": "claude-sonnet-5-5", "slots": 2,
            "estimate": {"model_factor": {"claude-sonnet-5-5": 1.0, "claude-opus-5-5": 3.0},
                         "effort_factor": {"default": 1.0, "medium": 1.0, "high": 2.0}},
            "plugins": {
                "fake": {"sets": [{
                    "name": "main", "runner": py + [str(tmp / "runner.py"), "{runs}", "--n", "{n}", "--model", "{model}",
                                                    "--effort", "{effort}"],
                    "case_flag": "--eval", "variant_flag": "--variant", "variants": ["baseline", "skill"],
                    "without": "baseline", "cases": ["alpha", "beta"],
                    "score": [{"cmd": py + [str(tmp / "scorer.py"), "{runs}"]}],
                    "adapter": "checks", "judges": False, "cost_guess": 1.0, "budget": 2.0}]},
                "later": {"pending": "the other agent", "sets": []}}}


class Driver(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="measure-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "runner.py").write_text(RUNNER, encoding="utf-8")
        (self.tmp / "scorer.py").write_text(SCORER, encoding="utf-8")
        self.m = manifest(self.tmp)
        path = self.tmp / "measure.json"
        path.write_text(json.dumps(self.m), encoding="utf-8")
        self.argv = ["--manifest", str(path)]
        patch = mock.patch.object(harness, "check_run_dir", side_effect=lambda p: pathlib.Path(p).resolve())
        patch.start()
        self.addCleanup(patch.stop)
        # The pilot gate has tests of its own (Guard); here each run counts as piloted.
        pilot = mock.patch.object(measure_plan, "check_pilot", lambda *a: None)
        pilot.start()
        self.addCleanup(pilot.stop)

    def main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = measure.main(self.argv + list(args))
        return code, out.getvalue()

    def test_the_command_line_takes_more_plugins(self):
        self.assertEqual(measure.selected(self.m, ["later", "fake", "later"]), ["later", "fake"])
        self.assertEqual(measure.selected(self.m, ["all"]), ["fake", "later"])
        with self.assertRaises(SystemExit):
            measure.selected(self.m, ["nothing"])

    def test_combinations_take_the_short_model_name(self):
        self.assertEqual([c[0] for c in measure.combos(self.m)], ["sonnet-medium", "opus-medium"])
        self.assertEqual(measure.combos(self.m, ["opus-medium"]), [("opus-medium", "claude-opus-5-5", "medium")])

    def test_a_job_for_each_case_and_variant_with_the_values(self):
        jobs = measure.jobs_of(self.m, "fake", self.m["plugins"]["fake"]["sets"][0], "opus-medium", "claude-opus-5-5", "medium")
        self.assertEqual(len(jobs), 4)
        cmd = jobs[0]["cmd"]
        self.assertEqual(cmd[0], sys.executable)
        self.assertEqual(cmd[2], str(self.tmp / "measure" / "fake" / "main" / "opus-medium"))
        self.assertEqual(cmd[-4:], ["--eval", "alpha", "--variant", "baseline"])
        self.assertIn("claude-opus-5-5", cmd)
        self.assertEqual(len(jobs[0]["todo"]), 2)

    def test_one_job_without_flags_takes_its_slots_and_gets_the_cases(self):
        s = dict(self.m["plugins"]["fake"]["sets"][0], job_slots=2, case_flag=None, variant_flag=None,
                 runner=["python3", "x.py", "{runs}", "--scenario", "{cases}", "--parallel", "2"])
        (job,) = measure.jobs_of(self.m, "fake", s, "sonnet-medium", "claude-sonnet-5-5", "medium")
        self.assertEqual(job["cmd"][3:], ["--scenario", "alpha", "beta", "--parallel", "2"])
        self.assertEqual((job["slots"], len(job["todo"])), (2, 8))

    def test_set_defaults_and_set_file(self):
        self.m["plugins"]["later"] = {"set_defaults": {"runner": ["python3", "t.py", "--set", "{set_file}"], "variants": ["plugin"],
                                                       "without": None, "cases": []},
                                      "sets": [{"name": "one", "set_file": "evals/x.json"}]}
        (self.tmp / "measure.json").write_text(json.dumps(self.m), encoding="utf-8")
        m = measure.load_manifest(self.tmp / "measure.json")
        self.assertEqual(m["plugins"]["later"]["sets"][0]["runner"], ["python3", "t.py", "--set", "evals/x.json"])

    def test_plugin_entry_in_its_own_file(self):
        (self.tmp / "measure").mkdir()
        (self.tmp / "measure" / "later.json").write_text(json.dumps({"sets": [{"name": "one", "variants": ["plugin"]}]}))
        self.m["plugins"]["later"] = "measure/later.json"
        (self.tmp / "measure.json").write_text(json.dumps(self.m), encoding="utf-8")
        m = measure.load_manifest(self.tmp / "measure.json")
        self.assertEqual(m["plugins"]["later"]["sets"][0]["name"], "one")

    def test_dry_run_lists_each_run_and_starts_nothing(self):
        code, out = self.main("run", "all", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("would start fake/main/"), 16)
        self.assertIn("later: pending", out)
        self.assertIn("fake: 16 runs to start", out)
        # The guess is for sonnet at medium; opus costs 3 times as much: 8 runs x 1 + 8 runs x 2 (the budget).
        self.assertIn("estimated USD 24.00", out)
        self.assertFalse((self.tmp / "measure" / "fake").exists())

    def test_run_scores_resumes_and_reports(self):
        self.assertEqual(self.main("run", "fake", "--slots", "2", "--budget", "100")[0], 0)
        runs = self.tmp / "measure" / "fake" / "main" / "sonnet-medium"
        self.assertTrue((runs / "beta" / "skill" / "2" / "checks.json").is_file())
        self.assertTrue((runs / ".measure-scored.json").is_file())
        # A second run starts nothing and does not score again.
        (runs / "beta" / "skill" / "2" / "checks.json").unlink()
        self.main("run", "fake", "--budget", "100")
        self.assertFalse((runs / "beta" / "skill" / "2" / "checks.json").exists())
        self.assertNotIn("start fake", (self.tmp / "measure" / "measure.log").read_text().split("run fake")[-1])
        # The estimate now uses the measured runs.
        self.assertIn("8 runs of sonnet-medium", self.main("run", "fake", "--dry-run")[1])
        self.main("score", "fake")
        self.main("report", "fake")
        text = (self.tmp / "report" / "fake.md").read_text(encoding="utf-8")
        self.assertIn("| alpha | sonnet-medium | 75% ± 35 (2 runs) | 100% (2 runs) | +25 points |", text)
        self.assertIn("2 ok, 1 infra retries", text)
        self.assertIn("$ 0.50", text)
        self.assertIn("Claude Code version: 9.9.9", text)
        self.assertIn("claude-opus-5-5, claude-sonnet-5-5", text)
        check = subprocess.run([sys.executable, str(ROOT / "shared" / "doccheck.py"), "--level", "standard",
                                str(self.tmp / "report" / "fake.md")], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout)

    def test_an_incomplete_set_is_not_scored(self):
        broken = self.tmp / "runner.py"
        broken.write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
        self.main("run", "fake", "--combo", "sonnet-medium", "--budget", "100")
        self.assertFalse((self.tmp / "measure" / "fake" / "main" / "sonnet-medium" / ".measure-scored.json").exists())
        self.assertIn("no final.md, so no score", (self.tmp / "measure" / "measure.log").read_text())

    def test_skip_run_sets_are_not_started(self):
        self.m["plugins"]["fake"]["sets"][0]["skip_run"] = "a separate driver"
        (self.tmp / "measure.json").write_text(json.dumps(self.m), encoding="utf-8")
        self.main("run", "all", "--budget", "100")
        self.assertFalse((self.tmp / "measure" / "fake" / "main").exists())


class Manifest(unittest.TestCase):
    def test_the_manifest_has_the_full_case_list_of_each_source(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = measure_cases.check(measure.load_manifest())
        self.assertEqual(code, 0, out.getvalue())

    def test_a_score_step_that_is_the_runner_needs_ai(self):
        m = measure.load_manifest()
        for s in m["plugins"]["triggers"]["sets"]:
            for step in s["score"]:
                step.pop("ai", None)
        out = io.StringIO()
        with redirect_stdout(out):
            code = measure_cases.check(m)
        self.assertEqual(code, 1)
        self.assertIn('triggers/dev-docs: a score step is the runner, so it needs "ai": true', out.getvalue())

    def test_score_no_ai_blocks_the_claude_command(self):
        measure.BLOCK_CLAUDE.set()
        try:
            env = measure.command_env()
        finally:
            measure.BLOCK_CLAUDE.clear()
        done = subprocess.run(["claude", "--version"], env=env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 3)
        self.assertIn("blocked", done.stderr)
        self.assertNotIn("no-ai-bin", measure.command_env()["PATH"])

    def test_the_manifest_measures_two_models_at_two_efforts(self):
        m = measure.load_manifest()
        self.assertEqual([c[0] for c in measure.combos(m)], ["sonnet-medium", "sonnet-high", "opus-medium", "opus-high"])
        self.assertEqual(m["runs_per_variant"], 5)
        for plugin, cfg in m["plugins"].items():
            for s in cfg["sets"]:
                if not s.get("skip_run"):
                    self.assertIn("{effort}", s["runner"], plugin)
                    parallel = [s["runner"][i + 1] for i, a in enumerate(s["runner"]) if a == "--parallel"]
                    self.assertEqual(parallel, [str(s.get("job_slots", 1))], f"{plugin}/{s['name']}")
                    if s.get("job_slots", 1) == 1:
                        self.assertTrue(s.get("case_flag") or s.get("variant_flag"), f"{plugin}/{s['name']}")

    def test_dev_flow_is_excluded_and_the_triggers_have_no_baseline(self):
        m = measure.load_manifest()
        self.assertNotIn("dev-flow", m["plugins"])
        self.assertTrue(any(k.startswith("dev-flow") for k in m["excluded"]))
        trigger_sets = {s["name"]: s for s in m["plugins"]["triggers"]["sets"]}
        self.assertIsNone(trigger_sets["dev-setup"]["without"])
        self.assertIn("init", trigger_sets["dev-setup"]["not_counted"]["q06"])
        self.assertEqual(trigger_sets["dev-setup"]["runner"][4], "evals/dev-setup/triggers.json")
        self.assertEqual(trigger_sets["ux-design"]["labels"]["ux-states-skip-2"], "ux-states-skip-2")
        self.assertEqual(trigger_sets["dev-setup"]["labels"]["q06"], "q06 expect init")
        self.assertNotIn("not_counted", {k for k, v in trigger_sets["ux-design"].items() if v})


    def test_the_texts_of_the_manifest_pass_the_language_check(self):
        """The report copies each note and metric, and CI checks each report with doccheck."""
        m = measure.load_manifest()
        texts = [cfg["note"] for cfg in m["plugins"].values() if cfg.get("note")]
        texts += [s["metric"] for cfg in m["plugins"].values() for s in cfg["sets"] if s.get("metric")]
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp) / "texts.md"
            page.write_text("# Texts\n\n" + "\n\n".join(texts) + "\n", encoding="utf-8")
            check = subprocess.run([sys.executable, str(ROOT / "shared" / "doccheck.py"), "--level", "standard", str(page)],
                                   capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout)


class Slots(unittest.TestCase):
    def test_a_weight_takes_more_slots_and_is_capped(self):
        slots = measure.Slots(3)
        self.assertEqual(slots.acquire(5, priority=0), 3)
        self.assertEqual(slots.free, 0)
        slots.release(3)
        self.assertEqual(slots.acquire(2), 2)
        self.assertEqual(slots.free, 1)


class Adapters(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="measure-adapt-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_dir(self, layout="{case}/{variant}/{n}", case="c", variant="skill", n=1):
        run = self.tmp / layout.format(case=case, variant=variant, n=n)
        run.mkdir(parents=True)
        (run / "final.md").write_text("x")
        (run / "meta.json").write_text(json.dumps({"outcome": "budget", "cost_usd": 1.0, "seconds": 120,
                                                   "per_turn": [{"attempts": [{"outcome": "infra"}]}]}))
        return run

    def result(self, s, **kw):
        return measure_report.run_result(s, self.tmp, kw.get("case", "c"), kw.get("variant", "skill"), 1, {})

    def test_checks_and_grade(self):
        run = self.run_dir()
        (run / "checks.json").write_text(json.dumps({"results": [{"ok": True}, {"ok": False}]}))
        (run / "grade.json").write_text(json.dumps({"results": [{"id": "J1", "pass": True}, {"id": "J2", "pass": True}]}))
        r = self.result({"adapter": "checks", "judges": True})
        self.assertEqual((r["rate"], r["ungraded"], r["outcome"], r["retries"], r["minutes"]), (0.75, False, "budget", 1, 2.0))

    def test_a_missing_grade_is_reported(self):
        run = self.run_dir()
        (run / "checks.json").write_text(json.dumps([{"ok": True}]))
        self.assertTrue(self.result({"adapter": "checks", "judges": True})["ungraded"])

    def test_rows(self):
        self.run_dir()
        rows = [{"eval": "c", "variant": "skill", "run": "1", "pass": True},
                {"eval": "c", "variant": "skill", "run": "1", "pass": False},
                {"eval": "c", "variant": "baseline", "run": "1", "pass": False}]
        (self.tmp / "score-rows.json").write_text(json.dumps(rows))
        self.assertEqual(self.result({"adapter": "rows"})["rate"], 0.5)

    def test_hidden_tests_and_a_run_that_does_not_build(self):
        self.run_dir(variant="team")
        self.run_dir(variant="baseline")
        (self.tmp / "scores.json").write_text(json.dumps({"c/team/1": {"built": True, "E": "3/4", "H": "1/1"},
                                                         "c/baseline/1": {"built": False, "E": "0/0", "H": "0/0"}}))
        s = {"adapter": "hidden", "hidden_keys": ["E", "H"]}
        self.assertEqual(self.result(s, variant="team")["rate"], 0.8)
        self.assertEqual(self.result(s, variant="baseline")["rate"], 0.0)

    def test_ux_core(self):
        run = self.run_dir()
        (run / "score.json").write_text(json.dumps({"design_exists": True, "mockup_files": 3, "tells": 0,
                                                    "missing_state_frames": 1, "design_errors": 0, "faults_total": 2,
                                                    "faults_detected": ["F1"], "faults_propagated": []}))
        self.assertEqual(self.result({"adapter": "ux-core"})["rate"], 7 / 9)

    def test_ux_setup_and_brand(self):
        self.run_dir(layout="setup/{case}/{variant}/{n}")
        (self.tmp / "setup").mkdir(exist_ok=True)
        (self.tmp / "setup" / "scores.json").write_text(json.dumps([{"run": "setup/c/skill/1", "has_section": True,
                                                                    "invented_seat": [], "facts": 4, "facts_total": 6, "topics": 8}]))
        r = measure_report.run_result({"adapter": "ux-setup", "layout": "setup/{case}/{variant}/{n}"}, self.tmp, "c", "skill", 1, {})
        self.assertEqual(r["rate"], 14 / 16)
        self.run_dir(layout="brand/{case}/{variant}/{n}")
        (self.tmp / "brand" / "scores.json").write_text(json.dumps([{"run": "brand/c/skill/1", "dtcg_errors": 0,
                                                                    "contrast_fails": 2, "design_in_order": True,
                                                                    "design_sections": 8, "faults_named": ["F1"]}]))
        faults = len(json.loads((ROOT / "evals" / "ux-design" / "faults.json").read_text()))
        r = measure_report.run_result({"adapter": "ux-brand", "layout": "brand/{case}/{variant}/{n}",
                                       "faults_file": "evals/ux-design/faults.json"}, self.tmp, "c", "skill", 1, {})
        self.assertEqual(r["rate"], (2 + 8 + 1) / (3 + 8 + faults))

    def test_dev_docs_and_dev_build_scores(self):
        run = self.run_dir()
        (run / "grade.json").write_text(json.dumps({"results": [{"id": "J1", "pass": False}]}))
        (self.tmp / "scores.json").write_text(json.dumps({"c": {"skill": {"1": {"checks": [{"passed": True}] * 3}}}}))
        self.assertEqual(self.result({"adapter": "docs", "judges": True})["rate"], 0.75)
        (self.tmp / "scores-agent.json").write_text(json.dumps({"c/skill/1": [{"id": "C1", "pass": True}, {"id": "C2", "pass": False}]}))
        self.assertEqual(self.result({"adapter": "keyed", "score_file": "scores-agent.json", "judges": True})["rate"], 1 / 3)

    def hashed(self, case, variant):
        run = measure_report.run_folder({"layout": "hash"}, self.tmp, "sonnet-high", case, variant, 1)
        import hashlib
        self.assertEqual(run.name, hashlib.sha1(f"{case}/{variant}/sonnet-1".encode()).hexdigest()[:10])
        run.mkdir(parents=True)
        (run / "final.md").write_text("x")
        return run

    def test_stack_split_checks_and_judge_grade(self):
        self.hashed("S1", "new")
        self.hashed("S2", "new")
        scores = {"S1/new/sonnet-1": {"written": True, "must": {"a": True, "b": False}, "never": {"c": False}, "grade": 6},
                  "S2/new/sonnet-1": {"written": False, "must": {}, "never": {}}}
        (self.tmp / "scores.json").write_text(json.dumps(scores))
        scen = self.tmp / "scen.json"
        scen.write_text(json.dumps({"S2": {"must": {"a": "x"}, "never": {"b": "y", "c": "z"}}}))
        s = {"adapter": "split", "layout": "hash", "judges": True, "scenarios_file": str(scen)}
        r = measure_report.run_result(s, self.tmp, "S1", "new", 1, {}, "sonnet-high")
        self.assertAlmostEqual(r["rate"], (2 + 0.6) / 4)
        r = measure_report.run_result(s, self.tmp, "S2", "new", 1, {}, "sonnet-high")
        self.assertEqual((r["rate"], r["ungraded"]), (0.0, True))

    def test_codefix_and_trigger(self):
        self.hashed("secure-coding-1", "skill")
        rows = [{"run": "secure-coding-1/skill/sonnet-1", "correct": c} for c in (True, True, False, True)]
        (self.tmp / "scores.json").write_text(json.dumps(rows))
        r = measure_report.run_result({"adapter": "codefix", "layout": "hash"}, self.tmp, "secure-coding-1", "skill", 1, {}, "sonnet-high")
        self.assertEqual(r["rate"], 0.75)
        run = self.tmp / "runs" / "q01-r1"
        run.mkdir(parents=True)
        (run / "final.md").write_text("x")
        (self.tmp / "triggers-result.json").write_text(json.dumps({"results": [{"id": "q01", "run": 1, "ok": False}]}))
        r = measure_report.run_result({"adapter": "trigger", "layout": "runs/{case}-r{n}"}, self.tmp, "q01", "plugin", 1, {})
        self.assertEqual(r["rate"], 0.0)

    def test_a_run_without_final_md_does_not_count(self):
        (self.tmp / "c" / "skill" / "1").mkdir(parents=True)
        self.assertIsNone(self.result({"adapter": "checks"}))


FAKE_CLAUDE = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, sys
    argv = sys.argv[1:]
    if "--version" in argv:
        print("9.9.9 (Claude Code)"); sys.exit(0)
    prompt = sys.stdin.read()
    with open(os.environ["FAKE_LOG"], "a") as f:
        f.write(json.dumps({"argv": argv, "cwd": os.getcwd(), "prompt": prompt}) + "\\n")
    ids = [line.split(":")[0][2:] for line in prompt.splitlines() if line.startswith("- ") and ":" in line and line[2] in "AJ"]
    answer = json.dumps({"results": [{"id": i, "pass": i != "A1", "evidence": "final.md"} for i in ids]})
    model = argv[argv.index("--model") + 1]
    for d in ({"type": "system", "subtype": "init", "model": model, "session_id": "s", "mcp_servers": [], "plugins": []},
              {"type": "assistant", "message": {"content": []}},
              {"type": "result", "is_error": False, "result": answer, "total_cost_usd": 0.1, "num_turns": 1, "duration_ms": 5}):
        print(json.dumps(d), flush=True)
    ''')


class JsonAnswer(unittest.TestCase):
    def test_the_last_object_of_a_corrected_answer_counts(self):
        text = 'x {"results": [{"id": "A1", "pass": true}]}\n\nCorrection:\n\n{"results": [{"id": "A1", "pass": false}]}'
        self.assertEqual(measure_grade.json_answer(text)["results"][0]["pass"], False)
        with self.assertRaises(ValueError):
            measure_grade.json_answer("no json {")


class Grader(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="measure-grade-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fake = self.tmp / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(FAKE_CLAUDE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "calls.jsonl"
        for patch in (mock.patch.dict(os.environ, {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}",
                                                   "FAKE_LOG": str(self.log)}),
                      mock.patch.dict(runwatch.DEFAULTS, {"poll_seconds": 0.05}),
                      mock.patch.object(harness, "check_run_dir", side_effect=lambda p: pathlib.Path(p).resolve()),
                      mock.patch.object(harness, "user_plugins", return_value=set())):
            patch.start()
            self.addCleanup(patch.stop)
        evals = {"evals": [{"name": "c", "request": "Set up the project.",
                            "assertions": [{"check": "file_exists"}, {"judge": "Asks one question."},
                                           {"judge": "Only for skill.", "variant": "skill"}]},
                           {"name": "checks-only", "request": "x", "assertions": [{"check": "file_exists"}]}]}
        self.evals = self.tmp / "evals.json"
        self.evals.write_text(json.dumps(evals))
        self.runs = self.tmp / "runs"
        for variant in ("baseline", "skill"):
            run = self.runs / "c" / variant / "1"
            (run / "repo").mkdir(parents=True)
            (run / "final.md").write_text("I asked one question.")
            (run / "meta.json").write_text(json.dumps({"variant": variant}))
            (run / "transcript.md").write_text("## Human")
        done = self.runs / "checks-only" / "skill" / "1"
        done.mkdir(parents=True)
        (done / "final.md").write_text("x")

    def test_each_run_gets_a_blind_grade(self):
        with redirect_stdout(io.StringIO()):
            measure_grade.main([str(self.runs), str(self.tmp / "graded"), "--evals", str(self.evals), "--model", "sonnet"])
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(len(calls), 2)
        for call in calls:
            self.assertNotIn("baseline", call["cwd"] + call["prompt"])
            self.assertNotIn("--effort", call["argv"])
            self.assertEqual(call["argv"][call["argv"].index("--model") + 1], "claude-sonnet-5-5")
            copy = pathlib.Path(call["cwd"])
            self.assertTrue((copy / "final.md").is_file() and (copy / "transcript.md").is_file())
            self.assertFalse((copy / "meta.json").exists())
        base = json.loads((self.runs / "c" / "baseline" / "1" / "grade.json").read_text())
        skill = json.loads((self.runs / "c" / "skill" / "1" / "grade.json").read_text())
        self.assertEqual([(r["id"], r["pass"]) for r in base["results"]], [("A1", False)])
        self.assertEqual([r["id"] for r in skill["results"]], ["A1", "A2"])
        self.assertFalse((self.runs / "checks-only" / "skill" / "1" / "grade.json").exists())
        mapping = json.loads((self.tmp / "graded" / "map.json").read_text())
        self.assertEqual(sorted(mapping.values()), ["c/baseline/1", "c/skill/1"])


if __name__ == "__main__":
    unittest.main()
