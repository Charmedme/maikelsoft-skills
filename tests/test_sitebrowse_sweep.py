"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitebrowse_sweep.py: B20 (edges), B22 (measure), B23 (sweep).

The rule tests use probe values, without a browser. The page tests serve small HTML pages with the layout of
references/layout.md and need Playwright for Python with a Chromium; without them, they skip. The last test keeps
the layout tokens of the static profile (site_theme.py) equal to layout.css of the scaffold.
Run: python3 -m unittest tests.test_sitebrowse_sweep
"""
import importlib.util
import pathlib
import re
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent / "plugins" / "dev-docs" / "skills" / "doc-site"
sys.path.insert(0, str(SKILL / "scripts"))
import sitebrowse_sweep as sw  # noqa: E402

HAS_PLAYWRIGHT = importlib.util.find_spec("playwright") is not None


def probe(**kw):
    p = {"left": 304, "right": 1076, "vw": 1100, "side": 280, "toc": None, "sections": 0, "bar": False, "menu": False,
         "label": True, "gutter": 24, "measure": 576, "max": 960, "card": 224, "hscroll": 0, "wide": [], "prose": [],
         "cards": [], "tables": [], "api": False}
    p.update(kw)
    return p


class Edges(unittest.TestCase):
    def test_left_edge_after_the_sidebar_and_right_edge_before_the_screen_edge_pass(self):
        self.assertEqual(sw.edge_findings(probe()), [])

    def test_a_centred_column_fails_on_both_edges(self):
        found = sw.edge_findings(probe(left=400, right=1000))
        self.assertEqual(len(found), 2, found)
        self.assertIn("not at x 304", found[0])

    def test_without_the_sidebar_the_content_starts_one_gutter_after_the_screen_edge(self):
        self.assertEqual(sw.edge_findings(probe(side=None, vw=900, left=24, right=876)), [])
        self.assertTrue(sw.edge_findings(probe(side=None, vw=900, left=16, right=876)))

    def test_with_the_toc_column_the_content_ends_one_gutter_before_it(self):
        self.assertEqual(sw.edge_findings(probe(vw=1440, toc=1200, right=1176)), [])
        found = sw.edge_findings(probe(vw=1440, toc=1200, right=1000))
        self.assertIn("before the TOC column at x 1200", found[0])

    def test_on_a_very_wide_screen_the_content_stops_at_the_maximum(self):
        self.assertEqual(sw.edge_findings(probe(vw=1920, right=304 + 960)), [])
        self.assertIn("the content maximum", sw.edge_findings(probe(vw=1920, right=1896))[0])

    def test_the_bar_on_this_page_starts_at_the_content_edge(self):
        self.assertEqual(sw.edge_findings(probe(barLeft=304.5)), [])
        self.assertIn("the bar 'On this page' starts at x 16", sw.edge_findings(probe(barLeft=16))[0])

    def test_one_px_of_rounding_passes(self):
        self.assertEqual(sw.edge_findings(probe(left=305, right=1077)), [])


class States(unittest.TestCase):
    def test_the_documented_states_pass(self):
        self.assertEqual(sw.state_findings(1100, probe()), [])
        self.assertEqual(sw.state_findings(390, probe(side=None, menu=True, label=False, left=16, right=374, vw=390)), [])
        self.assertEqual(sw.state_findings(1440, probe(vw=1440, toc=1200, right=1176, sections=3)), [])
        self.assertEqual(sw.state_findings(1000, probe(sections=3, bar=True)), [])
        # the layout option outline=inline: the list under the title at each width, no column and no bar
        self.assertEqual(sw.state_findings(1300, probe(sections=3, outline="inline")), [])
        self.assertEqual(sw.state_findings(600, probe(side=None, menu=True, label=False, sections=3, outline="inline")), [])
        self.assertIn("no column and no bar", sw.state_findings(1300, probe(sections=3, toc=1000, outline="inline"))[0])
        self.assertIn("no column and no bar", sw.state_findings(600, probe(side=None, menu=True, label=False, sections=3, bar=True, outline="inline"))[0])
        self.assertIn("from 1152 px the column", sw.state_findings(1300, probe(sections=3, bar=True))[0])

    def test_a_sidebar_under_the_menu_breakpoint_fails(self):
        self.assertIn("menu button", sw.state_findings(760, probe(vw=760))[0])

    def test_a_toc_column_under_its_breakpoint_fails_and_a_hidden_header_search_is_no_finding(self):
        found = sw.state_findings(1100, probe(sections=3, toc=900, right=876))
        self.assertTrue(any("TOC column" in f for f in found), found)
        self.assertEqual(sw.state_findings(1100, probe(label=None)), [])

    def test_scroll_overlap_and_blocks_fail(self):
        found = sw.state_findings(1100, probe(hscroll=12, left=270, wide=["table ends at x 1200"], prose=["p 700 px"],
                                              cards=["ds-card-grid card 150 px"], tables=["div.ds-table"]))
        text = " | ".join(found)
        for part in ("sideways by 12 px", "under the sidebar", "runs out of the content area", "wider than the measure",
                     "card minimum", "does not scroll"):
            self.assertIn(part, text)


class Measure(unittest.TestCase):
    def test_lines_in_the_range_pass_and_the_last_line_does_not_count(self):
        self.assertEqual(sw.measure_findings([{"text": "a", "lines": [66, 70, 64, 12]}], True), [])

    def test_more_than_80_characters_is_an_error_and_more_than_75_a_warning(self):
        self.assertEqual(sw.measure_findings([{"text": "a", "lines": [82, 70, 3]}], True)[0][0], "error")
        self.assertEqual(sw.measure_findings([{"text": "a", "lines": [77, 70, 3]}], True)[0][0], "warning")

    def test_short_lines_fail_only_with_room_for_the_measure(self):
        short = [{"text": "a", "lines": [40, 38, 3]}]
        self.assertEqual(sw.measure_findings(short, True)[0][0], "error")
        self.assertEqual(sw.measure_findings(short, False), [])

    def test_a_paragraph_of_one_full_line_is_not_measured(self):
        self.assertEqual(sw.measure_findings([{"text": "a", "lines": [90, 3]}], True), [])


CSS = ("body{margin:0;font:16px/1.5 sans-serif}:root{--ds-gutter:24px;--ds-measure:500px;--ds-content-max:900px;"
       "--ds-card-min:200px}.ds-header{height:40px}.ds-sidebar{position:fixed;left:0;top:0;width:280px;height:100vh}"
       "main{margin-left:280px;padding:0 24px}.ds-content{max-width:900px}.ds-body>*{max-width:500px}.ds-menubtn{display:none}"
       "@media (max-width:799px){.ds-sidebar,.ds-searchbtn .label{display:none}main{margin-left:0}.ds-menubtn{display:block}}")
BODY = ('<header class="ds-header"><button class="ds-menubtn">Menu</button><button class="ds-searchbtn">'
        '<span class="label">Zoeken</span></button></header><nav class="ds-sidebar"><a href="/">Start</a></nav>'
        '<main><div class="ds-content"><h1>Titel</h1><div class="ds-body"><p>{text}</p></div></div></main>')
TEXT = " ".join(["Een korte zin met gewone woorden voor de test van de regel."] * 12)


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class Pages(unittest.TestCase):
    def run_check(self, pages: dict[str, str], check: str) -> list[tuple]:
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
            run = sitebrowse.Run(type("A", (), {"profile": "manual"})(), browser, base, list(pages), {}, "")
            run.templates = list(pages)
            sitebrowse.CHECKS[check](run)
            browser.close()
        return run.found

    def page(self, css=""):
        return (f'<!doctype html><html lang="nl"><head><meta name="viewport" content="width=device-width">'
                f"<style>{CSS}{css}</style></head><body>{BODY.replace('{text}', TEXT)}</body></html>")

    def test_the_layout_of_layout_md_passes_b20_b22_and_b23(self):
        for check in ("B20", "B22", "B23"):
            self.assertEqual(self.run_check({"/": self.page()}, check), [], check)

    def test_a_centred_column_fails_b20_at_the_wide_widths(self):
        found = self.run_check({"/": self.page(".ds-content{margin:0 auto}")}, "B20")
        self.assertTrue(found and all(f[3] == "B20" for f in found), found)
        self.assertTrue(any("1920 px" in f[4] for f in found), found)

    def test_a_long_measure_fails_b22(self):
        found = self.run_check({"/": self.page(".ds-body>*{max-width:none}")}, "B22")
        self.assertTrue(any("characters" in f[4] for f in found), found)

    def test_a_fixed_width_block_fails_b23_with_the_sideways_scroll(self):
        found = self.run_check({"/": self.page(".ds-body{min-width:900px}")}, "B23")
        self.assertTrue(any("sideways" in f[4] and f[4].startswith("320 px") for f in found), found)
        self.assertTrue(any("400% zoom" in f[4] for f in found), found)


class Tokens(unittest.TestCase):
    def test_the_static_profile_has_the_tokens_of_layout_css(self):
        import site_theme  # noqa: PLC0415
        css = (SKILL / "assets" / "base" / "src" / "styles" / "layout.css").read_text(encoding="utf-8")
        for name in ("gutter", "measure", "content-max", "toc-width", "card-min", "cell-min"):
            value = re.search(rf"--ds-{name}: ([^;]+);", css).group(1)
            self.assertIn(f"--ds-{name}:{value};", site_theme.LAYOUT, name)


if __name__ == "__main__":
    unittest.main()
