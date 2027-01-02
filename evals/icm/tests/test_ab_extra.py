"""Tests of the extra analyses of evals/icm/ab_report.py: low baseline and flagged assertions."""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_ab_report as base  # noqa: E402

ab_report = base.ab_report


class Extra(unittest.TestCase):
    def test_low_baseline_and_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = base.make_study(pathlib.Path(tmp), "dev-stack", base.S_GAIN)
            study = {"skills": {"s": conf}, "primary": ["a", "b"], "low_baseline": ["s/case0", "s/case1"],
                     "flagged": {"s/case0": ["J1"], "s/case1": ["J1"], "s/case2": ["J1"], "s/case3": ["J1"]}}
            r = ab_report.analyse(study)
            self.assertEqual(r["extra"]["d_low_baseline"]["n"], 2)
            self.assertEqual(r["extra"]["d_other"]["n"], 2)
            self.assertAlmostEqual(r["extra"]["without_flagged"]["mean"], r["primary"]["H1"]["mean"])


if __name__ == "__main__":
    unittest.main()
