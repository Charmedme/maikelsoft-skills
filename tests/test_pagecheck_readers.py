"""Tests for the reader rules in plugins/dev-docs/shared/pagecheck_readers.py.

Run: python3 -m unittest discover -s tests. Each rule fires on its match example and not on its
no-match example, in Dutch and in English: front matter quotes and values, the body H1, the visible
TODO, the page for a child, the screen image, code names, "not applicable" rows, open and English
labels, the image kinds, the question set of task-test.md, and the search test.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import HOWTO_TERMS, PLAN, SUMMARY_NL, Fixture, page, table  # noqa: E402
import pagecheck  # noqa: E402

IMG = "![Het scherm met de knop Opslaan](../img/klaar.png)"


def img(i):
    """The screen of step i: a page shows each image once (PC-IMG)."""
    return IMG.replace("klaar.png", f"klaar-{i}.png")


CHILD = page("Een klusje afronden", "how-to", "## Stappen\n" + "".join(
    f"{i}. Kies **Opslaan**.\n   {img(i)}\n" for i in range(1, 4)) + "\nJe ziet een vinkje.\n\n"
    "Lukt het niet? Vraag je ouder: \"Wil je mijn klusje bekijken?\"\n", reader="child")
ROWS = [line for line in PLAN.splitlines() if line.startswith("| ") and not line.startswith("| path")]
CHILD_ROW = ("| kinderen/een-klusje-afronden.md | how-to | Een klusje afronden | Voor kinderen | end-user | Docs | doc-howto"
             " | | draft | | child | no |")
TUTORIAL = page("Je eerste bord maken", "tutorial",
                "## Je bord\n1. Kies **Nieuw item**.\n\n## Volgende stappen\n- [Werken met het bord](../kanban/index.md)\n")


class Readers(Fixture):
    def plan_with_child(self, extra_rows=()):
        """plan.md (it has the optional columns reader and translate) with a section for children."""
        text = PLAN.replace(ROWS[6] + "\n", ROWS[6] + "\n" + CHILD_ROW + "\n" + "".join(r + "\n" for r in extra_rows), 1)
        self.write_meta("plan.md", text)
        images = (self.meta / "images.md").read_text(encoding="utf-8")
        self.write_meta("images.md", images.replace(
            "| img/rebase.svg", "".join(f"| img/klaar{x}.png | screenshot | none | Klaar | no | Mijn dag | 1 | pass |\n"
                                        for x in ["", "-1", "-2", "-3", "-4", "-5", "-6"]) + "| img/rebase.svg"))
        self.write(self.content / "kinderen/een-klusje-afronden.md", CHILD)

    def check(self, rule, rel, old, match, nomatch, *args):
        for new, fires in ((match, True), (nomatch if nomatch is not None else old, False)):
            saved = (self.content / rel).read_text(encoding="utf-8")
            with self.subTest(rule=rule, page=rel, text=new[:60], fires=fires):
                self.edit(rel, old, new)
                self.assertEqual(rule in self.rules(*args, paths=[rel]), fires)
            self.write(self.content / rel, saved)

    def test_front_matter_quotes_values_and_reader(self):
        for rel, old in (("kanban/een-item-maken.md", "title: Een item maken"),
                         ("en/kanban/een-item-maken.md", "title: Create an item")):
            self.check("PC-FM", rel, old, "title: Error: 401 Unauthorized", 'title: "Error: 401 Unauthorized"')
            self.check("PC-FM", rel, old, old + " #2", old + " nummer 2")
        self.check("PC-FM", "kanban/een-item-maken.md", "owner: Team Docs", "owner: nog niet bekend", "owner: Team Klusjes")
        self.check("PC-FM", "en/kanban/een-item-maken.md", "owner: Team Docs", "owner: unknown", "owner: Docs team")
        self.check("PC-FM", "kanban/een-item-maken.md", f"search_terms: {HOWTO_TERMS}\n", "",
                   f"search_terms: item, {HOWTO_TERMS}\n")
        self.check("PC-FM", "kanban/een-item-maken.md", "status: draft", "status: draft\nreader: kid",
                   "status: draft\nreader: adult")

    def test_body_h1_and_visible_todo(self):
        for rel, h1, old in (("kanban/een-item-maken.md", "# Een item maken\n\n", ":::note[In het kort]"),
                             ("en/kanban/een-item-maken.md", "# Create an item\n\n", ":::note[In short]")):
            self.check("PC-H1", rel, old, h1 + old, None)
        self.edit("kanban/een-item-maken.md", "status: draft", "status: draft\nblocked_by: OPEN-3")
        self.check("PC-LEAK", "kanban/een-item-maken.md", "Het item staat", "TODO: de kolom. Het item staat",
                   "<!-- TODO: de kolom (OPEN-3). --> Het item staat")
        self.check("PC-LEAK", "en/kanban/een-item-maken.md", "The item is", "TODO: the column. The item is", None)

    def test_summary_box_and_preparation_are_optional_for_a_how_to(self):
        text = (self.content / "kanban/een-item-maken.md").read_text(encoding="utf-8")
        lean = text.replace(SUMMARY_NL.format("nieuw werk op het bord zetten."), "").replace(
            "## Voorbereiding\nJe hebt een project nodig. De [three amigos](../naslag/woordenlijst.md#three-amigos) bespreken het item eerst.\n", "")
        self.write(self.content / "kanban/een-item-maken.md", lean)
        self.assertEqual(self.rules(paths=["kanban/een-item-maken.md"]), set())

    def test_end_user_tutorial_parts(self):
        self.write(self.content / "kanban/eerste-bord.md", TUTORIAL)
        self.check("PC-PARTS", "kanban/eerste-bord.md", "## Je bord", "## 1. Je bord", "## Je bord maken")
        self.check("PC-PARTS", "kanban/eerste-bord.md", "## Volgende stappen", "## Opruimen\n## Volgende stappen", None)
        en = TUTORIAL.replace("## Volgende stappen", "## Next steps").replace("Je eerste bord maken", "Make your first board")
        self.write(self.content / "en/kanban/eerste-bord.md", en.replace("status: draft", "status: draft\nsource_commit: 3f2c1ab"))
        self.check("PC-PARTS", "en/kanban/eerste-bord.md", "## Next steps", "## Clean up\n## Next steps", None)

    def test_page_for_a_child(self):
        self.plan_with_child()
        rel = "kinderen/een-klusje-afronden.md"
        self.assertEqual(self.rules(paths=[rel]), set())
        self.check("PC-CHILD", rel, "## Stappen", SUMMARY_NL.format("een klusje klaar melden.") + "## Stappen", None)
        self.check("PC-CHILD", rel, "3. Kies **Opslaan**.\n   " + img(3) + "\n",
                   "".join(f"{i}. Kies **Opslaan**.\n   {img(i)}\n" for i in range(3, 7)), None)
        self.check("PC-CHILD", rel, "2. Kies **Opslaan**.\n   " + img(2), "2. Kies **Opslaan**.", None)
        self.check("PC-READER", rel, "Je ziet een vinkje.", "Lees [Een item maken](../kanban/een-item-maken.md).",
                   "Lees de [begrippen](../naslag/woordenlijst.md#three-amigos).")
        self.check("PC-READER", rel, "reader: child", "reader: adult", None)
        self.check("PC-READER", rel, "Je ziet een vinkje.", "Lees [Een item maken](/nl/kanban/een-item-maken/).", None)
        warns = lambda: {f[4][:20] for f in self.run_check(paths=[rel])[1] if f[3] == "PC-CHILD"}
        self.edit(rel, "Je ziet een vinkje.", "Je ziet een vinkje bij het klusje in de lijst van vandaag op je scherm.")
        self.assertIn("A sentence has more ", warns())
        self.edit(rel, "1. Kies **Opslaan**.", "1. Kies **Opslaan**. Wacht op de beloningsbevestiging.")
        self.assertIn("'beloningsbevestigin", warns())
        steps = lambda: {f[4][:20] for f in self.run_check(paths=[rel])[1] if f[3] == "PC-CHILD-STEP"}
        self.assertIn("The step has 2 sente", steps())  # run 1: a second action is an error, not a warning

    def test_voice_rules_of_run_1(self):
        self.plan_with_child()
        rel = "kinderen/een-klusje-afronden.md"
        self.check("PC-CHILD-STEP", rel, "1. Kies **Opslaan**.", "1. Zie je **Opslaan** niet? Kies dan **Menu**.",
                   "1. Kies **Menu**.")
        self.check("PC-CHILD-STEP", rel, "1. Kies **Opslaan**.", "1. Kies **Opslaan** onderaan het scherm, onder de lijst "
                   "met al je klusjes van vandaag.", "1. Kies **Opslaan** onderaan.")
        self.check("PC-CHILD-STEP", rel, "1. Kies **Opslaan**.", "1. Dat is de knop **Opslaan**.", None)
        self.check("PC-CHILD-STEP", rel, "1. Kies **Opslaan**.\n", "1. Kies **Opslaan**.\n\n   Kies daarna **Klaar**.\n", None)
        self.check("PC-CHILD-END", rel, 'Lukt het niet? Vraag je ouder: "Wil je mijn klusje bekijken?"',
                   "Lukt het niet? Vraag je ouder.", None)
        self.check("PC-IMG-SAME", rel, img(2), img(1), None)
        self.check("PC-ALT", rel, img(1), img(1).replace("![", "![Ontwerp van "), None)

    def test_repeated_sentences_and_help_sentences(self):
        self.plan_with_child()
        filler = "Dit geldt voor: Household in de browser op elke computer."
        for i in range(4):
            self.write(self.content / f"kinderen/klus-{i}.md", CHILD.replace("Een klusje afronden", f"Klus {i} doen")
                       .replace("Je ziet een vinkje.", "Je ziet een vinkje. " + filler))
        found = {f[3] for f in self.run_check()[1]}
        self.assertTrue({"PC-REPEAT", "PC-HELP-SAME"} <= found)
        for i in range(4):
            self.write(self.content / f"kinderen/klus-{i}.md", CHILD.replace("Een klusje afronden", f"Klus {i} doen")
                       .replace("mijn klusje bekijken", f"mijn {('bed', 'kamer', 'tafel', 'fiets')[i]} bekijken"))
        self.assertEqual([f[4] for f in self.run_check()[1] if f[3] in ("PC-REPEAT", "PC-HELP-SAME")], [])

    def test_overview_before_detail(self):
        rel = "naslag/rollen.md"
        head = "---\ntitle: Rollen\ndescription: De rollen in een huishouden en wat elke rol doet in elk werkproces.\n" \
               "type: reference\nowner: Team Docs\naudience: end-user\nstatus: draft\napplies_to: Planbord 4.2\n" \
               "search_terms: rollen, ouder, kind, wie mag wat\n---\n\nDeze pagina geeft de rollen.\n\n"
        roles = "## De rollen\n\nElke rol heeft een doel.\n\n| Rol | Doel |\n|---|---|\n| Ouder | Plant de klussen. |\n" \
                "| Kind | Doet de klussen. |\n\n"
        matrix = "## Rollen per werkproces\n\nDe tabel geeft per werkproces wat elke rol doet.\n\n" \
                 "| Werkproces | Ouder | Kind |\n|---|---|---|\n| Een klus plannen | Maakt de klus. | Ziet de klus. |\n"
        self.write(self.content / rel, head + matrix + roles)  # the matrix before the parts: illogical (owner)
        found = [f for f in self.run_check(paths=[rel])[1] if f[3] == "PC-ORDER"]
        self.assertTrue(found and {f[2] for f in found} == {"error"} and any("'Ouder'" in f[4] for f in found), found)
        self.write(self.content / rel, head + roles + matrix)  # the parts first, then the matrix
        self.assertEqual([f for f in self.run_check(paths=[rel])[1] if f[3] == "PC-ORDER"], [])
        self.write(self.content / rel, (head + matrix + roles).replace("type: reference", "type: explanation"))
        self.assertEqual({f[2] for f in self.run_check(paths=[rel])[1] if f[3] == "PC-ORDER"}, {"warning"})

    def test_owner_rules_12_to_16(self):
        rel = "kanban/een-item-maken.md"
        text = (self.content / rel).read_text(encoding="utf-8")
        shot = '![Het bord met de kolommen.](../img/bord.png "Ontwerp")'
        self.write(self.content / rel, text + "\n" + shot.replace("Ontwerp", "Robot = agent, zeshoek = besluit") + "\n")
        self.assertIn("PC-CAPTION", {f[3] for f in self.run_check(paths=[rel])[1]})
        self.write(self.content / rel, text + "\nDit plaatje is gemaakt met AI.\n")
        self.assertIn(("PC-CAPTION", "error"), {(f[3], f[2]) for f in self.run_check(paths=[rel])[1]})
        self.write(self.content / rel, text + "\nDit scherm is er sinds versie 4.2 van 12 december 2026.\n")
        self.assertIn("PC-HISTORY", {f[3] for f in self.run_check(paths=[rel])[1]})
        self.write(self.content / rel, text + "\nEen item met (gepland) bestaat nog niet.\n")
        self.assertNotIn("PC-HISTORY", {f[3] for f in self.run_check(paths=[rel])[1]})
        self.write(self.content / rel, text + "\n## Overzicht\n\nHet bord heeft kolommen.\n")
        self.assertIn("PC-TITLE-VAGUE", {f[3] for f in self.run_check(paths=[rel])[1]})
        self.write(self.content / rel, text + "\n## Voor wie is deze handleiding?\n\nVoor elk teamlid.\n")
        self.assertNotIn("PC-TITLE-VAGUE", {f[3] for f in self.run_check(paths=[rel])[1]})

    def test_curly_placeholder(self):
        self.check("PC-CURLY", "kanban/een-item-maken.md", "Het item staat", "Kies **{name} goedkeuren**. Het item staat",
                   "Kies **Sam goedkeuren**. Het item staat")

    def test_start_page_topics(self):
        start = ("---\ntitle: Start\ndescription: De handleiding van het bord, met de taken van elk teamlid en de hulp als iets "
                 "niet lukt.\ntype: start\nowner: Team Docs\naudience: end-user\nstatus: draft\n---\n\nHet bord van je team.\n\n"
                 "## Wat wil je doen?\n\n- [Een item maken](kanban/een-item-maken.md)\n")
        topic = ("\n## Werken met het bord\n\nHet bord toont het werk van je team. Je zet elk item in een kolom.\n\n"
                 "[Lees verder over het bord](kanban/index.md)\n")
        self.write(self.content / "index.md", start)
        self.assertIn("PC-START-TOPIC", {f[3] for f in self.run_check(paths=["index.md"])[1]})
        self.write(self.content / "index.md", start + topic)
        self.assertNotIn("PC-START-TOPIC", {f[3] for f in self.run_check(paths=["index.md"])[1]})

    def test_still_stuck_list(self):
        rel = "kanban/een-item-maken.md"
        long = "## Lukt het nog niet?\n" + "".join(f"- Oorzaak {i}.\n" for i in range(5))
        text = (self.content / rel).read_text(encoding="utf-8")
        self.write(self.content / rel, text + "\n" + long)
        self.assertIn("PC-STILL", {f[3] for f in self.run_check(paths=[rel])[1]})

    def test_child_section_stays_apart(self):
        mixed = CHILD_ROW.replace("kinderen/een-klusje-afronden.md", "kinderen/een-item-maken.md").replace("| child |", "| adult |")
        self.plan_with_child([mixed])
        self.assertIn("PC-PLAN-READER", self.rules("--plan"))
        self.plan_with_child()
        self.assertNotIn("PC-PLAN-READER", self.rules("--plan"))

    def test_screen_image_on_a_long_task_and_the_start_page(self):
        image = "   ![Het scherm](../img/scherm.png)\n"
        for rel, old in (("kanban/een-item-maken.md", "1. Kies **Nieuw item**.\n"),
                         ("en/kanban/een-item-maken.md", "1. Select **New item**.\n")):
            self.write_meta("images.md", (self.meta / "images.md").read_text(encoding="utf-8").replace(
                "| img/rebase.svg", "| img/scherm.png | screenshot | none | Het scherm | no | Item | 1 | pass |\n| img/rebase.svg", 1))
            self.check("PC-SHOT", rel, old, old + "1. Typ de naam.\n", old + "1. Typ de naam.\n" + image)
        self.write_meta("images.md", (self.meta / "images.md").read_text(encoding="utf-8").replace("| screenshot |", "| mockup |"))
        self.edit("kanban/een-item-maken.md", "1. Kies **Nieuw item**.\n", "1. Kies **Nieuw item**.\n1. Typ de naam.\n" + image)
        self.assertNotIn("PC-SHOT", self.rules(paths=["kanban/een-item-maken.md"]))
        self.assertIn("PC-IMG", self.rules("--release", "--pre"))
        style = (self.meta / "style.md").read_text(encoding="utf-8")
        self.write_meta("style.md", style.replace("| tokens_file |", "| screens_from_design | yes |\n| tokens_file |"))
        self.verify()
        self.assertNotIn("PC-IMG", self.rules("--release", "--pre"))
        self.write(self.content / "index.md", page("Planbord handleiding", "start", "Planbord helpt je team.\n\n## Waar begin je?\n"))
        self.check("PC-SHOT", "index.md", "## Waar begin je?", "## Waar begin je?", "![](img/bord.svg)\n\n## Waar begin je?")

    def test_code_names_and_not_applicable_rows(self):
        rel = "kanban/een-item-maken.md"
        self.check("PC-CODE-NAME", rel, "Het item staat in de kolom Backlog.", "Het item heeft de status PendingApproval.",
                   "Het item heeft de status Wacht op goedkeuring. Zie GitHub.")
        self.check("PC-CODE-NAME", "en/kanban/een-item-maken.md", "The item is in the column Backlog.",
                   "The flag is_active is true.", "The item is active.")
        self.check("PC-NA", rel, "Het item staat in de kolom Backlog.", "| Rol | Taak |\n|---|---|\n| Tester | n.v.t. |",
                   "| Rol | Taak |\n|---|---|\n| Tester | Toetst. |")
        self.check("PC-ROLES", "kanban/index.md", "| optioneel | Toetst de criteria. |",
                   "| niet van toepassing | Werkt niet aan dit proces. |", None)
        self.check("PC-ROLES", "en/kanban/index.md", "| optional | Checks the criteria. |",
                   "| not applicable | Does not work here. |", None)
        self.edit("en/kanban/index.md", "| optional | Checks the criteria. |", "| not applicable | Does not work here. |")
        self.assertNotIn("PC-NA", self.rules(paths=["en/kanban/index.md"]))  # one finding for one row
        self.check("PC-NA", rel, "Het item staat in de kolom Backlog.", "- Tester: niet van toepassing.\nHet item staat in de kolom Backlog.",
                   "- Tester: toetst het item.\nHet item staat in de kolom Backlog.")
        self.check("PC-CODE-NAME", rel, "Het item staat in de kolom Backlog.", "Kies de CardGrid in de lijst.",
                   '<CardGrid><LinkCard title="Start" href="/start/" /></CardGrid>')

    def test_open_and_english_labels(self):
        rows = (self.meta / "labels.md").read_text(encoding="utf-8").rstrip("\n") + "\n"
        self.write_meta("labels.md", rows + "|  | My day | Start | design/home.html | OPEN-3 |\n")
        rel = "kanban/een-item-maken.md"
        self.check("PC-LABELS", rel, "2. Typ de titel.", "2. Kies **My day**.", None)
        self.check("PC-LABELS", rel, "2. Typ de titel.", "2. Kies **Instellingen > My day**.", "2. Kies **Instellingen > Account**.")
        self.edit(rel, "status: draft", "status: draft\nblocked_by: OPEN-3")
        self.edit(rel, "2. Typ de titel.", "2. Kies **My day**.")
        self.assertNotIn("PC-LABELS", self.rules(paths=[rel]))
        self.edit(rel, "2. Kies **My day**.", "2. Typ de titel.")
        self.check("PC-LABELS", rel, "2. Typ de titel.", "2. Typ de titel in **Save**.", "2. Typ de titel in **Opslaan**.")
        self.write_meta("labels.md", rows + "| Klaar | Done | Item |  |  |\n")
        self.assertIn("PC-LABELS", self.rules(paths=[rel]))
        self.write_meta("labels.md", rows + "| Klaar | Done | Item |  | OPEN-3 |\n")
        self.assertNotIn("PC-LABELS", self.rules(paths=[rel]))
        self.write_meta("labels.md", "# Labels\n\n" + table(
            "Labels", ["label_nl", "label_en", "screen"], ("Opslaan", "Save", "Item"), ("Nieuw item", "New item", "Bord"),
            ("Instellingen", "Settings", "Menu"), ("Account", "Account", "Menu")))
        self.assertNotIn("PC-LABELS", self.rules(paths=[rel]))
        self.assertIn("PC-LABELS", self.rules("--release", "--pre"))

    def test_image_kind(self):
        images = (self.meta / "images.md").read_text(encoding="utf-8")
        self.write_meta("images.md", images.replace("| img/rebase.svg | diagram", "| img/rebase.svg | photo"))
        self.assertIn("PC-IMG", self.rules())
        self.write_meta("images.md", images.replace("| img/rebase.svg | diagram", "| img/rebase.svg | illustration"))
        self.assertNotIn("PC-IMG", self.rules())

    def test_question_set(self):
        good = (self.meta / "task-test.md").read_text(encoding="utf-8")
        for old, new in (("| problem | Mijn item", "| task | Mijn item"), ("| kanban/index.md |", "| kanban/bord.md |"),
                         ("| branch |", "|  |"), ("| gap |", "| vraag |")):
            with self.subTest(change=new):
                self.write_meta("task-test.md", good.replace(old, new, 1))
                self.assertIn("PC-TASKS", self.rules("--plan"))
        self.write_meta("task-test.md", good)
        self.assertNotIn("PC-TASKS", self.rules("--plan"))
        self.write_meta("task-test.md", good.replace("| answer_page | answer_step |", "| answer page | answer step |"))
        self.assertIn("PC-TASKS", self.rules("--plan"))
        (self.meta / "task-test.md").unlink()
        self.assertIn("PC-TASKS", self.rules("--plan"))
        self.reset("developer")
        self.assertNotIn("PC-TASKS", self.rules("--plan"))

    def test_search_finds_the_answer_page(self):
        good = (self.meta / "task-test.md").read_text(encoding="utf-8")
        self.write_meta("task-test.md", good.replace("| item kolom |", "| item munten |"))
        self.assertIn("PC-SEARCH", self.rules())
        self.assertNotIn("PC-SEARCH", self.rules(paths=["git/rebase.md"]))
        self.edit("kanban/een-item-maken.md", "search_terms: werk, taak", "search_terms: werk, taak, munt")
        self.assertNotIn("PC-SEARCH", self.rules())
        self.write_meta("task-test.md", good.replace("| item kolom |", "| fout 429, e-mail |"))
        self.assertIn("PC-SEARCH", self.rules())
        self.edit("kanban/een-item-maken.md", "Het item staat in de kolom", "Bij fout 429 krijg je een mail. Het item staat in de kolom")
        self.assertNotIn("PC-SEARCH", self.rules())
        self.write_meta("task-test.md", good.replace("| item kolom |", "| item wachtwoord |"))
        self.edit("kanban/een-item-maken.md", "search_terms: werk, taak, munt", "search_terms: wacht")
        self.assertIn("PC-SEARCH", self.rules())

    def test_terms_in_alt_text_link_text_and_tables(self):
        rel = "kanban/een-item-maken.md"
        old = "De [three amigos](../naslag/woordenlijst.md#three-amigos) bespreken"
        self.check("PC-TERMS", rel, old, "![De three amigos](../img/bord.svg) De three amigos bespreken",
                   "![De three amigos](../img/bord.svg) " + old)
        self.check("PC-TERMS", rel, old, "Lees [three amigos in Git](../git/index.md). De three amigos bespreken",
                   "Lees [three amigos in Git](../git/index.md). " + old)
        table_rows = "| Wie | Wat |\n|---|---|\n| three amigos | bespreken |\n"
        self.check("PC-TERMS", rel, old, table_rows + "| Tester | test |\n\nZij bespreken",
                   table_rows + "| [three amigos](../naslag/woordenlijst.md#three-amigos) | test |\n\nZij bespreken")

    def test_a_copy_without_the_reader_module_says_so(self):
        saved, pagecheck.readers = pagecheck.readers, None
        try:
            self.assertEqual(self.rules(), {"PC-SETUP"})
            self.assertEqual(self.run_check()[0], 0)
            self.assertIn("PC-SETUP", self.rules("--release", "--pre"))
        finally:
            pagecheck.readers = saved


CHILD_FIX = page("Je krijgt geen munten", "troubleshooting", "Je ziet geen munten bij je klusje.\n\n## Stappen\n"
                 f"1. Kies **Klaar**.\n   {img(1)}\n2. Wacht op je ouder.\n   {img(2)}\n\n"
                 "Lukt het niet? Vraag je ouder: \"Wil je mijn klusje nakijken?\"\n", reader="child")
FIX_NL = page("Je kunt niet inloggen", "troubleshooting", "Je ziet een fout bij het inloggen.\n\n## Oorzaak\nJe wachtwoord is oud.\n\n"
              "## Oplossing\n1. Kies **Wachtwoord vergeten**.\n2. Typ je e-mailadres.\n\n## Controleren\nJe ziet je bord.\n\n"
              "## Lukt het nog niet?\nMail naar de helpdesk.\n")
FIX_EN = page("You cannot sign in", "troubleshooting", "You see an error when you sign in.\n\n## Cause\nThe password is old.\n\n"
              "## Fix\n1. Select **Forgot password**.\n2. Type your email address.\n\n## Verify\nYou see your board.\n\n"
              "## Still stuck?\nSend a mail to the help desk.\n", lang="en", source_commit="3f2c1ab")
VALUES = {"nl": ("Statussen van een klusje", "Deze lijst geeft elke status.\n\n", ("Te doen", "Klaar", "Afgekeurd")),
          "en": ("Statuses of a chore", "This list gives each status.\n\n", ("To do", "Done", "Rejected"))}


class Q3Writing(Readers):
    """The rules of package Q3a: labels, the child problem page, dead ends, value lists, design images, coverage."""

    def labels(self, *rows):
        head = "# Labels\n\n" + table("Labels", ["label_nl", "label_en", "screen", "source", "status", "proposal"],
                                       ("Opslaan", "Save", "Item", "nl.json", "confirmed", ""), ("Nieuw item", "New item", "Bord", "nl.json", "confirmed", ""),
                                       ("Instellingen", "Settings", "Menu", "nl.json", "confirmed", ""),
                                       ("Account", "Account", "Menu", "nl.json", "confirmed", ""), *rows)
        self.write_meta("labels.md", head)

    def test_each_label_has_a_dutch_label_or_a_proposal(self):
        self.labels(("", "Ready for review", "Klusje", "design/today.html", "OPEN-3", ""))
        self.assertIn("PC-LABELS", self.rules("--plan"))
        self.labels(("", "Ready for review", "Klusje", "design/today.html", "OPEN-3", "Klaar om na te kijken"))
        self.assertNotIn("PC-LABELS", self.rules("--plan"))
        self.assertIn("PC-LABELS", self.rules("--release", "--pre"))  # a proposal is not the label of the product
        self.labels(("Klaar om na te kijken", "Ready for review", "Klusje", "nl.json", "confirmed", ""))
        self.assertNotIn("PC-LABELS", self.rules("--release", "--pre"))

    def test_child_and_heading_get_the_dutch_label_and_a_gloss_comes_once(self):
        self.plan_with_child()
        self.labels(("", "Mark as done", "Klusje", "design/today.html", "OPEN-3", ""))
        rel = "kinderen/een-klusje-afronden.md"
        self.edit(rel, "status: draft", "status: draft\nblocked_by: OPEN-3")
        self.check("PC-LABELS", rel, "1. Kies **Opslaan**.", "1. Kies **Mark as done**.", None)
        self.check("PC-LABELS", "kanban/een-item-maken.md", "## Stappen", "## Mark as done\n## Stappen", None)
        self.labels(("", "Mark as done", "Klusje", "design/today.html", "OPEN-3", "Klaar"))
        self.check("PC-LABELS", rel, "1. Kies **Opslaan**.", "1. Kies **Mark as done**.", "1. Kies **Klaar**.")
        self.labels(("", "My day", "Start", "design/home.html", "", ""))
        adult = "kanban/een-item-maken.md"
        once = "2. Kies **My day** (je lijst van vandaag).\n"
        warned = lambda: "PC-LABELS" in {f[3] for f in self.run_check(paths=[adult])[1] if f[2] == "warning"}
        self.edit(adult, "2. Typ de titel.\n", once + "Open **My day** (je lijst van vandaag).\n")
        self.assertTrue(warned())
        self.edit(adult, "Open **My day** (je lijst van vandaag).\n", "Open **My day**.\n")
        self.assertFalse(warned())

    def test_child_problem_page_has_the_child_form(self):
        self.plan_with_child()
        rel = "kinderen/geen-munten.md"
        self.write(self.content / rel, CHILD_FIX)
        self.assertNotIn("PC-CHILD", self.rules(paths=[rel]))
        self.check("PC-CHILD", rel, "## Stappen", "## Oplossing", None)
        self.check("PC-CHILD", rel, "Je ziet geen munten", "Dit geldt voor Household op je telefoon. Je ziet geen munten", None)
        self.check("PC-CHILD", rel, 'Vraag je ouder: "Wil je mijn klusje nakijken?"', "Vraag het aan je ouder.", None)
        self.check("PC-CHILD", rel, 'Lukt het niet? Vraag je ouder: "Wil je mijn klusje nakijken?"', 'Kies "Opslaan".', None)
        en = CHILD_FIX.replace("## Stappen", "## Steps").replace("Je ziet geen munten bij je klusje.", "You see no coins.")
        self.write(self.content / "en" / rel, en.replace("status: draft", "status: draft\nsource_commit: 3f2c1ab"))
        self.check("PC-CHILD", "en/" + rel, "## Steps", "## Steps\n## Still stuck?", None)
        self.check("PC-CHILD", "en/" + rel, "You see no coins.", "Applies to: Household 2. You see no coins.", None)

    def test_child_step_waits_for_its_screen_with_a_todo(self):
        self.plan_with_child()
        rel = "kinderen/een-klusje-afronden.md"
        no_image = "2. Kies **Opslaan**.\n   <!-- TODO: het scherm van de beloning (OPEN-3) -->"
        self.check("PC-CHILD", rel, "2. Kies **Opslaan**.\n   " + img(2), no_image, None)  # no blocked_by yet
        self.edit(rel, "2. Kies **Opslaan**.\n   " + img(2), no_image)
        self.edit(rel, "status: draft", "status: draft\nblocked_by: OPEN-3")
        self.assertNotIn("PC-CHILD", self.rules(paths=[rel]))
        self.assertIn("PC-CHILD", self.rules("--release", "--pre"))

    def test_a_fix_has_steps_or_a_next_action(self):
        for rel, text, steps, one in (
                ("problemen/niet-inloggen.md", FIX_NL, "1. Kies **Wachtwoord vergeten**.\n2. Typ je e-mailadres.\n",
                 "Zet een nieuw wachtwoord.\n"),
                ("en/problemen/niet-inloggen.md", FIX_EN, "1. Select **Forgot password**.\n2. Type your email address.\n",
                 "Set a new password.\n")):
            self.write(self.content / rel, text)
            link = "1. " + one.strip() + " Read [Create an item](../../kanban/een-item-maken.md).\n"
            self.check("PC-DEADEND", rel, steps, one, link)
            self.check("PC-DEADEND", rel, steps, "1. " + one, steps)

    def test_value_list_is_a_table(self):
        for lang, rel in (("nl", "naslag/statussen.md"), ("en", "en/naslag/statussen.md")):
            title, intro, names = VALUES[lang]
            wall = "".join(f"## {n}\nDe tekst van de status. Nog een zin.\n\n" for n in names)
            rows = "| Status | Betekenis |\n|---|---|\n" + "".join(f"| **{n}** | De tekst. |\n" for n in names)
            extra = {"source_commit": "3f2c1ab"} if lang == "en" else {}
            self.write(self.content / rel, page(title, "reference", intro + "WALL", lang=lang, **extra))
            self.check("PC-VALUES", rel, "WALL", wall, rows)

    def test_design_image_has_its_mark_and_ships_only_without_a_product(self):
        images = (self.meta / "images.md").read_text(encoding="utf-8")
        row = "| img/scherm.png | mockup | none | Het scherm | no | design/today.html | 1 | pass |\n"
        self.write_meta("images.md", images.replace("| img/rebase.svg", row + "| img/rebase.svg", 1))
        for rel, old, mark in (("kanban/een-item-maken.md", "2. Typ de titel.", "Ontwerp"),
                               ("en/kanban/een-item-maken.md", "2. Type the title.", "Design")):
            self.check("PC-IMG", rel, old, old + "\n   ![Het scherm](../img/scherm.png)",
                       old + f'\n   ![Het scherm](../img/scherm.png "{mark}")')
            self.check("PC-IMG", rel, old, old + '\n<Figure src="../img/scherm.png" alt="Het scherm" caption="Scherm" />',
                       old + f'\n<Figure src="../img/scherm.png" alt="Het scherm" caption="{mark}: het scherm" />')
        self.assertIn("PC-IMG", self.rules("--release", "--pre"))
        style = (self.meta / "style.md").read_text(encoding="utf-8")
        self.write_meta("style.md", style.replace("| tokens_file |", "| product_runs | no |\n| tokens_file |"))
        self.verify()
        self.assertNotIn("PC-IMG", self.rules("--release", "--pre"))
        self.write_meta("images.md", images.replace("| img/rebase.svg", row.replace("design/today.html", ""), 1))
        self.assertIn("PC-IMG", self.rules())

    def test_start_hero_import_and_the_404_page(self):
        images = (self.meta / "images.md").read_text(encoding="utf-8")
        self.write_meta("images.md", images.replace("| img/rebase.svg", "| img/hero.png | mockup | none | De app | no | "
                                                    "design/home.html | 1 | pass |\n| img/rebase.svg", 1))
        hero = "import heroImage from './img/hero.png';\n\n<StartHero title=\"Start\" picture={heroImage} />\n"
        self.write(self.content / "index.mdx", page("Planbord handleiding", "start", "BODY"))
        self.check("PC-SHOT", "index.mdx", "BODY", "Planbord helpt je team.\n", hero + "Planbord helpt je team.\n")
        self.write(self.content / "404.mdx", page("Pagina niet gevonden", "start", "Deze pagina is er niet.\n"))
        self.assertNotIn("PC-SHOT", self.rules(paths=["404.mdx"]))

    def test_coverage_synonyms_and_the_whole_question(self):
        good = (self.meta / "task-test.md").read_text(encoding="utf-8")
        for old, new in (("| Het bord printen | README.md |  | OPEN-3 |", "| Het bord printen | README.md |  |  |"),
                         ("| OPEN-3 |", "| OPEN-9 |"), ("## Coverage", "## Dekking"), ("| item | kaart |", "| item |  |")):
            with self.subTest(change=new):
                self.write_meta("task-test.md", good.replace(old, new, 1))
                self.assertTrue({"PC-COVER", "PC-SEARCH"} & self.rules("--plan"))
        self.write_meta("task-test.md", good)
        self.assertEqual(self.rules("--plan"), set())
        self.write_meta("task-test.md", good.replace("| item | kaart |", "| item | ticket\\d |"))
        self.assertIn("PC-SEARCH", self.rules())  # a sign in a synonym is text, not a pattern
        self.write_meta("task-test.md", good.replace("| item | kaart |", "| item | ticket |"))
        self.assertIn("PC-SEARCH", self.rules())
        self.write_meta("task-test.md", good.replace("Mijn item staat niet op het bord.", "Waarom zie ik mijn munten niet?"))
        self.assertIn("PC-SEARCH", self.rules())
        self.write_meta("task-test.md", good)
        self.assertNotIn("PC-SEARCH", self.rules())

    def test_jargon_test_for_a_child_must_pass_before_release(self):
        self.plan_with_child()
        verify = (self.meta / "verify.md").read_text(encoding="utf-8")
        for verdict, fires in (("fail", True), ("pass", False)):
            self.write_meta("verify.md", verify + table("Reviewers", ["reviewer", "verdict", "findings"], ("Jargon test", "pass", "0"),
                                                        ("Jargon test kind", "fail", "6"), ("Jargon test kind", verdict, "3")))
            with self.subTest(verdict=verdict):
                self.assertEqual("PC-CHILD" in self.rules("--release", "--pre"), fires)
        self.write_meta("verify.md", verify)
        self.assertIn("PC-CHILD", self.rules("--release", "--pre"))

    def test_draft_waits_for_the_check_date_and_the_version(self):
        for rel in ("kanban/een-item-maken.md", "en/kanban/een-item-maken.md"):
            self.edit(rel, "last_validated: 2026-12-01\n", "")
            self.check("PC-FM", rel, "status: draft", "status: ready", "status: draft")
            self.edit(rel, "applies_to: Planbord 4.2\n", "")
            self.assertNotIn("PC-FM", self.rules(paths=[rel]))
            self.assertIn("PC-FM", self.rules("--release", "--pre"))

    def test_term_in_an_mdx_alt_prop_is_not_its_first_use(self):
        rel = "kanban/een-item-maken.md"
        old = "De [three amigos](../naslag/woordenlijst.md#three-amigos) bespreken"
        self.check("PC-TERMS", rel, old, '<Figure src="x.svg" alt="De three amigos" /> De three amigos bespreken',
                   '<Figure src="x.svg" alt="De three amigos" /> ' + old)
