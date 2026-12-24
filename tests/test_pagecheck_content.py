"""Tests for plugins/dev-docs/shared/pagecheck_content.py (dev-docs 2.4.0).

Run: python3 -m unittest tests.test_pagecheck_content. Each rule fires on its match example and not on its
no-match example, in Dutch and in English: the results list of a tutorial (PC-OUTCOMES), the order and the breaking
changes of release notes (PC-CL-ORDER, PC-CL-BREAK), the index and the end of a reference page (PC-REF-INDEX,
PC-END), a tutorial track (PC-PLAN-TRACK, PC-TRACK-NEXT), version labels (PC-SINCE), writer's notes
(PC-WRITER-NOTE), terms (PC-TERM-ORDER, PC-TERM-FIRST), the glossary (PC-GLOSS-ORDER, PC-GLOSS-LOOP), count
claims (PC-COUNT), and signs that the page explains (PC-IMG with legend 'page').
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import PLAN, Fixture, page, style, table, TERMS  # noqa: E402

COLS = ["path", "type", "title", "section", "audience", "owner", "writer", "process", "status", "old_paths", "reader",
        "translate", "track"]
TUT_NL = "Je zet het bord klaar voor je team.\n\n{}## Voorbereiding\nJe hebt een account nodig.\n## Het bord maken\n" \
         "1. Kies **Nieuw item**.\n2. Typ de titel.\n## Volgende stappen\n- [Een item maken](../kanban/een-item-maken.md)\n"
TUT_EN = "You set up the board for your team.\n\n{}## Before you start\nYou need an account.\n## Make the board\n" \
         "1. Select **New item**.\n2. Type the title.\n## Next steps\n- [Create an item](../kanban/een-item-maken.md)\n"
LEARN_NL = "## Wat je leert\n- Een bord maken.\n- Een item toevoegen.\n- Je team uitnodigen.\n\n"
LEARN_EN = "## What you will learn\n- Create a board.\n- Add an item.\n- Invite your team.\n\n"


def row(path, kind, title, section, writer, track=""):
    return (path, kind, title, section, "end-user", "Docs", writer, "", "draft", "", "", "", track)


class Content(Fixture):
    def found(self, rel, text, *args):
        self.write(self.content / rel, text)
        return {(f[3], f[2]) for f in self.run_check(*args, paths=[rel])[1]}

    def assert_rule(self, rel, text, rule, severity, *args):
        self.assertIn((rule, severity), self.found(rel, text, *args))

    def assert_no_rule(self, rel, text, rule, *args):
        self.assertNotIn(rule, {r for r, _ in self.found(rel, text, *args)})

    # PC-OUTCOMES ---------------------------------------------------------------
    def test_tutorial_starts_with_its_results(self):
        nl, en = "aan-de-slag/je-eerste-bord.md", "en/aan-de-slag/je-eerste-bord.md"
        tut = lambda body, lang="nl": page("Je eerste bord maken" if lang == "nl" else "Make your first board",  # noqa: E731
                                           "tutorial", body, lang=lang, **({"source_commit": "3f2c1ab"} if lang == "en" else {}))
        self.assert_rule(nl, tut(TUT_NL.format("")), "PC-OUTCOMES", "error")
        self.assert_no_rule(nl, tut(TUT_NL.format(LEARN_NL)), "PC-OUTCOMES")
        self.assert_rule(en, tut(TUT_EN.format(""), "en"), "PC-OUTCOMES", "error")
        self.assert_no_rule(en, tut(TUT_EN.format(LEARN_EN), "en"), "PC-OUTCOMES")
        late = TUT_NL.format("").replace("## Het bord maken", LEARN_NL + "## Het bord maken")
        self.assert_rule(nl, tut(late), "PC-OUTCOMES", "error")  # after "Voorbereiding"
        seven = LEARN_NL.replace("\n\n", "\n" + "".join(f"- Stap {i} doen.\n" for i in range(4)) + "\n")
        self.assert_rule(nl, tut(TUT_NL.format(seven)), "PC-OUTCOMES", "warning")
        self.assert_rule(nl, tut(TUT_NL.format(LEARN_NL.replace("Een bord maken.", "Over het bord."))), "PC-OUTCOMES", "warning")
        self.assert_rule(en, tut(TUT_EN.format(LEARN_EN.replace("Create a board.", "The board."), "en"), "en"),
                         "PC-OUTCOMES", "warning")

    def test_a_tutorial_for_a_child_needs_no_results_list(self):
        body = "## Stappen\n1. Kies **Nieuw item**.\n2. Typ de titel.\n"
        self.assert_no_rule("kinderen/een-bord.md", page("Een bord maken", "tutorial", body, reader="child"), "PC-OUTCOMES")

    # PC-CL-ORDER and PC-CL-BREAK ----------------------------------------------------
    def test_release_notes_newest_first_with_a_date(self):
        rel, en = "wat-is-er-nieuw/index.md", "en/changelog.md"
        new = lambda body: page("Wat is er nieuw", "whats-new", body)  # noqa: E731
        log = lambda body: page("Changelog", "changelog", body, lang="en", source_commit="3f2c1ab")  # noqa: E731
        good_nl = "## 2 december 2026\nJe kunt een item blokkeren.\n\n## 4 november 2026\nJe kunt items importeren.\n"
        bad_nl = "## 4 november 2026\nJe kunt items importeren.\n\n## 2 december 2026\nJe kunt een item blokkeren.\n"
        self.assert_rule(rel, new(bad_nl), "PC-CL-ORDER", "error")
        self.assert_no_rule(rel, new(good_nl), "PC-CL-ORDER")
        good_en = "## [Unreleased]\n\n## [1.3.0] - 2026-11-18\n### Added\n- Filters.\n\n## [1.2.0] - 2026-11-04\n### Fixed\n- Search.\n"
        bad_en = "## [1.2.0] - 2026-11-04\n### Fixed\n- Search.\n\n## [1.3.0] - 2026-11-18\n### Added\n- Filters.\n"
        self.assert_rule(en, log(bad_en), "PC-CL-ORDER", "error")
        self.assert_no_rule(en, log(good_en), "PC-CL-ORDER")
        self.assert_rule(en, log("## 1.3.0\n### Added\n- Filters.\n"), "PC-CL-ORDER", "warning")  # no date
        self.assert_no_rule(en, log("## 1.3.0\n\n2026-11-18\n\n### Added\n- Filters.\n"), "PC-CL-ORDER")  # date under it

    def test_breaking_change_comes_first_with_a_label(self):
        en, rel = "en/changelog.md", "wat-is-er-nieuw/index.md"
        log = lambda body: page("Changelog", "changelog", body, lang="en", source_commit="3f2c1ab")  # noqa: E731
        late = "## [2.0.0] - 2026-12-02\n### Added\n- Filters.\n### Changed\n- **Breaking:** a list returns 50 items.\n"
        first = "## [2.0.0] - 2026-12-02\n### Action required\n- **Breaking:** a list returns 50 items.\n### Added\n- Filters.\n"
        self.assert_rule(en, log(late), "PC-CL-BREAK", "warning")
        self.assert_no_rule(en, log(first), "PC-CL-BREAK")
        self.assert_rule(en, log("## [2.0.0] - 2026-12-02\n### Changed\n- A breaking change: a list returns 50 items.\n"),
                         "PC-CL-BREAK", "warning")  # no label
        new = lambda body: page("Wat is er nieuw", "whats-new", body)  # noqa: E731
        late_nl = "## 2 december 2026\n### Items blokkeren\nJe kunt een item blokkeren.\n### Actie nodig\nZet je filters opnieuw.\n"
        first_nl = "## 2 december 2026\n### Actie nodig\nZet je filters opnieuw.\n### Items blokkeren\nJe kunt een item blokkeren.\n"
        self.assert_rule(rel, new(late_nl), "PC-CL-BREAK", "warning")
        self.assert_no_rule(rel, new(first_nl), "PC-CL-BREAK")

    # PC-REF-INDEX and PC-END ------------------------------------------------------
    def test_long_reference_page_starts_with_an_index(self):
        rel = "naslag/instellingen.md"
        entries = "".join(f"## Instelling {i}\nDe waarde van instelling {i}.\n" for i in range(9))
        index = "| Instelling | Wat het doet |\n|---|---|\n| Instelling 0 | De eerste. |\n\n"
        end = "## Zie ook\n- [Rollen](rollen.md)\n"
        ref = lambda body, lang="nl", **x: page("Instellingen" if lang == "nl" else "Settings", "reference", body, lang=lang, **x)  # noqa: E731
        self.assert_rule(rel, ref("Elke instelling van het bord.\n\n" + entries + end), "PC-REF-INDEX", "warning")
        self.assert_no_rule(rel, ref("Elke instelling van het bord.\n\n" + index + entries + end), "PC-REF-INDEX")
        en = entries.replace("Instelling", "Setting").replace("De waarde van", "The value of")
        self.assert_rule("en/" + rel, ref("Each setting of the board.\n\n" + en + "## Related\n- [Roles](rollen.md)\n", "en",
                                          source_commit="3f2c1ab"), "PC-REF-INDEX", "warning")

    def test_reference_page_ends_with_a_way_on(self):
        rel = "naslag/statussen.md"
        ref = lambda body, lang="nl", **x: page("Statussen" if lang == "nl" else "Statuses", "reference", body, lang=lang, **x)  # noqa: E731
        table_nl = "Elke status van een item.\n\n| Status | Betekenis |\n|---|---|\n| **Open** | Nog niet begonnen. |\n"
        self.assert_rule(rel, ref(table_nl), "PC-END", "warning")
        self.assert_no_rule(rel, ref(table_nl + "\n## Zie ook\n- [Een item maken](../kanban/een-item-maken.md)\n"), "PC-END")
        self.assert_no_rule(rel, ref(table_nl + "\nLees ook [Een item maken](../kanban/een-item-maken.md).\n"), "PC-END")
        table_en = "Each status of an item.\n\n| Status | Meaning |\n|---|---|\n| **Open** | Not started. |\n"
        self.assert_rule("en/" + rel, ref(table_en, "en", source_commit="3f2c1ab"), "PC-END", "warning")
        self.assert_no_rule("en/" + rel, ref(table_en + "\n## Related\n- [Create an item](../kanban/een-item-maken.md)\n",
                                             "en", source_commit="3f2c1ab"), "PC-END")

    # PC-PLAN-TRACK and PC-TRACK-NEXT ---------------------------------------------------
    def plan(self, *rows):
        self.write_meta("plan.md", "# Plan\n\n" + table("Pages", COLS, *rows))
        return {(f[3], f[2]) for f in self.run_check("--plan")[1]}

    def test_track_pages_follow_each_other(self):
        a = row("les/een.md", "tutorial", "Een bord maken", "Aan de slag", "doc-tutorial", "start")
        b = row("les/twee.md", "tutorial", "Een item maken", "Aan de slag", "doc-tutorial", "start")
        c = row("les/drie.md", "tutorial", "Het team uitnodigen", "Aan de slag", "doc-tutorial", "start")
        other = row("les/los.md", "how-to", "Een filter zetten", "Aan de slag", "doc-howto")
        self.assertNotIn("PC-PLAN-TRACK", {r for r, _ in self.plan(a, b, c, other)})
        self.assertIn(("PC-PLAN-TRACK", "error"), self.plan(a, b, other, c))  # a gap
        moved = c[:3] + ("Taken",) + c[4:]
        self.assertIn(("PC-PLAN-TRACK", "error"), self.plan(a, b, moved))  # two sections
        loose = [r[:-1] + ("",) for r in (a, b, c)]
        self.assertIn(("PC-PLAN-TRACK", "warning"), self.plan(*loose))  # 3 tutorials in a row and no track
        self.assertNotIn("PC-PLAN-TRACK", {x for x, _ in self.plan(*[r[:-1] + ("no",) for r in (a, b, c)])})

    def test_a_plan_without_the_track_column_stays_valid(self):
        self.assertNotIn("PC-PLAN-TRACK", {f[3] for f in self.run_check("--plan")[1]})
        self.assertIn("| translate |", PLAN)

    def test_a_track_page_links_to_the_next_page(self):
        a = row("les/een.md", "tutorial", "Een bord maken", "Aan de slag", "doc-tutorial", "start")
        b = row("les/twee.md", "tutorial", "Een item maken", "Aan de slag", "doc-tutorial", "start")
        self.plan(a, b)
        body = TUT_NL.format(LEARN_NL)
        tut = lambda text: page("Een bord maken", "tutorial", text)  # noqa: E731
        self.assert_rule("les/een.md", tut(body), "PC-TRACK-NEXT", "error")
        self.assert_no_rule("les/een.md", tut(body + "- [Een item maken](twee.md)\n"), "PC-TRACK-NEXT")
        self.assert_no_rule("les/twee.md", tut(body), "PC-TRACK-NEXT")  # the last page
        en = TUT_EN.format(LEARN_EN)
        self.assert_rule("en/les/een.md", page("Make a board", "tutorial", en, lang="en", source_commit="3f2c1ab"),
                         "PC-TRACK-NEXT", "error")

    # PC-SINCE ---------------------------------------------------------------------
    def versions(self, n):
        text = (self.meta / "style.md").read_text(encoding="utf-8")
        self.write_meta("style.md", text.replace("| names |", f"| live_versions | {n} |\n| names |"))

    def test_version_label_names_the_version(self):
        rel = "kanban/een-item-maken.md"
        old = (self.content / rel).read_text(encoding="utf-8")
        new = old.replace("Het item staat in de kolom Backlog.", "Het item staat in de kolom Backlog. **Nieuw**")
        since = old.replace("Het item staat in de kolom Backlog.", "Het item staat in de kolom Backlog. Sinds versie 4.2.")
        self.assert_no_rule(rel, new, "PC-SINCE")  # one live version: no label rule
        self.versions(2)
        self.assert_rule(rel, new, "PC-SINCE", "error")
        found = self.found(rel, since)
        self.assertNotIn("PC-SINCE", {r for r, _ in found})
        self.assertNotIn("PC-HISTORY", {r for r, _ in found})  # a version label is allowed with live_versions
        en = (self.content / "en" / rel).read_text(encoding="utf-8")
        self.assert_rule("en/" + rel, en.replace("The item is in the column Backlog.", "New: the item is in the column Backlog."),
                         "PC-SINCE", "error")
        self.assert_no_rule("en/" + rel, en.replace("The item is in the column Backlog.",
                                                    "Since version 4.2, the item is in the column Backlog."), "PC-SINCE")

    def test_each_page_names_its_version(self):
        rel = "kanban/index.md"
        self.versions(2)
        text = (self.content / rel).read_text(encoding="utf-8")
        self.assert_rule(rel, text, "PC-SINCE", "error")
        self.assert_no_rule(rel, text.replace("status: draft", "status: draft\napplies_to: Planbord 4.1, 4.2"), "PC-SINCE")

    # PC-WRITER-NOTE ----------------------------------------------------------------
    def test_no_writer_note_in_reader_text(self):
        rel = "kanban/een-item-maken.md"
        old = "Het item staat in de kolom Backlog."
        self.check_note(rel, old, "Wij vonden dat het item in de kolom Backlog staat.")
        self.check_note(rel, old, "Het item staat in de kolom Backlog (open vraag in het ontwerp).")
        self.check_note("en/" + rel, "The item is in the column Backlog.", "The item is in the column Backlog. This is still an open question.")
        self.check_note("en/" + rel, "The item is in the column Backlog.", "We found that the item is in the column Backlog.")
        text = (self.content / rel).read_text(encoding="utf-8")  # an open question as a step of the work is no note
        self.assert_no_rule(rel, text.replace(old, "Bij een open vraag beslist de productowner."), "PC-WRITER-NOTE")

    def check_note(self, rel, old, new):
        text = (self.content / rel).read_text(encoding="utf-8")
        self.assert_rule(rel, text.replace(old, new), "PC-WRITER-NOTE", "error")
        self.assert_no_rule(rel, text, "PC-WRITER-NOTE")
        self.write(self.content / rel, text)

    # PC-TERM-ORDER and PC-TERM-FIRST -------------------------------------------------
    def glossary(self, *entries, lang="nl"):
        glossary_row = "| naslag/woordenlijst.md | glossary | Begrippen | Naslag | end-user | Docs | doc-reference |  | draft |  |  |  |"
        self.write_meta("plan.md", PLAN.replace("\n\n## Roles", "\n" + glossary_row + "\n\n## Roles", 1))
        body = "Deze lijst geeft de woorden van het bord.\n\n" + "".join(f"## {t}\n{d}\n\n" for t, d in entries)
        path = ("en/" if lang == "en" else "") + "naslag/woordenlijst.md"
        self.write(self.content / path, page("Begrippen" if lang == "nl" else "Glossary", "glossary", body, lang=lang,
                                             **({"source_commit": "3f2c1ab"} if lang == "en" else {})))
        return path

    def test_term_before_its_definition(self):
        self.write_meta("style.md", style("nl", "je", "nl=kies, en=select", TERMS + [("swimlane", "swimlane", "Een rij.", "no", "")]))
        self.verify()
        rel = "kanban/een-item-maken.md"
        text = (self.content / rel).read_text(encoding="utf-8")
        late = text.replace("Je hebt een project nodig.", "Zet het item in een swimlane.").replace(
            "Het item staat in de kolom Backlog.", "**Swimlane**: een rij op het bord.")
        first = text.replace("Je hebt een project nodig.", "**Swimlane**: een rij op het bord. Zet het item in een swimlane.")
        self.assert_rule(rel, late, "PC-TERM-ORDER", "warning")
        self.assert_no_rule(rel, first, "PC-TERM-ORDER")
        en = (self.content / "en" / rel).read_text(encoding="utf-8")
        late_en = en.replace("You need a project.", "Put the item in a swimlane.").replace(
            "The item is in the column Backlog.", "**Swimlane**: a row on the board.")
        self.assert_rule("en/" + rel, late_en, "PC-TERM-ORDER", "warning")

    def test_glossary_term_is_linked_at_first_use(self):
        self.glossary(("Dagenreeks", "Het aantal dagen achter elkaar."), ("Three amigos", "Een overleg van drie rollen."))
        rel = "kanban/een-item-maken.md"
        text = (self.content / rel).read_text(encoding="utf-8")
        bare = text.replace("Je hebt een project nodig.", "Je ziet je dagenreeks bovenaan.")
        linked = text.replace("Je hebt een project nodig.", "Je ziet je [dagenreeks](../naslag/woordenlijst.md#dagenreeks) bovenaan.")
        self.assert_rule(rel, bare, "PC-TERM-FIRST", "warning")
        self.assert_no_rule(rel, linked, "PC-TERM-FIRST")
        self.glossary(("Streak", "The number of days in a row."), lang="en")
        en = (self.content / "en" / rel).read_text(encoding="utf-8")
        self.assert_rule("en/" + rel, en.replace("You need a project.", "You see your streak at the top."), "PC-TERM-FIRST", "warning")

    # PC-GLOSS-ORDER and PC-GLOSS-LOOP ------------------------------------------------
    def test_glossary_in_alphabetical_order(self):
        path = self.glossary(("Beloning", "Iets leuks."), ("Abonnement", "De afspraak."))
        self.assertIn(("PC-GLOSS-ORDER", "warning"), self.found(path, (self.content / path).read_text(encoding="utf-8")))
        path = self.glossary(("Abonnement", "De afspraak."), ("Beloning", "Iets leuks."), ("Één klus", "Een klus."))
        self.assert_no_rule(path, (self.content / path).read_text(encoding="utf-8"), "PC-GLOSS-ORDER")
        path = self.glossary(("Streak", "Days in a row."), ("Reward", "Something nice."), lang="en")
        self.assertIn(("PC-GLOSS-ORDER", "warning"), self.found(path, (self.content / path).read_text(encoding="utf-8")))

    def test_glossary_rows_do_not_point_to_each_other(self):
        loop = (("Klus", "Niet gebruiken. Gebruik [taak](#taak)."), ("Taak", "Niet gebruiken. Gebruik **klus**."))
        path = self.glossary(*loop)
        self.assertIn(("PC-GLOSS-LOOP", "error"), self.found(path, (self.content / path).read_text(encoding="utf-8")))
        path = self.glossary(("Klus", "Werk in huis."), ("Taak", "Niet gebruiken. Gebruik [klus](#klus)."))
        self.assert_no_rule(path, (self.content / path).read_text(encoding="utf-8"), "PC-GLOSS-LOOP")
        path = self.glossary(("Chore", "Do not use. Use **task**."), ("Task", "Do not use. Use [chore](#chore)."), lang="en")
        self.assertIn(("PC-GLOSS-LOOP", "error"), self.found(path, (self.content / path).read_text(encoding="utf-8")))

    def test_glossary_table_with_a_do_not_use_column(self):
        path = self.glossary()
        head = (self.content / path).read_text(encoding="utf-8")
        rows = lambda *r: "| Begrip | Betekenis | Niet gebruiken |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in r)  # noqa: E731
        loop = head + rows(("Klus", "Werk in huis.", "taak"), ("Taak", "Een deel van een klus.", "klus"))
        self.assertIn(("PC-GLOSS-LOOP", "error"), self.found(path, loop))
        qualified = head + rows(("Label", "Een woord op een kaart.", "tag"), ("Tag", "Een naam van een versie.", "label (in git)"))
        self.assertIn(("PC-GLOSS-LOOP", "error"), self.found(path, qualified))
        self.assert_no_rule(path, head + rows(("Klus", "Werk in huis.", "taak, karwei"), ("Punten", "Wat je krijgt.", "")), "PC-GLOSS-LOOP")
        self.assertIn(("PC-GLOSS-ORDER", "warning"), self.found(path, head + rows(("Taak", "x.", ""), ("Klus", "y.", ""))))
        groups = head + "## Woorden van het bord\n\n" + rows(("Kolom", "x.", "")) + "\n## Git\n\n" + rows(("Branch", "y.", ""))
        self.assert_no_rule(path, groups, "PC-GLOSS-ORDER")  # each table is its own group

    # PC-COUNT -------------------------------------------------------------------
    def test_count_in_the_text_matches_the_list(self):
        rel, old = "kanban/index.md", "Het bord heeft vier kolommen. Het werk gaat van links naar rechts."
        text = (self.content / rel).read_text(encoding="utf-8")
        lines = lambda n: "".join(f"- Deel {i}.\n" for i in range(n))  # noqa: E731
        self.assert_rule(rel, text.replace(old, old + "\n\nHet bord heeft vijf delen:\n\n" + lines(6)), "PC-COUNT", "warning")
        self.assert_no_rule(rel, text.replace(old, old + "\n\nHet bord heeft vijf delen:\n\n" + lines(5)), "PC-COUNT")
        rows = lambda n: "| Moment | Wat |\n|---|---|\n" + "".join(f"| M{i} | Iets. |\n" for i in range(n))  # noqa: E731
        self.assert_rule(rel, text.replace(old, old + "\n\nEr zijn drie vaste momenten:\n\n" + rows(5)), "PC-COUNT", "warning")
        en_rel = "en/kanban/index.md"
        en = (self.content / en_rel).read_text(encoding="utf-8")
        claim = "The board has four columns. The work moves from left to right."
        self.assert_rule(en_rel, en.replace(claim, "The board has three columns:\n\n" + lines(4)), "PC-COUNT", "warning")
        self.assert_no_rule(en_rel, en.replace(claim, "The board has four columns:\n\n" + lines(4)), "PC-COUNT")

    # PC-IMG with legend 'page' -------------------------------------------------------
    def test_signs_explained_on_the_page(self):
        self.write_meta("images.md", "# Images\n\n" + table(
            "Images", ["file", "kind", "signs", "alt", "legend", "source", "rounds", "verdict"],
            ("img/bord.svg", "diagram", "kolom, kaart", "Het bord", "yes", "bord.json", "1", "pass"),
            ("img/rebase.svg", "diagram", "none", "Twee branches", "no", "rebase.json", "2", "pass"),
            ("img/robot.png", "illustration", "zeshoek", "Een robot", "page", "robot.json", "1", "pass")))
        rel, old = "kanban/index.md", "Het bord heeft vier kolommen. Het werk gaat van links naar rechts."
        text = (self.content / rel).read_text(encoding="utf-8")
        pic = old + "\n\n![Een robot](../img/robot.png)\n"
        self.assertIn("PC-IMG", {r for r, _ in self.found(rel, text.replace(old, pic))})
        signs = pic + "\n## Tekens in de beelden\nDe zeshoek is een besluit van een mens.\n"
        self.assert_no_rule(rel, text.replace(old, signs), "PC-IMG")


if __name__ == "__main__":
    unittest.main()
