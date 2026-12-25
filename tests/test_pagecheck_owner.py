"""Tests for the owner input of 2026-12-24 on pagecheck.py: PC-FM per key, --max-per-rule, the glossary form and size
(PC-GLOSS-FORM, PC-GLOSS-SIZE), the tools of a tutorial (PC-TOOL), a claim without a fact marker (PC-FACT), the fixed
lines of a template (PC-REPEAT), a blocked item that is no blocked reader (PC-COVER-BLOCK), and the language of doccheck.
Run: python3 -m unittest tests.test_pagecheck_owner
"""
import contextlib
import io
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_pagecheck_foreign as base  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared"))
import doccheck  # noqa: E402

fm, table = base.fm, base.table


class Output(base.Foreign):
    def test_a_key_missing_on_many_pages_is_one_finding(self):
        self.with_meta()
        for i in range(5):
            self.write(f"p{i}.md", fm(description=None) + "Tekst.\n")
        found = [f[4] for f in self.run_check()[1] if f[3] == "PC-FM" and "description" in f[4]]
        self.assertEqual(len(found), 1, found)
        self.assertIn("on 5 pages", found[0])

    def test_max_per_rule_caps_the_lines_of_a_rule(self):
        for i in range(5):
            self.write(f"p{i}.md", base.ReadOnlyReview.FOREIGN)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            base.pagecheck.main(["--profile", "end-user", "--no-meta", "--content", str(self.content), "--max-per-rule", "1"])
        base.pagecheck.foreign.MAX_PER_RULE = 0
        lines = out.getvalue().splitlines()
        self.assertEqual(len([x for x in lines if " ERROR PC-FM " in x]), 1)
        self.assertTrue(any(x.startswith("PC-FM: ") and "more finding" in x for x in lines), lines)


class Glossary(base.Foreign):
    def test_a_glossary_entry_is_a_heading(self):
        self.with_meta()
        self.write("g.md", fm(type="glossary", title="Begrippen") + "| Term | Betekenis |\n|---|---|\n| Klus | Een taak. |\n")
        self.assertEqual(len(self.messages("PC-GLOSS-FORM")), 1)
        self.write("g.md", fm(type="glossary", title="Begrippen") + "### Klus\n\nEen taak.\n")
        self.assertEqual(self.messages("PC-GLOSS-FORM"), [])

    def test_a_long_glossary_is_split(self):
        self.with_meta()
        body = "".join(f"### Term {i}\n\nUitleg {i}.\n\n" for i in range(110))
        self.write("g.md", fm(type="glossary", title="Begrippen") + body)
        found = [f for f in self.run_check()[1] if f[3] == "PC-GLOSS-SIZE"]
        self.assertEqual([f[2] for f in found], ["warning"])
        self.assertIn("split it by letter", found[0][4])


class Tools(base.Foreign):
    TUT = fm(type="tutorial", title="Je eerste item") + "## Wat je leert\n\n- Een item maken\n\n"

    def test_a_tutorial_explains_its_tool_and_gives_the_install_command(self):
        self.with_meta()
        self.write("t.md", self.TUT + "## Voorbereiding\n\nJe hebt de plugin nodig.\n\n```sh\nclaude --version\n```\n")
        found = self.messages("PC-TOOL")
        self.assertTrue(any("'claude'" in m for m in found), found)
        self.assertTrue(any("'plugin'" in m for m in found), found)
        self.assertTrue(any("install command" in m for m in found), found)
        good = self.TUT + "## Voorbereiding\n\nClaude Code is een programma voor de terminal. Een plugin is een uitbreiding " \
            "van Claude Code. Een terminal is het venster waarin je opdrachten typt.\n\n```sh\nclaude plugin install planbord\n```\n"
        self.write("t.md", good)
        self.assertEqual(self.messages("PC-TOOL"), [])


class Facts(base.Foreign):
    def test_a_claim_about_another_product_needs_a_marker(self):
        self.with_meta()
        self.write("a.md", fm() + "GitHub bewaart een branch 90 dagen.\n")
        self.assertEqual(len(self.messages("PC-FACT")), 1)
        marker = lambda: [m for m in self.messages("PC-FACT") if "no fact marker" in m]  # noqa: E731
        self.write("a.md", fm() + "GitHub bewaart een branch 90 dagen. <!-- fact:F1 -->\n")
        self.assertEqual(marker(), [])
        self.write("a.md", fm() + "1. Open GitHub.\n2. Kies **Planbord 4**.\n3. Het team heeft maximaal 5 leden. GitHub toont ze.\n")
        self.assertEqual(marker(), [])


class Template(base.Foreign):
    def test_a_fixed_line_of_role_pages_is_no_filler(self):
        self.with_meta()
        line = "Deze rol werkt met het bord van het team en volgt de regels van het werkproces."
        for i in range(5):
            self.write(f"rollen/r{i}.md", fm(type="reference", title=f"Rol {i}") + f"## Wat de rol doet\n\n{line}\n\nRol {i} doet iets eigens.\n")
        self.assertEqual(self.messages("PC-REPEAT"), [])
        for i in range(5):
            self.write(f"rollen/r{i}.md", fm(type="reference", title=f"Rol {i}") + f"## Deel {i}\n\nRol {i} eerst.\n\n{line}\n")
        self.assertEqual(len(self.messages("PC-REPEAT")), 1)


class Cover(base.Foreign):
    def test_a_blocked_card_is_no_blocked_reader(self):
        self.with_meta(pages=[("a.md", "how-to")], coverage=[("Kaart in de kolom Geblokkeerd", "board", "", ""),
                                                              ("Abonnement verlopen", "billing", "", "")])
        self.write("a.md", fm() + "Tekst.\n")
        found = self.messages("PC-COVER-BLOCK", "--plan")
        self.assertEqual(len(found), 1, found)
        self.assertIn("Abonnement verlopen", found[0])


class DoccheckLanguage(unittest.TestCase):
    def test_the_given_language_wins(self):
        _, metrics = doccheck.check("| a | b |\n\nThe page shows the board of the team.\n", "x.md", "nl", "standard")
        self.assertEqual(metrics["language"], "nl")


if __name__ == "__main__":
    unittest.main()
