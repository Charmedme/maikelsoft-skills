"""Tests for plugins/dev-docs/skills/doc-site/scripts/scaffold_langs.py (the languages of a site).

Run: python3 -m unittest tests.test_scaffold_langs. One language gives one root locale and no picker. More languages
give the source as the root and a folder for each other language, each with its label in its own language. A
language without UI strings gets a copy of the English strings, and scaffold.py names it.
"""
import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "plugins/dev-docs/skills/doc-site/scripts"
sys.path.insert(0, str(SCRIPTS))
import scaffold  # noqa: E402
import scaffold_langs as langs  # noqa: E402


class Languages(unittest.TestCase):
    def test_one_language_is_the_root(self):
        self.assertEqual(langs.locales("nl", "nl"), {"root": {"label": "Nederlands", "lang": "nl"}})

    def test_both_keeps_its_meaning(self):
        self.assertEqual(langs.languages("both", "nl"), ["nl", "en"])
        self.assertEqual(list(langs.locales("both", "en")), ["root", "nl"])

    def test_a_comma_list_gives_one_folder_for_each_other_language(self):
        loc = langs.locales("nl,en,de", "nl")
        self.assertEqual(loc["root"]["lang"], "nl")
        self.assertEqual((loc["en"]["label"], loc["de"]["label"]), ("English", "Deutsch"))
        self.assertEqual(langs.languages("en,nl", "nl"), ["nl", "en"])  # --source puts the source first

    def test_a_language_without_ui_strings_gets_the_english_strings(self):
        extra = langs.extra_ui_strings(["nl", "en", "de"], SCRIPTS.parent / "assets/base/src/content/i18n")
        self.assertEqual(list(extra), ["de"])
        self.assertIn('"ds.problems"', extra["de"])

    def test_the_scaffold_writes_the_locales_and_the_strings(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = scaffold.parse_args(["--profile", "manual", "--lang", "nl,en,de", "--out", tmp, "--dry-run"])
            files, notes = scaffold.build_plan(args)
        config = next(t for p, t in files.items() if p.name == "astro.config.mjs.tmpl" or p.name == "astro.config.mjs")
        self.assertIn('"de": {"label": "Deutsch", "lang": "de"}', config)
        self.assertTrue(any(p.name == "de.json" for p in files))
        self.assertTrue(any("de.json" in n for n in notes))

    def test_sitecheck_a36_needs_a_search_index_for_each_language(self):
        import json  # noqa: PLC0415
        import types  # noqa: PLC0415
        import sitecheck  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "pagefind").mkdir()
            (root / "pagefind" / "pagefind-entry.json").write_text(json.dumps({"languages": {"nl": {}}}), encoding="utf-8")
            found = []
            site = types.SimpleNamespace(root=root, locales=["nl", "en"])
            sitecheck.check_search_languages(site, lambda *f: found.append(f[3]))
            self.assertEqual(found, ["A36"])
            site.locales = ["nl"]
            found.clear()
            sitecheck.check_search_languages(site, lambda *f: found.append(f[3]))
            self.assertEqual(found, [])

    def test_the_sidebar_takes_the_titles_of_the_translated_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = pathlib.Path(tmp)
            (content / "en" / "taken").mkdir(parents=True)
            (content / "en" / "taken" / "maken.md").write_text("---\ntitle: Make a chore\n---\n", encoding="utf-8")
            items = [{"label": "Klussen", "items": [{"label": "Een klus maken", "link": "/taken/maken/"},
                                                    {"label": "Nakijken", "link": "/taken/nakijken/"}]}]
            groups = [{"label": "Klussen", "href": "/taken/"}, {"label": "Naslag", "href": "/naslag/"}]
            rows = [{"section": "Klussen", "section_en": "Chores"}, {"section": "Klussen", "section_en": ""}]
            langs.translate_sidebar(items, ["nl", "en"], content, rows, groups)
        self.assertEqual(items[0]["translations"], {"en": "Chores"})
        self.assertEqual(groups[0]["translations"], {"en": "Chores"})  # the overview title of /en/taken/ (fix pass)
        self.assertNotIn("translations", groups[1])
        self.assertEqual(items[0]["items"][0]["translations"], {"en": "Make a chore"})
        self.assertNotIn("translations", items[0]["items"][1])

    def test_a_bad_code_or_a_third_source_language_stops(self):
        for lang in ("nl,EN", "de,nl"):
            with self.subTest(lang=lang), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                scaffold.parse_args(["--profile", "manual", "--lang", lang, "--out", "x"])


class Run3Languages(unittest.TestCase):
    """Run 3: the translated start page source (D1), a 404 page for each language, and site.css (D10)."""

    def plan(self, tmp, *extra):
        pages = pathlib.Path(tmp) / "pages"
        (pages / "en").mkdir(parents=True)
        (pages / "index.md").write_text("---\ntitle: Klusjes handleiding\ndescription: d\n---\n\nDe hulp bij je klusjes.\n\n"
                                        "## Wat wil je doen?\n\n- [Een klus maken](klussen/maken.md)\n", encoding="utf-8")
        (pages / "en" / "index.md").write_text("---\ntitle: Chores manual\ndescription: d\n---\n\nThe help for your chores.\n\n"
                                               "## What do you want to do?\n\n- [Make a chore](klussen/maken.md)\n", encoding="utf-8")
        args = scaffold.parse_args(["--profile", "manual", "--lang", "nl,en", "--pages", str(pages), "--out",
                                    str(pathlib.Path(tmp) / "site"), *extra])
        return scaffold.build_plan(args)[0]

    def test_the_second_language_takes_its_own_start_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.plan(tmp, "--dry-run")
        en = next(t for p, t in files.items() if p.name == "index.mdx" and p.parent.name == "en")
        self.assertIn("The help for your chores.", en)
        self.assertIn("/en/klussen/maken/", en)
        self.assertNotIn("De hulp bij je klusjes.", en)

    def test_each_language_has_its_404_page_and_the_root_page_leads_to_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.plan(tmp, "--dry-run")
        pages = {p.parent.name: t for p, t in files.items() if p.name == "404.mdx"}
        self.assertIn("Page not found", pages["en"])
        self.assertIn('<p lang="en" class="ds-404__other">', pages["docs"])
        self.assertIn('href="/en/"', pages["docs"])

    def test_site_css_is_written_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.plan(tmp)
            out = pathlib.Path(tmp) / "site"
            scaffold.write_plan(files, out, False)
            site_css = out / "src" / "styles" / "site.css"
            site_css.write_text(".fix { color: red; }\n", encoding="utf-8")
            scaffold.write_plan(files, out, True)
            self.assertEqual(site_css.read_text(encoding="utf-8"), ".fix { color: red; }\n")
            self.assertIn("./src/styles/site.css", (out / "astro.config.mjs").read_text(encoding="utf-8"))


class SynonymLanguage(unittest.TestCase):
    def test_b17_leaves_out_the_synonyms_of_a_second_language(self):
        import sitecheck_nav  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "task-test.md"
            path.write_text("## Synonyms\n\n| word | synonyms | lang |\n|---|---|---|\n| klus | taak |  |\n| chore | task | en |\n",
                            encoding="utf-8")
            self.assertEqual(sitecheck_nav.task_synonyms(pathlib.Path(tmp), {}, str(path)), [("taak", "klus")])


class MenuLanguage(unittest.TestCase):
    """A37 (sitecheck_nav.check_ui_language): the menu of an English page shows the English title of a translated page."""

    def site(self, tmp, en_label, en_title="Make a chore", en_extra=""):
        import types  # noqa: PLC0415
        root = pathlib.Path(tmp)
        menu = '<ul class="top-level"><li><a href="{}"><span>{}</span></a></li></ul></nav>'
        files = {"x/index.html": menu.format("/x/", "Een klus maken"), "en/x/index.html": menu.format("/en/x/", en_label) + en_extra}
        titles = {"x/index.html": "Een klus maken | Handleiding", "en/x/index.html": f"{en_title} | Manual"}
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        locale = lambda rel: "en" if rel.startswith("en/") else "nl"  # noqa: E731
        key = lambda rel: rel[3:] if rel.startswith("en/") else rel  # noqa: E731
        return types.SimpleNamespace(root=root, base="/", root_lang="nl", locale=locale, key=key,
                                     pages={r: types.SimpleNamespace(title=t) for r, t in titles.items()})

    def test_a_source_label_on_a_translated_page_is_found(self):
        import sitecheck_nav  # noqa: PLC0415
        for label, want in (("Een klus maken", ["A37"]), ("Make a chore", [])):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                found = []
                sitecheck_nav.check_ui_language(self.site(tmp, label), lambda *f: found.append(f[3]))
                self.assertEqual(found, want)

    def test_an_overview_or_a_page_with_the_source_title_is_found(self):
        """Fix pass of run 3: /en/abonnement/ had the Dutch title 'Je abonnement'. A fallback page keeps its title."""
        import sitecheck_nav  # noqa: PLC0415
        for extra, want in (('<meta name="doc-type" content="overview">', ["A37"]), ("<main data-pagefind-body>", ["A37"]),
                            ("<main>", [])):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                found = []
                site = self.site(tmp, "Make a chore", en_title="Een klus maken", en_extra=extra)
                sitecheck_nav.check_ui_language(site, lambda *f: found.append(f[3]))
                self.assertEqual(found, want)


if __name__ == "__main__":
    unittest.main()
