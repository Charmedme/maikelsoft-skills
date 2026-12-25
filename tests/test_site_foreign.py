"""Tests for doc-site on a foreign doc set (a set that doc-manual did not make): build_site.py, site_markdown.py,
scaffold_plan.py, sitecheck.py, and sitebrowse.py (items B1 to B11 and A24 of the foreign-set fix pass).

Run: python3 -m unittest tests.test_site_foreign. The browser tests need Playwright for Python and a Chromium;
without them, they skip. They need no axe-core.
"""
import contextlib
import functools
import http.server
import io
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins" / "dev-docs" / "skills" / "doc-site"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_site  # noqa: E402
import scaffold_plan  # noqa: E402
import site_markdown as smd  # noqa: E402
import sitecheck  # noqa: E402
import sitecheck_rules  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False
STRINGS = build_site.sh.STRINGS["nl"]
DESC = "Een beschrijving van precies genoeg tekens voor de meta description van deze pagina, met een paar woorden extra."
FRONT = f"description: {DESC}\nowner: Docs\nlast_validated: 2026-12-01\nstatus: ready\nsearch_terms: taak\n"
START = ("---\ntitle: Bordje handleiding\n" + FRONT + "type: start\n---\n\nMet Bordje plant je het werk.\n\n"
         "## Wat wil je doen?\n\n### Voor teamleden\n\n- [Een taak doen](taken/a.md)\n")


def png(path: pathlib.Path, width: int, height: int) -> None:
    """Write a white RGB PNG (a near-empty image for pngcheck.py)."""
    raw = b"".join(b"\x00" + b"\xff" * (3 * width) for _ in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = build_site.main([str(a) for a in argv])
    return code, out.getvalue(), err.getvalue()


class SetCase(unittest.TestCase):
    """A folder docs/manual with pages, docs/_meta/manual, and a site folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(self.tmp.name)
        self.dir, self.pages, self.meta, self.out = d, d / "docs" / "manual", d / "docs" / "_meta" / "manual", d / "site"
        self.meta.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, files: dict):
        for rel, text in files.items():
            (self.pages / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.pages / rel).write_text(text, encoding="utf-8")

    def build(self, *extra):
        return run("--pages", self.pages, "--meta", self.meta, "--out", self.out, "--force", *extra)

    def html(self, route):
        return (self.out / "dist" / route.strip("/") / "index.html").read_text(encoding="utf-8")


class Titles(SetCase):
    """B1: the title comes from the front matter, else the H1 with a warning; never the file stem."""

    def test_the_h1_is_the_title_with_a_warning(self):
        self.write({"index.md": START, "taken/a.md": "---\n" + FRONT + "type: how-to\n---\n\n# Een taak doen\n\nTekst.\n"})
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertIn("<h1>Een taak doen</h1>", self.html("/taken/a/"))
        self.assertIn("<title>Een taak doen | Bordje handleiding</title>", self.html("/taken/a/"))
        self.assertNotIn("<h1>a</h1>", self.html("/taken/a/"))
        self.assertIn("build_site: warning: taken/a.md has no 'title': the H1 'Een taak doen' is the title", err)

    def test_no_title_and_no_h1_stops_with_exit_1(self):
        self.write({"index.md": START, "taken/a.md": "---\n" + FRONT + "type: how-to\n---\n\nTekst.\n"})
        code, out, err = self.build()
        self.assertEqual(code, 1)
        self.assertIn("taken/a.md has no 'title' and no H1", err)

    def test_one_warning_line_for_each_missing_field(self):
        bare = "---\ntitle: Pagina {}\ntype: how-to\nstatus: ready\n---\n\nTekst.\n"
        self.write({"index.md": START, **{f"taken/{n}.md": bare.format(n) for n in "abc"}})
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertEqual(err.count("have no 'description'"), 1)
        self.assertIn("3 of 4 pages have no 'description' (A4 needs it)", err)
        self.assertIn("3 of 4 pages have no 'search_terms'", err)


class ForeignStart(SetCase):
    """B2: the start page under another name, the foreign front matter, and the start page parser."""

    FOREIGN = ("---\ntype: uitleg\neigenaar: Team\ngecontroleerd: 2026-12-20\n---\n\n# Werkprocessen\n\n"
               "> **In het kort**\n>\n> * Deze handleiding legt het werk uit.\n\n## Waar begin je?\n\n"
               "Zoek je situatie in de tabel.\n\n| Je situatie | Begin met |\n|---|---|\n| Alleen | [Taak](taken/a.md) |\n\n"
               "## Hulp nodig?\n\nMail de [beheerder](mailto:beheer@bordje.nl).\n")

    def page(self, kind="naslag"):
        return f"---\ntype: {kind}\neigenaar: Team\ngecontroleerd: 2026-12-20\n---\n\n# Een taak\n\nTekst.\n"

    def test_00_start_md_is_the_start_page_with_a_warning(self):
        self.write({"00-start.md": self.FOREIGN, "taken/a.md": self.page()})
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertIn("00-start.md is the start page", err)
        self.assertIn("<h1>Werkprocessen</h1>", (self.out / "dist" / "index.html").read_text(encoding="utf-8"))
        self.assertFalse((self.out / "dist" / "00-start").exists())

    def test_the_start_option_names_the_start_page(self):
        self.write({"home.md": self.FOREIGN, "taken/a.md": self.page()})
        code, out, err = self.build("--start", "home.md")
        self.assertEqual(code, 0, err)
        self.assertNotIn("is the start page", err)

    def test_foreign_keys_and_types_become_contract_values(self):
        self.write({"00-start.md": self.FOREIGN, "taken/a.md": self.page("naslag"), "taken/b.md": self.page("blabla")})
        code, out, err = self.build()
        a, b = self.html("/taken/a/"), self.html("/taken/b/")
        self.assertIn('<meta name="doc-type" content="reference">', a)
        self.assertIn('<meta name="last-validated" content="2026-12-20">', a)
        self.assertNotIn('content="blabla"', b)
        self.assertNotIn('name="doc-type"', b)
        self.assertIn("type that page-types.md does not have: blabla (1)", err)

    def test_the_type_map_of_style_md_comes_first(self):
        (self.meta / "style.md").write_text("# Style\n\n## Decisions\n\n| key | value |\n|---|---|\n"
                                            "| type_map | blabla=how-to |\n", encoding="utf-8")
        self.write({"00-start.md": self.FOREIGN, "taken/b.md": self.page("blabla")})
        self.build()
        self.assertIn('<meta name="doc-type" content="how-to">', self.html("/taken/b/"))

    def test_a_start_page_without_task_heading_has_no_cards_and_no_raw_markdown(self):
        self.write({"00-start.md": self.FOREIGN, "taken/a.md": self.page()})
        code, out, err = self.build()
        start = (self.out / "dist" / "index.html").read_text(encoding="utf-8")
        self.assertIn("shows no task cards", err)
        self.assertNotIn('class="ds-card"', start)
        hero = start.split('<section class="ds-hero">')[1].split("</section>")[0]
        for raw in ("&gt;", "| Je situatie", "**", "Zoek je situatie"):
            self.assertNotIn(raw, hero + "".join(start.split('class="ds-help"')[1:]))
        self.assertEqual(start.count('class="ds-help"'), 1)
        self.assertIn("beheerder", start.split('class="ds-help"')[1])

    def test_the_parser_keeps_the_help_line_after_the_cards(self):
        data = scaffold_plan.start_from_index("---\ntitle: X\n---\n\nLead.\n\n## Wat wil je doen?\n\n### Voor jou\n\n"
                                              "- [A](a.md)\n\nLukt iets niet? Vraag het aan de beheerder.\n")
        self.assertEqual([h["text"] for h in data["help"]], ["Lukt iets niet? Vraag het aan de beheerder."])
        data = scaffold_plan.start_from_index(self.FOREIGN)
        self.assertEqual((data["lead"], data["cards"]), ("", []))
        self.assertEqual([h["text"] for h in data["help"]], ["Mail de beheerder."])


class Callouts(unittest.TestCase):
    """B3: a blockquote callout of a foreign set renders as the callout of ':::note' and the others."""

    def render(self, md):
        return smd.Renderer(STRINGS).render(md)

    def test_let_op_tip_and_alert_are_callouts(self):
        self.assertIn('<aside class="ds-callout ds-callout--caution" aria-label="Let op">', self.render("> **Let op**\n>\n> Pas op.\n"))
        self.assertIn('<aside class="ds-callout ds-callout--tip" aria-label="Tip">', self.render("> **Tip:** doe dit.\n"))
        self.assertIn("<p>doe dit.</p>", self.render("> **Tip:** doe dit.\n"))
        self.assertIn("ds-callout--tip", self.render("> [!TIP]\n> Hallo\n"))

    def test_in_het_kort_is_the_summary_box(self):
        html = self.render("> **In het kort**\n>\n> * a\n> * b\n")
        self.assertIn('<aside class="ds-summary" aria-label="In het kort">', html)
        self.assertIn("<li>a</li>", html)

    def test_a_plain_blockquote_stays_a_quote(self):
        self.assertEqual(self.render("> Een quote met **vet**.\n"), "<blockquote><p>Een quote met <strong>vet</strong>.</p></blockquote>")


class Images(SetCase):
    """B8 and B10: the screen class follows images.md or the name; one wide SVG scrolls at its natural width."""

    def test_only_a_screen_image_gets_the_screen_frame(self):
        png(self.pages / "illustraties" / "cover.png", 40, 30)
        png(self.pages / "img" / "bord-2x.png", 40, 30)
        png(self.pages / "img" / "lijst.png", 40, 30)
        (self.meta / "images.md").write_text("# Images\n\n## Images\n\n| file | kind |\n|---|---|\n"
                                             "| img/lijst.png | screenshot |\n| illustraties/cover.png | illustration |\n",
                                             encoding="utf-8")
        body = "![Cover](../illustraties/cover.png)\n\n![Bord](../img/bord-2x.png)\n\n![Lijst](../img/lijst.png)\n"
        self.write({"index.md": START, "taken/a.md": "---\ntitle: A\n" + FRONT + "type: how-to\n---\n\n" + body})
        self.assertEqual(self.build()[0], 0)
        html = self.html("/taken/a/")
        self.assertIn('<figure class="ds-figure"><img src="/illustraties/cover.png"', html)
        self.assertIn('<figure class="ds-figure ds-figure--screen"><img src="/img/bord-2x.png"', html)
        self.assertIn('<figure class="ds-figure ds-figure--screen"><img src="/img/lijst.png"', html)

    def test_one_wide_svg_goes_into_a_scroll_box(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300"><text font-size="14">x</text></svg>'
        (self.pages / "img").mkdir(parents=True)
        (self.pages / "img" / "flow.svg").write_text(svg, encoding="utf-8")
        (self.pages / "img" / "klein.svg").write_text(svg.replace("1200", "600"), encoding="utf-8")
        body = "![De flow](../img/flow.svg)\n\n![Klein](../img/klein.svg)\n"
        self.write({"index.md": START, "taken/a.md": "---\ntitle: A\n" + FRONT + "type: how-to\n---\n\n" + body})
        self.build()
        html = self.html("/taken/a/")
        self.assertIn('<figure class="ds-figure ds-figure--scroll"><div class="ds-scroll" role="region" tabindex="0" '
                      'aria-label="De flow"><img src="/img/flow.svg"', html)
        self.assertIn('<figure class="ds-figure"><img src="/img/klein.svg"', html)


class SiteChecks(SetCase):
    """B5, B8, B11, and A24 in sitecheck.py."""

    def check(self, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            sitecheck.main([str(self.out / "dist"), "--source", str(self.pages), "--tokens", str(self.out / "tokens.css"),
                            *map(str, extra)])
        return out.getvalue()

    def test_a4_counts_the_page_part_of_a_long_title(self):
        title = "De weg van een verzoek naar productie en terug"  # 46 characters: with the site title over 60
        self.write({"index.md": START, "taken/a.md": f"---\ntitle: {title}\n" + FRONT + "type: how-to\n---\n\nTekst.\n"})
        self.build("--title", "Werkprocessen met AI-agents")
        self.assertIn('<meta property="og:site_name" content="Werkprocessen met AI-agents">', self.html("/taken/a/"))
        self.assertNotIn("A4 The page title", self.check())

    def test_a4_takes_the_site_title_of_sitecheck_json_without_og_site_name(self):
        page = sitecheck_rules.read("<html lang=nl><head><title>" + "x" * 46 + " | Werkprocessen met AI-agents</title>"
                                    f'<meta name="description" content="{DESC}"></head><body><h1>x</h1></body></html>')
        ctx = {"lang": "nl", "profile": "manual", "site_title": "Werkprocessen met AI-agents"}
        self.assertFalse([f for f in sitecheck_rules.check_page(page, ctx) if "page title" in f[3]])
        ctx["site_title"] = ""
        self.assertTrue([f for f in sitecheck_rules.check_page(page, ctx) if "page title" in f[3]])

    def test_a32_reads_only_the_screen_images_of_the_pages(self):
        png(self.pages / "illustraties" / "cover.png", 300, 200)
        png(self.pages / "img" / "ongebruikt.png", 300, 200)
        png(self.pages / "img" / "leeg-2x.png", 300, 200)
        body = "![Cover](../illustraties/cover.png)\n\n![Leeg](../img/leeg-2x.png)\n"
        self.write({"index.md": START, "taken/a.md": "---\ntitle: A\n" + FRONT + "type: how-to\n---\n\n" + body})
        self.build()
        a32 = [ln for ln in self.check().splitlines() if " A32 " in ln]
        self.assertEqual(len(a32), 1, a32)
        self.assertIn("leeg-2x.png", a32[0])

    def test_the_summary_line_counts_the_404_page(self):
        self.write({"index.md": START, "taken/a.md": "---\ntitle: A\n" + FRONT + "type: how-to\n---\n\nTekst.\n"})
        self.build()
        self.assertIn("| pages=3 (with 404.html)", self.check())

    def test_the_plan_path_works_with_a_config_in_another_folder(self):
        (self.meta / "plan.md").write_text("# Plan\n\n## Pages\n\n| path | type | title | section |\n|---|---|---|---|\n"
                                           "| taken/a.md | how-to | A | Taken |\n", encoding="utf-8")
        self.write({"index.md": START, "taken/a.md": "---\ntitle: A\n" + FRONT + "type: how-to\n---\n\nTekst.\n"})
        self.build()
        other = self.dir / "elders" / "deep"
        other.mkdir(parents=True)
        cfg = json.loads((self.out / "sitecheck.json").read_text(encoding="utf-8"))
        cfg["plan"] = os.path.relpath(self.meta / "plan.md", other)
        (other / "sitecheck.json").write_text(json.dumps(cfg), encoding="utf-8")
        self.assertNotIn("plan.md is not found", self.check("--config", other / "sitecheck.json"))

    def test_a24_masks_a_confirmed_label(self):
        labels = "# UI labels\n\n## Labels\n\n| label_nl | label_en | screen | source | status | proposal |\n|---|---|---|---|---|---|\n"
        page = "---\ntitle: Start a task\n---\n\nSelect **I'll do this now** to start the task.\n"
        self.pages.mkdir(parents=True)
        (self.pages / "a.md").write_text(page, encoding="utf-8")
        site = types.SimpleNamespace(root=self.dir / "site" / "dist")
        for status, want in (("confirmed", 0), ("OPEN-2", 1)):
            (self.meta / "labels.md").write_text(labels + f"| Ik doe dit nu | I'll do this now | x | y | {status} | |\n",
                                                 encoding="utf-8")
            found = []
            sitecheck.check_source(site, lambda *f: found.append(f), self.pages, self.meta / "labels.md")
            self.assertEqual(len([f for f in found if "STE-4.2" in f[4]]), want, (status, found))


class Docs(unittest.TestCase):
    """B4, B7, B9, B11: the text of the skill."""

    def setUp(self):
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.profiles = (SKILL / "references" / "profiles.md").read_text(encoding="utf-8")
        self.checks = (SKILL / "references" / "site-checks.md").read_text(encoding="utf-8")

    def test_skill_md_stays_under_20000_bytes(self):
        self.assertLess(len(self.skill.encode("utf-8")), 20000)

    def test_the_static_commands_give_source_tokens_and_content(self):
        self.assertIn("--source docs/<set> --tokens docs-site/tokens.css", self.skill)
        self.assertIn("--content docs/<set>", self.skill)

    def test_profiles_has_the_foreign_set_and_axe_without_npm(self):
        self.assertIn("## Foreign set", self.profiles)
        self.assertIn("registry.npmjs.org/axe-core/-/axe-core-", self.profiles)
        self.assertIn("tar -xzf", self.profiles)

    def test_site_checks_has_the_a16_fix_and_the_sweep_sheets(self):
        self.assertRegex(self.checks, r"\| A16, A17 \| .*1200 px")
        self.assertIn("sweep-light.png", self.checks)

    def test_the_check_ranges_agree(self):
        self.assertIn("A1-A45", (SCRIPTS / "sitecheck.py").read_text(encoding="utf-8").splitlines()[1])
        self.assertIn("B1-B29", (SCRIPTS / "sitebrowse.py").read_text(encoding="utf-8").splitlines()[1])
        self.assertIn("A1 to A45", self.checks)
        self.assertIn("B1 to B29", self.checks)
        for b in ("B20", "B21", "B22", "B23", "B24", "B25", "B26", "B27", "B28", "B29", "A38", "A39", "A40", "A41", "A42", "A43", "A44", "A45"):
            self.assertIn(f"| {b} |", self.checks)


def browse(dist, *args):
    out = subprocess.run([sys.executable, str(SCRIPTS / "sitebrowse.py"), str(dist), *map(str, args)],
                         capture_output=True, text=True, timeout=300, cwd=str(dist))
    return out.returncode, out.stdout, out.stderr


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class Browser(unittest.TestCase):
    """B2 at 1440 px, the hero height, B3 with a scroll box, and the axe rule of B4."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dist = pathlib.Path(self.tmp.name) / "site" / "dist"
        self.dist.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def site(self, body: str, style: str = ""):
        (self.dist / "index.html").write_text(
            f'<!doctype html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width"><title>Start</title><style>body{{margin:0}}{style}</style></head>'
            f"<body><main>{body}</main></body></html>", encoding="utf-8")

    def test_b2_checks_1440_px_too(self):
        self.site("<h1>Start</h1><div class=w>x</div>", "@media (min-width:1000px){.w{width:2600px}}")
        code, out, err = browse(self.dist, "--checks", "B2")
        self.assertIn("At 1440 px the page scrolls sideways", out, err)
        self.assertNotIn("At 320 px", out)

    def test_b14_checks_the_hero_height_at_1440_px(self):
        self.site('<section class="ds-hero" style="height:800px"><h1>Start</h1></section>')
        code, out, err = browse(self.dist, "--checks", "B14", "--profile", "manual")
        self.assertIn("At 1440 px the hero of the start page is 800 px high", out, err)

    def test_b1_alone_needs_axe_and_gives_the_way_without_node(self):
        self.site("<h1>Start</h1>")
        code, out, err = browse(self.dist, "--checks", "B2")
        self.assertNotEqual(code, 3, err)
        code, out, err = browse(self.dist, "--checks", "B1")
        self.assertEqual(code, 3)
        self.assertIn("curl -fsSLO https://registry.npmjs.org/axe-core/-/axe-core-", err)

    def test_b3_names_the_file_and_measures_a_scroll_box_at_its_width(self):
        (self.dist / "flow.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" '
                                            'height="300"><text x="10" y="20" font-size="16">Stap</text></svg>', encoding="utf-8")
        (self.dist / "klein.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="600" '
                                             'height="300"><text x="10" y="20" font-size="8">Stap</text></svg>', encoding="utf-8")
        self.site('<figure class="ds-figure ds-figure--scroll"><div class="ds-scroll" role="region" tabindex="0" '
                  'aria-label="Flow" style="overflow-x:auto"><img src="/flow.svg" alt="Flow" width="1200" height="300" '
                  'style="max-width:none"></div></figure><img src="/klein.svg" alt="Klein" width="600" height="300" '
                  'style="max-width:100%;height:auto">', "main{max-width:680px}")
        code, out, err = browse(self.dist, "--checks", "B3")
        self.assertNotIn("does not fit", out, err)
        self.assertNotIn("flow.svg", out)
        self.assertIn("(klein.svg)", out)


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class HeroCss(SetCase):
    """B6: a 1536 x 1024 hero image stays in the hero at 1440 px, and the hero is 360 px high or less."""

    def test_a_wide_hero_image_fits(self):
        png(self.pages / "illustraties" / "cover.png", 1536, 1024)
        start = START.replace("Met Bordje plant je het werk.", "Met Bordje plant je het werk.\n\n![Cover](illustraties/cover.png)")
        self.write({"index.md": start, "taken/a.md": "---\ntitle: A\n" + FRONT + "type: how-to\n---\n\nTekst.\n"})
        self.build("--title", "Bordje handleiding")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(
            type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(self.out / "dist")))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
                try:
                    browser = p.chromium.launch()
                except Exception:  # noqa: BLE001 (no browser of this Playwright version: a Chromium on the PATH)
                    browser = p.chromium.launch(executable_path=exe)
                pg = browser.new_page(viewport={"width": 1440, "height": 900})
                pg.goto(f"http://127.0.0.1:{server.server_address[1]}/")
                extra, height = pg.evaluate("() => [document.documentElement.scrollWidth - innerWidth, "
                                            "document.querySelector('.ds-hero').getBoundingClientRect().height]")
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
        self.assertLessEqual(extra, 0)
        self.assertLessEqual(height, 360)


if __name__ == "__main__":
    unittest.main()
