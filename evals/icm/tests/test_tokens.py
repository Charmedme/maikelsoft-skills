"""Tests of evals/icm/tokens.py on synthetic streams and on real recorded streams of each runner layout.

The fixtures are recorded streams with the "user" events (tool results) removed:
- pf-refine: a product-flow v2 refine run, 4 resumed turns (measure-2026-11-27).
- dev-stack-run: an aspnetcore run (ds3-new) plus a failed attempt without a result (security-2026-11-27).
- dd-two-models: a dev-docs-layout record with a hidden Haiku call (WebFetch) in modelUsage.
- dd-conversation: 2 resumed turns of a dev-build conversation run (beh-140-main).
"""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import tokens  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def result(usage, cost, model_usage, turns=1):
    return {"type": "result", "usage": usage, "total_cost_usd": cost, "num_turns": turns, "duration_ms": 10,
            "modelUsage": model_usage}


def u(i, cc, cr, o):
    return {"input_tokens": i, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr, "output_tokens": o}


def mu(i, cc, cr, o):
    return {"inputTokens": i, "cacheCreationInputTokens": cc, "cacheReadInputTokens": cr, "outputTokens": o}


def write_stream(path, events):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e) for e in events) + "\nnot json\n", encoding="utf-8")


INIT = {"type": "system", "subtype": "init", "model": "m"}


class Synthetic(unittest.TestCase):
    def test_single_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = pathlib.Path(tmp)
            read = {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/SKILL.md"}},
                {"type": "tool_use", "name": "Skill", "input": {"skill": "dev-docs:doc-howto"}}]}}
            write_stream(rec / "stream.jsonl", [INIT, read, result(u(1, 10, 100, 5), 0.5, {"m": mu(1, 10, 100, 5)})])
            t = tokens.totals(rec)
            self.assertEqual(t["tokens"]["total"], 116)
            self.assertEqual(t["cost_usd"], 0.5)
            self.assertEqual(t["reads"], ["/x/SKILL.md"])
            self.assertEqual(t["skills"], ["dev-docs:doc-howto"])
            self.assertTrue(t["consistent"])

    def test_resumed_turns_sum_usage_and_take_the_last_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = pathlib.Path(tmp)
            write_stream(rec / "turn-1/stream.jsonl", [INIT, result(u(1, 10, 100, 5), 0.2, {"m": mu(1, 10, 100, 5)})])
            write_stream(rec / "turn-2/stream.jsonl", [INIT, result(u(2, 20, 200, 6), 0.5, {"m": mu(3, 30, 300, 11)})])
            t = tokens.totals(rec)
            self.assertEqual((t["streams"], t["tokens"]["input_tokens"], t["cost_usd"]), (2, 3, 0.5))
            self.assertTrue(t["consistent"])

    def test_other_model_is_not_a_fault_but_a_main_model_difference_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = pathlib.Path(tmp)
            write_stream(rec / "stream.jsonl", [INIT, result(u(1, 1, 1, 1), 0.1, {"m": mu(1, 1, 1, 1), "h": mu(9, 0, 0, 9)})])
            t = tokens.totals(rec)
            self.assertTrue(t["consistent"])
            self.assertEqual(t["other_models"], {"h": 18})
            write_stream(rec / "stream.jsonl", [INIT, result(u(1, 1, 1, 1), 0.1, {"m": mu(5, 1, 1, 1)})])
            self.assertFalse(tokens.totals(rec)["consistent"])

    def test_records_skip_human_and_attempt_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs = pathlib.Path(tmp)
            for rel in ("_records/c/plugin/1", "_records/c/plugin/1/attempt-1", "_records/c/plugin/2/turn-1",
                        "_records/c/plugin/2/human-1"):
                write_stream(runs / rel / "stream.jsonl", [])
            names = sorted(str(p.relative_to(runs)) for p in tokens.records(runs))
            self.assertEqual(names, ["_records/c/plugin/1", "_records/c/plugin/2"])


class Recorded(unittest.TestCase):
    def test_product_flow_layout(self):
        t = tokens.totals(FIX / "pf-refine", "product-flow")
        self.assertEqual(t["streams"], 4)
        self.assertTrue(t["consistent"])
        self.assertAlmostEqual(t["cost_usd"], 0.134164, places=5)  # meta.json of the runner says 0.459
        self.assertEqual(t["tokens"]["total"], 288947)

    def test_dev_stack_layout_with_a_failed_attempt(self):
        t = tokens.totals(FIX / "dev-stack-run", "dev-stack")
        self.assertEqual((t["streams"], t["attempts"]), (1, 1))
        self.assertTrue(t["consistent"])
        self.assertAlmostEqual(t["cost_usd"], 0.432554, places=5)
        self.assertEqual(tokens.streams(FIX / "pf-refine", "dev-stack"), [])

    def test_hidden_haiku_call_is_consistent(self):
        t = tokens.totals(FIX / "dd-two-models")
        self.assertTrue(t["consistent"])
        self.assertIn("claude-haiku-5-5", t["other_models"])

    def test_resumed_conversation(self):
        t = tokens.totals(FIX / "dd-conversation")
        self.assertEqual(t["streams"], 2)
        self.assertTrue(t["consistent"])
        self.assertAlmostEqual(t["cost_usd"], 0.0928508, places=5)


if __name__ == "__main__":
    unittest.main()
