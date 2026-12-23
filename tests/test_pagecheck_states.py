"""Tests for the run 3 rules of plugins/dev-docs/shared/pagecheck_states.py.

Run: python3 -m unittest tests.test_pagecheck_states. Each rule fires on its match example and not on its
no-match example: no promise of later content (PC-PROMISE), a first sentence about the task (PC-META), an undo
route on a task page (PC-UNDO), one block for each cause on a problem page (PC-CAUSE), and a page for each state
that stops the reader (PC-COVER-BLOCK).
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import TASK_TEST, Fixture  # noqa: E402
import test_pagecheck_readers as readers  # noqa: E402  (a module: its test class is not collected twice)

HOWTO = "kanban/een-item-maken.md"
FIX = "problemen/niet-inloggen.md"
UNDO = "Per ongeluk gemaakt? Verwijder het item dan weer.\n"
CAUSES = ("Je ziet een fout bij het inloggen.\n\n## Je wachtwoord is oud\n1. Kies **Wachtwoord vergeten**.\n"
          "2. Typ je e-mailadres.\n\n## Je account is nieuw\n1. Open de mail met de uitnodiging.\n\n"
          "## Lukt het nog niet?\nMail naar de helpdesk.\n")


class StatesRun3(Fixture):
    check = readers.Readers.check

    def test_no_promise_of_later_content(self):
        self.check("PC-PROMISE", HOWTO, "Het item staat in de kolom Backlog.",
                   "Het item staat in de kolom Backlog. Een schermbeeld volgt later.", None)
        self.check("PC-PROMISE", HOWTO, "Het item staat in de kolom Backlog.",
                   "Het item staat in de kolom Backlog. Het mailadres komt later.",
                   "Het item staat in de kolom Backlog. Vraag hulp aan de persoon die je uitnodigde.")

    def test_first_sentence_is_about_the_task(self):
        self.check("PC-META", "naslag/rollen.md", "Deze lijst geeft elke rol", "Deze pagina geeft elke rol", None)

    def test_task_page_has_an_undo_route(self):
        self.check("PC-UNDO", HOWTO, UNDO, "", "## Terugdraaien\nVerwijder het item dan weer.\n")
        self.check("PC-UNDO", HOWTO, UNDO, "", None)  # the line itself is the route
        self.edit(HOWTO, UNDO, "")
        self.assertIn("PC-UNDO", self.rules(paths=[HOWTO]))
        self.edit(HOWTO, "status: draft", "status: draft\nundo: none")
        self.assertNotIn("PC-UNDO", self.rules(paths=[HOWTO]))

    def test_problem_page_in_cause_blocks(self):
        self.write(self.content / FIX, readers.FIX_NL)
        self.assertNotIn("PC-CAUSE", self.rules(paths=[FIX]))  # the old form still passes
        text = readers.FIX_NL.split("Je ziet een fout bij het inloggen.")[0] + CAUSES
        self.write(self.content / FIX, text)
        found = self.rules(paths=[FIX])
        self.assertNotIn("PC-CAUSE", found)
        self.assertNotIn("PC-PARTS", found)
        self.check("PC-CAUSE", FIX, "1. Open de mail met de uitnodiging.\n", "Open de mail met de uitnodiging.\n", None)

    def test_old_form_with_the_same_headings_twice(self):
        double = readers.FIX_NL.replace("## Oorzaak\n", "## Oorzaak\n### Oud wachtwoord\n").replace(
            "## Oplossing\n", "## Oplossing\n### Oud wachtwoord\n")
        self.write(self.content / FIX, double)
        self.assertIn("PC-CAUSE", self.rules(paths=[FIX]))

    def test_descriptions_do_not_share_a_template(self):
        import pagecheck_states as states  # noqa: PLC0415
        import types  # noqa: PLC0415
        page = lambda d: types.SimpleNamespace(name="x.md", lang="nl", fm={"description": d})  # noqa: E731
        same = [page(f"Een klus {i} maken met een datum en een kind. Zo zie je wie wat doet.") for i in range(4)]
        own = [page(f"Een klus {i} maken met een datum en een kind {i}. Klaar.") for i in range(3)]
        self.assertEqual({f[3] for f in states.set_rules(same, None)}, {"PC-DESC-SAME"})
        self.assertEqual(states.set_rules(own, None), [])

    def test_title_length(self):
        self.check("PC-TITLE-LEN", HOWTO, "title: Een item maken", "title: " + "Een item maken op het bord " * 3, None)

    def test_source_text_on_a_translated_page(self):
        rel = "en/kanban/een-item-maken.md"
        self.check("PC-TRANS-FOREIGN", rel, "The item is in the column Backlog.",
                   "Het item staat in de kolom Backlog en je ziet het op het bord.",
                   "The item is in the column Backlog, and you see it on the board.")

    def test_each_language_of_the_start_source_is_checked(self):  # D9 of run 2
        start = self.content.parent / "start-src"
        (start / "en").mkdir(parents=True)
        head = "---\ntitle: Start\ndescription: x\ntype: start\nowner: Team Docs\naudience: end-user\nstatus: draft\n---\n\n"
        (start / "index.md").write_text(head + "Het bord.\n", encoding="utf-8")
        (start / "en" / "index.md").write_text(head + "This page shows the board.\n", encoding="utf-8")
        found = self.run_check("--start", str(start / "index.md"))[1]
        self.assertTrue(any(f[3] == "PC-META" and f[0].endswith("en/index.md") for f in found))

    def test_language_columns_of_the_meta_tables(self):  # D1 and D2 of the demo of run 3
        self.write_meta("task-test.md", TASK_TEST.replace("| word | synonyms |\n|---|---|", "| word | synonyms | lang |\n|---|---|---|")
                        + "| chore | task | en |\n")
        plan = (self.meta / "plan.md").read_text(encoding="utf-8")
        head = next(x for x in plan.splitlines() if x.startswith("| path |"))
        self.assertEqual(self.run_check("--plan")[0], 0)
        self.write_meta("plan.md", plan.replace(head, head + " section_en |").replace(head.replace("path", "---"), head.replace("path", "---")))
        self.assertNotEqual(self.run_check("--plan")[0], 2)

    def test_a_translated_404_page_needs_no_source_commit(self):
        rel = "en/404.mdx"
        (self.content / "en").mkdir(exist_ok=True)
        self.write(self.content / rel, "---\ntitle: Page not found\ndescription: " + "x" * 120 + "\ntype: start\nowner: Team Docs\n"
                   "audience: end-user\nstatus: draft\npagefind: false\n---\n\nThis page does not exist.\n")
        self.assertFalse(any(f[3] == "PC-FM" and "source_commit" in f[4] for f in self.run_check(paths=[rel])[1]))

    def test_a_blocking_state_needs_a_page(self):
        row = "| Het bord printen | README.md |  | OPEN-3 |"
        self.assertIn(row, TASK_TEST)
        self.write_meta("task-test.md", TASK_TEST.replace(row, "| Het abonnement is verlopen | README.md |  | OPEN-3 |"))
        self.assertIn("PC-COVER-BLOCK", self.rules("--plan"))
        self.write_meta("task-test.md", TASK_TEST.replace(row, "| Het abonnement is verlopen | README.md | kanban/een-item-maken.md |  |"))
        self.assertNotIn("PC-COVER-BLOCK", self.rules("--plan"))
        self.write_meta("task-test.md", TASK_TEST)
        self.assertNotIn("PC-COVER-BLOCK", self.rules("--plan"))


if __name__ == "__main__":
    unittest.main()
