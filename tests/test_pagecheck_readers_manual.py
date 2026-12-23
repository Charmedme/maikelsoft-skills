"""Tests for the contracts of doc-manual for the site of doc-site (Q4, demo 3; continues test_pagecheck_readers.py)."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import Fixture  # noqa: E402

# ---------- Q4 (demo 3): the contracts of doc-manual for the site of doc-site ----------
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

import crops  # noqa: E402
from test_pagecheck import page  # noqa: E402

SHARED = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "shared"
MANUAL = SHARED.parent / "skills" / "doc-manual"


class ImageRulesText(unittest.TestCase):
    def test_d1_image_rules_give_the_crops_py_spec(self):
        text = (MANUAL / "references" / "image-rules.md").read_text(encoding="utf-8")
        self.assertFalse("crops.mjs" in text or "`pad`" in text, "image-rules.md gives the old Node script")
        for key in ("crops.py", "`padding`", "-2x.png", "`theme`", "`replace`", "`viewport`"):
            self.assertIn(key, text)
        for key in re.findall(r"`(padding|viewport|scale|theme|actions|selector|clip|html|image|url|out|lang)`", text):
            self.assertIn(f'"{key}"', crops.__doc__)


class Gates(unittest.TestCase):
    def test_d2_each_filled_gate_question_passes_doccheck(self):
        text = (SHARED / "gates.md").read_text(encoding="utf-8")
        rows = [r for r in text.splitlines() if r.startswith("| G-")]
        self.assertEqual(len(rows), 6)  # Q6: G-contact
        with tempfile.TemporaryDirectory() as d:
            for row in rows:
                for question in re.findall(r'"([^"]+)"', row):
                    filled = re.sub(r"<[^>]+>", "38", question).replace("`", "")  # as copied into approvals.md
                    path = pathlib.Path(d) / "q.md"
                    path.write_text(f"# Vraag\n\n{filled}\n", encoding="utf-8")
                    out = subprocess.run([sys.executable, str(SHARED / "doccheck.py"), "--level", "standard", str(path)],
                                         capture_output=True, text=True).stdout
                    self.assertNotIn("B1-LEN", out, filled)


class ManualPages(Fixture):
    def test_d7_a_link_is_the_relative_path_of_the_md_file(self):
        rel = "kanban/een-item-maken.md"
        self.edit(rel, "## Zie ook\n", "## Zie ook\n\n- [Rebase](../git/rebase/)\n")
        self.assertIn("PC-LINK-FORM", self.rules(paths=[rel]))
        self.edit(rel, "[Rebase](../git/rebase/)", "[Rebase](../git/rebase.md)")
        self.assertNotIn("PC-LINK-FORM", self.rules(paths=[rel]))

    def test_d8_a_bold_label_without_a_row_is_a_warning(self):
        rel = "kanban/een-item-maken.md"
        self.edit(rel, "## Zie ook\n", "Kies **Weekbalans**.\n\n## Zie ook\n")
        found = self.run_check(paths=[rel])[1]
        self.assertIn(("PC-LABEL-NEW", "warning"), {(f[3], f[2]) for f in found})

    def test_d10_a_title_has_60_characters_at_most(self):
        rel = "kanban/een-item-maken.md"
        self.edit(rel, "title: Een item maken", "title: Een item maken " + "en nog wat " * 5)
        self.assertIn("PC-TITLE-CODE", self.rules(paths=[rel]))

    def test_d12_no_example_domain_in_the_text_of_an_end_user_page(self):
        rel = "kanban/een-item-maken.md"
        self.edit(rel, "## Zie ook\n", "Typ partner@example.com.\n\n## Zie ook\n")
        self.assertIn("PC-EXAMPLE", self.rules(paths=[rel]))
        self.edit(rel, "Typ partner@example.com.", "Typ `partner@example.com`.")
        self.assertNotIn("PC-EXAMPLE", self.rules(paths=[rel]))

    def test_d15_a_draft_passes_the_pre_run_without_last_validated(self):
        rel = "kanban/een-item-maken.md"
        self.edit(rel, "last_validated: 2026-12-01\n", "")
        self.assertNotIn("PC-FM", self.rules("--release", "--pre", paths=[rel]))
        self.assertIn("PC-FM", self.rules("--release", paths=[rel]))

    def test_visual_an_image_shows_once_on_a_page(self):
        rel = "kanban/een-item-maken.md"
        shot = "![Het bord](../img/bord.svg)\n\n"
        self.edit(rel, "## Zie ook\n", shot + shot + "## Zie ook\n")
        self.assertIn("PC-IMG", self.rules(paths=[rel]))


class ChildCaption(Fixture):
    def test_d13_a_design_image_on_a_child_page_has_the_child_caption(self):
        images = (self.meta / "images.md").read_text(encoding="utf-8")
        self.write_meta("images.md", images.replace(
            "| img/rebase.svg", "| img/dag-2x.png | mockup | none | Je lijst | no | dag.html | 1 | pass |\n| img/rebase.svg"))
        body = "## Stappen\n\n1. Kies **Opslaan**.\n\n   ![Je lijst](../img/dag-2x.png \"{}\")\n\nJe ziet een vinkje.\n"
        for caption, fires in (("Ontwerp", True), ("Zo ziet het er ongeveer uit", False)):
            with self.subTest(caption=caption):
                self.write(self.content / "kinderen/dag.md", page("Je dag zien", "how-to", body.format(caption), reader="child"))
                found = {f[4] for f in self.run_check(paths=["kinderen/dag.md"])[1] if f[3] == "PC-IMG"}
                self.assertEqual(any("design image" in m for m in found), fires)

if __name__ == "__main__":
    unittest.main()
