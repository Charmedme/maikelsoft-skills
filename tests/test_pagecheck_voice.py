"""Tests for the run 2 rules of plugins/dev-docs/shared/pagecheck_voice.py.

Run: python3 -m unittest tests.test_pagecheck_voice. Each rule fires on its match example and not on its
no-match example: the screen of a step names the button of the step (PC-SHOT-LABEL), a glossary link goes to
the term (PC-TERM-LINK), a question to a child is positive (PC-CHILD-NEG), and the start page has 6 topics or
fewer (PC-START-TOPIC). The rules of run 1 are in test_pagecheck_readers.py.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import Fixture  # noqa: E402
import test_pagecheck_readers as readers  # noqa: E402  (a module: its test class is not collected twice)

HOWTO = "kanban/een-item-maken.md"
CHILD = "kinderen/een-klusje-afronden.md"


class VoiceRun2(Fixture):
    plan_with_child = readers.Readers.plan_with_child
    check = readers.Readers.check

    def test_shot_label(self):
        self.check("PC-SHOT-LABEL", HOWTO, "1. Kies **Nieuw item**.\n",
                   "1. Kies **Nieuw item**.\n   ![Het scherm met de knop Opslaan](../img/a.png)\n",
                   "1. Kies **Nieuw item**.\n   ![Het bord met de knop Nieuw item bovenaan](../img/a.png)\n")

    def test_shot_label_needs_the_whole_label(self):
        self.check("PC-SHOT-LABEL", HOWTO, "1. Kies **Nieuw item**.\n",
                   "1. Kies **Foto**.\n   ![Het scherm met de knop Fotoalbum](../img/a.png)\n",
                   "1. Kies **Foto**.\n   ![Het scherm met de knop Foto](../img/a.png)\n")

    def test_diagram_has_no_design_caption(self):
        self.check("PC-CAPTION", HOWTO, "Het item staat", "![Het proces](../img/p.svg \"Voorbeeld\")\n\nHet item staat",
                   "![Het proces](../img/p.svg \"Zo loopt een klus\")\n\nHet item staat")

    def test_first_sentence_does_not_repeat_the_description(self):
        rel = "kanban/een-item-maken.md"
        desc = (self.content / rel).read_text(encoding="utf-8").split("description: ", 1)[1].split("\n", 1)[0].strip().strip('"')
        self.check("PC-LEAD-DUP", rel, "## Voorbereiding", desc + "\n\n## Voorbereiding", None)

    def test_term_link(self):
        self.check("PC-TERM-LINK", HOWTO, "[three amigos](../naslag/woordenlijst.md#three-amigos)",
                   "[three amigos](../naslag/woordenlijst.md)", None)

    def test_child_question_is_positive(self):
        self.plan_with_child()
        self.check("PC-CHILD-NEG", CHILD, "Je ziet een vinkje.", "Moet je ouder je klus niet nakijken? Dan krijg je punten.",
                   "Kijkt je ouder je klus na? Dan krijg je later punten.")
        self.check("PC-CHILD-NEG", CHILD, "Je ziet een vinkje.", "Hoef je geen foto te sturen? Kies dan Klaar.",
                   "Komt je beloning niet? Vraag het je ouder.")  # a symptom question is clear

    def test_child_step_has_one_action(self):
        self.plan_with_child()
        self.check("PC-CHILD-STEP", CHILD, "1. Kies **Opslaan**.", "1. Typ je naam en kies **Opslaan**.", None)

    def test_start_page_has_six_topics_or_fewer(self):
        head = ("---\ntitle: Start\ndescription: De handleiding van het bord, met de taken van elk teamlid en de hulp als "
                "iets niet lukt.\ntype: start\nowner: Team Docs\naudience: end-user\nstatus: draft\n---\n\nHet bord.\n\n"
                "## Wat wil je doen?\n\n- [Een item maken](kanban/een-item-maken.md)\n")
        topic = ("\n## Onderwerp {}\n\nHet bord toont het werk van je team. Je zet elk item in een kolom.\n\n"
                 "[Lees verder over het bord](kanban/index.md)\n")
        messages = lambda n: [f[4] for f in self.write_start(head + "".join(topic.format(i) for i in range(n)))
                              if f[3] == "PC-START-TOPIC"]
        self.assertEqual(messages(6), [])
        self.assertTrue(any("7 topics" in m for m in messages(7)))

    def write_start(self, text):
        self.write(self.content / "index.md", text)
        return self.run_check(paths=["index.md"])[1]


if __name__ == "__main__":
    unittest.main()
