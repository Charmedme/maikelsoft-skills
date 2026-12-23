"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitecheck.py: the site checks.

Run: python3 -m unittest discover -s tests

build_site() writes a small fixture site: 3 Dutch pages and a 404 page in dist/,
the sitemap, robots.txt, the Pagefind entry, the CSS and JS, sitecheck.json,
tokens.css, and the Markdown source. The clean site passes each check. Each test
breaks one part and expects the check of that part. test_sitebrowse.py uses the
same site. The match and no-match cases of the page checks are in
test_sitecheck_rules.py.
"""
import contextlib
import io
import pathlib
import tempfile
import unittest

from _sitecheck_helpers import SiteTest, check, sitecheck  # noqa: F401


class CleanSite(SiteTest):
    def test_clean_site_passes_each_check(self):
        code, found = check(self.dist)
        self.assertEqual((code, found), (0, []))

    def test_text_output_and_page_count(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sitecheck.main([str(self.dist), "--today", "2026-12-21"])
        self.assertEqual(code, 0)
        self.assertIn("sitecheck: 0 errors, 0 warnings | pages=4", out.getvalue())

    def test_usage_errors_give_exit_2(self):
        self.assertEqual(check(self.tmp / "nothing")[0], 2)
        self.assertEqual(check(self.tmp)[0], 2)  # no index.html: not the build folder
        (self.tmp / "sitecheck.json").write_text("{", encoding="utf-8")
        self.assertEqual(check(self.dist)[0], 2)


# ---------- A29 (sitecheck_nav.py) and the searches of B16 ----------
import sitecheck_nav as nav  # noqa: E402

PLAN = """# Plan

## Pages

| path | type | title | section | audience | owner | writer | process | status | old_paths | reader |
|---|---|---|---|---|---|---|---|---|---|---|
| index.md | start | Start | Start | end-user | T | doc-manual | | draft | | |
| aan-de-slag/opzetten.md | tutorial | Opzetten | Aan de slag | end-user | T | doc-tutorial | | draft | | |
| kinderen/afronden.md | how-to | Afronden | Voor kinderen | end-user | T | doc-howto | | draft | | child |
| taken/maken.md | how-to | Maken | Klusjes | end-user | T | doc-howto | | draft | | |
| taken/toewijzen.md | how-to | Toewijzen | Klusjes | end-user | T | doc-howto | | draft | | |
| naslag/statussen.md | reference | Statussen | Naslag | end-user | T | doc-reference | | draft | | |
"""
GOOD = [("Aan de slag", ["/aan-de-slag/opzetten/"]), ("Voor kinderen", ["/kinderen/afronden/"]),
        ("Klusjes", ["/taken/maken/", "/taken/toewijzen/"]), ("Naslag", ["/naslag/statussen/"])]


def sidebar_html(groups):
    """A Starlight sidebar: groups of (label, [paths])."""
    body = "".join(f'<li><details open><summary><span class="group-label"><span class="large">{label}</span></span>'
                   f'</summary><ul>' + "".join(f'<li><a href="{p}">x</a></li>' for p in paths) + "</ul></details></li>"
                   for label, paths in groups)
    return f'<nav><ul class="top-level">{body}</ul></sl-sidebar-state-persist></nav>'


class SidebarOrder(unittest.TestCase):
    def test_the_plan_order_passes(self):
        self.assertEqual(nav.check_order(sidebar_html(GOOD), PLAN), [])

    def test_a_missing_page_passes(self):
        groups = [g if g[0] != "Klusjes" else ("Klusjes", ["/taken/toewijzen/"]) for g in GOOD]
        self.assertEqual(nav.check_order(sidebar_html(groups), PLAN), [])

    def test_alphabetical_order_fails(self):
        groups = [g if g[0] != "Klusjes" else ("Klusjes", ["/taken/toewijzen/", "/taken/maken/"]) for g in GOOD]
        found = nav.check_order(sidebar_html(groups), PLAN)
        self.assertEqual([f[2] for f in found], ["A29"])
        self.assertIn("/taken/maken/", found[0][3])

    def test_a_page_in_another_group_fails(self):
        groups = [("Aan de slag", ["/aan-de-slag/opzetten/", "/kinderen/afronden/"])] + GOOD[2:]
        found = nav.check_order(sidebar_html(groups), PLAN)
        self.assertTrue(any("group 'Aan de slag'" in f[3] for f in found), found)

    def test_check_plan_reads_the_key_of_sitecheck_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = pathlib.Path(tmp)
            (site / "dist").mkdir()
            (site / "dist" / "index.html").write_text(sidebar_html(GOOD[::-1]), encoding="utf-8")
            (site / "plan.md").write_text(PLAN, encoding="utf-8")
            found = []
            nav.check_plan(site / "dist", {"plan": "plan.md"}, "", "/", lambda *f: found.append(f))
            self.assertTrue(found and all(f[3] == "A29" for f in found), found)
            found.clear()
            nav.check_plan(site / "dist", {}, "", "/", lambda *f: found.append(f))
            self.assertEqual(found, [])

    def test_task_test_gives_each_question_and_search_word(self):
        text = ("# Task test\n\n## Questions\n\n| id | audience | kind | question | answer_page | answer_step | search |\n"
                "|---|---|---|---|---|---|---|\n| Q1 | kind | task | Hoe krijg ik punten? | kinderen/afronden.md | 2 | "
                "punten krijgen, klaar melden |\n| Q2 | ouder | gap | Kan ik geld opnemen? | none | none | geld |\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "task-test.md"
            path.write_text(text, encoding="utf-8")
            out = nav.task_searches(pathlib.Path(tmp) / "dist", {}, str(path))
        self.assertIn(("Hoe krijg ik punten?", "/kinderen/afronden/", "warning"), out)
        self.assertIn(("punten krijgen", "/kinderen/afronden/", "error"), out)
        self.assertIn(("geld", "", "error"), out)
        self.assertNotIn("Kan ik geld opnemen?", [q for q, _, _ in out])


if __name__ == "__main__":
    unittest.main()
