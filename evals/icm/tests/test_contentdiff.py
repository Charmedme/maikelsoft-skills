"""Tests of evals/icm/contentdiff.py: the mechanical content-equality gates."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import contentdiff  # noqa: E402

A = """---
name: x
description: Does X.
---

# Title

Run `python3 scripts/check.py --level 2`. Done when 0 errors.

- Keep each fact.
"""


def skill(root, text, extra=None):
    root.mkdir(parents=True)
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    for name, data in (extra or {}).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(data, encoding="utf-8")
    return root


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = pathlib.Path(self.tmp.name)
        self.a = skill(self.base / "a", A, {"scripts/check.py": "pass"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_identical_passes(self):
        b = skill(self.base / "b", A, {"scripts/check.py": "pass"})
        self.assertTrue(contentdiff.compare(self.a, b)["pass"])

    def test_changed_description_fails_gate_1(self):
        b = skill(self.base / "b", A.replace("Does X.", "Does Y."), {"scripts/check.py": "pass"})
        r = contentdiff.compare(self.a, b)
        self.assertFalse(r["1_frontmatter"]["pass"])

    def test_dropped_number_fails_units_and_literals(self):
        b = skill(self.base / "b", A.replace("--level 2", "--level 3"), {"scripts/check.py": "pass"})
        r = contentdiff.compare(self.a, b)
        self.assertFalse(r["3_literals"]["pass"])
        self.assertIn("python3 scripts/check.py --level 2", r["3_literals"]["only_in_a"])

    def test_table_form_is_matched_and_new_labels_need_a_move(self):
        text = A + "\n| Check | Pass Condition |\n|---|---|\n| Facts | Keep each fact |\n"
        b = skill(self.base / "b", text, {"scripts/check.py": "pass"})
        r = contentdiff.compare(self.a, b)
        only = [u["unit"] for u in r["2_units"]["only_in_b"]]
        self.assertEqual(only, ["Check", "Pass Condition", "Facts"])
        moves = {"b_only": {u: "label" for u in only}}
        self.assertTrue(contentdiff.compare(self.a, b, moves)["pass"])

    def test_missing_and_orphan_files_fail_gate_4(self):
        b = skill(self.base / "b", A, {"references/extra.md": "x"})
        r = contentdiff.compare(self.a, b)
        self.assertEqual(r["4_files"]["missing_or_changed"], ["scripts/check.py"])
        self.assertEqual(r["4_files"]["orphans_in_b"], ["references/extra.md"])

    def test_units_keep_code_blocks_whole_and_skip_comments(self):
        body = "<!-- BEGIN x -->\n~~~md\n# T\n\x60\x60\x60sh\nls\n\x60\x60\x60\n~~~\nOne. Two.\n"
        units = contentdiff.units(body)
        self.assertEqual(len(units), 3)
        self.assertTrue(units[0].startswith("~~~md"))

    def test_main_refuses_a_move_without_reason(self):
        b = skill(self.base / "b", A, {"scripts/check.py": "pass"})
        moves = self.base / "m.json"
        moves.write_text(json.dumps({"b_only": {"x": ""}}), encoding="utf-8")
        with self.assertRaises(SystemExit):
            contentdiff.main(["--a", str(self.a), "--b", str(b), "--moves", str(moves)])


if __name__ == "__main__":
    unittest.main()
