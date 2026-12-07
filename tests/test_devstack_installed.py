"""Tests for the eval set installed of dev-stack: evals/dev-stack/installed.py, the variants bare and plugin of
evals/dev-stack/run.py, the blind copy and the cost of evals/dev-stack/grade.py, and evals/measure-installed.json."""
import argparse
import json
import pathlib
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "evals" / "dev-stack"))
sys.path.insert(0, str(REPO / "evals"))

import cases  # noqa: E402
import grade  # noqa: E402
import installed  # noqa: E402
import measure  # noqa: E402
import measure_plan  # noqa: E402
import run  # noqa: E402

MANIFEST = REPO / "evals" / "measure-installed.json"


def tmp():
    return pathlib.Path(tempfile.mkdtemp())


def write_stream(folder, uses, init=None):
    events = [{"type": "system", "subtype": "init", **(init or {})}]
    for name, inp in uses:
        events.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}})
    events.append({"type": "result", "result": "done"})
    path = pathlib.Path(folder) / "stream.jsonl"
    path.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    return path


def fake_plugins(root):
    """plugins/dev-stack with redis and a stub dotnet-testing, plugins/test-stack with the real dotnet-testing."""
    for plugin, skill, text in (("dev-stack", "redis", "Rules."), ("dev-stack", "dotnet-testing", "This skill has a new name: test-stack:dotnet-testing."),
                                ("test-stack", "dotnet-testing", "Rules.")):
        folder = root / "plugins" / plugin
        (folder / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        (folder / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": plugin}), encoding="utf-8")
        (folder / "skills" / skill).mkdir(parents=True, exist_ok=True)
        (folder / "skills" / skill / "SKILL.md").write_text(f"---\nname: {skill}\n---\n{text}\n", encoding="utf-8")
    return root


class Prompt(unittest.TestCase):
    def setUp(self):
        self.ev = next(e for e in cases.load_list() if e["name"] == "csharp-pricing")

    def test_bare_and_plugin_get_the_same_prompt_without_a_skill(self):
        bare = run.prompt_for(self.ev, "bare", "/r")
        self.assertEqual(bare, run.prompt_for(self.ev, "plugin", "/r"))
        self.assertNotIn("SKILL.md", bare)
        self.assertNotIn("skill", bare.lower())
        self.assertIn(installed.NEW_SENTENCE, bare)
        self.assertNotIn(installed.OLD_SENTENCE, bare)

    def test_the_variants_of_main_keep_their_prompt(self):
        self.assertIn(installed.OLD_SENTENCE, run.prompt_for(self.ev, "baseline", "/r"))
        self.assertIn("SKILL.md", run.prompt_for(self.ev, "skill", "/r"))

    def test_a_changed_runner_md_stops_the_run(self):
        with self.assertRaises(ValueError):
            installed.prompt("a text without the sentence")


class Command(unittest.TestCase):
    def args(self, dirs):
        return argparse.Namespace(model="claude-sonnet-5-5", budget=5, effort="medium", plugin_dirs=dirs)

    def blocked(self, cmd):
        return cmd[cmd.index("--disallowedTools") + 1:cmd.index("--disallowedTools") + 1 + len(cmd)]

    def test_plugin_installs_the_copies_and_has_the_skill_tool(self):
        dirs = [pathlib.Path("/c/dev-stack"), pathlib.Path("/c/test-stack")]
        cmd, given = run.command("plugin", self.args(dirs))
        self.assertEqual(given, dirs)
        self.assertEqual([cmd[i + 1] for i, a in enumerate(cmd) if a == "--plugin-dir"], [str(d) for d in dirs])
        self.assertNotIn("Skill", self.blocked(cmd))
        for tool in ("Agent", "Monitor") + installed.BLOCKED:
            self.assertIn(tool, self.blocked(cmd))
        self.assertEqual(cmd[cmd.index("--max-budget-usd") + 1], "5")

    def test_bare_has_the_skill_tool_and_no_plugin(self):
        cmd, given = run.command("bare", self.args([pathlib.Path("/c/dev-stack")]))
        self.assertEqual(given, [])
        self.assertNotIn("--plugin-dir", cmd)
        self.assertNotIn("Skill", self.blocked(cmd))
        self.assertIn("Workflow", self.blocked(cmd))

    def test_the_variants_of_main_keep_the_skill_tool_blocked(self):
        for variant in ("baseline", "skill"):
            cmd, given = run.command(variant, self.args([]))
            self.assertIn("Skill", self.blocked(cmd))
            self.assertNotIn("--plugin-dir", cmd)
            self.assertEqual(given, ())


class Copies(unittest.TestCase):
    def test_copies_are_made_once_outside_the_repository(self):
        root = fake_plugins(tmp())
        dest = tmp() / "_plugins"
        dirs = installed.copy_plugins(dest, root)
        self.assertEqual([d.name for d in dirs], ["dev-stack", "test-stack"])
        self.assertTrue((dest / "dev-stack" / "skills" / "redis" / "SKILL.md").is_file())
        inode = (dest / "dev-stack").stat().st_ino
        installed.copy_plugins(dest, root)
        self.assertEqual((dest / "dev-stack").stat().st_ino, inode, "a second runner must not copy again")
        self.assertEqual([p.name for p in dest.iterdir() if p.name.startswith(".")], [])

    def test_the_real_plugins_hold_the_case_skills(self):
        skills = installed.stack_skills([REPO / "plugins" / p for p in installed.PLUGINS])
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        for case in data["plugins"]["dev-stack"]["sets"][0]["cases"]:
            ev = next(e for e in cases.load_list() if e["name"] == case)
            self.assertTrue(installed.is_stack_skill(ev["skill"], skills), case)


class Skills(unittest.TestCase):
    def setUp(self):
        root = fake_plugins(tmp())
        self.skills = installed.stack_skills([root / "plugins" / "dev-stack", root / "plugins" / "test-stack"])

    def test_a_stub_of_an_old_name_is_not_a_stack_skill(self):
        self.assertFalse(installed.is_stack_skill("dev-stack:dotnet-testing", self.skills))
        self.assertTrue(installed.is_stack_skill("test-stack:dotnet-testing", self.skills))
        self.assertTrue(installed.is_stack_skill("dotnet-testing", self.skills))
        self.assertTrue(installed.is_stack_skill("dev-stack:redis", self.skills))
        self.assertFalse(installed.is_stack_skill("code-review", self.skills))
        self.assertFalse(installed.is_stack_skill("other:redis", self.skills))

    def use(self, uses, expected="redis", review=False):
        return installed.skill_use(write_stream(tmp(), uses), expected, self.skills, review)

    def test_skill_before_the_first_edit(self):
        u = self.use([("Read", {"file_path": "/r/a.cs"}), ("Skill", {"skill": "dev-stack:redis"}), ("Edit", {}), ("Write", {})])
        self.assertEqual(u["called"], ["dev-stack:redis"])
        self.assertEqual(u["stack"], ["redis"])
        self.assertTrue(u["any_stack"] and u["expected"] and u["before_edit"])

    def test_skill_after_the_first_edit(self):
        u = self.use([("Write", {}), ("Skill", {"skill": "redis"})])
        self.assertTrue(u["expected"])
        self.assertFalse(u["before_edit"])

    def test_no_skill_and_an_edit(self):
        u = self.use([("Edit", {})])
        self.assertFalse(u["any_stack"] or u["expected"])
        self.assertFalse(u["before_edit"])

    def test_a_review_and_a_run_without_an_edit_have_no_value_before_edit(self):
        self.assertIsNone(self.use([("Skill", {"skill": "dev-stack:redis"}), ("Edit", {})], review=True)["before_edit"])
        self.assertIsNone(self.use([("Skill", {"skill": "dev-stack:redis"})])["before_edit"])

    def test_a_stub_or_a_built_in_skill_does_not_count(self):
        u = self.use([("Skill", {"skill": "dev-stack:dotnet-testing"}), ("Skill", {"skill": "code-review"})], expected="dotnet-testing")
        self.assertEqual(u["called"], ["dev-stack:dotnet-testing", "code-review"])
        self.assertFalse(u["any_stack"] or u["expected"])

    def test_another_stack_skill_is_use_but_not_the_expected_skill(self):
        u = self.use([("Skill", {"skill": "test-stack:dotnet-testing"})])
        self.assertTrue(u["any_stack"])
        self.assertFalse(u["expected"])

    def test_a_read_of_skill_md_in_the_copies_is_a_second_signal(self):
        self.assertTrue(self.use([("Read", {"file_path": "/x/_plugins/dev-stack/skills/redis/SKILL.md"})])["read_skill_md"])
        self.assertFalse(self.use([("Read", {"file_path": "/x/repo/SKILL.md"})])["read_skill_md"])


class Isolation(unittest.TestCase):
    dirs = [pathlib.Path("/c/_plugins/dev-stack"), pathlib.Path("/c/_plugins/test-stack")]
    builtin = {"name": "cc-plugin-verbs", "path": "builtin"}

    def init(self, plugins, skills):
        return {"plugins": [self.builtin] + plugins, "skills": skills}

    def test_the_copies_and_their_skills_are_isolated(self):
        init = self.init([{"name": "dev-stack", "path": "/c/_plugins/dev-stack"}, {"name": "test-stack", "path": "/c/_plugins/test-stack"}],
                         ["dev-stack:redis", "test-stack:dotnet-testing", "code-review"])
        self.assertEqual(installed.isolation(init, "plugin", self.dirs), [])

    def test_a_user_copy_of_the_same_plugin_is_found(self):
        init = self.init([{"name": "dev-stack", "path": "/home/u/.claude/plugins/dev-stack"}], ["dev-stack:redis"])
        self.assertTrue(any("dev-stack" in p for p in installed.isolation(init, "plugin", self.dirs)))

    def test_bare_has_no_plugin_and_no_plugin_skill(self):
        self.assertEqual(installed.isolation(self.init([], ["code-review"]), "bare", self.dirs), [])
        self.assertEqual(installed.isolation(self.init([], ["dev-stack:redis"]), "bare", self.dirs), ["skill dev-stack:redis"])
        init = self.init([{"name": "dev-stack", "path": "/c/_plugins/dev-stack"}], [])
        self.assertTrue(installed.isolation(init, "bare", self.dirs))

    def test_a_personal_skill_with_a_plugin_part_is_found(self):
        init = self.init([{"name": "dev-stack", "path": "/c/_plugins/dev-stack"}], ["mine:csharp"])
        self.assertEqual(installed.isolation(init, "plugin", self.dirs), ["skill mine:csharp"])


def row(combo, case, variant, rate, kind="feature", **extra):
    r = {"combo": combo, "case": case, "kind": kind, "variant": variant, "rate": rate, "outcome": "ok", "isolation": [],
         "cost": 1.0, "minutes": 2.0, "called": [], "any_stack": False, "expected": False, "before_edit": None, "read_skill_md": False}
    r.update(extra)
    return r


class Summary(unittest.TestCase):
    def test_paired_difference_wins_ties_losses(self):
        rows = [row("s", "a", "bare", 0.5), row("s", "a", "plugin", 1.0), row("s", "b", "bare", 0.8), row("s", "b", "plugin", 0.6),
                row("s", "c", "bare", 0.7), row("s", "c", "plugin", 0.7), row("s", "d", "plugin", 1.0)]
        p = installed.paired(rows)
        self.assertEqual((p["pairs"], p["wins"], p["ties"], p["losses"]), (3, 1, 1, 1))
        self.assertAlmostEqual(p["mean"], 0.1)
        self.assertLessEqual(p["low"], p["mean"])
        self.assertGreaterEqual(p["high"], p["mean"])
        self.assertEqual(p, installed.paired(rows), "the interval must be the same each time")

    def test_runs_that_are_not_ok_or_not_isolated_are_left_out(self):
        rows = [row("s", "a", "bare", 0.5), row("s", "a", "plugin", 1.0, any_stack=True, expected=True),
                row("s", "b", "bare", 0.5), row("s", "b", "plugin", 0.0, isolation=["skill mine:x"]),
                row("s", "c", "bare", 0.5, outcome="timeout"), row("s", "c", "plugin", 0.9, kind="review")]
        s = installed.summary(rows)
        self.assertEqual((s["runs"], s["counted"]), (6, 4))
        self.assertEqual({(r["case"], r["variant"]) for r in s["left_out"]}, {("b", "plugin"), ("c", "bare")})
        self.assertEqual(s["total"]["paired"]["pairs"], 1)
        self.assertEqual(s["use"]["any_stack"], {"count": 1, "of": 2, "share": 0.5})
        self.assertEqual(s["by_kind"]["review"]["plugin"], 0.9)
        self.assertEqual(s["cost"]["plugin"]["total"], 3.0)

    def test_rows_read_the_run_folders(self):
        root = tmp()
        skills = {("dev-stack", "redis"): False}
        ev = {"name": "redis-trap", "skill": "redis", "kind": "write"}
        for variant, checks, judges in (("bare", [True, False], [False]), ("plugin", [True, True], [True])):
            folder = root / "sonnet-medium" / "redis-trap" / variant / "1"
            folder.mkdir(parents=True)
            (folder / "final.md").write_text("report", encoding="utf-8")
            (folder / "meta.json").write_text(json.dumps({"outcome": "ok", "cost_usd": 0.5, "isolation": []}), encoding="utf-8")
            (folder / "checks.json").write_text(json.dumps([{"ok": c} for c in checks]), encoding="utf-8")
            (folder / "grade.json").write_text(json.dumps({"results": [{"id": "J1", "pass": j} for j in judges]}), encoding="utf-8")
            write_stream(folder, [("Skill", {"skill": "dev-stack:redis"}), ("Edit", {})] if variant == "plugin" else [("Edit", {})])
        (root / "_plugins").mkdir()
        rows = {r["variant"]: r for r in installed.rows(root, {"redis-trap": ev}, skills)}
        self.assertAlmostEqual(rows["bare"]["rate"], 1 / 3)
        self.assertEqual(rows["plugin"]["rate"], 1.0)
        self.assertEqual(rows["plugin"]["kind"], "trap")
        self.assertTrue(rows["plugin"]["expected"] and rows["plugin"]["before_edit"])
        self.assertFalse(rows["bare"]["any_stack"])


class Grader(unittest.TestCase):
    def test_the_copy_hides_the_skill_names(self):
        self.assertEqual(grade.blind("I used dev-stack:redis and test-stack:dotnet-testing. Redis is fast."),
                         "I used [skill] and [skill]. Redis is fast.")

    def test_the_cost_of_a_grader_start(self):
        folder = tmp()
        (folder / "grader.json").write_text(json.dumps({"total_cost_usd": 0.12, "result": "{}"}), encoding="utf-8")
        self.assertEqual(grade.grader_cost(folder / "grader.json"), 0.12)
        (folder / "broken.json").write_text("not json", encoding="utf-8")
        self.assertIsNone(grade.grader_cost(folder / "broken.json"))
        self.assertIsNone(grade.grader_cost(folder / "missing.json"))
        events = [{"type": "system"}, {"type": "result", "total_cost_usd": 0.14, "result": "ok"}]
        (folder / "events.json").write_text(json.dumps(events), encoding="utf-8")
        self.assertEqual(grade.grader_cost(folder / "events.json"), 0.14)

    def test_the_grade_in_the_answer_of_the_grader(self):
        text = 'Here:\n```json\n{"run": "x", "results": [{"id": "J1", "pass": true, "evidence": "a {b}"}]}\n```\nDone.'
        self.assertEqual(grade.grade_in_text(text)["results"][0]["id"], "J1")
        self.assertIsNone(grade.grade_in_text("no json {here}"))
        self.assertIsNone(grade.grade_in_text(None))


class Manifest(unittest.TestCase):
    def setUp(self):
        self.m = measure_plan.apply_profile(measure.load_manifest(MANIFEST), "installed", "/tmp/installed-test")
        self.s = self.m["plugins"]["dev-stack"]["sets"][0]

    def test_only_the_set_installed_with_bare_and_plugin(self):
        self.assertEqual([s["name"] for p in self.m["plugins"].values() for s in p["sets"]], ["installed"])
        self.assertEqual((self.s["variants"], self.s["without"]), (["bare", "plugin"], "bare"))
        self.assertEqual(self.s["runner"][self.s["runner"].index("--budget") + 1], "5")
        self.assertEqual(measure.variants_of(self.m, self.s), ["bare", "plugin"])

    def test_each_combination_runs_its_own_5_cases_and_each_case_runs_once(self):
        known = {e["name"] for e in cases.load_list()}
        seen = []
        for combo, _, _ in measure.combos(self.m):
            picked = measure.cases_of(self.m, self.s, combo)
            self.assertEqual(len(picked), 5, combo)
            seen += picked
        self.assertEqual(sorted(seen), sorted(self.s["cases"]))
        self.assertEqual(len(set(seen)), 20)
        self.assertLessEqual(set(seen), known)

    def test_the_pilot_runs_the_first_case_of_the_first_combination(self):
        pm = measure_plan.pilot_manifest(self.m)
        combo = measure.combos(pm)[0][0]
        self.assertEqual(combo, "sonnet-medium")
        self.assertEqual(measure.cases_of(pm, self.s, combo), ["csharp-pricing"])

    def test_a_plan_entry_without_cases_keeps_all_cases(self):
        m = dict(self.m, plan=[{"model": "claude-sonnet-5-5", "effort": "medium", "runs": 1}])
        self.assertEqual(measure.cases_of(m, self.s, "sonnet-medium"), self.s["cases"])

    def test_the_manifest_passes_the_check(self):
        import io
        from contextlib import redirect_stdout
        import measure_cases
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(measure_cases.check(measure.load_manifest(MANIFEST)), 0, out.getvalue())


class StartWiring(unittest.TestCase):
    """run.start() with a fake claude run: the plugin folders reach the harness, and meta.json gets the
    isolation result and the skill calls. A run that is not isolated stops and leaves no final.md."""

    def start(self, init, uses, variant="plugin"):
        from unittest import mock
        runs = tmp()
        run_dir = runs / "csharp-pricing" / variant / "1"
        run_dir.mkdir(parents=True)
        dirs = [runs.parent / "_plugins" / "dev-stack", runs.parent / "_plugins" / "test-stack"]
        seen = {}

        def fake_run_claude(cmd, cwd, run, prompt, limits, plugin_dirs=(), **kw):
            seen.update(cmd=cmd, plugin_dirs=list(plugin_dirs), prompt=prompt)
            write_stream(run, uses, init)
            return {"outcome": "ok", "cost_usd": 0.1, "final": "report"}

        args = argparse.Namespace(model="claude-sonnet-5-5", budget=5, effort="medium", plugin_dirs=dirs, runs=runs,
                                  max_minutes=40, stall_minutes=6)
        ev = next(e for e in cases.load_list() if e["name"] == "csharp-pricing")
        with mock.patch.object(run.harness, "run_claude", fake_run_claude), \
                mock.patch.object(run.prepare, "make_repo", lambda ev, repo: repo.mkdir(parents=True)), \
                mock.patch.object(installed, "personal_skills", lambda: {"mine"}):
            try:
                run.start(run_dir, ev, variant, args)
                error = None
            except SystemExit as e:
                error = str(e)
        return run_dir, seen, error, dirs

    def init(self, dirs, skills):
        return {"plugins": [{"name": d.name, "path": str(d)} for d in dirs] + [{"name": "cc-plugin-verbs", "path": "builtin"}],
                "skills": skills}

    def test_an_isolated_plugin_run(self):
        dirs = [pathlib.Path("x")]
        run_dir, seen, error, dirs = self.start(None, [("Skill", {"skill": "dev-stack:csharp"}), ("Edit", {})])
        self.assertIsNone(error)
        self.assertEqual(seen["plugin_dirs"], dirs)
        self.assertIn("--plugin-dir", seen["cmd"])
        meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["skills_called"], ["dev-stack:csharp"])
        self.assertEqual(meta["isolation"], [])
        self.assertTrue((run_dir / "final.md").is_file())

    def test_a_run_that_is_not_isolated_stops_without_final_md(self):
        runs_parent = None
        run_dir, seen, error, dirs = self.start({"plugins": [{"name": "dev-stack", "path": "/home/u/.claude/plugins/dev-stack"}],
                                                 "skills": ["dev-stack:csharp"]}, [])
        self.assertIn("not isolated", error)
        meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["outcome"], "not_isolated")
        self.assertFalse((run_dir / "final.md").exists())

    def test_a_personal_skill_in_bare_stops_the_run(self):
        run_dir, seen, error, dirs = self.start({"plugins": [], "skills": ["mine", "code-review"]}, [], variant="bare")
        self.assertIn("skill mine without a plugin part", error)
        self.assertEqual(seen["plugin_dirs"], [])


class MoreIsolation(unittest.TestCase):
    STREAM = pathlib.Path("/var/tmp/maikelsoft-evals/measure-2026-11-27/triggers/dev-stack/opus-medium/runs/q01-r1/stream.jsonl")

    @unittest.skipUnless(STREAM.is_file(), "no stored trigger run on this machine")
    def test_the_real_init_event_of_a_trigger_run(self):
        import harness
        init = harness.parse_stream(self.STREAM)["init"]
        dirs = [pathlib.Path(p["path"]) for p in init["plugins"] if p.get("path") != "builtin"]
        self.assertEqual(installed.isolation(init, "plugin", dirs, installed.personal_skills()), [])
        self.assertTrue(installed.isolation(init, "bare", dirs))

    def test_an_unprefixed_stack_or_personal_skill_is_found(self):
        init = {"plugins": [], "skills": ["csharp", "design", "open-pencil"]}
        self.assertEqual(installed.isolation(init, "bare", [], {"open-pencil"}),
                         ["skill csharp without a plugin part", "skill open-pencil without a plugin part"])

    def test_copies_of_other_plugin_files_stop_the_run(self):
        root = fake_plugins(tmp())
        dest = tmp() / "_plugins"
        installed.copy_plugins(dest, root)
        (root / "plugins" / "dev-stack" / "skills" / "redis" / "SKILL.md").write_text("changed", encoding="utf-8")
        with self.assertRaises(SystemExit):
            installed.copy_plugins(dest, root)

    def test_a_file_that_a_run_adds_to_a_copy_does_not_stop_the_run(self):
        root = fake_plugins(tmp())
        dest = tmp() / "_plugins"
        installed.copy_plugins(dest, root)
        (dest / "dev-stack" / "skills" / "redis" / "cache.txt").write_text("x", encoding="utf-8")
        installed.copy_plugins(dest, root)
        (dest / "dev-stack" / "skills" / "redis" / "SKILL.md").unlink()
        with self.assertRaises(SystemExit):
            installed.copy_plugins(dest, root)

    def test_a_copy_that_another_runner_made_first_wins(self):
        from unittest import mock
        root = fake_plugins(tmp())
        dest = tmp() / "_plugins"
        real_rename = installed.os.rename

        def other_runner_first(src, dst):
            if not pathlib.Path(dst).exists():
                import shutil
                shutil.copytree(src, dst)
            return real_rename(src, dst)

        with mock.patch.object(installed.os, "rename", other_runner_first):
            installed.copy_plugins(dest, root)
        self.assertTrue((dest / "dev-stack" / ".claude-plugin" / "plugin.json").is_file())
        self.assertEqual([p.name for p in dest.iterdir() if p.name.startswith(".")], [])


class MoreGrader(unittest.TestCase):
    def test_the_copy_hides_paths_and_plugin_names(self):
        text = "Read /x/_plugins/dev-stack/skills/redis/SKILL.md; per the dev-stack redis skill and test-stack."
        out = grade.blind(text)
        for word in ("_plugins", "dev-stack", "test-stack", "SKILL.md"):
            self.assertNotIn(word, out)
        self.assertIn("redis skill", out)

    def test_grade_writes_the_cost_and_the_budget_guard_counts_it(self):
        from unittest import mock
        runs, graded = tmp(), tmp() / "graded"
        run_dir = runs / "csharp-review" / "plugin" / "1"
        (run_dir / "repo").mkdir(parents=True)
        (run_dir / "final.md").write_text("I used dev-stack:csharp.", encoding="utf-8")

        def fake_run(cmd, input, cwd, env, stdout, stderr, text, timeout):
            stdout.write(json.dumps({"total_cost_usd": 0.25, "result": "{}"}))
            (pathlib.Path(cwd) / "grade.json").write_text(json.dumps({"results": []}), encoding="utf-8")

        ev = next(e for e in cases.load_list() if e["name"] == "csharp-review")
        args = argparse.Namespace(graded=graded, runs=runs, model="sonnet", budget=5, timeout=60)
        with mock.patch.object(grade.subprocess, "run", fake_run):
            grade.grade(("G001", run_dir, ev), args)
        self.assertEqual((graded / "G001" / "final.md").read_text(encoding="utf-8"), "I used [skill].")
        self.assertEqual(json.loads((graded / "G001" / "meta.json").read_text(encoding="utf-8"))["cost_usd"], 0.25)
        self.assertAlmostEqual(measure_plan.spent(graded.parent), 0.25)

    def test_grade_takes_the_json_of_the_answer_when_grade_json_is_missing(self):
        from unittest import mock
        runs, graded = tmp(), tmp() / "graded"
        run_dir = runs / "csharp-review" / "plugin" / "1"
        (run_dir / "repo").mkdir(parents=True)
        (run_dir / "final.md").write_text("done", encoding="utf-8")
        answer = '```json\n{"results": [{"id": "J1", "pass": false}]}\n```'

        def fake_run(cmd, input, cwd, env, stdout, stderr, text, timeout):
            stdout.write(json.dumps([{"type": "result", "total_cost_usd": 0.1, "result": answer}]))

        ev = next(e for e in cases.load_list() if e["name"] == "csharp-review")
        args = argparse.Namespace(graded=graded, runs=runs, model="sonnet", budget=5, timeout=60)
        with mock.patch.object(grade.subprocess, "run", fake_run):
            self.assertTrue(grade.grade(("G001", run_dir, ev), args).endswith(" ok"))
        self.assertFalse(json.loads((run_dir / "grade.json").read_text(encoding="utf-8"))["results"][0]["pass"])


class MoreSummary(unittest.TestCase):
    def test_a_run_without_a_grade_counts_for_use_but_not_for_the_pass_rate(self):
        rows = [row("s", "a", "bare", 0.5), row("s", "a", "plugin", 1.0, ungraded=True, any_stack=True)]
        s = installed.summary(rows)
        self.assertEqual(s["counted"], 1)
        self.assertEqual(s["total"]["paired"]["pairs"], 0)
        self.assertEqual(s["use"]["any_stack"]["count"], 1)


if __name__ == "__main__":
    unittest.main()
