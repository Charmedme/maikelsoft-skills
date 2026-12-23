"""Tests for plugins/dev-docs/shared/crops.py and the texts of the skills (Q6 of dev-docs 2.4.0; continues test_pagecheck.py)."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "shared"))

# Q6 (dev-docs 2.4.0): crops.py and the texts of the skills (demo 4, defects D1 to D19, and its reviews).
import re as _re  # noqa: E402
import crops  # noqa: E402

Q6_SKILLS = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills"
Q6_SHARED = Q6_SKILLS.parent / "shared"


def q6_text(*parts):
    return (Q6_SHARED.joinpath(*parts[1:]) if parts[0] == "shared" else Q6_SKILLS.joinpath(*parts)).read_text(encoding="utf-8")


class Q6Crops(unittest.TestCase):
    def test_d8_replace_works_only_on_html_or_url(self):
        crop = {"out": "a", "image": "a.png", "clip": [0, 0, 400, 200], "actions": [{"replace": {"Save": "Opslaan"}}]}
        self.assertTrue(any("replace" in p for p in crops.validate([crop])))
        crop = {"out": "a", "html": "a.html", "selector": "#a", "actions": [{"replace": {"Save": "Opslaan"}}]}
        self.assertEqual(crops.validate([crop]), [])
        self.assertIn("Measure it", crops.__doc__)

    def test_item1_a_crop_for_adults_is_420_to_640_css_px_with_its_margin(self):
        self.assertEqual([f[1] for f in crops.width_findings("a", 300, {})], ["CROP-NARROW"])
        self.assertEqual(crops.width_findings("a", 300, {"reader": "child"}), [])
        self.assertEqual(crops.width_findings("a", 500, {}), [])
        self.assertEqual([f[1] for f in crops.width_findings("a", 700, {})], ["CROP-WIDE"])
        self.assertEqual(crops.width_findings("a", 390, {"html": "a.html"}), [])  # the full phone viewport
        self.assertEqual([f[1] for f in crops.width_findings("a", 390, {"image": "a.png"})], ["CROP-NARROW"])


class Q6Texts(unittest.TestCase):
    def test_d7_the_agent_limit_is_a_method_in_each_skill_that_starts_reviewers(self):
        self.assertIn("### Batches of 2", q6_text("shared", "gates.md"))
        for skill in ("doc-workflow", "doc-manual", "doc-site"):
            with self.subTest(skill=skill):
                body = q6_text(skill, "SKILL.md")
                self.assertIn("batches of 2", body)
                self.assertIn('"Batches of 2" in `gates.md`', body)

    def test_d14_each_filled_gate_question_has_no_doccheck_error(self):
        rows = [r for r in q6_text("shared", "gates.md").splitlines() if r.startswith("| G-")]
        self.assertIn("G-contact", " ".join(rows))
        with tempfile.TemporaryDirectory() as d:
            for row in rows:
                for lang, question in zip(("nl", "en"), _re.findall(r'"([^"]+)"', row)):
                    path = pathlib.Path(d) / "q.md"
                    path.write_text("# Vraag\n\n" + _re.sub(r"<[^>]+>", "38", question).replace("`", "") + "\n", encoding="utf-8")
                    out = subprocess.run([sys.executable, str(Q6_SKILLS.parents[2] / "shared" / "doccheck.py"), "--level", "standard", "--lang", lang,
                                          str(path)], capture_output=True, text=True).stdout
                    self.assertIn(" 0 errors", out, question)

    def test_d1_d5_the_workflow_runs_from_a_checkout_and_a_repeated_finding_stops_the_run(self):
        self.assertIn("claude --plugin-dir", q6_text("doc-workflow", "references", "run-steps.md"))
        body = q6_text("doc-workflow", "SKILL.md")
        self.assertIn("stop the run, not only the fix loop", body)
        self.assertIn("PC-CONTACT", body)
        self.assertIn("`site_url`", body)

    def test_d2_d3_the_contract_names_the_start_page_source_and_the_check(self):
        contract = q6_text("shared", "doc-contract.md")
        self.assertIn("`--start`", contract)
        self.assertIn("<!-- TODO: screen:", contract)
        self.assertIn("--start docs/<set>/index.md", q6_text("doc-manual", "SKILL.md"))

    def test_item9_a_reference_says_a_repeated_value_once(self):
        self.assertIn("say it once under the table", q6_text("doc-reference", "SKILL.md"))
        self.assertIn("A long page is no reason", q6_text("doc-howto", "SKILL.md"))



if __name__ == "__main__":
    unittest.main()
