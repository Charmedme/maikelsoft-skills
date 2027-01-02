"""Tests of evals/icm/pool.py: the neutral pooled root, the dropped records, the term scan, and clean."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import pool  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def run(root, case, folder, n, text):
    f = root / case / folder / str(n)
    f.mkdir(parents=True)
    (f / "final.md").write_text(text.replace("RUN", str(f)), encoding="utf-8")
    (f / "grade.json").write_text("{}", encoding="utf-8")
    (f / "turn-1.jsonl").write_text("{}", encoding="utf-8")
    (f / "home").mkdir()
    return f


class Pool(unittest.TestCase):
    def test_pool_hides_roots_drops_records_and_keeps_a_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            r1, r2 = base / "x1", base / "x2"
            for n in (1, 2):
                run(r1, "c1", "skill", n, "saved RUN/out.md; skill /frozen/k3/plugins")
                run(r2, "c1", "skill", n, "saved RUN/out.md; skill /frozen/q7/plugins. Audit table done.")
            out = base / "pooled"
            key = pool.pool({"a": r1, "b": r2}, out, seed=3,
                            neutral=[("/frozen/k3", "/opt/skills"), ("/frozen/q7", "/opt/skills")])
            self.assertEqual(sorted(v["variant"] for v in key.values()), ["a", "a", "b", "b"])
            self.assertEqual(pool.leaks(out, [str(r1), str(r2), "/frozen/k3", "/frozen/q7"]), [])
            one = out / "c1/skill/1"
            self.assertIn(str(one), (one / "final.md").read_text(encoding="utf-8"))
            for gone in ("grade.json", "turn-1.jsonl", "home"):
                self.assertFalse((one / gone).exists())
            t = pool.terms(out, key)
            self.assertEqual((t["a"]["with_terms"], t["b"]["with_terms"]), (0, 2))
            self.assertEqual(pool.clean(out), 2)
            self.assertEqual(pool.terms(out, key)["b"]["with_terms"], 0)

    def test_plan_is_seeded(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for n in range(1, 4):
                run(base / "a", "c", "plugin", n, "x")
                run(base / "b", "c", "plugin", n, "x")
            roots = {"a": base / "a", "b": base / "b"}
            self.assertEqual(pool.plan(roots, 5), pool.plan(roots, 5))


if __name__ == "__main__":
    unittest.main()
