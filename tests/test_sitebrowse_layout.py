"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitebrowse_layout.py: B20 (one column) and B21 (the page navigation).

The tests serve small HTML pages and need Playwright for Python with a Chromium. Without them, the tests skip.
Run: python3 -m unittest tests.test_sitebrowse_layout
"""
import importlib.util
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts"))
HAS_PLAYWRIGHT = importlib.util.find_spec("playwright") is not None

HEAD = ('<!doctype html><html lang="nl"><head><meta name="viewport" content="width=device-width"><style>'
        'body { margin: 0; } nav.ds-sidebar { position: fixed; left: 0; top: 0; width: 200px; height: 100px; }'
        '.ds-toc { position: fixed; right: 0; top: 0; width: 200px; } {css}</style></head><body>'
        '<nav class="ds-sidebar"><a href="/">Start</a></nav>')
TOC = ('<aside class="ds-toc"><nav aria-label="Op deze pagina"><ul><li><a href="#a">A</a></li>'
       '<li><a href="#b">B</a></li></ul></nav></aside>')
COLUMN = '<main style="margin-left: {x}px; width: {w}px"><h1>Titel</h1><h2 id="a">A</h2><h2 id="b">B</h2></main>'


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class Layout(unittest.TestCase):
    def run_check(self, pages: dict[str, str], check: str, cfg=None) -> list[tuple]:
        import sitebrowse  # noqa: PLC0415 - imports Playwright only in main()
        from playwright.sync_api import Error, sync_playwright  # noqa: PLC0415
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        for route, html in pages.items():
            folder = tmp / route.strip("/")
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "index.html").write_text(html + "</body></html>", encoding="utf-8")
        server, base = sitebrowse.serve(tmp)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch()
            except Error:
                exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
                if not exe:
                    self.skipTest("no Chromium")
                browser = p.chromium.launch(executable_path=exe)
            run = sitebrowse.Run(type("A", (), {"profile": "manual"})(), browser, base, list(pages), cfg or {}, "")
            run.templates = list(pages)
            sitebrowse.CHECKS[check](run)
            browser.close()
        return run.found

    def page(self, x=240, w=600, toc=True, css=""):
        return HEAD.replace("{css}", css) + (TOC if toc else "") + COLUMN.format(x=x, w=w)

    def test_b20_the_same_column_with_and_without_toc_passes(self):
        self.assertEqual(self.run_check({"/": self.page(toc=False), "/a/": self.page()}, "B20"), [])

    def test_b20_a_page_without_toc_at_another_x_fails(self):
        found = self.run_check({"/": self.page(x=300, toc=False), "/a/": self.page()}, "B20")
        self.assertTrue(found, found)
        self.assertEqual({(f[0], f[3]) for f in found}, {("/", "B20")})
        self.assertIn("starts at x 300", found[0][4])

    def test_b20_a_wider_column_fails_and_1_px_passes(self):
        self.assertTrue(self.run_check({"/": self.page(w=640, toc=False), "/a/": self.page()}, "B20"))
        self.assertEqual(self.run_check({"/": self.page(x=241, toc=False), "/a/": self.page()}, "B20"), [])

    def test_b21_a_visible_page_navigation_passes(self):
        self.assertEqual(self.run_check({"/a/": self.page()}, "B21"), [])

    def test_b21_a_page_navigation_that_waits_for_a_scroll_fails(self):
        found = self.run_check({"/a/": self.page(css=".ds-toc { opacity: 0; visibility: hidden; }")}, "B21")
        self.assertEqual(len(found), 3, found)  # 390, 820, and 1440 px
        self.assertTrue(all("not visible at the top" in f[4] for f in found), found)

    def test_b21_has_no_exclusion_in_sitecheck_json(self):
        cfg = {"exclude": {"B21": ["/a/"], "B20": ["/"]}}
        hidden = self.page(css=".ds-toc { visibility: hidden; }")
        self.assertEqual(len(self.run_check({"/a/": hidden}, "B21", cfg)), 3)  # an accessibility error stays
        self.assertEqual(self.run_check({"/": self.page(x=300, toc=False), "/a/": self.page()}, "B20", cfg), [])

    def test_b21_a_page_navigation_hidden_on_a_phone_fails(self):
        found = self.run_check({"/a/": self.page(css="@media (max-width: 500px) { .ds-toc { display: none; } }")}, "B21")
        self.assertEqual([f[4][:9] for f in found], ["At 390 px"], found)

    def test_b21_a_page_navigation_out_of_the_tab_order_fails(self):
        html = self.page().replace('<a href="#a">', '<a tabindex="-1" href="#a">').replace('<a href="#b">', '<a tabindex="-1" href="#b">')
        found = self.run_check({"/a/": html}, "B21")
        self.assertTrue(found and all("does not reach" in f[4] for f in found), found)

    def test_b21_a_page_with_3_sections_and_no_page_navigation_fails(self):
        html = self.page(toc=False).replace('<h2 id="b">B</h2>', '<h2 id="b">B</h2><h2 id="c">C</h2>')
        found = self.run_check({"/a/": html}, "B21")
        self.assertEqual(len(found), 3, found)

    def test_b20_without_a_page_navigation_the_first_page_is_the_reference(self):
        found = self.run_check({"/": self.page(toc=False), "/b/": self.page(x=300, toc=False)}, "B20")
        self.assertEqual({f[0] for f in found}, {"/b/"})

    def test_b21_a_page_with_one_section_needs_no_page_navigation(self):
        html = self.page(toc=False).replace('<h2 id="b">B</h2>', "")
        self.assertEqual(self.run_check({"/a/": html}, "B21"), [])


if __name__ == "__main__":
    unittest.main()
