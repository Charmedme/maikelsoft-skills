"""Tests of evals/icm/launch.py (runner loading, run folder) and evals/icm/pfgrade.py (prompt)."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import launch  # noqa: E402
import pfgrade  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"

ROOT = pathlib.Path(__file__).resolve().parents[3]


class Launch(unittest.TestCase):
    def test_run_folders(self):
        self.assertEqual(launch.run_folder("/r", "dev-docs", "c", 2), pathlib.Path("/r/c/plugin/2"))
        self.assertEqual(launch.run_folder("/r", "product-flow", "c", 1), pathlib.Path("/r/c/skill/1"))

    def test_load_each_runner_of_the_repository(self):
        for kind in ("dev-docs", "dev-stack", "product-flow"):
            mod = launch.load_runner(ROOT, kind)
            self.assertTrue(callable(mod.start), kind)
            self.assertEqual(pathlib.Path(mod.__file__).resolve(), (ROOT / launch.RUNNER[kind]).resolve())


class PfGrade(unittest.TestCase):
    def test_prompt_names_the_judges_in_order(self):
        ev = {"request": "Refine  it.", "assertions": [{"check": "spec_ok"}, {"judge": "Asked first."},
                                                       {"judge": "One message."}]}
        text = pfgrade.prompt_for(ev, "/g/G001")
        self.assertIn("- J1: Asked first.", text)
        self.assertIn("- J2: One message.", text)
        self.assertIn("/g/G001/transcript.md", text)


if __name__ == "__main__":
    unittest.main()
