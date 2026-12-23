"""Tests for the sidebar groups, the draft bar, and the review loop of doc-site (Package Q6 of dev-docs 2.4.0; continues test_sitecheck_rules.py)."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills" / "doc-site"
                       / "scripts"))
import sitecheck_rules as rules  # noqa: E402

# ---------- Package Q6 of dev-docs 2.4.0 (demo 4): the sidebar groups, the draft bar, the review loop ----------
Q6_SKILL = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills" / "doc-site"


def q6_text(path):
    return path.read_text(encoding="utf-8")


class DraftBar(unittest.TestCase):
    """S4 (review B 2 and 4, C P1): one draft bar in a preview build, no badge on each page."""

    def test_the_preview_build_shows_one_bar_and_no_badge(self):
        title = q6_text(Q6_SKILL / "assets" / "base" / "src" / "components" / "PageTitle.astro")
        self.assertIn("process.env.DOCS_SHOW_DRAFTS === '1'", title)
        self.assertIn("data-ds-draft-bar", title)
        self.assertNotIn("ds-badge--draft", title)
        self.assertLess(title.index("data-ds-draft-bar"), title.index("data.type !== 'start'"))  # also on the start page
        for lang in ("nl", "en"):
            self.assertIn("ds.draftBar", json.loads(q6_text(Q6_SKILL / "assets" / "base" / "src" / "content" / "i18n" / f"{lang}.json")))

    def test_a_release_build_with_the_bar_fails(self):
        found = rules.check_release('<p class="ds-draft-bar" data-ds-draft-bar>Concept</p>', [], True)
        self.assertEqual([f[2] for f in found], ["A33"])
        self.assertEqual(rules.check_release('<p data-ds-draft-bar>x</p>', [], False), [])


class SidebarGroups(unittest.TestCase):
    """S5 (review C P6, run 2): a section of 2 or more pages is a group; a section of one page is a direct link."""

    PLAN = ("# Plan\n\n## Pages\n\n| path | title | type | section | reader |\n|---|---|---|---|---|\n"
            "| taken/a.md | A | how-to | Taken | adult |\n| taken/b.md | B | how-to | Taken | adult |\n"
            "| naslag/s.md | Statussen | reference | Naslag | adult |\n")

    def test_a_section_of_one_page_is_a_direct_link(self):
        import scaffold_plan as splan  # noqa: PLC0415
        items, data = splan.sidebar(splan.rows(self.PLAN))
        self.assertEqual(["items" in i for i in items], [True, False], items)
        self.assertEqual(items[1]["link"], "/naslag/s/")
        self.assertEqual([g["small"] for g in data["groups"]], [False, True])  # one page: no overview page

    def test_a29_passes_a_direct_link_of_a_section_of_one_page(self):
        import sitecheck_nav as nav  # noqa: PLC0415
        html = ('<ul class="top-level"><li><details><summary><span class="large">Taken</span></summary>'
                '<a href="/taken/a/">A</a><a href="/taken/b/">B</a></details></li>'
                '<li><a href="/naslag/s/">Statussen</a></li></ul></nav>')
        self.assertEqual(nav.check_order(html, self.PLAN), [])

    def test_a29_fails_on_a_loose_link_of_a_section_of_two_pages(self):
        import sitecheck_nav as nav  # noqa: PLC0415
        html = ('<ul class="top-level"><li><details><summary><span class="large">Taken</span></summary>'
                '<a href="/taken/a/">A</a></details></li><li><a href="/taken/b/">B</a></li>'
                '<li><a href="/naslag/s/">Statussen</a></li></ul></nav>')
        found = nav.check_order(html, self.PLAN)
        self.assertEqual([f[2] for f in found], ["A29"])
        self.assertIn("the group ''", found[0][3])


class ReviewLoop(unittest.TestCase):
    """S6 (D11, review A M4, C P7): a fixed reviewer set with a design log, a bar of 2.7, Identity 3."""

    def test_section_9_and_step_7(self):
        rules_md = q6_text(Q6_SKILL / "references" / "site-rules.md")
        for words in ("Identity scores 3, and the average of the 9 criteria is 2.7 or more", "**The fixed reviewer set.**",
                      "design-log.md", "never undoes a fix of the log", "**A stalled average.**", "Design log: <path",
                      '"Batches of 2" in `gates.md`'):
            self.assertIn(words, rules_md)
        self.assertIn("not `surface`: the hero never has the surface of the cards (TELL-12)", rules_md)
        skill = q6_text(Q6_SKILL / "SKILL.md")
        self.assertIn('in batches of 2 ("Batches of 2" in `gates.md`)', skill)
        self.assertIn("the next brief names the weakest criterion", skill)
        self.assertIn("B17,B18", skill)  # D13: the step-6 list has B17, and B18
        self.assertLess(len(skill.encode("utf-8")), 20000)


if __name__ == "__main__":
    unittest.main()
