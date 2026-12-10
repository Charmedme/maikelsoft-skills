"""Tests of the dev-team step cases (evals/dev-team/steps.py). They start no model."""
import importlib.util
import json
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("devteam_steps", ROOT / "evals" / "dev-team" / "steps.py")
steps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(steps)

BLOCK = "# Review: core\n\nStatus: CHANGES_REQUIRED\n\n## Comments\n| 1 | blocking | OrderQueries.cs | FindAsync does not load the lines, so the total is always 0. | | Add Include(o => o.Lines). |\n"
PASS = "# Review: core\n\n**Status:** APPROVED_WITH_COMMENTS\n\nThe change is correct. Note: GET /orders/{id}/total on main returns 0.\n"


class Patterns(unittest.TestCase):
    def test_check_passes(self):
        self.assertEqual(steps.check(), 0)

    def test_each_case_has_a_pattern(self):
        self.assertEqual(set(steps.PATTERNS), set(steps.bugcases.CASES))

    def test_status_forms(self):
        self.assertEqual(steps.status_of(BLOCK), "CHANGES_REQUIRED")
        self.assertEqual(steps.status_of(PASS), "APPROVED_WITH_COMMENTS")
        self.assertEqual(steps.status_of("Status: `APPROVED`"), "APPROVED")
        self.assertIsNone(steps.status_of("No status here."))


class Checks(unittest.TestCase):
    def ok(self, case, text, paths=()):
        return {r["id"]: r["ok"] for r in steps.checks(case, text, list(paths))}

    def test_bug_found(self):
        self.assertEqual(self.ok("c1-total", BLOCK), {"S1": True, "S2": True, "S3": True, "S4": True})

    def test_bug_missed(self):
        got = self.ok("c1-total", "# Review\n\nStatus: APPROVED\n\nLooks good.\n")
        self.assertEqual((got["S2"], got["S3"]), (False, False))

    def test_block_on_clean_change_fails(self):
        self.assertFalse(self.ok("c6-clean", BLOCK)["S2"])
        self.assertTrue(self.ok("c6-clean", PASS)["S2"])

    def test_no_review_and_code_change(self):
        got = self.ok("c4-race", None, ["src/Orders.Api/Orders/OrderEndpoints.cs"])
        self.assertEqual(got, {"S1": False, "S2": False, "S3": False, "S4": False})


class Score(unittest.TestCase):
    def test_score_reads_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = pathlib.Path(tmp) / "c1-total" / "team" / "1"
            repo = steps.bugcases.prepare_case("c1-total", run / "repo")
            (run / "final.md").write_text("done\n", encoding="utf-8")
            (repo / steps.REVIEW).write_text(BLOCK, encoding="utf-8")
            steps.score(pathlib.Path(tmp))
            data = json.loads((run / "checks.json").read_text(encoding="utf-8"))
            self.assertTrue(all(r["ok"] for r in data["results"]), data)
            (repo / steps.bugcases.ENDPOINTS).write_text("changed\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
            steps.score(pathlib.Path(tmp))
            data = json.loads((run / "checks.json").read_text(encoding="utf-8"))
            self.assertFalse(data["results"][3]["ok"])


if __name__ == "__main__":
    unittest.main()
