"""Tests of evals/icm/mde.py: no power at 0, more power for a larger effect."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import mde  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


class Mde(unittest.TestCase):
    BASE = {f"p{i}": {"mean": 0.6, "sd": 0.15} for i in range(12)}

    def test_false_positive_rate_is_near_alpha(self):
        self.assertLess(mde.power(self.BASE, 0.0, sims=300)[0], 0.07)

    def test_power_grows_with_the_effect(self):
        small = mde.power(self.BASE, 0.03, sims=200)[0]
        large = mde.power(self.BASE, 0.15, sims=200)[0]
        self.assertGreater(large, small)
        self.assertGreater(large, 0.8)


if __name__ == "__main__":
    unittest.main()
