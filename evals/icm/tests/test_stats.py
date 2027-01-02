"""Tests of evals/icm/stats.py against known values."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import stats  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


class Stats(unittest.TestCase):
    def test_t_quantile(self):
        self.assertAlmostEqual(stats.t_quantile(0.975, 14), 2.1448, places=3)
        self.assertAlmostEqual(stats.t_quantile(0.975, 2), 4.3027, places=3)

    def test_paired_t(self):
        r = stats.paired_t([0.1, 0.2, -0.05, 0.15, 0.0])
        self.assertAlmostEqual(r["mean"], 0.08)
        self.assertAlmostEqual(r["p"], 0.1596, places=3)
        self.assertLess(r["ci"][0], 0)
        self.assertEqual(stats.paired_t([0.1])["p"], None)

    def test_sign_test(self):
        self.assertEqual(stats.sign_test([1, 1, 1, 1, 1, 0, -1]), {"wins": 5, "ties": 1, "losses": 1, "p": 0.21875})

    def test_wilcoxon_exact(self):
        self.assertAlmostEqual(stats.wilcoxon([1, 2, 3, 4, 5])["p"], 0.0625)
        self.assertEqual(stats.wilcoxon([0, 0])["p"], 1.0)
        self.assertGreater(stats.wilcoxon([0.5, -0.2, 0.3, 0.1, -0.4, 0.6])["p"], 0.3)

    def test_holm(self):
        self.assertEqual(stats.holm({"H1": 0.01, "H2": 0.04}), {"H1": (0.02, True), "H2": (0.04, True)})
        self.assertFalse(stats.holm({"H1": 0.03, "H2": 0.04})["H1"][1])

    def test_fisher_and_pass_k_and_classes(self):
        self.assertAlmostEqual(stats.fisher_one_sided(3, 3, 1, 3), 0.2)
        self.assertEqual(stats.pass_k([1.0, 1.0]), 1)
        self.assertEqual(stats.pass_k([1.0, 0.8]), 0)
        self.assertEqual(stats.divergence(3, 1, 3, 3), "worse")
        self.assertEqual(stats.divergence(3, 3, 3, 3), "no-effect")
        self.assertEqual(stats.divergence(1, 3, 3, 3), "skill-win")

    def test_bootstrap_is_seeded(self):
        cell = {"p1": {"a": [0.5, 0.6], "b": [0.7, 0.8]}, "p2": {"a": [0.4, 0.5], "b": [0.4, 0.6]}}
        f = lambda c: sum(sum(v["b"]) - sum(v["a"]) for v in c.values())
        self.assertEqual(stats.bootstrap(cell, f, 200), stats.bootstrap(cell, f, 200))


if __name__ == "__main__":
    unittest.main()
