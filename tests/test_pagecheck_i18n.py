"""Tests for plugins/dev-docs/shared/pagecheck_i18n.py (the translation rules of pagecheck.py).

Run: python3 -m unittest tests.test_pagecheck_i18n. A translation is stale when its source page changed after its
source_commit, except for a commit with "typo". A started language needs each page of the source, unless the
column translate of plan.md leaves a page out, and a translated page links to no page without a translation. A set
with one language gets no finding.
"""
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins/dev-docs/shared"))
import pagecheck_i18n as i18n  # noqa: E402


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, check=True).stdout.strip()


class Translations(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "t@t")
        git(self.root, "config", "user.name", "t")
        self.src = self.root / "taken" / "maken.md"
        self.src.parent.mkdir()
        self.commit("Een klus maken.\n", "first")

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, text, message):
        self.src.write_text(text, encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)
        return git(self.root, "rev-parse", "--short", "HEAD")

    def meta(self, langs="nl, en", run="page", plan=()):
        values = {"source_language": "nl", "languages": langs}
        rows = [{"path": p, "translate": t} for p, t in plan]
        return types.SimpleNamespace(value=lambda k: values.get(k, ""), run=run, git_date=object(), t=lambda f, t: rows,
                                     listv=lambda k: [x.strip() for x in values.get(k, "").split(",") if x.strip()])

    def page(self, lang, rel, kind="how-to", commit="", path=None, text=""):
        lines = text.splitlines()
        return types.SimpleNamespace(lang=lang, rel=rel, type=kind, translated=lang != "nl", path=path or self.src,
                                     name=f"{lang}/{rel}", fm={"source_commit": commit} if commit else {},
                                     lines=lines, code=[False] * len(lines))

    def rules(self, pages, **kw):
        return [(f[2], f[3]) for f in i18n.translations(pages, self.meta(**kw))]

    def test_a_source_change_makes_the_translation_stale(self):
        first = git(self.root, "rev-parse", "--short", "HEAD")
        pages = [self.page("nl", "taken/maken.md"), self.page("en", "taken/maken.md", commit=first)]
        self.assertEqual(self.rules(pages), [])
        self.commit("Een klus maken, nu met een foto.\n", "add the photo step")
        self.assertEqual(self.rules(pages), [("warning", "PC-TRANS-STALE")])
        self.assertEqual(self.rules(pages, run="release"), [("error", "PC-TRANS-STALE")])

    def test_a_typo_commit_keeps_the_translation_current(self):
        first = git(self.root, "rev-parse", "--short", "HEAD")
        self.commit("Een klus maken!\n", "typo in the first line")
        pages = [self.page("nl", "taken/maken.md"), self.page("en", "taken/maken.md", commit=first)]
        self.assertEqual(self.rules(pages), [])

    def test_a_started_language_needs_each_page_of_the_source(self):
        pages = [self.page("nl", "index.md", "start"), self.page("nl", "taken/maken.md"), self.page("nl", "taken/weg.md"),
                 self.page("en", "taken/maken.md", commit="")]
        found = i18n.translations(pages, self.meta())
        self.assertEqual([(f[2], f[3]) for f in found], [("error", "PC-TRANS-MISSING")])
        self.assertIn("2 pages", found[0][4])  # run 3: 17 of 50 pages, and no check said so
        pages += [self.page("en", "index.md", "start"), self.page("en", "taken/weg.md")]
        self.assertEqual(self.rules(pages), [])

    def test_the_release_run_needs_a_language_that_has_not_started(self):
        pages = [self.page("nl", "index.md", "start"), self.page("nl", "taken/maken.md")]
        self.assertEqual(self.rules(pages, run="release"), [("error", "PC-TRANS-MISSING")])

    def test_a_scope_of_the_owner_leaves_a_page_out_and_a_link_into_it_fails(self):
        plan = [("taken/maken.md", ""), ("taken/weg.md", "no")]
        link = "Lees [een klus weghalen](weg.md).\n"
        pages = [self.page("nl", "taken/maken.md"), self.page("nl", "taken/weg.md"),
                 self.page("en", "taken/maken.md", text="Read the steps.\n")]
        self.assertEqual(self.rules(pages, plan=plan), [])
        pages[2] = self.page("en", "taken/maken.md", text=link)
        found = i18n.translations(pages, self.meta(plan=plan))
        self.assertEqual([(f[2], f[3], f[1]) for f in found], [("error", "PC-TRANS-LINK", 1)])
        self.assertEqual(self.rules(pages, plan=[("taken/weg.md", "en")]), [("error", "PC-TRANS-LINK"), ("error", "PC-TRANS-MISSING")])
        self.assertEqual(self.rules(pages, plan=[("taken/weg.md", "de")], langs="nl, en, de"), [("error", "PC-TRANS-LINK")])
        pages.append(self.page("en", "taken/weg.md"))
        self.assertEqual(self.rules(pages, plan=plan), [])

    def test_a_typo_in_the_column_translate_fails(self):
        pages = [self.page("nl", "taken/maken.md"), self.page("en", "taken/maken.md")]
        self.assertEqual(self.rules(pages, plan=[("taken/maken.md", "nee"), ("taken/weg.md", "-")]),
                         [("error", "PC-TRANS-SCOPE")])

    def test_a_link_to_a_folder_finds_its_index_page(self):
        pages = [self.page("nl", "taken/maken.md"), self.page("nl", "naslag/index.md"),
                 self.page("en", "taken/maken.md", text="See [the reference](../naslag/).\n")]
        self.assertIn(("error", "PC-TRANS-LINK"), self.rules(pages, plan=[("naslag/index.md", "no")]))

    def test_an_absolute_link_to_an_untranslated_page_fails(self):
        pages = [self.page("nl", "taken/maken.md"), self.page("nl", "taken/weg.md"),
                 self.page("en", "taken/maken.md", text="See [the page](/en/taken/weg/).\n")]
        self.assertIn(("error", "PC-TRANS-LINK"), self.rules(pages, plan=[("taken/weg.md", "no")]))

    def test_one_language_and_an_unstarted_language_give_nothing(self):
        pages = [self.page("nl", "index.md", "start"), self.page("nl", "taken/maken.md")]
        self.assertEqual(self.rules(pages, langs="nl"), [])
        self.assertEqual(self.rules(pages), [])

    def test_a_translation_without_its_source_page(self):
        self.assertEqual(self.rules([self.page("en", "taken/weg.md", commit="abc")]), [("warning", "PC-TRANS-SOURCE")])


if __name__ == "__main__":
    unittest.main()
