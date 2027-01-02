"""Tests of evals/icm/capped.py: spend of sessions, seeded units, batches, and the cap monitor."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import capped  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def stream(path, session, costs):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"type": "system", "subtype": "init", "session_id": session})]
    lines += [json.dumps({"type": "result", "session_id": session, "total_cost_usd": c}) for c in costs]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class Spend(unittest.TestCase):
    def test_resumed_session_counts_once_and_attempts_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            area = pathlib.Path(tmp)
            stream(area / "r/c/skill/1/turn-1.jsonl", "s1", [0.1])
            stream(area / "r/c/skill/1/turn-2.jsonl", "s1", [0.3])
            stream(area / "r/_records/c/plugin/1/stream.jsonl", "s2", [0.2])
            (area / "r/_records/c/plugin/1/attempt-1").mkdir(parents=True)
            (area / "r/_records/c/plugin/1/attempt-1/stream.jsonl").write_text("{}\n", encoding="utf-8")
            (area / "g/G001").mkdir(parents=True)
            (area / "g/G001/grader.json").write_text(json.dumps([{"type": "result", "session_id": "s3",
                                                                   "total_cost_usd": 0.05}]), encoding="utf-8")
            s = capped.spent(area)
            self.assertAlmostEqual(s["usd"], 0.3 + 0.2 + 0.05 + capped.ATTEMPT_RESERVE)
            self.assertEqual(s["sessions"], 3)

    def test_recorded_product_flow_run(self):
        self.assertAlmostEqual(capped.spent(FIX / "pf-refine")["usd"], 0.1342, places=3)


class Order(unittest.TestCase):
    JOBS = [{"eval": e, "n": n, "variant": v} for e in ("x", "y") for n in (1, 2) for v in ("a", "b")]

    def test_units_keep_variants_of_a_case_and_run_together(self):
        u = capped.units(self.JOBS, 5)
        self.assertEqual(len(u), 4)
        for unit in u:
            self.assertEqual(len({(j["eval"], j["n"]) for j in unit}), 1)
            self.assertEqual(sorted(j["variant"] for j in unit), ["a", "b"])
        self.assertEqual(u, capped.units(self.JOBS, 5))

    def test_batches_do_not_split_a_unit(self):
        b = capped.batches(capped.units(self.JOBS, 5), 3)
        self.assertEqual([sum(len(u) for u in x) for x in b], [2, 2, 2, 2])


class Monitor(unittest.TestCase):
    def test_stop_at_90_and_kill_at_100(self):
        with tempfile.TemporaryDirectory() as tmp:
            area = pathlib.Path(tmp) / "area"
            stream(area / "s.jsonl", "s", [9.2])
            (area / "s.jsonl").rename(area / "stream.jsonl")
            m = capped.Monitor(area, 10.0, {})
            m.check()
            self.assertTrue(m.stop_new.is_set())
            self.assertFalse(m.killed.is_set())
            m2 = capped.Monitor(area, 10.0, {1: None, 2: None})
            m2.check()  # 9.2 plus 2 running runs at the reserve: above the cap
            self.assertTrue(m2.killed.is_set())


class UsageLimit(unittest.TestCase):
    def test_limit_text_and_exit(self):
        self.assertTrue(capped.limit_hit(75, ""))
        self.assertTrue(capped.limit_hit(1, "You've hit your 5-hour limit · resets 2:10am"))
        self.assertFalse(capped.limit_hit(0, "ok $0.12"))

    def test_limit_stops_the_whole_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            area = pathlib.Path(tmp) / "area"
            jobs = [{"kind": "dev-docs", "root": tmp, "runs": tmp + "/runs", "eval": e, "n": 1, "variant": "a"}
                    for e in ("limit", "slow1", "slow2", "slow3")]
            plan = {"area": str(area), "cap_usd": 100, "parallel": 2, "batch": 2, "seed": 1, "jobs": jobs}
            old = capped.launch_cmd
            capped.launch_cmd = lambda job, p: [sys.executable, "-c", (
                "print('STOP x: usage limit of the account'); raise SystemExit(75)" if job["eval"] == "limit"
                else "import time; time.sleep(60)")]
            try:
                status = capped.run_plan(plan)
            finally:
                capped.launch_cmd = old
            log = (area / "capped.log").read_text(encoding="utf-8")
            self.assertEqual(status, 5)
            self.assertNotIn("batch 2/", log)
            self.assertIn("usage limit of the account: fault", log)


if __name__ == "__main__":
    unittest.main()
