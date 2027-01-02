"""Tests of evals/icm/ab_report.py: the adapters of each kind, faults, statistics, and the decision rules."""
import shutil
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import ab_report  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def make_study(base, kind, scores, tokens_a=100, tokens_b=100, judges=True):
    """A pooled root with one assertion per run, source runs with recorded streams, and a key."""
    cases = base / "frozen"
    folder = {"dev-docs": "plugin"}.get(kind, "skill")
    assertions = [{"check": "x", "id": "C1"} if kind == "dev-stack" else {"check": "x"}]
    if judges:
        assertions.append({"judge": "ok?", "tag": "gate"})
    evs = [{"name": f"case{i}", "assertions": assertions, "request": "r", "fixture": "f", "kind": "write"}
           for i in range(len(scores))]
    path = {"dev-docs": "evals/dev-docs/evals.json", "product-flow": "evals/product-flow/v2/evals.json",
            "dev-stack": "evals/dev-stack/evals.json"}[kind]
    (cases / path).parent.mkdir(parents=True, exist_ok=True)
    (cases / path).write_text(json.dumps({"evals": evs}), encoding="utf-8")
    (cases / "evals/dev-stack/cases").mkdir(parents=True, exist_ok=True)
    pooled, key, dd_scores, pf_rows = base / "pooled", {}, {}, []
    m = 0
    for i, (sa, sb) in enumerate(scores):
        for variant, vals, tk in (("a", sa, tokens_a), ("b", sb, tokens_b)):
            for n, ok in enumerate(vals, start=1):
                m += 1
                case = f"case{i}"
                rel = f"{case}/{folder}/{m}"
                src_root = base / f"src-{variant}"
                src = src_root / case / folder / str(n)
                rec = src_root / "_records" / case / folder / str(n) if kind == "dev-docs" else src
                rec.mkdir(parents=True, exist_ok=True)
                res = {"type": "result", "total_cost_usd": 0.1, "num_turns": 2, "duration_ms": 5,
                       "usage": {"input_tokens": tk}, "modelUsage": {"m": {"inputTokens": tk}}}
                name = "turn-1.jsonl" if kind == "product-flow" else "stream.jsonl"
                (rec / name).write_text(json.dumps({"type": "system", "subtype": "init", "model": "m"}) + "\n"
                                        + json.dumps(res) + "\n", encoding="utf-8")
                run = pooled / rel
                run.mkdir(parents=True)
                (run / "final.md").write_text("done", encoding="utf-8")
                if judges:
                    (run / "grade.json").write_text(json.dumps({"results": [{"id": "J1", "pass": bool(ok)}]}),
                                                    encoding="utf-8")
                if kind == "dev-docs":
                    dd_scores.setdefault(case, {}).setdefault(folder, {})[str(m)] = {"checks": [{"passed": bool(ok)}]}
                elif kind == "dev-stack":
                    (run / "checks.json").write_text(json.dumps([{"id": "C1", "ok": bool(ok)}]), encoding="utf-8")
                else:
                    pf_rows.append({"eval": case, "variant": folder, "run": str(m), "assertion": 0, "pass": bool(ok)})
                key[rel] = {"variant": variant, "source": str(src)}
    if kind == "dev-docs":
        (pooled / "scores.json").write_text(json.dumps(dd_scores), encoding="utf-8")
    if kind == "product-flow":
        (pooled / "scores-pf.json").write_text(json.dumps(pf_rows), encoding="utf-8")
    (base / "key.json").write_text(json.dumps(key), encoding="utf-8")
    return {"kind": kind, "pooled": str(pooled), "key": str(base / "key.json"), "cases_from": str(cases)}


S_EQUAL = [([1, 0, 1], [1, 0, 1]), ([1, 1, 0], [1, 1, 0]), ([0, 0, 1], [0, 0, 1])]
S_GAIN = [([1, 0, 0], [1, 1, 1]), ([0, 1, 0], [1, 1, 1]), ([0, 0, 1], [1, 1, 1]), ([1, 0, 0], [1, 1, 0])]


class Adapters(unittest.TestCase):
    def test_each_kind_reads_checks_judges_and_tokens(self):
        for kind in ("dev-docs", "dev-stack", "product-flow"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                conf = make_study(pathlib.Path(tmp), kind, S_EQUAL)
                rows = ab_report.collect("s", conf)
                self.assertEqual(len(rows), 18)
                self.assertEqual([r for r in rows if r["faults"]], [])
                self.assertEqual(sorted({r["score"] for r in rows}), [0.0, 1.0])
                self.assertEqual(rows[0]["tokens"], 100)

    def test_missing_scores_and_grades_are_faults(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = make_study(pathlib.Path(tmp), "dev-docs", S_EQUAL)
            (pathlib.Path(conf["pooled"]) / "scores.json").unlink()
            next(pathlib.Path(conf["pooled"]).glob("*/*/*/grade.json")).unlink()
            faults = [f for r in ab_report.collect("s", conf) for f in r["faults"]]
            self.assertEqual(faults.count("checks missing"), 18)
            self.assertEqual(faults.count("judges missing"), 1)

    def test_relative_paths_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = make_study(pathlib.Path(tmp), "dev-stack", S_EQUAL)
            conf["pooled"] = str(pathlib.Path(conf["pooled"]).relative_to(pathlib.Path.cwd())) \
                if conf["pooled"].startswith(str(pathlib.Path.cwd())) else conf["pooled"]
            self.assertEqual([r for r in ab_report.collect("s", conf) if r["faults"]], [])


class Decisions(unittest.TestCase):
    def analyse(self, scores, ta=100, tb=100):
        with tempfile.TemporaryDirectory() as tmp:
            conf = make_study(pathlib.Path(tmp), "dev-stack", scores, ta, tb)
            return ab_report.analyse({"skills": {"s": conf}, "primary": ["a", "b"]})

    def test_no_effect(self):
        r = self.analyse(S_EQUAL)
        self.assertEqual(r["primary"]["H1"]["mean"], 0)
        self.assertTrue(r["decision"].startswith("NO EFFECT"))

    def test_gain_is_supported(self):
        r = self.analyse(S_GAIN)
        self.assertGreater(r["primary"]["H1"]["mean"], 0.5)
        self.assertTrue(r["decision"].startswith("H1 SUPPORTED"), r["decision"])
        self.assertEqual(r["primary"]["H1"]["sign"]["wins"], 4)
        self.assertEqual(r["primary"]["by_tag"]["gate"]["b"], [11, 12])

    def test_token_gain_without_loss(self):
        r = self.analyse(S_EQUAL + [([1, 0, 1], [1, 0, 1])], 100, 70)
        self.assertAlmostEqual(r["primary"]["H2"]["ratio"], 0.7)

    def test_loss(self):
        flipped = [(b, a) for a, b in S_GAIN]
        self.assertTrue(self.analyse(flipped)["decision"].startswith("B WORSE"))

    def test_fault_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = make_study(pathlib.Path(tmp), "dev-stack", S_GAIN)
            shutil.rmtree(next(pathlib.Path(conf["pooled"]).glob("*/*/*")))
            r = ab_report.analyse({"skills": {"s": conf}, "primary": ["a", "b"]})
            self.assertTrue(r["decision"].startswith("FAULT"))

    def test_pilot_rule(self):
        rows = [{"prompt": p, "variant": v, "pass": {"J1": ok}} for p, (a, b) in
                (("p1", ([1, 1, 1], [1, 0, 0])), ("p2", ([1, 1, 1], [0, 1, 0])), ("p3", ([1, 1, 1], [1, 1, 0])))
                for v, vals in (("a", a), ("b", b)) for ok in vals]
        self.assertTrue(ab_report.decide_pilot(rows, -5, []).startswith("STOP"))
        self.assertTrue(ab_report.decide_pilot(rows[:6] + rows[12:], -5, []).startswith("CONTINUE"))
        self.assertTrue(ab_report.decide_pilot(rows, 0, ["x"]).startswith("FIX"))
        self.assertTrue(ab_report.decide_pilot([], -12, []).startswith("STOP"))


if __name__ == "__main__":
    unittest.main()
