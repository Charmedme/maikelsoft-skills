"""Tests for the foreign-set part of pagecheck.py (pagecheck_foreign.py, foreignset.py) and the fixes of the trial on
a 44-page Dutch manual that doc-manual did not make (feedback of 2026-12-23, items B-1 to B-16 and the check table).
Run: python3 -m unittest tests.test_pagecheck_foreign
"""
import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "dev-docs" / "skills" / "doc-manual" / "scripts"))
sys.path.insert(0, str(ROOT / "plugins" / "dev-docs" / "shared"))
import pagecheck  # noqa: E402
import mdxstrip  # noqa: E402
import diagram  # noqa: E402

import foreignset  # noqa: E402

DESC = "Deze pagina laat zien hoe het werk op het bord loopt, met de stappen, de rollen en de controle aan het einde."


def table(name, cols, *rows):
    return f"## {name}\n\n| {' | '.join(cols)} |\n|{'---|' * len(cols)}\n" + "".join(f"| {' | '.join(r)} |\n" for r in rows) + "\n"


def fm(**fields):
    base = {"title": "Een item maken", "description": DESC, "type": "how-to", "owner": "Team", "last_validated": "2026-12-01",
            "audience": "end-user", "status": "draft", "search_terms": "werk, taak", "applies_to": "Planbord 4"}
    base.update(fields)
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in base.items() if v is not None) + "---\n\n"


class Foreign(unittest.TestCase):
    """A small set in a temporary folder: docs/manual and, when a test asks for it, docs/_meta/manual."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.content = self.root / "docs/manual"
        self.meta = self.root / "docs/_meta/manual"
        self.content.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text, base=None):
        path = (base or self.content) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def with_meta(self, pages=(), labels=(), images=(), terms=(), roles=(), coverage=None, names="Azure DevOps, GitHub"):
        dec = [("source_language", "nl"), ("languages", "nl"), ("names", names), ("menu_separator", ">")]
        self.write("style.md", "# Style\n\n" + table("Decisions", ["key", "value"], *dec) + table(
            "Terms", ["term_nl", "term_en", "definition", "explain", "banned"], *terms), self.meta)
        rows = [(p, t, "Titel", "", "end-user", "Team", pagecheck.rules.TYPES.get(t, ""), "", "draft", "") for p, t in pages]
        self.write("plan.md", "# Plan\n\n" + table("Pages", ["path", "type", "title", "section", "audience", "owner", "writer",
                                                             "process", "status", "old_paths"], *rows)
                   + table("Roles", ["id", "title", "page"], *roles), self.meta)
        self.write("labels.md", "# Labels\n\n" + table("Labels", ["label_nl", "label_en", "screen", "source", "status",
                                                                   "proposal"], *labels), self.meta)
        self.write("images.md", "# Images\n\n" + table("Images", ["file", "kind", "signs", "alt", "legend", "source", "rounds",
                                                                   "verdict"], *images), self.meta)
        if coverage is not None:
            self.write("task-test.md", "# Task test\n\n" + table("Coverage", ["feature", "source", "page", "open"], *coverage),
                       self.meta)

    def run_check(self, *args, meta=True):
        argv = ["--profile", "end-user", "--content", str(self.content), "--today", "2026-12-23"]
        argv += ["--meta", str(self.meta)] if meta else []
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                code, found, _, _ = pagecheck.check(argv + list(args))
            except pagecheck.UsageError as e:
                return 2, [], str(e)
            except SystemExit:  # an option that the script does not know
                return 2, [], err.getvalue()
        return code, found, err.getvalue()

    def rules(self, *args, meta=True):
        return {f[3] for f in self.run_check(*args, meta=meta)[1]}

    def messages(self, rule, *args, meta=True):
        return [f[4] for f in self.run_check(*args, meta=meta)[1] if f[3] == rule]


class ReadOnlyReview(Foreign):
    """B-1, B-3, B-5: a review that needs no meta folder, a first draft of the meta, and the summary output."""

    FOREIGN = "---\ntitel: Kanban\neigenaar: Team\ntype: uitleg\nversie: 3\n---\n\n# Kanban\n\nKanban is een werkwijze.\n\n" \
              "![Het bord](img/bord.png)\n"

    def test_no_meta_runs_with_a_default_meta(self):
        self.write("kanban.md", self.FOREIGN)
        self.write("img/bord.png", "")
        code, found, err = self.run_check("--no-meta", meta=False)
        self.assertNotEqual(code, 2, err)
        self.assertIn("default meta in memory", err)
        self.assertTrue(any("Rename the keys" in f[4] and "'eigenaar' to 'owner'" in f[4] for f in found), found)
        self.assertFalse(any("no row in images.md" in f[4] for f in found), found)

    def test_a_missing_meta_folder_names_the_way_out(self):
        self.write("kanban.md", self.FOREIGN)
        code, _, err = self.run_check()
        self.assertEqual(code, 2)
        self.assertIn("--no-meta", err)

    def test_no_meta_is_for_the_page_run_only(self):
        self.write("kanban.md", self.FOREIGN)
        self.assertEqual(self.run_check("--no-meta", "--plan", meta=False)[0], 2)

    def test_write_meta_writes_a_first_draft_and_keeps_a_file(self):
        self.write("kanban.md", self.FOREIGN)
        out = self.root / "draft"
        self.assertEqual(self.run_check("--write-meta", str(out), meta=False)[0], 0)
        plan = (out / "plan.md").read_text(encoding="utf-8")
        self.assertIn("| kanban.md | explanation | Kanban |", plan)
        self.assertIn("| img/bord.png | illustration |", (out / "images.md").read_text(encoding="utf-8"))
        self.assertIn("| source_language | nl |", (out / "style.md").read_text(encoding="utf-8"))
        (out / "plan.md").write_text("mine", encoding="utf-8")
        self.run_check("--write-meta", str(out), meta=False)
        self.assertEqual((out / "plan.md").read_text(encoding="utf-8"), "mine")

    def test_summary_groups_each_rule(self):
        for i in range(3):
            self.write(f"p{i}.md", self.FOREIGN)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            try:
                pagecheck.main(["--profile", "end-user", "--no-meta", "--content", str(self.content), "--summary"])
            except SystemExit:
                pass
        text = out.getvalue()
        self.assertRegex(text, r"PC-FM error: \d+ on 3 file\(s\)")
        self.assertLessEqual(len([x for x in text.splitlines() if x.startswith("  ")]), 3 * len(
            [x for x in text.splitlines() if not x.startswith("  ")]))

    def test_missing_fields_are_one_finding_and_no_status_is_reported_alone(self):
        self.with_meta(pages=[("a.md", "how-to")])
        self.write("a.md", fm(description=None, owner=None, status=None, last_validated=None) + "Tekst.\n")
        found = [m for m in self.messages("PC-FM") if m.startswith("Front matter has no")]
        self.assertEqual(len(found), 1, found)
        self.assertIn("'status'", found[0])
        self.assertNotIn("last_validated", found[0])


class Types(Foreign):
    """B-4: an invalid type gives an error and never silences the type rules."""

    STEPS = "Lees dit.\n\n1. Open het bord.\n2. Kies een kaart.\n"

    def test_a_mapped_type_runs_the_type_rules(self):
        self.with_meta()
        self.write("a.md", fm(type="uitleg") + self.STEPS)
        found = self.run_check()[1]
        self.assertTrue(any(f[3] == "PC-FM" and "reads it as 'explanation'" in f[4] for f in found), found)
        self.assertTrue(any(f[3] == "PC-PARTS" and f[4].startswith("An explanation page has numbered steps") for f in found))

    def test_the_plan_gives_the_type_and_an_unknown_type_says_that_the_rules_did_not_run(self):
        self.with_meta(pages=[("a.md", "explanation")])
        self.write("a.md", fm(type="iets") + self.STEPS)
        self.assertIn("PC-PARTS", self.rules())
        self.with_meta()
        self.assertTrue(any("did not run" in m for m in self.messages("PC-FM")))

    def test_the_start_page_of_another_name_is_the_start_page(self):
        self.with_meta()
        self.write("00-start.md", fm(type=None, title="Welkom") + "Welkom bij het team.\n")
        self.assertTrue(any("start page needs a hero" in m for m in self.messages("PC-SHOT")))

    def test_the_h1_is_the_title_with_a_warning(self):
        self.with_meta()
        self.write("a.md", fm(title=None) + "# Een item maken\n\nTekst.\n")
        found = self.run_check()[1]
        self.assertTrue(any(f[2] == "warning" and "the H1 'Een item maken' is the title" in f[4] for f in found), found)
        self.assertFalse(any(f[3] == "PC-H1" or ("no 'title'" in f[4] and f[2] == "error") for f in found), found)


class Labels(Foreign):
    """B-6: a label that stays English on purpose, run-in headings, callouts, and code in a label."""

    def test_status_en_keeps_the_english_label(self):
        self.with_meta(labels=[("", "Backlog", "Bord", "tracker", "en", "")])
        self.write("a.md", fm() + "Het item staat in **Backlog**.\n")
        self.assertNotIn("PC-LABELS", self.rules())
        self.assertNotIn("PC-LABELS", self.rules("--release", "--pre"))

    def test_the_plan_warns_for_a_proposal_that_is_the_english_label(self):
        self.with_meta(labels=[("", "Ready", "Bord", "tracker", "OPEN-2", "Ready")])
        found = [f for f in self.run_check("--plan")[1] if f[3] == "PC-LABELS"]
        self.assertTrue(found and found[0][2] == "warning", found)

    def test_bold_that_is_no_label(self):
        self.with_meta(labels=[("Opslaan", "Save", "Item", "nl.json", "confirmed", ""),
                               ("Staat aan (wizardwoord on)", "On", "Wizard", "x", "confirmed", "")])
        self.write("a.md", fm() + "> **Let op**\n>\n> Dit kan niet terug.\n\n**Ready zeggen.** De PO zegt het.\n\n"
                   "Kies **Staat aan (wizardwoord `on`)** en **Opslaan**.\n")
        self.assertEqual(self.messages("PC-LABEL-NEW"), [])


class Pages(Foreign):
    """B-7, B-8, B-10, B-11, B-14, B-16: the page form of a foreign set."""

    BOX = "> **In het kort**\n>\n> **Doel:** werk zichtbaar maken.\n> **Voor wie:** teams.\n> **Wanneer:** altijd.\n" \
          "> **Vooraf nodig:** een bord.\n\n"

    def test_summary_box_as_a_blockquote_and_a_picture_before_it(self):
        self.with_meta(pages=[("p.md", "process")])
        self.write("p.md", fm(type="process", title="Kanban") + self.BOX + "## Het proces\n\nTekst.\n")
        self.assertEqual(self.messages("PC-SUMMARY"), [])
        self.write("p.md", fm(type="process", title="Kanban") + "![Bord](b.png)\n\n" + self.BOX)
        self.assertTrue(any(m.startswith("A picture comes before") for m in self.messages("PC-SUMMARY")))
        self.write("p.md", fm(type="process", title="Kanban") + "Tekst.\n")
        self.assertFalse(any("under the H1" in m for m in self.messages("PC-SUMMARY")))

    def test_legend_in_the_alt_text_and_a_round_of_the_owner(self):
        self.with_meta(images=[("ill.png", "illustration", "robot", "Een robot, de agent", "alt", "x", "2+1 owner", "pass")])
        self.write("ill.png", "")
        self.write("a.md", fm() + "![Een robot, de agent](ill.png)\n")
        self.assertEqual(self.messages("PC-IMG"), [])
        self.with_meta(images=[("ill.png", "illustration", "robot", "Een robot", "no", "x", "3", "pass")])
        self.assertTrue(any("2+1 owner" in m for m in self.messages("PC-IMG")))

    def test_roles_table_and_heading_of_another_name(self):
        self.with_meta(pages=[("p.md", "process"), ("h.md", "how-to")])
        roles = "| Rol | Nodig | Wat de rol doet in Kanban |\n|---|---|---|\n| Developer | Verplicht | Bouwt. |\n"
        self.write("p.md", fm(type="process", title="Kanban") + self.BOX + "## Het proces\n\nTekst.\n\n## Rollen\n\n" + roles)
        found = [f for f in self.run_check()[1] if f[3] == "PC-ROLES"]
        self.assertTrue(found and all(f[2] == "warning" for f in found), found)
        self.write("p.md", fm(type="process", title="Kanban") + self.BOX + "| Rol | Wie | Wat |\n|---|---|---|\n| A | B | C |\n")
        self.assertTrue(any("found 'rol | wie | wat'" in m for m in self.messages("PC-ROLES")))
        self.write("h.md", fm() + "## Stap voor stap\n\n1. Open het bord.\n")
        parts = [f for f in self.run_check()[1] if f[3] == "PC-PARTS" and "'## Stappen'" in f[4]]
        self.assertTrue(parts and all(f[2] == "warning" for f in parts), parts)

    def test_a_terminal_task_needs_no_screenshot(self):
        self.with_meta()
        steps = "".join(f"{i}. Typ `git pull`.\n" for i in range(1, 6))
        self.write("git.md", fm(title="Een branch bijwerken") + "## Stappen\n\n" + steps)
        self.assertNotIn("PC-SHOT", self.rules())
        self.write("ui.md", fm() + "## Stappen\n\n" + "".join(f"{i}. Kies **Opslaan**.\n" for i in range(1, 6)))
        self.assertIn("PC-SHOT", self.rules())

    def test_a_missing_image_file(self):
        self.with_meta(images=[("img/a.png", "screenshot", "none", "Het bord", "no", "x", "1", "pass")])
        self.write("sub/a.md", fm() + "![Het bord](img/a.png)\n")
        self.assertTrue(any("does not exist" in m for m in self.messages("PC-IMG-FILE")))
        self.write("sub/img/a.png", "")
        self.assertEqual(self.messages("PC-IMG-FILE"), [])

    def test_a_blocking_feature_with_a_section_of_a_page(self):
        self.with_meta(pages=[("howto/x.md", "how-to")], coverage=[("Je abonnement verloopt", "plan", "howto/x.md#abonnement", "")])
        self.assertNotIn("PC-COVER-BLOCK", {f[3] for f in self.run_check("--plan")[1]})


class Words(Foreign):
    """The check table of the feedback: PC-CODE-NAME, PC-CASE, PC-ORDER, PC-TERM-LINK, PC-HISTORY, PC-NA."""

    def test_code_names(self):
        self.with_meta(roles=[("ba", "Business Analyst", "rollen/ba.md")])
        self.write("a.md", fm() + "Een DevOps Engineer bouwt de weg.\n\nTyp `git reset --hard ORIG_HEAD`. Git zet ORIG_HEAD terug.\n")
        self.assertEqual(self.messages("PC-CODE-NAME"), [])
        self.write("a.md", fm() + "Een FooBar is fout.\n")
        self.assertEqual(len(self.messages("PC-CODE-NAME")), 1)

    def test_role_titles_keep_their_capitals(self):
        self.with_meta(roles=[("ba", "Business Analyst", "rollen/ba.md")])
        self.write("ba.md", fm(type="explanation", title="Business Analyst: wat je doet") + "Tekst.\n")
        self.assertEqual(self.messages("PC-CASE"), [])

    def test_order_skips_small_words_and_a_table_that_repeats(self):
        self.with_meta()
        body = "## Alle woorden\n\nZeg ja of nee. Het item staat in In progress.\n\n| Woord | Wat |\n|---|---|\n" \
               "| In progress (ontwerp en bouw) | bouwen |\n\n## Het woord of\n\nTekst.\n\n## Scrum\n\n| Kolom | Wat |\n" \
               "|---|---|\n| In progress | bouwen |\n| of | keuze |\n"
        self.write("r.md", fm(type="reference", title="Woorden") + body)
        self.assertEqual([m for m in self.messages("PC-ORDER") if "'of'" in m or "'In progress'" in m], [])

    def test_a_menu_line_needs_no_anchor(self):
        self.with_meta()
        self.write("a.md", fm() + "Lees verder: [Begrippen](naslag/begrippen.md) en [Statussen](naslag/s.md).\n")
        self.assertEqual(self.messages("PC-TERM-LINK"), [])
        self.write("a.md", fm() + "Lees in de [begrippen](naslag/begrippen.md) wat elk woord van het bord betekent.\n")
        self.assertEqual(len(self.messages("PC-TERM-LINK")), 1)

    def test_a_source_line_may_have_its_date(self):
        self.with_meta()
        self.write("a.md", fm() + "Bron: de procesbestanden, versie 20 december 2026.\n")
        self.assertEqual(self.messages("PC-HISTORY"), [])

    def test_not_applicable_names_the_matrix_form(self):
        self.with_meta()
        self.write("a.md", fm(type="reference") + "| Rol | Kanban |\n|---|---|\n| Tester | Niet van toepassing |\n")
        self.assertTrue(any("'–'" in m for m in self.messages("PC-NA")))


class DemoGaps(Foreign):
    """The faults that the reviewers found on the Dutch demo pages of run 3: two actions in a step, actions as
    bullets, and a glossary term without a row in Terms."""

    def test_two_actions_in_one_step(self):
        self.with_meta()
        self.write("a.md", fm() + "## Stappen\n\n1. Geef het kind de beloning, en kies **Gegeven**.\n")
        self.assertEqual(len(self.messages("PC-STEP-ONE")), 1)
        self.write("a.md", fm() + "## Stappen\n\n1. Kies **Gegeven**.\n2. Kies het kind en de dag.\n")
        self.assertEqual(self.messages("PC-STEP-ONE"), [])
        self.write("a.md", fm() + "## Stappen\n\n1. Open de klus:\n   - Kies **Ja**.\n   - Kies **Nee**.\n")
        self.assertEqual(len(self.messages("PC-STEP-ONE")), 1)

    def test_bullets_after_a_choice_are_options(self):
        """Fresh review, finding 7: the reader does one of the bullets, so they are no second action."""
        self.with_meta()
        for intro in ("Kies een van deze:", "Do one of these:", "Kies wat past, ja of nee:"):
            self.write("a.md", fm() + f"## Stappen\n\n1. {intro}\n   - Kies **Ja**.\n   - Kies **Nee**.\n")
            self.assertEqual(self.messages("PC-STEP-ONE"), [], intro)

    def test_a_glossary_term_has_a_row_in_terms(self):
        self.with_meta(terms=[("Klus", "Chore", "Een taak.", "no", "")])
        self.write("g.md", fm(type="glossary", title="Begrippen") + "## Klus\n\nEen taak.\n\n## Dagenreeks\n\nDagen op rij.\n")
        found = self.messages("PC-TERMS")
        self.assertTrue(any("'Dagenreeks'" in m for m in found) and not any("'Klus'" in m for m in found), found)


class ReviewFindings(Foreign):
    """The findings of the fresh review of the pagecheck side that were left open: 4 (summary total), 9 (image row
    match), and 14 (the quote of PC-REPEAT)."""

    def test_summary_gives_the_pages_without_a_type(self):
        for i in range(2):
            self.write(f"p{i}.md", "---\ntitle: Pagina\n---\n\nTekst.\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            try:
                pagecheck.main(["--profile", "end-user", "--no-meta", "--content", str(self.content), "--summary"])
            except SystemExit:
                pass
        self.assertIn("Pages without a type: 2", out.getvalue())

    def test_an_image_row_needs_the_full_path_when_two_rows_end_the_same(self):
        self.with_meta(images=[("kids/img/a.png", "illustration", "", "Kind", "", "x", "1", "pass"),
                               ("parents/img/a.png", "illustration", "", "Ouder", "", "x", "1", "pass")])
        self.write("kids/img/a.png", "")
        self.write("parents/img/a.png", "")
        self.write("kids/p.md", fm() + "![Kind](img/a.png)\n")
        self.assertEqual([m for m in self.messages("PC-IMG") if "no row" in m], [])
        self.write("kids/p.md", fm() + "![Kind](a.png)\n")
        self.write("kids/a.png", "")
        found = [m for m in self.messages("PC-IMG") if "no row" in m]
        self.assertTrue(found and "match only by the end" in found[0], found)

    def test_repeat_quote_is_cut_at_a_word(self):
        self.assertEqual(pagecheck.rules.short("Een zin die " + "heel " * 30 + "lang is.", 30), "Een zin die heel heel heel ...")
        self.assertEqual(pagecheck.rules.short("Kort.", 30), "Kort.")


class Search(Foreign):
    def test_the_message_names_the_synonym_row(self):
        self.with_meta(pages=[("a.md", "how-to")])
        self.write("task-test.md", "# Task test\n\n" + table(
            "Questions", ["id", "audience", "kind", "question", "answer_page", "answer_step", "search"],
            ("Q1", "teamlid", "task", "Hoe maak ik een item?", "a.md", "Stappen", "item maken")) + table(
            "Synonyms", ["word", "synonyms"], ("item", "kaartje")), self.meta)
        self.write("a.md", fm(search_terms="item, maken, hoe maak ik een item") + "Een item maken.\n")
        self.assertTrue(any("Synonyms row 'item'" in m for m in self.messages("PC-SEARCH")))


class Tools(unittest.TestCase):
    """B-9 diagram.py, B-15 and the owner decision of mdxstrip.py, and foreignset.py."""

    def test_diagram_spec_with_type_and_a_scrolled_inline_svg(self):
        self.assertIn("'type' is 'board'", diagram.validate({"type": "board", "title": "Bord"})[0][1])
        with tempfile.TemporaryDirectory() as d:
            svg = pathlib.Path(d) / "a.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 1010 200" width="1010">'
                           '<title>T</title><desc>D</desc><rect width="1010" height="200" fill="var(--bg)"/>'
                           '<text font-size="13">Kolom</text></svg>', encoding="utf-8")
            plain = {r for r, _ in diagram.check_svg(svg, 358)}
            self.assertTrue({"DG-WIDTH", "DG-VAR", "DG-TEXT"} <= plain, plain)
            self.assertEqual({r for r, _ in diagram.check_svg(svg, 358, inline=True, scroll=True)}, set())

    def test_mdxstrip_masks_confirmed_labels_and_blanks_tables(self):
        labels = "## Labels\n\n| label_nl | label_en | screen | source | status | proposal |\n|---|---|---|---|---|---|\n" \
                 "| Ik doe dit nu | I'll do this now | Klus | x | confirmed | |\n| Open | Opened | Klus | x | OPEN-2 | |\n" \
                 "|  | `We'll see` | Klus | x | OPEN-2 | We zien het |\n"
        page = "Tap **I'll do this now** or **Opened**.\n\n| a | b |\n\nTap **We'll see** or **We zien het**.\n"
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "labels.md").write_text(labels, encoding="utf-8")
            (pathlib.Path(d) / "p.md").write_text(page, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                mdxstrip.main(["--labels", str(pathlib.Path(d) / "labels.md"), "--no-tables", str(pathlib.Path(d) / "p.md")])
        self.assertEqual(out.getvalue().splitlines(), ["Tap **Label** or **Opened**.", "", "", "", "Tap **Label** or **We zien het**."])

    def test_foreignset(self):
        self.assertEqual(foreignset.callout("> **Let op**")[0], "caution")
        self.assertIsNone(foreignset.callout("> **Ready zeggen.** De PO zegt het."))
        mapped = foreignset.map_front_matter({"type": "naslag", "eigenaar": "x"}, {"type": 2, "eigenaar": 3}, "", "",
                                             pagecheck.rules.TYPES)
        self.assertEqual((mapped[0]["owner"], mapped[3]), ("x", ("naslag", "reference")))
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "00-start.md").write_text("x", encoding="utf-8")
            path, note = foreignset.find_start(d)
            self.assertEqual((path.name, bool(note)), ("00-start.md", True))


if __name__ == "__main__":
    unittest.main()
