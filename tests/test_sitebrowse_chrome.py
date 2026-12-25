"""Tests for doc-site/scripts/sitebrowse_chrome.py: the chrome budget B24 (the header), B25 (one bar at the top),
B26 (nothing over the text), and the Tab stops of B5. Also the path line of the search result rows of B7
(sitebrowse_search.py).

The tests serve small HTML pages and need Playwright for Python with a Chromium. Without them, the tests skip.
Run: python3 -m unittest tests.test_sitebrowse_chrome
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

TEXT = "".join(f"<p>Dit is alinea {i} met tekst over het werk van de dag en de klussen van het gezin.</p>" for i in range(40))


def page(header=60, links=3, extra="", css="", body=TEXT):
    nav = "".join(f'<a href="/x{i}/">Link {i}</a> ' for i in range(links))
    return ('<!doctype html><html lang="nl"><head><meta name="viewport" content="width=device-width"><style>'
            "body { margin: 0; font: 16px/1.5 sans-serif; } html { scroll-padding-top: " + str(header + 20) + "px; }"
            ".skip { position: absolute; left: -9999px; } .skip:focus { left: 8px; top: 8px; }"
            "header.top { position: fixed; top: 0; left: 0; right: 0; height: " + str(header) + "px; background: #fff; }"
            "main { margin: " + str(header + 16) + "px 16px 0; max-width: 40rem; } " + css +
            '</style></head><body><a class="skip" href="#inhoud">Naar de inhoud</a><header class="top">' + nav +
            '</header><main id="inhoud"><h1>Titel</h1>' + body + "</main>" + extra + "</body></html>")


class Harness(unittest.TestCase):
    def run_check(self, pages: dict[str, str], check: str, cfg=None) -> list[tuple]:
        import sitebrowse  # noqa: PLC0415 - imports Playwright only in main()
        from playwright.sync_api import Error, sync_playwright  # noqa: PLC0415
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        for route, html in pages.items():
            folder = tmp / route.strip("/")
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "index.html").write_text(html, encoding="utf-8")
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
        return [f for f in run.found if f[3] == check]


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class Chrome(Harness):
    def test_b24_a_header_of_60_px_passes(self):
        self.assertEqual(self.run_check({"/a/": page()}, "B24"), [])

    def test_b24_a_header_of_100_px_fails_at_each_width(self):
        found = self.run_check({"/a/": page(header=100)}, "B24")
        self.assertEqual([f[4][:9] for f in found], ["At 390 px", "At 1440 p"], found)

    def test_b25_a_second_fixed_bar_fails(self):
        bar = '<div class="notice" style="position: fixed; top: 60px; left: 0; right: 0; height: 48px; background: #ffd">Nieuw!</div>'
        found = self.run_check({"/a/": page(extra=bar)}, "B25")
        self.assertTrue(found and all("second bar" in f[4] for f in found), found)

    def test_b25_the_page_navigation_bar_under_the_header_is_one_band(self):
        toc = ('<nav class="tocbar" aria-label="Op deze pagina" style="position: fixed; top: 60px; left: 0; right: 0; '
               'height: 48px; background: #fff"><details><summary>Op deze pagina</summary><a href="#a">A</a></details></nav>')
        self.assertEqual(self.run_check({"/a/": page(extra=toc)}, "B25"), [])
        high = toc.replace("height: 48px", "height: 90px")
        found = self.run_check({"/a/": page(extra=high)}, "B25")
        self.assertTrue(found and all("120 at most" in f[4] for f in found), found)

    def test_b26_a_fixed_box_over_the_text_fails(self):
        box = ('<div class="chat" style="position: fixed; bottom: 0; left: 0; right: 0; height: 200px; '
               'background: #eef">Vraag het ons</div>')
        found = self.run_check({"/a/": page(extra=box)}, "B26")
        self.assertTrue(found, found)
        self.assertIn("covers the text", found[0][4])

    def test_b26_a_page_without_a_box_passes(self):
        self.assertEqual(self.run_check({"/a/": page()}, "B26"), [])

    def test_b5_twelve_header_links_fail(self):
        found = [f for f in self.run_check({"/a/": page(links=12)}, "B5") if "Tab stops" in f[4]]
        self.assertEqual([f[4][:9] for f in found], ["At 390 px", "At 1440 p"], found)

    def test_b5_three_header_links_pass(self):
        self.assertEqual([f for f in self.run_check({"/a/": page()}, "B5") if "Tab stops" in f[4]], [])


SEARCH = """<dialog class="search"><input type="search" aria-label="Zoeken"><ul class="results"></ul></dialog>
<script>
const d = document.querySelector('dialog'), i = d.querySelector('input'), list = d.querySelector('ul');
document.addEventListener('keydown', (e) => { if ((e.ctrlKey && e.key.toLowerCase() === 'k') || e.key === '/') {
  e.preventDefault(); if (!d.open) { d.showModal(); i.focus(); } } });
i.addEventListener('input', () => { list.innerHTML = i.value ? '<li class="pagefind-ui__result"><a class="pagefind-ui__result-link" '
  + 'href="/a/">Een klus maken</a><p class="pagefind-ui__result-excerpt">PATH tekst</p></li>' : ''; });
</script>"""


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class SearchPath(Harness):
    def test_b7_a_result_row_with_a_path_line_passes(self):
        html = page(extra=SEARCH.replace("PATH", '<span class="ds-result-path" data-ds-result-path>Klussen</span>'))
        found = self.run_check({"/a/": html}, "B7", {"search": [{"query": "klus", "expect": "/a/"}]})
        self.assertEqual([f for f in found if "path" in f[4]], [])

    def test_b7_a_result_row_without_a_path_line_fails(self):
        html = page(extra=SEARCH.replace("PATH", ""))
        found = self.run_check({"/a/": html}, "B7", {"search": [{"query": "klus", "expect": "/a/"}]})
        self.assertTrue(any("1 of 1 result rows have no path line" in f[4] for f in found), found)


if __name__ == "__main__":
    unittest.main()
