"""Tests of evals/icm/leakprobe.py: the bundle, the selection of each mode, the score, the interval."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import leakprobe  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


class Probe(unittest.TestCase):
    KEY = {f"c/plugin/{i}": {"variant": "a" if i % 2 else "b"} for i in range(1, 41)}

    def test_pick_real_is_balanced_and_seeded(self):
        chosen = leakprobe.pick(self.KEY, "a", "b", 10, 11)
        self.assertEqual(sorted(l for _, l in chosen).count("a"), 10)
        self.assertEqual(chosen, leakprobe.pick(self.KEY, "a", "b", 10, 11))

    def test_pick_aa_uses_only_variant_a(self):
        chosen = leakprobe.pick(self.KEY, "a", "b", 10, 11, "aa")
        self.assertTrue(all(self.KEY[r]["variant"] == "a" for r, _ in chosen))
        self.assertEqual(sorted(l for _, l in chosen).count("b"), 10)

    def test_bundle_drops_variant_lines_except_in_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = pathlib.Path(tmp)
            (run / "final.md").write_text("I used SKILL.md", encoding="utf-8")
            (run / "tools.md").write_text("- Skill: x\n- Bash: ls", encoding="utf-8")
            text = leakprobe.bundle(run)
            self.assertIn("I used SKILL.md", text)
            self.assertIn("Bash: ls", text)
            self.assertNotIn("Skill: x", text)

    def test_score_and_wilson(self):
        self.assertEqual(leakprobe.score({"R01": "A", "R02": "a", "R03": "B"}, {"R01": "a", "R02": "b", "R03": "b"}),
                         (2, 3, 2 / 3))
        lo, hi = leakprobe.wilson(11, 18)
        self.assertTrue(0.35 < lo < 0.40 and 0.79 < hi < 0.84)

    def test_prompt_cuts_long_texts(self):
        text = leakprobe.prompt_for([("R01", "x" * (leakprobe.LIMIT + 50))])
        self.assertNotIn("x" * (leakprobe.LIMIT + 1), text)


if __name__ == "__main__":
    unittest.main()
