"""Tests for doc-site/scripts/site_build_meta.py and the parity of the static profile (build_site.py).

A static build gets the parts of the Starlight profile: the step label "Stap N van M" of a track and the next link
of the track (A41), the banner of an old build (A42), the version picker, the path line of each search result (B7),
the section tabs as one Tab stop, a link on each heading (A45), and a site under a sub-path (A43).
Run: python3 -m unittest tests.test_site_build_meta
"""
import contextlib
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_site  # noqa: E402
import site_build_meta as meta_files  # noqa: E402
import sitecheck  # noqa: E402

PLAN = """# Plan

## Pages

| path | type | title | section | audience | owner | writer | process | status | old_paths | reader | track |
|---|---|---|---|---|---|---|---|---|---|---|---|
| index.md | start | Bordje handleiding | Start | end-user | Docs | doc-manual | | ready | | | |
| les/een.md | tutorial | Les een | Aan de slag | end-user | Docs | doc-tutorial | | ready | | | basis |
| les/twee.md | tutorial | Les twee | Aan de slag | end-user | Docs | doc-tutorial | | ready | | | basis |
| les/drie.md | tutorial | Les drie | Aan de slag | end-user | Docs | doc-tutorial | | ready | | | basis |
| naslag/statussen.md | reference | Statussen | Naslag | end-user | Docs | doc-reference | | ready | | | |
"""
STYLE = """# Style

## Decisions

| key | value |
|---|---|
| live_versions | 2 |
| latest_url | https://docs.example.com/ |
| version_links | 2.0 https://docs.example.com/, 1.0 https://docs.example.com/1.0/ |
"""
INDEX = """---
title: Bordje handleiding
description: Alles over het bord, de taken en de lessen van Bordje, voor elke gebruiker van het bord.
type: start
status: ready
---

Bordje helpt je met je taken.
"""


def doc(title, body="Een zin."):
    return (f"---\ntitle: {title}\ndescription: Een beschrijving van precies genoeg tekens voor de meta description van "
            f"deze pagina, met woorden.\ntype: tutorial\nstatus: ready\nlast_validated: 2026-12-01\nsearch_terms: {title.lower()}\n---\n\n"
            f"## Eerste deel\n\n{body}\n\n## Tweede deel\n\nNog een zin.\n")


class StaticParity(unittest.TestCase):
    def build(self, style=STYLE, url="https://docs.example.com/1.0/", extra=()):
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        pages, meta = tmp / "pages", tmp / "meta"
        for rel, text in {"index.md": INDEX, "les/een.md": doc("Les een", "Ga door met [Les twee](twee.md)."),
                          "les/twee.md": doc("Les twee", "Ga door met [Les drie](drie.md)."), "les/drie.md": doc("Les drie"),
                          "naslag/statussen.md": doc("Statussen").replace("tutorial", "reference")}.items():
            (pages / rel).parent.mkdir(parents=True, exist_ok=True)
            (pages / rel).write_text(text, encoding="utf-8")
        meta.mkdir()
        (meta / "plan.md").write_text(PLAN, encoding="utf-8")
        if style:
            (meta / "style.md").write_text(style, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = build_site.main(["--pages", str(pages), "--meta", str(meta), "--out", str(tmp / "site"),
                                    "--site-url", url, "--version", "1.0", *extra])
        self.assertEqual(code, 0)
        return tmp / "site"

    def html(self, site, route):
        return (site / "dist" / route.strip("/") / "index.html").read_text(encoding="utf-8")

    def check(self, site, rules):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            sitecheck.main([str(site / "dist"), "--tokens", str(site / "tokens.css"), "--format", "json"])
        return [f for f in json.loads(out.getvalue() or "[]") if f["rule"] in rules]

    def test_a_track_page_has_the_step_label_and_the_next_link_of_the_track(self):
        site = self.build()
        page = self.html(site, "/les/twee/")
        self.assertIn('data-ds-step="2/3">Stap 2 van 3</p>', page)
        self.assertIn('rel="next" href="/1.0/les/drie/"', page)
        self.assertIn('data-ds-step="1"', page)  # the numbered group of the sidebar
        nav = json.loads((site / "nav.json").read_text(encoding="utf-8"))
        self.assertEqual(nav["tracks"]["/les/een/"], {"n": 1, "m": 3, "next": "/les/twee/"})

    def test_an_old_build_has_the_banner_the_picker_and_passes_a41_to_a45(self):
        site = self.build()
        page = self.html(site, "/les/een/")
        self.assertIn("data-ds-version-banner", page)
        self.assertIn('href="https://docs.example.com/">Naar de nieuwste versie', page)
        self.assertIn('<nav class="ds-versions" aria-label="Versies">', page)
        self.assertIn('aria-current=page>1.0</a>', page)
        self.assertEqual(json.loads((site / "sitecheck.json").read_text())["version"]["latest_url"], "https://docs.example.com/")
        self.assertEqual(self.check(site, {"A41", "A42", "A43", "A44", "A45", "A38", "A7"}), [])

    def test_a42_finds_a_page_without_the_banner_and_a43_a_root_link(self):
        site = self.build()
        path = site / "dist" / "les" / "een" / "index.html"
        text = path.read_text(encoding="utf-8").replace("data-ds-version-banner", "")
        path.write_text(text.replace('href="/1.0/les/twee/"', 'href="/les/twee/"', 1), encoding="utf-8")
        rules = {f["rule"] for f in self.check(site, {"A42", "A43"})}
        self.assertEqual(rules, {"A42", "A43"})

    def test_the_newest_build_has_no_banner(self):
        site = self.build(url="https://docs.example.com/")
        self.assertNotIn("data-ds-version-banner", self.html(site, "/les/een/"))
        self.assertNotIn("version", json.loads((site / "sitecheck.json").read_text()))

    def test_one_live_version_has_no_banner_and_no_picker(self):
        site = self.build(style=STYLE.replace("| live_versions | 2 |", "| live_versions | 1 |"))
        page = self.html(site, "/les/een/")
        self.assertNotIn("data-ds-version-banner", page)
        self.assertNotIn("ds-versions", page)

    def test_the_search_index_has_the_path_of_each_page(self):
        site = self.build(url="https://docs.example.com/")
        index = json.loads((site / "dist" / "pagefind" / "index.json").read_text(encoding="utf-8"))
        paths = {e["u"]: e["p"] for e in index}
        self.assertEqual(paths["/les/twee/"], "Aan de slag")
        self.assertEqual(paths["/"], "Start")
        self.assertIn("data-ds-result-path", (site / "dist" / "assets" / "site.js").read_text(encoding="utf-8"))

    def test_each_heading_has_a_named_link(self):
        page = self.html(self.build(url="https://docs.example.com/"), "/les/een/")
        self.assertIn('<a class="ds-anchor" href="#eerste-deel"><span aria-hidden="true">#</span>'
                      '<span class="ds-sr">Link naar dit kopje: Eerste deel</span></a>', page)

    def test_the_tabs_row_is_one_tab_stop(self):
        page = self.html(self.build(url="https://docs.example.com/", extra=("--variant", "signal")), "/naslag/statussen/")
        tabs = page[page.index('<nav class="ds-tabs"'):page.index("</nav>", page.index('<nav class="ds-tabs"'))]
        self.assertEqual(tabs.count("tabindex=-1"), tabs.count("<a ") - 1)
        self.assertIn('href="/naslag/statussen/" aria-current=true>', tabs)

    def test_density_uses_the_space_tokens(self):
        css = (self.build(url="https://docs.example.com/") / "dist" / "assets" / "site.css").read_text(encoding="utf-8")
        self.assertIn(".ds-body h2{font-size:var(--ds-text-h2);letter-spacing:-0.01em;margin:var(--ds-space-12) 0 var(--ds-space-3)}", css)


class Rebase(unittest.TestCase):
    def test_base_path(self):
        self.assertEqual(meta_files.base_path("https://a.example.io/repo"), "/repo/")
        self.assertEqual(meta_files.base_path("https://a.example.io/"), "/")

    def test_rebase_puts_root_urls_under_the_base(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "index.html").write_text('<a href="/x/">x</a><a href="//cdn.example/x">c</a><img src="/a.png" '
                                        'srcset="/a.png 1x, /b.png 2x"><a href="https://a.example/x">e</a>', encoding="utf-8")
        (tmp / "site.css").write_text("@font-face{src:url(/assets/f.woff2)}", encoding="utf-8")
        self.assertEqual(meta_files.rebase(tmp, "/repo/"), 2)
        self.assertEqual((tmp / "index.html").read_text(), '<a href="/repo/x/">x</a><a href="//cdn.example/x">c</a><img src='
                         '"/repo/a.png" srcset="/repo/a.png 1x, /repo/b.png 2x"><a href="https://a.example/x">e</a>')
        self.assertIn("url(/repo/assets/f.woff2)", (tmp / "site.css").read_text())
        self.assertEqual(meta_files.rebase(tmp, "/"), 0)



class StaticSynonyms(unittest.TestCase):
    def test_a_word_of_the_reader_finds_the_page_of_its_term(self):  # B17 in the static profile
        import site_search
        entries = [site_search.page_entry("/betalen/", "Betalen", "", "", "Zo regel je het betalen."),
                   site_search.page_entry("/punten/", "Punten", "", "", "Zo krijg je punten.")]
        self.assertEqual(site_search.score(entries[0], "factuur"), 0.0)
        site_search.add_synonyms(entries, {"factuur": "betalen"})
        self.assertGreater(site_search.score(entries[0], "factuur"), 0.0)
        self.assertEqual(site_search.score(entries[1], "factuur"), 0.0)

if __name__ == "__main__":
    unittest.main()
