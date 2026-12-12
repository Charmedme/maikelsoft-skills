"""Tests of the cost and safety parts of the measure driver (evals/measure_plan.py): profiles, the cost plan,
the verify and pilot gates, the budget guard, and scoring without AI. The fake runner and scorer of
test_measure play the eval scripts, so the tests need no API access.
"""
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "evals"))
import harness  # noqa: E402
import measure  # noqa: E402
import measure_plan  # noqa: E402
from test_measure import RUNNER, SCORER, manifest  # noqa: E402

PROFILES = {
    "change": {"plan": [{"model": "claude-sonnet-5-5", "effort": "medium", "runs": 2}], "reuse_without": True},
    "release": {"plan": [{"model": "claude-sonnet-5-5", "effort": "medium", "runs": 3},
                         {"model": "claude-opus-5-5", "effort": "medium", "runs": 1}], "reuse_without": True},
    "sample": {"plan": [{"model": "claude-sonnet-5-5", "effort": "high", "runs": 1, "max_cases": 1}], "reuse_without": True},
    "baseline": {"plan": [{"model": "claude-sonnet-5-5", "effort": "medium", "runs": 3}], "only_without": True},
}


def write_run(folder, cost, model="claude-sonnet-5-5", effort="medium"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "final.md").write_text("done")
    (folder / "meta.json").write_text(json.dumps({"cost_usd": cost, "model": model, "effort": effort, "outcome": "ok"}))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="measure-plan-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "runner.py").write_text(RUNNER, encoding="utf-8")
        (self.tmp / "scorer.py").write_text(SCORER, encoding="utf-8")
        self.m = manifest(self.tmp)
        self.m["profiles"] = PROFILES
        self.m["cost_basis_root"] = str(self.tmp / "basis")
        self.save()
        patch = mock.patch.object(harness, "check_run_dir", side_effect=lambda p: pathlib.Path(p).resolve())
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(measure.STOPPING.clear)

    def save(self):
        (self.tmp / "measure.json").write_text(json.dumps(self.m), encoding="utf-8")

    def main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = measure.main(["--manifest", str(self.tmp / "measure.json")] + list(args))
        return code, out.getvalue()

    def profile(self, name):
        return measure_plan.apply_profile(measure.load_manifest(self.tmp / "measure.json"), name, self.tmp / name)


class Profiles(Base):
    def test_a_profile_needs_a_root(self):
        with self.assertRaises(SystemExit):
            measure_plan.apply_profile(self.m, "change", None)
        with self.assertRaises(SystemExit):
            measure_plan.apply_profile(self.m, "nothing", self.tmp / "x")

    def test_the_release_runs_sonnet_three_times_and_opus_once_without_the_baseline(self):
        m = self.profile("release")
        s = m["plugins"]["fake"]["sets"][0]
        self.assertEqual([c[0] for c in measure.combos(m)], ["sonnet-medium", "opus-medium"])
        sonnet = measure.jobs_of(m, "fake", s, "sonnet-medium", "claude-sonnet-5-5", "medium")
        opus = measure.jobs_of(m, "fake", s, "opus-medium", "claude-opus-5-5", "medium")
        self.assertEqual([j["name"] for j in sonnet], ["alpha-skill", "beta-skill"])
        self.assertEqual(sum(len(j["runs"]) for j in sonnet), 6)
        self.assertEqual(sum(len(j["runs"]) for j in opus), 2)
        self.assertIn("3", sonnet[0]["cmd"])

    def test_a_sample_takes_the_first_cases_and_a_fixed_runner_keeps_each_variant(self):
        m = self.profile("sample")
        s = m["plugins"]["fake"]["sets"][0]
        self.assertEqual([j["name"] for j in measure.jobs_of(m, "fake", s, "sonnet-high", "claude-sonnet-5-5", "high")],
                         ["alpha-skill"])
        self.assertEqual(measure.variants_of(m, dict(s, fixed_variants=True)), ["baseline", "skill"])
        m["plan"][0]["max_cases"] = 3
        self.assertEqual(measure.cases_of(m, dict(s, cases=[f"c{i}" for i in range(10)]), "sonnet-high"), ["c0", "c4", "c8"])

    def test_a_profile_with_sample_runs_only_the_sample_of_a_set(self):
        m = self.profile("release")
        s = dict(m["plugins"]["fake"]["sets"][0], sample=["beta"])
        self.assertEqual(measure.cases_of(m, s, "sonnet-medium"), ["alpha", "beta"])
        m["sample"] = True
        self.assertEqual(measure.cases_of(m, s, "sonnet-medium"), ["beta"])
        self.assertEqual(measure.cases_of(m, m["plugins"]["fake"]["sets"][0], "sonnet-medium"), ["alpha", "beta"])
        m["only_cases"] = ["alpha"]
        self.assertEqual(measure.cases_of(m, s, "sonnet-medium"), ["alpha"])

    def test_the_manifest_check_finds_a_sample_case_that_the_set_does_not_have(self):
        import measure_cases
        m = {"plugins": {"fake": {"sets": [{"name": "main", "cases": ["alpha"], "sample": ["gamma"]}]}}}
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(measure_cases.check(m), 1)
        self.assertIn("gamma", out.getvalue())

    def test_the_baseline_profile_runs_only_the_variant_without_the_plugin(self):
        m = self.profile("baseline")
        self.assertEqual(measure.variants_of(m, m["plugins"]["fake"]["sets"][0]), ["baseline"])

    def test_variants_and_cases_fill_a_runner_without_flags(self):
        m = self.profile("change")
        m["only_cases"] = ["beta"]
        s = dict(m["plugins"]["fake"]["sets"][0], case_flag=None, variant_flag=None,
                 runner=["python3", "x.py", "--scenario", "{cases}", "--arm", "{variants}", "--n", "{n}"])
        (job,) = measure.jobs_of(m, "fake", s, "sonnet-medium", "claude-sonnet-5-5", "medium")
        self.assertEqual(job["cmd"][2:], ["--scenario", "beta", "--arm", "skill", "--n", "2"])


class Chrome(Base):
    def test_the_pinned_chrome_in_the_cache_sets_both_variables(self):
        chrome = self.tmp / "chrome-headless-shell"
        chrome.write_text("")
        with mock.patch.object(measure_plan, "CHROME", chrome):
            env = {}
            self.assertEqual(measure_plan.chrome_env(env), str(chrome))
            self.assertEqual(env["PUPPETEER_EXECUTABLE_PATH"], str(measure_plan.CHROME_WRAPPER))
            env = {"EVAL_CHROME": "/own/chrome"}
            measure_plan.chrome_env(env)
            self.assertEqual(env["EVAL_CHROME"], "/own/chrome")
        with mock.patch.object(measure_plan, "CHROME", self.tmp / "missing"):
            env = {}
            self.assertIsNone(measure_plan.chrome_env(env))
            self.assertEqual(env, {})

    def test_verify_checks_the_chrome_before_the_self_test(self):
        names = [n for n, _ in measure_plan.verify_steps(["dev-stack"])]
        self.assertLess(names.index("chrome of the PDF cases"), names.index("dev-stack self test"))
        self.assertIn("chrome of the PDF cases", [n for n, _ in measure_plan.verify_steps(["dev-stack"], quick=True)])
        self.assertNotIn("chrome of the PDF cases", [n for n, _ in measure_plan.verify_steps(["dev-team"])])

    def test_verify_checks_the_dotnet_sdks_for_the_dotnet_plugins(self):
        for plugin in ("dev-stack", "test-stack"):
            self.assertIn("dotnet sdks of the fixtures", [n for n, _ in measure_plan.verify_steps([plugin], quick=True)])
        self.assertNotIn("dotnet sdks of the fixtures", [n for n, _ in measure_plan.verify_steps(["dev-team"])])

    def test_sdk_check_fails_when_an_sdk_is_missing(self):
        fake = self.tmp / "bin"
        fake.mkdir()
        dotnet = fake / "dotnet"
        env = dict(os.environ)
        for listed, want in ((["10.0.405", "11.0.101"], 0), (["10.0.405"], 1)):
            lines = "".join(f"echo '{v} [/sdk]'; " for v in listed)
            dotnet.write_text(f"#!/bin/sh\n{lines}\n", encoding="utf-8")
            dotnet.chmod(0o755)
            env["PATH"] = f"{fake}{os.pathsep}{os.environ['PATH']}"
            code = subprocess.run(measure_plan.sdk_check(), env=env, capture_output=True).returncode
            self.assertEqual(code, want, listed)


class Plan(Base):
    def test_the_plan_uses_the_recorded_cost_of_the_cost_basis(self):
        basis = self.tmp / "basis" / "fake" / "main" / "sonnet-medium"
        for n in (1, 2):
            write_run(basis / "alpha" / "skill" / str(n), 0.10)
        code, out = self.main("plan", "fake", "--profile", "release", "--root", str(self.tmp / "r"), "--quiet")
        self.assertEqual(code, 0)
        self.assertIn("2 runs of sonnet-medium of the cost basis", out)
        # 6 sonnet runs x 0.10 + 2 opus runs x 0.30 (the opus factor of the manifest)
        self.assertIn("estimated USD 1.20", out)

    def test_a_command_that_starts_runs_needs_a_profile_and_a_budget(self):
        with self.assertRaises(SystemExit):
            self.main("run", "fake", "--budget", "5")
        with self.assertRaises(SystemExit) as stop:
            self.main("run", "fake", "--profile", "change", "--root", str(self.tmp / "r"))
        self.assertIn("--budget", str(stop.exception))


class Gates(Base):
    def setUp(self):
        super().setUp()
        steps = mock.patch.object(measure_plan, "verify_steps", lambda names, quick=False: [("ok", [sys.executable, "-c", "pass"])])
        steps.start()
        self.addCleanup(steps.stop)
        self.root = str(self.tmp / "change")
        self.args = ["fake", "--profile", "change", "--root", self.root]

    def test_run_needs_a_pilot_and_the_pilot_needs_a_verify(self):
        with self.assertRaises(SystemExit) as stop:
            self.main("pilot", *self.args)
        self.assertIn("verify", str(stop.exception))
        with self.assertRaises(SystemExit) as stop:
            self.main("run", *self.args, "--budget", "5")
        self.assertIn("pilot", str(stop.exception))

    def test_verify_pilot_then_run(self):
        self.assertEqual(self.main("verify", *self.args)[0], 0)
        code, out = self.main("pilot", *self.args, "--budget", "5")
        self.assertEqual(code, 0, out)
        self.assertIn("pilot fake/main: ok", out)
        pilot = pathlib.Path(self.root) / "_pilot" / "fake" / "main" / "sonnet-medium"
        self.assertEqual(sorted(p.relative_to(pilot).as_posix() for p in pilot.glob("*/*/*/final.md")),
                         ["alpha/skill/1/final.md"])
        self.assertEqual(self.main("run", *self.args, "--budget", "5")[0], 0)
        runs = pathlib.Path(self.root) / "fake" / "main" / "sonnet-medium"
        self.assertEqual(len(list(runs.glob("*/skill/*/final.md"))), 4)
        self.assertFalse(list(runs.glob("*/baseline")))

    def test_a_pilot_of_another_tree_does_not_count(self):
        self.main("verify", *self.args)
        self.main("pilot", *self.args, "--budget", "5")
        with mock.patch.object(measure_plan, "tree_id", lambda: "changed"):
            with self.assertRaises(SystemExit):
                self.main("run", *self.args, "--budget", "5")

    def test_a_failed_pilot_blocks_the_run(self):
        self.main("verify", *self.args)
        (self.tmp / "runner.py").write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
        code, out = self.main("pilot", *self.args, "--budget", "5")
        self.assertEqual(code, 1)
        self.assertIn("1 runs without final.md", out)
        with self.assertRaises(SystemExit):
            self.main("run", *self.args, "--budget", "5")


class Budget(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="measure-budget-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_spent_counts_each_start_once_and_skips_the_repo(self):
        run = self.tmp / "a" / "skill" / "1"
        write_run(run, 1.0)
        write_run(run / "logs" / "turn-1", 0.4)  # holds part of the 1.0 of its run
        write_run(self.tmp / "b" / "skill" / "1" / "logs" / "turn-1", 0.25)  # a run in progress
        write_run(self.tmp / "graded" / "G001" / "try-1", 0.05)
        write_run(run / "repo" / "node_modules" / "x", 99.0)
        self.assertAlmostEqual(measure_plan.spent(self.tmp), 1.3)

    def test_no_new_runs_at_90_percent_and_a_stop_at_the_budget(self):
        import threading
        ms = mock.Mock(STOPPING=threading.Event())
        guard = measure_plan.BudgetGuard(ms, self.tmp, 1.0)
        write_run(self.tmp / "a" / "1", 0.5)
        self.assertTrue(guard.check())
        self.assertFalse(ms.STOPPING.is_set())
        write_run(self.tmp / "a" / "2", 0.45)
        self.assertTrue(guard.check())
        self.assertTrue(ms.STOPPING.is_set())
        ms.stop_self.assert_not_called()
        write_run(self.tmp / "a" / "3", 0.1)
        self.assertFalse(guard.check())
        ms.stop_self.assert_called_once()

    def test_a_broken_docker_stops_the_run(self):
        import threading
        ms = mock.Mock(STOPPING=threading.Event())
        guard = measure_plan.BudgetGuard(ms, self.tmp, 1.0, health_every=2, health=lambda: False)
        self.assertTrue(guard.healthy())
        self.assertFalse(guard.healthy())
        self.assertTrue(ms.STOPPING.is_set())
        ms.stop_self.assert_called_once()

    def test_verify_checks_docker_first(self):
        self.assertEqual(measure_plan.verify_steps(["dev-stack"])[0][1], measure_plan.DOCKER_CHECK)

    def test_the_budget_counts_only_new_cost(self):
        write_run(self.tmp / "old" / "1", 50.0)
        ms = mock.Mock()
        guard = measure_plan.BudgetGuard(ms, self.tmp, 1.0)
        self.assertAlmostEqual(guard.used(), 0.0)


class NoAi(Base):
    def test_score_without_ai_skips_the_ai_steps_and_the_grader(self):
        s = self.m["plugins"]["fake"]["sets"][0]
        marker = self.tmp / "ai-ran"
        s["score"].append({"cmd": [sys.executable, "-c", f"open({str(marker)!r}, 'w')"], "ai": True})
        s["grade"] = [{"cmd": [sys.executable, "-c", f"open({str(marker)!r}, 'w')"]}]
        self.save()
        runs = self.tmp / "measure" / "fake" / "main" / "sonnet-medium"
        for case in ("alpha", "beta"):
            for variant in ("baseline", "skill"):
                for n in (1, 2):
                    write_run(runs / case / variant / str(n), 0.1)
                    (runs / case / variant / str(n) / "repo").mkdir()
        self.main("score", "fake", "--no-ai", "--combo", "sonnet-medium")
        self.assertFalse(marker.exists())
        self.assertTrue((runs / ".measure-scored-noai.json").is_file())
        self.assertFalse((runs / ".measure-scored.json").exists())
        self.assertTrue((runs / "alpha" / "skill" / "1" / "checks.json").is_file())


if __name__ == "__main__":
    unittest.main()
