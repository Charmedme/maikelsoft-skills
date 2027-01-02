"""Tests of evals/icm/postrun.py: each claude step goes through capped.py with the pinned claude."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import postrun  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[3]


class Commands(unittest.TestCase):
    def test_full_plan(self):
        study = json.loads((ROOT / "docs/work/icm/full/study-full.json").read_text(encoding="utf-8"))
        plan = json.loads((ROOT / "docs/work/icm/full/plan-full.json").read_text(encoding="utf-8"))
        cmds = postrun.commands(study, plan, "all")
        claude_steps = [c for c in cmds if any(x.endswith(("grade.py", "pfgrade.py", "run.py", "leakprobe.py")) for x in c)]
        self.assertEqual(len(claude_steps), 3 + 9)
        for c in claude_steps:
            self.assertIn("--claude-bin", c)
            self.assertEqual(c[c.index("--claude-version") + 1], "2.1.353")
        dd = next(c for c in cmds if any(x.endswith("dev-docs/run.py") for x in c))
        self.assertEqual(dd[dd.index("--runs-per-variant") + 1], "24")


if __name__ == "__main__":
    unittest.main()
