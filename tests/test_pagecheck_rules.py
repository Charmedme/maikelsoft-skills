"""Tests for the page rules in plugins/dev-docs/shared/pagecheck_rules.py.

Run: python3 -m unittest discover -s tests. Each rule of the grill file (section
"Checker rules") fires on its match example and not on its no-match example, in
Dutch and in English. The clean sets and the fixture are in test_pagecheck.py.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import QUICK_EN, DESC, Fixture  # noqa: E402


STEPS = lambda n: "\n".join(f"{i}. Typ de titel." for i in range(1, n + 1))
# (rule, set, page, old text, match text, no-match text). None as no-match text: the clean page.
CASES = [
    ("PC-FM", "manual", "kanban/een-item-maken.md", "type: how-to", "type: guide", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "last_validated: 2026-12-01", "last_validated: 2027-13-01", None),
    ("PC-AGE", "manual", "kanban/een-item-maken.md", "last_validated: 2026-12-01", "last_validated: 2025-11-30",
     "last_validated: 2026-06-01"),
    ("PC-PARTS", "manual", "kanban/een-item-maken.md", "## Stappen", "## Werkwijze", None),
    ("PC-PARTS", "manual", "en/kanban/een-item-maken.md", "## Steps", "## Procedure", None),
    ("PC-PARTS", "manual", "naslag/rollen.md", "Deze lijst geeft", "1. Deze lijst geeft", None),
    ("PC-TITLE-CODE", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: De wizard /setup doorlopen",
     "title: Een project instellen"),
    ("PC-TITLE-CODE", "manual", "en/kanban/een-item-maken.md", "title: Create an item", "title: Run /setup",
     "title: Set up a project"),
    ("PC-TITLE-FORM", "manual", "kanban/een-item-maken.md", "title: Een item maken",
     "title: Instellingen van een project", "title: Inloggen"),
    ("PC-TITLE-FORM", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: Het bord van een project",
     "title: Kanban"),
    ("PC-TITLE-FORM", "manual", "en/kanban/een-item-maken.md", "title: Create an item", "title: Project settings",
     "title: Change the project settings"),
    ("PC-SUMMARY", "manual", "kanban/een-item-maken.md", "**Doel:** nieuw werk op het bord zetten.",
     "**Doel:** Een item maken.", None),
    ("PC-SUMMARY", "manual", "kanban/een-item-maken.md", ":::note[In het kort]", "Een alinea.\n\n:::note[In het kort]", None),
    ("PC-SUMMARY", "manual", "en/kanban/een-item-maken.md", "**Goal:** put new work on the board.",
     "**Goal:** Create an item.", None),
    ("PC-STEPS", "manual", "naslag/rollen.md", "Deze lijst geeft elke rol van het team.",
     "Deze lijst geeft elke rol.\n\n" + STEPS(13), "Deze lijst geeft elke rol.\n\n- " + STEPS(8).replace("\n", "\n- ")),
    ("PC-STEPS", "manual", "kanban/een-item-maken.md", "1. Kies **Nieuw item**.", STEPS(13), STEPS(8)),
    ("PC-LEN", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "Het item staat in de kolom Backlog. " * 100, "Het item staat in de kolom Backlog. " * 40),
    ("PC-TIME", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "Binnenkort kun je exporteren.", "Een nieuw item maken."),
    ("PC-TIME", "manual", "en/kanban/een-item-maken.md", "The item is in the column Backlog.",
     "This is currently in beta.", "Create a new invoice."),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Open /home/ann/docs/x.md",
     "Lees [Home](/home/start/)."),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "Deze afbeelding komt hier zodra hij klaar is.", "Het bestand komt hier terecht."),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "TODO: de kolom.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "```sh\ncurl http://localhost:8080\n```", None),
    ("PC-LEAK", "developer", "start-a-local-server.md", "You need Node.js 22",
     "Open http://localhost:8080 in the browser. You need Node.js 22", None),
    ("PC-LEAK", "developer", "make-your-first-call.md", "export PLANBORD_KEY=your-key", "export KEY=ghp_abc123",
     "git clone https://github.com/org/repo"),
    ("PC-LEAK", "developer", "make-your-first-call.md", "https://api.example.com/v2/projects",
     "https://api.acme-corp.io/v2/projects", "https://api.planbord.example.com/v2/projects"),
    ("PC-TERMS", "manual", "kanban/een-item-maken.md", "De [three amigos](../naslag/woordenlijst/) bespreken het item eerst.",
     "De three amigos komen eerst samen.", "**Three amigos**: een overleg van drie rollen."),
    ("PC-TERMS", "manual", "en/kanban/een-item-maken.md", "The [three amigos](../naslag/woordenlijst/) talk",
     "The three amigos meet first. They talk", "The [three amigos](../glossary/) meet"),
    ("PC-LABELS", "manual", "kanban/een-item-maken.md", "kies **Opslaan**", "kies **Opslaan als**", "typ **admin**"),
    ("PC-LABELS", "manual", "kanban/een-item-maken.md", "Het item staat", "Kies **Bewaren**. Het item staat",
     "**Let op:** de wijziging is direct zichtbaar. Het item staat"),
    ("PC-LABELS", "manual", "en/kanban/een-item-maken.md", "Select **Save**.", "Select **Save changes**.", "Type **admin**."),
    ("PC-NL", "manual", "kanban/een-item-maken.md", "Je hebt een project nodig.",
     "Kies je project. Daarna ziet u het bord.", "Kies je project. Daarna zie je het bord."),
    ("PC-NL", "manual", "kanban/een-item-maken.md", "Je hebt een project nodig.", "Daarna ziet u uw bord.",
     "Het scherm vraagt \"Weet u het zeker?\". Kies a.u.b. een project."),
    ("PC-VERB", "manual", "kanban/een-item-maken.md", "Kies **Nieuw item**.", "Klik op **Nieuw item**.", None),
    ("PC-VERB", "manual", "en/kanban/een-item-maken.md", "Select **New item**.", "Click **New item**.", None),
    ("PC-CASE", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: Een Project Instellen",
     "title: Een project instellen in GitHub"),
    ("PC-CASE", "manual", "en/kanban/een-item-maken.md", "title: Create an item", "title: Create An Invoice",
     "title: Create an invoice in GitHub"),
    ("PC-ROLES", "manual", "kanban/index.md", "| optioneel | Toetst de criteria. |", "| misschien | Toetst de criteria. |", None),
    ("PC-ROLES", "manual", "kanban/index.md", "| optioneel | Toetst de criteria. |", "| optioneel |  |", None),
    ("PC-ROLES", "manual", "en/kanban/index.md", "| optional | Checks the criteria. |", "| maybe | Checks the criteria. |", None),
    ("PC-LINKS", "manual", "kanban/index.md", "- [Git bij het bord](../git/)\n", "", None),
    ("PC-METHOD-IMG", "manual", "git/rebase.md", "![Twee branches voor en na een rebase](../img/rebase.svg)\n", "", None),
    ("PC-IMG", "manual", "kanban/index.md", "../img/bord.svg", "../img/nieuw.svg", None),
    ("PC-IMG", "manual", "kanban/index.md", "![Het bord met vier kolommen]", "![" + "Het bord. " * 20 + "]", None),
    ("PC-FACT", "manual", "git/rebase.md", "<!-- fact:F1 -->", "<!-- fact:F12 -->", "{/* fact:F1 */}"),
    ("PC-OPEN", "manual", "kanban/een-item-maken.md", "status: draft", "status: draft\nblocked_by: OPEN-9",
     "status: draft\nblocked_by: OPEN-3"),
    ("PC-OPEN", "manual", "kanban/een-item-maken.md", "status: draft", "status: ready\nblocked_by: OPEN-3", None),
    ("PC-CODE", "developer", "make-your-first-call.md", "This command gets the list of projects:\n", "",
     "Deze opdracht haalt de projecten op:\n"),
    ("PC-CODE", "developer", "make-your-first-call.md", "samples_tested: docs-samples\n", "", "samples_tested: no\n"),
    ("PC-QS", "developer", "make-your-first-call.md", "The API sends this answer:\n```json\n{\"projects\": []}\n```",
     "The API sends a list.", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", DESC["nl"], "Te kort.", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "applies_to: Planbord 4.2\n", "", None),
    ("PC-FM", "manual", "en/kanban/een-item-maken.md", "source_commit: 3f2c1ab\n", "", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "status: draft", "status: draft\nslug: x", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "audience: end-user", "audience: end-user, cfo", "audience: end-user, po"),
    ("PC-PARTS", "manual", "kanban/een-item-maken.md", "Past dit niet? Lees dan", "Lees dan", None),
    ("PC-PARTS", "manual", "en/kanban/een-item-maken.md", "## Related", "## Related\n## Roll back", "## Roll back\nUndo it.\n## Related"),
    ("PC-TITLE-CODE", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: " + "Een item maken " * 5,
     "title: Een item maken op het bord van het team"),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Gebruik sk_live_123.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "-----BEGIN RSA PRIVATE KEY-----", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Sleutel AKIAABCDEFGHIJKLMNOP.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "De prijs is TBD.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "FIXME: de kolom.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Lorem ipsum dolor.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Open localhost in de browser.", None),
    ("PC-LEAK", "developer", "make-your-first-call.md", "export PLANBORD_KEY=your-key", "cat /Users/ann/key.txt", None),
    ("PC-TERMS", "manual", "kanban/een-item-maken.md", "De [three amigos](../naslag/woordenlijst/) bespreken",
     "De three amigos bespreken", "De **three amigos** (een overleg van drie rollen) bespreken"),
    ("PC-NL", "manual", "kanban/een-item-maken.md", "Je hebt een project nodig.", "Daarna ziet u uw bord.", "Maak een U-bocht."),
    ("PC-ROLES", "manual", "kanban/index.md", "| optioneel | Toetst de criteria. |", "| optioneel | |",
     "| **optioneel** | `review` |"),
    ("PC-CODE", "developer", "make-your-first-call.md", "This command gets the list of projects:",
     "This command gets the list of projects.", "**This command gets the list of projects:**"),
    ("PC-QS", "developer", "make-your-first-call.md", "## First request\n", "## First request\nSee below.\n## Request\n", None),
]


class Rules(Fixture):
    def test_each_rule_fires_on_match_and_not_on_no_match(self):
        for rule, set_name, rel, old, match, nomatch in CASES:
            for new, fires in ((match, True), (nomatch if nomatch is not None else old, False)):
                with self.subTest(rule=rule, page=rel, text=new[:60], fires=fires):
                    self.reset(set_name)
                    self.edit(rel, old, new)
                    self.assertEqual(rule in self.rules(paths=[rel]), fires)

    def test_quickstart_order_in_both_languages(self):
        self.reset("developer")
        swap = lambda t, a, b: t.replace(a, "@").replace(b, a).replace("@", b)
        nl = QUICK_EN
        for en, dutch in zip(["Authentication", "First request", "Response", "Next steps"],
                             ["Authenticatie", "Eerste aanroep", "Antwoord", "Volgende stappen"]):
            nl = nl.replace("## " + en, "## " + dutch)
        for rel, text, a, b in (("make-your-first-call.md", QUICK_EN, "## Authentication", "## First request"),
                                ("nl/make-your-first-call.md", nl, "## Authenticatie", "## Eerste aanroep")):
            with self.subTest(page=rel):
                self.write(self.content / rel, swap(text, a, b))
                self.assertIn("PC-QS", self.rules(paths=[rel]))
                self.write(self.content / rel, text)
                self.assertNotIn("PC-QS", self.rules(paths=[rel]))

    def test_image_rows(self):
        rows = (self.meta / "images.md").read_text(encoding="utf-8")
        for old, new in (("| 1 | pass |", "| 3 | pass |"), ("| yes | bord.json", "| no | bord.json")):
            with self.subTest(row=new):
                self.write_meta("images.md", rows.replace(old, new))
                self.assertIn("PC-IMG", self.rules(paths=["kanban/index.md"]))
        self.write_meta("images.md", rows)
        self.assertNotIn("PC-IMG", self.rules(paths=["kanban/index.md"]))


if __name__ == "__main__":
    unittest.main()
