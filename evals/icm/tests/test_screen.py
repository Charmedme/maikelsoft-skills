"""Tests of evals/icm/screen.py: the selection rule."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import screen  # noqa: E402


class Select(unittest.TestCase):
    def test_band_order_and_limit(self):
        means = {"s": {"a": {"mean": 1.0}, "b": {"mean": 0.5}, "c": {"mean": 0.3}, "d": {"mean": 0.9}, "e": {"mean": 0.2}}}
        cands = {"s": [{"name": n, "order": i} for i, n in enumerate(["d", "a", "c", "b", "e"], start=1)]}
        self.assertEqual(screen.select(means, cands, keep=2), {"s": ["d", "c"]})
        self.assertEqual(screen.select(means, cands), {"s": ["d", "c", "b"]})


if __name__ == "__main__":
    unittest.main()
