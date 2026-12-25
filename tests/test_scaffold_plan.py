"""Tests for the tracks and the old-version banner of doc-site/scripts/scaffold_plan.py (A41, A42), and for the
parts of the Astro templates that show them, the path line of a search result (B7), and the overview cards (A40).
Run: python3 -m unittest tests.test_scaffold_plan
"""
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins" / "dev-docs" / "skills" / "doc-site"
sys.path.insert(0, str(SKILL / "scripts"))
import scaffold_plan as splan  # noqa: E402

BASE = SKILL / "assets" / "base" / "src"


def row(path, kind="tutorial", section="Aan de slag", track=""):
    return {"path": path, "type": kind, "title": path, "section": section, "track": track}


def style(rows: str) -> pathlib.Path:
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "style.md").write_text("# Style\n\n## Decisions\n\n| key | value |\n|---|---|\n" + rows, encoding="utf-8")
    return folder


class Tracks(unittest.TestCase):
    def test_each_page_of_a_track_gets_its_step_and_the_next_page(self):
        rows = [row("aan-de-slag/a.md", track="start"), row("aan-de-slag/b.md", track="start"),
                row("aan-de-slag/c.md", track="start"), row("taken/d.md", "how-to", "Taken")]
        steps = splan.track_steps(rows)
        self.assertEqual(steps["/aan-de-slag/b/"], {"n": 2, "m": 3, "next": "/aan-de-slag/c/"})
        self.assertEqual(steps["/aan-de-slag/c/"]["next"], "")
        self.assertNotIn("/taken/d/", steps)

    def test_no_and_a_track_of_one_page_give_no_label(self):
        rows = [row("a.md", track="no"), row("b.md", track="no"), row("c.md", track="solo")]
        self.assertEqual(splan.track_steps(rows), {})

    def test_the_sidebar_data_has_the_tracks_only_when_the_plan_has_one(self):
        _, nav = splan.sidebar([row("aan-de-slag/a.md"), row("aan-de-slag/b.md")])
        self.assertNotIn("tracks", nav)
        _, nav = splan.sidebar([row("aan-de-slag/a.md", track="t"), row("aan-de-slag/b.md", track="t")])
        self.assertEqual(nav["tracks"]["/aan-de-slag/a/"]["m"], 2)


class Versions(unittest.TestCase):
    def test_an_old_build_gets_the_banner_data(self):
        meta = style("| live_versions | 2 |\n| latest_url | https://docs.planbord.nl/ |\n")
        self.assertEqual(splan.version_info(meta, "https://docs.planbord.nl/v3/", "3.0"),
                         {"version": "3.0", "latest_url": "https://docs.planbord.nl/"})

    def test_the_newest_build_one_live_version_or_no_url_gets_no_banner(self):
        both = style("| live_versions | 2 |\n| latest_url | https://docs.planbord.nl/ |\n")
        self.assertEqual(splan.version_info(both, "https://docs.planbord.nl", "4.0"), {})
        self.assertEqual(splan.version_info(style("| live_versions | 1 |\n| latest_url | https://x.nl/ |\n"), "", ""), {})
        self.assertEqual(splan.version_info(style("| live_versions | 2 |\n| latest_url | |\n"), "", ""), {})
        self.assertEqual(splan.version_info(None, "", ""), {})


class Templates(unittest.TestCase):
    def test_the_title_block_shows_the_step_label_and_the_banner(self):
        text = (BASE / "components" / "PageTitle.astro").read_text(encoding="utf-8")
        self.assertIn("data-ds-step=", text)
        self.assertIn("data-ds-version-banner", text)
        self.assertLess(text.index("data-ds-step="), text.index("<Default />"))  # above the h1

    def test_the_strings_of_the_labels_are_in_each_language_and_the_schema(self):
        schema = (BASE / "content.config.ts").read_text(encoding="utf-8")
        for lang, step in (("nl", "Stap {n} van {m}"), ("en", "Step {n} of {m}")):
            strings = json.loads((BASE / "content" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertEqual(strings["ds.step"], step)
            for key in ("ds.oldVersion", "ds.oldBuild", "ds.latest"):
                self.assertIn(key, strings)
                self.assertIn(f"'{key}'", schema)

    def test_the_search_row_shows_the_path_of_the_page(self):
        self.assertIn('data-pagefind-meta="path"', (BASE / "components" / "Breadcrumb.astro").read_text(encoding="utf-8"))
        ui = (BASE / "pagefind-ui.mjs").read_text(encoding="utf-8")
        self.assertIn("data-ds-result-path", ui)
        self.assertIn("processResult", ui)

    def test_the_overview_card_has_one_sentence_and_a_group_its_count(self):
        text = (BASE / "pages" / "[...overview].astro").read_text(encoding="utf-8")
        self.assertIn("sentence(page.data.description)", text)
        self.assertIn("COUNT_FROM = 5", text)


if __name__ == "__main__":
    unittest.main()


class VersionsAndBase(unittest.TestCase):
    def test_version_links_need_two_live_versions(self):
        rows = "| live_versions | 2 |\n| version_links | 2.0 https://a.invalid/, 1.0 https://a.invalid/1.0/ |\n"
        self.assertEqual(splan.version_links(style(rows)), [{"label": "2.0", "url": "https://a.invalid/"},
                                                           {"label": "1.0", "url": "https://a.invalid/1.0/"}])
        self.assertEqual(splan.version_links(style(rows.replace("| 2 |", "| 1 |"))), [])

    def test_the_footer_has_the_version_picker(self):
        footer = (BASE / "components" / "Footer.astro").read_text(encoding="utf-8")
        self.assertIn('<nav class="ds-versions" aria-label={t(\'ds.versions\')}>', footer)
        for lang in ("nl", "en"):
            self.assertIn('"ds.versions"', (BASE / "content" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))

    def test_base_path_and_the_links_of_a_generated_page(self):
        self.assertEqual(splan.base_path("https://owner.example.io/repo"), "/repo/")
        self.assertEqual(splan.base_path("https://docs.example.com"), "/")
        page = '[Lees](/klussen/) <a href="/en/">x</a> {"href": "/a/"} [Ext](https://x.invalid/)'
        self.assertEqual(splan.rebase_page(page, "/repo/"), '[Lees](/repo/klussen/) <a href="/repo/en/">x</a> '
                                                            '{"href": "/repo/a/"} [Ext](https://x.invalid/)')
        self.assertEqual(splan.rebase_page(page, "/"), page)
        self.assertIn("base: '@@BASE@@'", (SKILL / "assets" / "base" / "astro.config.mjs.tmpl").read_text(encoding="utf-8"))

    def test_a_track_page_gets_its_number_in_the_sidebar(self):
        rows = [row("aan-de-slag/a.md", track="s"), row("aan-de-slag/b.md", track="s"), row("aan-de-slag/c.md")]
        items, _ = splan.sidebar(rows)
        group = next(i for i in items if "items" in i)
        self.assertEqual([i.get("attrs") for i in group["items"]], [{"data-ds-step": "1"}, {"data-ds-step": "2"}, None])
