"""Tests for doc-site/scripts/sitebrowse_page.py: B27 (the page text starts in the first screen), B28 (the heading
scale), B29 (the panes of the API page), the 44 px warning of B8, and the server under a sub-path.

The browser tests serve small HTML pages and need Playwright for Python with a Chromium. Without them, they skip.
Run: python3 -m unittest tests.test_sitebrowse_page
"""
import pathlib
import shutil
import sys
import tempfile
import unittest
import urllib.request

from test_sitebrowse_chrome import HAS_PLAYWRIGHT, Harness

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins/dev-docs/skills/doc-site/scripts"))
import sitebrowse_page  # noqa: E402

TEXT = "<p>Dit is de eerste alinea van de pagina, met de taak van de lezer.</p>"


def doc(body, css="", head=""):
    return ('<!doctype html><html lang="nl"><head><meta name="viewport" content="width=device-width">' + head + '<style>'
            "body { margin: 0; font: 16px/1.5 sans-serif; } main { margin: 16px; max-width: 40rem; } " + css +
            '</style></head><body><main><h1 style="font-size: 36px">Titel</h1><div class="ds-body">' + body +
            "</div></main></body></html>")


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class Page(Harness):
    def test_b27_text_in_the_first_screen_passes(self):
        self.assertEqual(self.run_check({"/a/": doc(TEXT)}, "B27"), [])

    def test_b27_a_tall_block_before_the_text_fails(self):
        found = self.run_check({"/a/": doc('<div style="height: 900px">Lijst</div>' + TEXT)}, "B27")
        self.assertEqual(len(found), 1, found)
        self.assertIn("under the first screen", found[0][4])

    def test_b28_a_good_scale_passes(self):
        body = '<p>Een.</p><h2>Deel</h2><p>Twee.</p><h3>Stuk</h3><p>Drie.</p>'
        css = "h2 { font-size: 26px; margin: 48px 0 12px; } h3 { font-size: 21px; } p { margin: 0 0 12px; }"
        self.assertEqual(self.run_check({"/a/": doc(body, css)}, "B28"), [])

    def test_b28_an_h2_as_large_as_the_h3_fails_and_a_tight_space_above_fails(self):
        body = '<p>Een.</p><h2>Deel</h2><p>Twee.</p><h3>Stuk</h3><p>Drie.</p>'
        css = "h2 { font-size: 22px; margin: 8px 0 24px; } h3 { font-size: 22px; } p { margin: 0; }"
        found = [f[4] for f in self.run_check({"/a/": doc(body, css)}, "B28")]
        self.assertTrue(any("1.15 times the h3" in m for m in found), found)
        self.assertTrue(any("space above the h2" in m for m in found), found)

    def test_b8_warns_for_a_small_menu_button_at_390_px(self):
        body = '<button class="ds-menubtn" style="width: 80px; height: 32px">Menu</button>' + TEXT
        found = self.run_check({"/a/": doc(body)}, "B8")
        self.assertTrue(any(f[2] == "warning" and "44 x 44" in f[4] for f in found), found)
        self.assertFalse([f for f in found if f[2] == "error"], found)

    def test_b29_two_narrow_panes_on_the_api_page_fail(self):
        panes = ('<div data-ds-api><div class="section"><div class="section-columns" style="display: flex">'
                 '<div style="flex: none; width: 300px">Tekst</div><div style="flex: none; width: 300px">Voorbeeld</div></div></div></div>')
        found = self.run_check({"/reference/api/": doc(panes)}, "B29")
        self.assertEqual(len(found), 2, found)
        wide = panes.replace("width: 300px", "width: 420px", 1)
        self.assertEqual(self.run_check({"/reference/api/": doc(wide)}, "B29"), [])


class Server(unittest.TestCase):
    def test_a_site_under_a_sub_path_answers_under_that_path(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "index.html").write_text('<link rel="canonical" href="https://owner.example.io/repo/">', encoding="utf-8")
        (tmp / "a").mkdir()
        (tmp / "a" / "index.html").write_text("pagina a", encoding="utf-8")
        self.assertEqual(sitebrowse_page.base_of(tmp), "/repo/")
        server, base = sitebrowse_page.serve(tmp)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for path in ("/a/", "/repo/a/"):
            with urllib.request.urlopen(base + path) as r:  # noqa: S310 - a local test server
                self.assertEqual(r.read().decode(), "pagina a")


if __name__ == "__main__":
    unittest.main()
