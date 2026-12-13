"""Tests for the auditfacts.py script of the plugin-audit skill. Run: python3 -m unittest tests.test_auditfacts"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-build" / "skills" / "plugin-audit" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import auditfacts  # noqa: E402

SKILL = "---\nname: {name}\ndescription: {desc}\n---\n\n# Title\n\n1. Read the notes. Done when you read them.\n"
RESULTS = """# Results 2026-09-01

| Assertion | Baseline | v1 | note-write |
|-----------|----------|----|------------|
| Decisions come first | 1/3 | 2/3 | 3/3 |
| The title is at the top | 2/3 | 3/3 | 1/3 |
"""
MEASURE = """# Measure run

## Set main

| Case | Model and effort | baseline | skill | skill minus baseline |
|---|---|---|---|---|
| write-short | sonnet-medium | 50% (5 runs) | 100% (5 runs) | +50 |
| write-trap | sonnet-medium | 20% (5 runs) | 80% (5 runs) | +60 |
| sum-short | sonnet-medium | no score (0 of 5 runs) | no score (0 of 5 runs) | - |

| Case | Model and effort | Variant | Min to max | Cost |
|---|---|---|---|---|
| write-short | sonnet-medium | skill | 80 to 100 | $1 |
"""


def git(folder, *args):
    subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                    "-C", str(folder), *args], check=True, capture_output=True)


class PluginCase(unittest.TestCase):
    """A temporary repository with the plugin plugins/notes."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name).resolve()
        self.plugin = self.repo / "plugins" / "notes"
        (self.plugin / ".claude-plugin").mkdir(parents=True)
        (self.plugin / ".claude-plugin" / "plugin.json").write_text('{"name": "notes", "version": "1.2.0"}')
        for name, desc in (("note-sum", "Summary of notes. Use when the user wants notes made shorter."),
                           ("note-write", "I write meeting notes for you.")):
            (self.plugin / "skills" / name).mkdir(parents=True)
            (self.plugin / "skills" / name / "SKILL.md").write_text(SKILL.format(name=name, desc=desc))
        git(self.repo, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()


class NotRunTests(PluginCase):
    def test_missing_tools_give_not_run_lines(self):
        real = subprocess.run

        def no_claude(cmd, *a, **k):
            if cmd[0] == "claude":
                raise FileNotFoundError(cmd[0])
            return real(cmd, *a, **k)

        with mock.patch.object(auditfacts, "find_tool", return_value=None), \
                mock.patch.object(auditfacts.shutil, "which", return_value=None), \
                mock.patch.object(auditfacts.subprocess, "run", side_effect=no_claude):
            facts = auditfacts.collect(self.plugin)
        text = auditfacts.markdown(facts)
        self.assertIn("NOT RUN: skillcheck.py not found", text)
        self.assertIn("NOT RUN: doccheck.py not found", text)
        self.assertIn("NOT RUN: claude is not installed", text)
        self.assertIsNone(facts["validate"]["passed"])
        self.assertIn("No eval source found", text)

    def test_missing_agentcheck_gives_not_run(self):
        (self.plugin / "agents").mkdir()
        (self.plugin / "agents" / "helper.md").write_text("---\nname: helper\n---\n")
        with mock.patch.object(auditfacts, "find_tool", return_value=None):
            self.assertEqual(auditfacts.agent_checks(self.plugin)["lines"], ["NOT RUN: agentcheck.py not found"])

    def test_no_agents_folder_gives_no_agent_section(self):
        self.assertIsNone(auditfacts.agent_checks(self.plugin))


class CheckerTests(PluginCase):
    def test_skillcheck_json_form(self):
        rows = {r["skill"]: r for r in auditfacts.skill_checks(self.plugin)}
        self.assertIsInstance(rows["note-write"]["errors"], int)
        self.assertTrue(any("SK-TRIG" in line for line in rows["note-write"]["lines"]))

    def test_agentcheck_runs_on_agents(self):
        (self.plugin / "agents").mkdir()
        (self.plugin / "agents" / "helper.md").write_text("---\nname: helper\n---\n\nYou help.\n")
        result = auditfacts.agent_checks(self.plugin)
        self.assertEqual(result["files"], 1)
        self.assertIsInstance(result["errors"], int)

    def test_doc_files_skip_references_and_fixtures(self):
        for rel in ("README.md", "skills/note-write/references/language.md", "evals/fixtures/x/README.md"):
            (self.plugin / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.plugin / rel).write_text("# Text\n")
        names = [p.relative_to(self.plugin).as_posix() for p in auditfacts.doc_files(self.plugin)]
        self.assertIn("README.md", names)
        self.assertNotIn("skills/note-write/references/language.md", names)
        self.assertNotIn("evals/fixtures/x/README.md", names)

    def test_bad_plugin_name_is_refused(self):
        (self.plugin / ".claude-plugin" / "plugin.json").write_text('{"name": "../x"}')
        with self.assertRaises(SystemExit):
            auditfacts.collect(self.plugin)


class EvalSourceTests(PluginCase):
    def test_results_report_newest_and_last_column(self):
        folder = self.repo / "evals" / "notes"
        folder.mkdir(parents=True)
        (folder / "results-2026-08-01.md").write_text(RESULTS.replace("1/3", "3/3"))
        (folder / "results-2026-09-01.md").write_text(RESULTS)
        found = auditfacts.results_source(self.repo, self.plugin, "notes")
        self.assertEqual(found["file"], "evals/notes/results-2026-09-01.md")
        self.assertEqual(found["below_full"], ["The title is at the top: 1/3 (note-write)"])

    def test_measure_report_cases_below_full(self):
        for run in ("2026-11-01-old", "2026-12-12-new"):
            (self.repo / "docs" / "work" / "measure" / run).mkdir(parents=True)
            (self.repo / "docs" / "work" / "measure" / run / "notes.md").write_text(MEASURE)
        found = auditfacts.measure_source(self.repo, "notes")
        self.assertEqual(found["file"], "docs/work/measure/2026-12-12-new/notes.md")
        self.assertEqual(len(found["below_full"]), 2)
        self.assertTrue(found["below_full"][0].startswith("Set main / write-trap (sonnet-medium): 80%"))
        self.assertIn("no score", found["below_full"][1])

    def test_plugin_eval_result(self):
        folder = self.plugin / "evals" / "results" / "2026-12-01"
        folder.mkdir(parents=True)
        data = {"cases": [{"name": "c1", "arms": {"with": [{"graders": [{"name": "g1", "passed": True}]},
                                                           {"graders": [{"name": "g1", "passed": False}]}],
                                                  "without": [{"graders": [{"name": "g1", "passed": False}]}]}}]}
        (folder / "aggregate-result.json").write_text(json.dumps(data))
        self.assertEqual(auditfacts.native_source(self.plugin)["below_full"], ["c1 / g1: 1/2"])

    def test_sources_keep_the_order(self):
        (self.repo / "evals" / "notes").mkdir(parents=True)
        (self.repo / "evals" / "notes" / "results-2026-09-01.md").write_text(RESULTS)
        (self.repo / "docs" / "work" / "measure" / "2026-12-12-x").mkdir(parents=True)
        (self.repo / "docs" / "work" / "measure" / "2026-12-12-x" / "notes.md").write_text(MEASURE)
        with mock.patch.object(auditfacts, "validate", return_value={"passed": None, "lines": []}), \
                mock.patch.object(auditfacts, "details", return_value={"always_on": None, "components": [], "lines": []}):
            facts = auditfacts.collect(self.plugin)
        self.assertEqual([e["source"] for e in facts["evals"]], ["measure report", "results report"])


class ReportTests(PluginCase):
    def facts(self):
        with mock.patch.object(auditfacts, "validate", return_value={"passed": True, "lines": []}), \
                mock.patch.object(auditfacts, "details", return_value={"always_on": None, "components": [], "lines": []}):
            return auditfacts.collect(self.plugin)

    def fill(self, text, priority="High", source="skillcheck `SK-TRIG`"):
        row = f"| W1 | The description has no trigger. | Add a trigger sentence. | {priority} | {source} |"
        out = []
        for line in text.splitlines():
            if line.startswith(auditfacts.FILL):
                out.append(row if "row" in line or "rij" in line else "- The plugin gets no new skill. The cost is too high.")
            else:
                out.append(line)
        return "\n".join(out) + "\n"

    def test_report_path_in_repo_root_and_no_overwrite(self):
        facts = self.facts()
        first = auditfacts.report_path(facts)
        self.assertEqual(first.parent, self.repo / "docs" / "audits")
        self.assertRegex(first.name, r"^notes-\d{4}-\d{2}-\d{2}\.md$")
        first.parent.mkdir(parents=True)
        first.write_text("old")
        self.assertTrue(auditfacts.report_path(facts).name.endswith("-2.md"))

    def test_skeleton_fails_check_and_filled_report_passes(self):
        path = self.repo / "report.md"
        skeleton = auditfacts.skeleton(self.facts(), "en")
        for heading in ("## Facts", "## note-sum", "## note-write", "## What not to add", "## Proposed release"):
            self.assertIn(heading, skeleton)
        path.write_text(skeleton)
        problems = auditfacts.check_report(path)
        self.assertTrue(any("placeholder" in p for p in problems))
        path.write_text(self.fill(skeleton))
        self.assertEqual(auditfacts.check_report(path), [])

    def test_count_gaps(self):
        path = self.repo / "report.md"
        path.write_text(self.fill(auditfacts.skeleton(self.facts(), "en")))
        self.assertEqual(auditfacts.count_gaps(path), "3 gap(s): High 3, Medium 0, Low 0, Question for you 0.")

    def test_high_without_opened_source_is_a_problem(self):
        path = self.repo / "report.md"
        path.write_text(self.fill(auditfacts.skeleton(self.facts(), "en"), source="source not checked"))
        self.assertTrue(any("Question for you" in p for p in auditfacts.check_report(path)))

    def test_unknown_priority_is_a_problem(self):
        path = self.repo / "report.md"
        path.write_text(self.fill(auditfacts.skeleton(self.facts(), "en"), priority="Urgent"))
        self.assertTrue(any("Urgent" in p for p in auditfacts.check_report(path)))

    def test_dutch_report(self):
        path = self.repo / "report.md"
        skeleton = auditfacts.skeleton(self.facts(), "nl")
        self.assertIn("## Wat we niet toevoegen", skeleton)
        path.write_text(self.fill(skeleton, priority="Hoog"))
        self.assertEqual(auditfacts.check_report(path), [])

    def test_final_check_needs_the_research_rows(self):
        path = self.repo / "report.md"
        path.write_text(self.fill(auditfacts.skeleton(self.facts(), "en")))
        self.assertEqual(auditfacts.check_report(path), [])
        self.assertTrue(any("research" in p for p in auditfacts.check_report(path, final=True)))
        path.write_text(self.fill(auditfacts.skeleton(self.facts(), "en"), source="https://keepachangelog.com/en/1.1.0/"))
        self.assertEqual(auditfacts.check_report(path, final=True), [])

    def test_missing_report(self):
        self.assertTrue(auditfacts.check_report(self.repo / "nothing.md")[0].endswith("does not exist."))


if __name__ == "__main__":
    unittest.main()
