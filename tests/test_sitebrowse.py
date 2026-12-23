"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitebrowse.py: the browser checks.

The exit codes run always: 3 without Playwright or axe-core, 2 for bad usage.
The browser tests need Playwright for Python, a Chromium, and axe-core: set
AXE_CORE_JS to the path of axe.min.js. Without them, the tests skip. They use the
fixture site of test_sitecheck.py (3 pages): the clean site passes, and a broken
site fails on reflow, axe, contrast, diagram text, the menu, search, and the
start page. Run: python3 -m unittest discover -s tests
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE.parent / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts" / "sitebrowse.py"
sys.path.insert(0, str(HERE))
import _sitecheck_helpers as fixture  # noqa: E402

AXE = os.environ.get("AXE_CORE_JS", "")
HAS_PLAYWRIGHT = importlib.util.find_spec("playwright") is not None


def browse(dist, *args, env=None):
    """Run sitebrowse.py on the build folder. Return (exit code, findings, stderr)."""
    run = subprocess.run([sys.executable, str(SCRIPT), str(dist), "--format", "json", *args],
                         capture_output=True, text=True, env=env, timeout=600)
    found = json.loads(run.stdout) if run.returncode in (0, 1) and run.stdout.strip() else []
    return run.returncode, found, run.stderr


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dist = fixture.build_site(self.tmp / "site")

    def edit(self, rel, old, new):
        f = self.tmp / "site" / rel
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new), encoding="utf-8")


class ExitCodes(Base):
    def test_exit_3_without_playwright(self):
        fake = self.tmp / "fake" / "playwright"
        fake.mkdir(parents=True)
        (fake / "__init__.py").write_text("raise ImportError('no playwright in this test')\n", encoding="utf-8")
        code, _, err = browse(self.dist, env={**os.environ, "PYTHONPATH": str(fake.parent)})
        self.assertEqual(code, 3)
        self.assertIn("Playwright for Python is missing", err)

    @unittest.skipUnless(HAS_PLAYWRIGHT, "Playwright is not installed")
    def test_exit_3_without_axe(self):
        code, _, err = browse(self.dist, "--axe", str(self.tmp / "no-axe.js"))
        self.assertEqual(code, 3)
        self.assertIn("axe-core is missing", err)

    def test_exit_2_for_bad_usage(self):
        self.assertEqual(browse(self.tmp / "nothing")[0], 2)
        self.assertEqual(browse(self.dist, "--checks", "B99")[0], 2)


@unittest.skipUnless(HAS_PLAYWRIGHT and AXE and pathlib.Path(AXE).is_file(),
                     "needs Playwright for Python and AXE_CORE_JS (the path of axe.min.js)")
class Browser(Base):
    def run_checks(self, *args):
        code, found, err = browse(self.dist, "--axe", AXE, "--out", str(self.tmp / "shots"), *args)
        if code == 3:
            self.skipTest(f"Chromium does not start: {err.strip()[:200]}")
        return code, found

    def test_clean_site_passes_and_makes_the_screenshots(self):
        code, found = self.run_checks()
        self.assertEqual(code, 0, found)
        self.assertEqual([f["rule"] for f in found], ["B13"])
        shots = sorted(p.name for p in (self.tmp / "shots").glob("*.png"))
        self.assertEqual(len(shots), 24)  # 3 templates (start, how-to, 404) x 3 widths x 2 themes, 2 menus, 4 compare sheets
        self.assertIn("taken-390-dark.png", shots)
        self.assertIn("menu-390-light.png", shots)

    def test_broken_site_fails_each_check(self):
        self.edit("dist/taken/index.html", "<h2 id=\"voorbereiding\">",
                  '<div style="width: 600px">Een brede tabel zonder eigen scrollvak.</div>\n'
                  '<p style="color: #b8b8b8">Lichtgrijze tekst die slecht te lezen is.</p>\n'
                  '<svg role="img" viewBox="0 0 1200 120" width="1200" height="120"><title>Een breed schema</title>'
                  '<text x="10" y="24" font-size="14">Te doen</text></svg>\n'
                  '<figure><svg role="img" viewBox="0 0 1200 120" width="1200" height="120"><title>Een klein schema'
                  '</title><text x="10" y="24" font-size="14">Klaar</text></svg></figure>\n<h2 id="voorbereiding">')
        self.edit("dist/_astro/site.js", 'if (e.key === "Escape" && btn', 'if (e.key === "Esc" && btn')
        self.edit("dist/index.html", '<h2 id="waar-begin-je">', "<p>" + "Een lange inleiding. " * 120 + "</p>\n<h2 id=\"waar-begin-je\">")
        self.edit("sitecheck.json", '"expect": "/over/"', '"expect": "/taken/"')
        code, found = self.run_checks("--checks", "B1,B2,B3,B4,B6,B7,B14")
        rules = {f["rule"] for f in found}
        self.assertEqual(code, 1)
        self.assertEqual(rules, {"B1", "B2", "B3", "B4", "B6", "B7", "B14"}, found)
        self.assertTrue(any("color-contrast" in f["message"] for f in found if f["rule"] == "B1"))
        self.assertTrue(any("'fout'" in f["message"] for f in found if f["rule"] == "B7"))
        b3 = [f["message"] for f in found if f["rule"] == "B3"]
        self.assertTrue(any("does not fit" in m for m in b3) and any("At 390 px the text" in m for m in b3), b3)

    def test_b15_a_table_that_squeezes_its_cells_fails(self):
        self.edit("dist/taken/index.html", '<h2 id="voorbereiding">',
                  '<table style="width: 100%; table-layout: fixed"><thead><tr><th>Rol</th><th>Status</th><th>Inbreng</th>'
                  '<th>Extra</th><th>Meer</th></tr></thead><tbody><tr><td>Ouder</td><td>verplicht</td>'
                  '<td>Maakt klusjes, geeft ze aan gezinsleden en keurt ze goed als het werk klaar is.</td>'
                  '<td>x</td><td>y</td></tr></tbody></table>\n<h2 id="voorbereiding">')
        code, found = self.run_checks("--checks", "B15")
        self.assertEqual(code, 1)
        self.assertTrue(all(f["rule"] == "B15" for f in found) and found, found)

    def test_b12_reads_the_lighthouse_result(self):
        stub = self.tmp / "bin" / "lighthouse"
        stub.parent.mkdir()
        stub.write_text('#!/bin/sh\necho \'{"audits": {"largest-contentful-paint": {"numericValue": 3200}, '
                        '"cumulative-layout-shift": {"numericValue": 0.02}}}\'\n', encoding="utf-8")
        stub.chmod(0o755)
        code, found, err = browse(self.dist, "--axe", AXE, "--checks", "B12",
                                  env={**os.environ, "PATH": f"{stub.parent}{os.pathsep}{os.environ.get('PATH', '')}"})
        if code == 3:
            self.skipTest(f"Chromium does not start: {err.strip()[:200]}")
        self.assertEqual(code, 1)
        self.assertTrue(found and all(f["rule"] == "B12" and "LCP 3.20 s" in f["message"] and "Lighthouse" in f["message"]
                                      for f in found), found)

    def test_keyboard_targets_spacing_print_and_theme(self):
        self.edit("dist/index.html", '<a class="skip" href="#inhoud">Naar de inhoud</a>', "")
        self.edit("dist/index.html", '<div class="cards">',
                  '<nav aria-label="Klein"><a href="/taken/" style="font-size: 8px; line-height: 1">a</a> '
                  '<a href="/over/" style="font-size: 8px; line-height: 1">b</a></nav>\n'
                  '<div style="width: 200px; height: 30px; overflow: hidden">Kort label met tekst</div>\n<div class="cards">')
        self.edit("dist/_astro/site.css", "@media print { header.top, nav, dialog { display: none; }",
                  "@media print { nav { display: block !important; }")
        self.edit("dist/_astro/site.js", 'localStorage.setItem("theme", sel.value);', "")
        code, found = self.run_checks("--checks", "B5,B8,B9,B10,B11")
        self.assertEqual(code, 1)
        self.assertEqual({f["rule"] for f in found}, {"B5", "B8", "B9", "B10", "B11"}, found)


@unittest.skipUnless(HAS_PLAYWRIGHT and AXE and pathlib.Path(AXE).is_file(),
                     "needs Playwright for Python and AXE_CORE_JS (the path of axe.min.js)")
class SearchBoxAndSentences(Base):
    """Q3b: B7 clicks and taps the search box of the start page; B17 types whole questions and synonyms."""

    run_checks = Browser.run_checks

    BOX = ('<button type="button" class="ds-search-box">Zoek in de handleiding</button>\n'
           '<script>document.querySelector(".ds-search-box").addEventListener("click", (e) => {%s '
           'document.querySelector(".search-open").click(); });\n'
           'window.addEventListener("click", (e) => { const d = document.querySelector("dialog.search"); '
           'if (d.open && !d.contains(e.target) && !e.target.closest(".search-open")) d.close(); });</script>\n<h2 id="waar-begin-je">')

    def test_b7_a_search_box_whose_click_reaches_the_window_fails(self):
        self.edit("dist/index.html", '<h2 id="waar-begin-je">', self.BOX % "e.stopPropagation();")
        code, found = self.run_checks("--checks", "B7")
        self.assertEqual((code, found), (0, []))
        self.edit("dist/index.html", "e.stopPropagation();", "")
        code, found = self.run_checks("--checks", "B7")
        self.assertEqual(code, 1)
        self.assertTrue(any("click on the search box at 1440 px" in f["message"] for f in found), found)
        self.assertTrue(any("tap on the search box at 390 px" in f["message"] for f in found), found)

    def test_b17_types_questions_and_synonyms_in_the_search_box(self):
        (self.tmp / "site" / "task-test.md").write_text(
            "# Task test\n\n## Questions\n\n| id | question | answer_page | search |\n|---|---|---|---|\n"
            "| Q1 | Taken beheren | taken.md | |\n| Q2 | Zwemmen in zee? | over.md | |\n", encoding="utf-8")
        (self.tmp / "site" / "src" / "search.json").write_text(json.dumps(
            {"stop": {"nl": []}, "synonyms": {"nl": {"kaartje": "taak", "zzz": "taak"}}}), encoding="utf-8")
        code, found = self.run_checks("--checks", "B17", "--task-test", str(self.tmp / "site" / "task-test.md"))
        self.assertEqual(code, 1)
        messages = [f["message"] for f in found if f["rule"] == "B17"]
        self.assertTrue(any("'Zwemmen in zee?' finds no page" in m for m in messages), messages)
        self.assertTrue(any("synonym 'zzz'" in m for m in messages), messages)
        self.assertFalse(any("synonym 'kaartje'" in m for m in messages), messages)
        self.assertIn("1 of 2 questions show their answer page in the first 3 results", messages)


class Templates(unittest.TestCase):
    """The default screenshot templates (no browser needed)."""

    def test_default_templates_take_one_page_of_each_kind(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import sitebrowse  # noqa: E402 - the module imports Playwright only in main()
        routes = ["/", "/a/", "/b/", "/c/", "/d/", "/e/"]
        kinds = {"/": "start", "/a/": "tutorial", "/b/": "how-to", "/c/": "how-to+child", "/d/": "reference", "/e/": "how-to"}
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "404.html").write_text("x", encoding="utf-8")
            out = sitebrowse.default_templates(pathlib.Path(tmp), routes, kinds)
        self.assertEqual(out, ["/", "/b/", "/d/", "/c/", "/404.html"])


# ---------- Package Q6 of dev-docs 2.4.0 (demo 4): B18, the screen size, the dark rule, the release blocks,
# the child faces, the search rank, and the install size. docs-html.mjs runs with node (skip without it).
import re  # noqa: E402
import struct  # noqa: E402
import zlib  # noqa: E402

SKILL = SCRIPT.parent.parent
SCRIPTS = SKILL / "scripts"
SRC = SKILL / "assets" / "base" / "src"
STYLES = SRC / "styles"
sys.path.insert(0, str(SCRIPTS))
NODE = shutil.which("node")


def text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def rewrite(html: str) -> str:
    """Run rewrite() of docs-html.mjs on one HTML page."""
    script = f"import {{ rewrite }} from {json.dumps((SRC / 'docs-html.mjs').as_uri())};\n" \
             "let s = ''; process.stdin.on('data', (d) => { s += d; }).on('end', () => process.stdout.write(rewrite(s)));\n"
    run = subprocess.run([NODE, "--input-type=module", "-e", script], input=html, capture_output=True, text=True, timeout=60)
    if run.returncode:
        raise AssertionError(run.stderr)
    return run.stdout


def page(body: str, lang: str = "nl", child: bool = False) -> str:
    reader = ' data-reader="child"' if child else ""
    return (f'<html lang="{lang}"><body><div class="ds-title-block"{reader}></div>'
            f'<div class="sl-markdown-content">{body}</div><footer></footer></body></html>')


def png(path: pathlib.Path, width: int, height: int) -> None:
    """A grey PNG of the given size (no Pillow)."""
    raw = b"".join(b"\x00" + b"\xc8\xc8\xc8" * width for _ in range(height))
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Playwright for Python")
class B18Whole(unittest.TestCase):
    """S1 (D19): a screen image that the CSS cuts or covers fails B18 at 390, 820, and 1440 px."""

    FIG = '<figure class="ds-figure ds-figure--screen">{0}<img src="/shot.png" alt="Scherm" width="360" height="200">{1}</figure>'

    def run_b18(self, body: str) -> list[tuple]:
        import sitebrowse  # noqa: PLC0415 - imports Playwright only in main()
        from playwright.sync_api import Error, sync_playwright  # noqa: PLC0415
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        png(tmp / "shot.png", 360, 200)
        (tmp / "index.html").write_text(
            '<!doctype html><html lang="nl"><head><meta name="viewport" content="width=device-width">'
            '<style>body { margin: 0 16px; } main { max-width: 680px; } img { max-width: 100%; height: auto; display: block; }'
            '</style></head><body><main><h1>Test</h1>' + body + "</main></body></html>", encoding="utf-8")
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
            run = sitebrowse.Run(type("A", (), {"profile": "manual"})(), browser, base, ["/"], {}, "")
            sitebrowse.b18_whole(run)
            browser.close()
        return run.found

    def test_a_whole_image_passes(self):
        self.assertEqual(self.run_b18(self.FIG.format("", "<figcaption>Zo ziet het eruit</figcaption>")), [])

    def test_a_zoom_sign_over_the_corner_fails(self):
        found = self.run_b18('<figure class="ds-figure ds-figure--screen" style="position: relative; width: fit-content">'
                             '<img src="/shot.png" alt="Scherm" width="360" height="200">'
                             '<span class="ds-zoom__icon" style="position: absolute; right: 4px; bottom: 4px; width: 60px; '
                             'height: 60px; background: #fff"></span></figure>')
        self.assertEqual({f[3] for f in found}, {"B18"})
        self.assertTrue(all("under span.ds-zoom__icon" in f[4] for f in found), found)
        self.assertEqual(len(found), 3, found)  # one finding at each width

    def test_a_plate_that_clips_fails(self):
        found = self.run_b18('<figure class="ds-figure ds-figure--screen" style="width: 200px; overflow: hidden">'
                             '<img src="/shot.png" alt="Scherm" width="360" height="200" style="max-width: none"></figure>')
        self.assertTrue(found and all("cut by figure.ds-figure" in f[4] for f in found), found)

    def test_an_image_outside_the_viewport_fails_at_390(self):
        found = self.run_b18('<img data-zoom="true" src="/shot.png" alt="Scherm" width="360" height="200" '
                             'style="max-width: none; margin-left: 120px">')
        self.assertEqual([f[4].split(" a screen")[0] for f in found], ["At 390 px"], found)
        self.assertIn("outside the viewport", found[0][4])


@unittest.skipUnless(NODE, "needs node")
class ScreenSize(unittest.TestCase):
    """S2 (review A M1, M2, review C P3): a -2x crop at its CSS width, sharp, with its space reserved."""

    def test_a_2x_crop_gets_half_its_size_and_the_density_descriptor(self):
        out = rewrite(page('<p><img src="/_astro/stap-2x.Ab.png" alt="Stap" width="900" height="500" loading="lazy"></p>'))
        img = re.search(r"<img[^>]*>", out).group(0)
        self.assertIn('srcset="/_astro/stap-2x.Ab.png 2x"', img)
        self.assertIn('width="450"', img)
        self.assertIn('height="250"', img)

    def test_a_tall_screen_scales_down_to_its_height_cap(self):
        adult = re.search(r"<img[^>]*>", rewrite(page('<p><img src="/a-2x.png" alt="A" width="760" height="1200"></p>'))).group(0)
        self.assertIn('width="263" height="416"', adult)
        child = re.search(r"<img[^>]*>", rewrite(page('<p><img src="/a-2x.png" alt="A" width="760" height="1200"></p>',
                                                       child=True))).group(0)
        self.assertIn('height="352"', child)

    def test_the_css_keeps_the_shown_size_and_the_column(self):
        css = text(STYLES / "sections.css")
        rule = css.split(".sl-markdown-content > ol > li > .ds-figure--screen img {")[1].split("}")[0]
        self.assertIn("max-width: 100%", rule)
        self.assertIn("height: auto", rule)
        self.assertNotIn("width: auto", rule)  # width: auto drops the size of a lazy image (layout shift)
        self.assertNotIn("26rem", rule)  # the old cap kept a crop of 420 px at 416 px
        self.assertNotIn("max-height", text(STYLES / "warm.css").split("ds-figure--screen img {")[-1].split("}")[0])


class DarkRuleAndPorts(unittest.TestCase):
    """S3 (D17, review C P4): one dark rule for screen images, and the fixes of the design rounds."""

    def test_only_content_css_sets_a_filter_on_a_screen(self):
        for name in ("sections.css", "warm.css", "start.css", "components.css", "theme.css"):
            for line in text(STYLES / name).splitlines():
                if re.search(r"^\s*filter:", line):
                    self.assertIn("none", line, (name, line))
        content = text(STYLES / "content.css")
        self.assertIn("--ds-shot-filter: brightness(var(--ds-shot-brightness, 0.9))", content)
        self.assertIn("filter: var(--ds-shot-filter)", content)
        self.assertIn("--ds-shot-brightness: 0.85", text(STYLES / "warm.css"))

    def test_the_ports_of_the_demo_site(self):
        self.assertIn("var(--sl-color-bg-sidebar) 0 calc(var(--sl-sidebar-width) - 1px)", text(STYLES / "theme.css"))
        sections, warm = text(STYLES / "sections.css"), text(STYLES / "warm.css")
        for css, selector in ((sections, ".ds-topics .ds-topics__label {"), (sections, ".pagination-links .link-title {"),
                              (warm, ".ds-overview__title {")):
            self.assertNotIn("balance", css.split(selector)[1].split("}")[0], selector)
        for css in (sections, warm):
            fills = [b.split("}")[0] for b in css.split(".ds-overview__list a::before {")[1:] if "background" in b.split("}")[0]]
            self.assertTrue(fills and all("var(--ds-tone-soft" in b for b in fills), fills)

    def test_the_zoom_sign_is_under_the_image(self):
        content = text(STYLES / "content.css")
        icon = content.split(".ds-zoom__icon {")[1].split("}")[0]
        self.assertNotIn("absolute", icon)
        self.assertIn("flex-direction: column", content.split(".ds-zoom {")[1].split("}")[0])
        footer = text(SRC / "components" / "Footer.astro")
        self.assertIn('<template class="ds-zoom-sign">', footer)
        self.assertLess(footer.index("button.append(img)"), footer.index("button.append(sign.content"))


class ReleaseBlocks(unittest.TestCase):
    """S7 (D16, review A N4, M3): an example site URL and a missing screen stop a release."""

    def test_an_example_domain_in_robots_txt_fails_a_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = fixture.build_site(pathlib.Path(tmp) / "site")
            code = subprocess.run([sys.executable, str(SCRIPTS / "sitecheck.py"), str(dist), "--release", "--format", "json"],
                                  capture_output=True, text=True)
        found = json.loads(code.stdout)
        self.assertTrue(any(f["file"] == "robots.txt" and f["rule"] == "A30" for f in found), found)

    def test_a_canonical_example_url_fails_a_release(self):
        import sitecheck_rules as rules  # noqa: PLC0415
        found = rules.check_release('<link rel="canonical" href="https://docs.example.com/x/">', [], True)
        self.assertEqual([f[2] for f in found], ["A30"])

    @unittest.skipUnless(NODE, "needs node")
    def test_a_missing_screen_has_a_hidden_mark_and_fails_a_release(self):
        out = rewrite(page("<ol><li><p>Kies Klaar.</p><!-- TODO: screen: het scherm Mijn dag (OPEN-6) --></li></ol>"))
        self.assertIn('hidden data-pagefind-ignore data-ds-todo="OPEN-6" data-ds-what="het scherm Mijn dag"', out)
        self.assertNotIn("Schermbeeld volgt", out)  # run 3: a visible placeholder read as a promise (PC-PROMISE)
        self.assertNotIn("<!--", out)
        self.assertNotIn("OPEN-6", re.sub(r"<[^>]+>", "", out))  # A10 of the preview reads only the text
        self.assertNotIn("Screen image to come", rewrite(page("<!-- TODO: scherm: the board -->", lang="en")))
        import sitecheck_rules as rules  # noqa: PLC0415
        found = rules.check_release(out, [], True)
        self.assertIn("A10", [f[2] for f in found])
        self.assertTrue(any("screen image is missing" in f[3] for f in found), found)

    def test_step_2_asks_the_site_url(self):
        profiles = text(SKILL / "references" / "profiles.md")
        self.assertIn("| Site URL |", profiles)
        self.assertIn("`site_url` in Design", profiles)
        self.assertIn("write `site_url` = `open` in the Design table", text(SKILL / "SKILL.md"))


class ChildFaces(unittest.TestCase):
    """S8 (review A M5): the overview of a child section shows a face per topic; child targets are 44 px."""

    def test_the_overview_of_a_child_section_has_faces(self):
        overview = text(SRC / "pages" / "[...overview].astro")
        self.assertIn("reader: section.child ? 'child' : 'adult'", overview)
        self.assertIn('class="ds-overview__face"', overview)
        self.assertIn("<Icon size={28} />", overview)  # no screen image: the icon of the section
        import scaffold_plan as splan  # noqa: PLC0415
        plan = ("# Plan\n\n## Pages\n\n| path | title | type | section | reader |\n|---|---|---|---|---|\n"
                "| taken/a.md | A | how-to | Taken | adult |\n")
        _, data = splan.sidebar(splan.rows(plan + "| kinderen/k.md | K | how-to | Voor kinderen | child |\n"))
        self.assertTrue(next(g for g in data["groups"] if g["label"] == "Voor kinderen")["child"])

    def test_targets_on_a_child_page_are_44_px(self):
        css = text(STYLES / "sections.css")
        rule = css.split(":root:has(.ds-title-block[data-reader='child']) :is(.ds-overview__list a, .pagination-links a) {")[1]
        self.assertIn("min-height: 2.75rem", rule.split("}")[0])


class SearchRank(unittest.TestCase):
    """S9 (review B): the answer page in the first 3 results, synonyms and old words, and the weights."""

    def test_b17_needs_the_first_3_results_and_gives_an_error(self):
        import sitebrowse_search as search  # noqa: PLC0415
        self.assertEqual(search.TOP, 3)
        source = text(SCRIPTS / "sitebrowse_search.py")
        self.assertIn('run.add(page, "error", "B17", f"The question \'{question}\' does not show this page in the first {TOP}', source)

    def test_the_synonyms_table_of_task_test_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "task-test.md"
            path.write_text("# T\n\n## Synonyms\n\n| word | synonyms |\n|---|---|\n| punten | munten, sterren |\n"
                            "| nakijken | controleren |\n", encoding="utf-8")
            import sitecheck_nav as nav  # noqa: PLC0415
            pairs = nav.task_synonyms(pathlib.Path(tmp) / "dist", {}, str(path))
        self.assertEqual(pairs, [("munten", "punten"), ("sterren", "punten"), ("controleren", "nakijken")])

    def test_search_terms_weigh_more_than_body_text(self):
        self.assertIn('class="ds-terms" aria-hidden="true" data-pagefind-weight="7"', text(SRC / "components" / "PageTitle.astro"))


class InstallSize(unittest.TestCase):
    """S10 (D10, D15): the dry run gives the direct packages and about the total; a brand font without a pin."""

    def test_the_dry_run_prints_both_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = subprocess.run([sys.executable, str(SCRIPTS / "scaffold.py"), "--profile", "manual", "--lang", "nl",
                                  "--out", str(pathlib.Path(tmp) / "docs-site"), "--dry-run", "--design", "warm"],
                                 capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertRegex(run.stdout, r"package\.json: \d+ packages with exact versions, about 415 packages with their dependencies\.")
        self.assertIn("sitecheck.py --release fails on it (A30)", run.stdout)

    def test_each_profile_has_a_measured_size(self):
        import scaffold  # noqa: PLC0415
        versions = scaffold.load_versions()
        self.assertEqual(scaffold.install_size(versions, "developer", "calm", True), 596)
        self.assertEqual(scaffold.install_size(versions, "manual", "calm", False), 414)
        for key in ("manual", "manual+warm", "developer", "developer+warm", "developer+openapi"):
            self.assertGreater(versions["install_size"][key], 300, key)

    def test_step_4_names_the_brand_font_without_a_pin(self):
        skill = text(SKILL / "SKILL.md")
        self.assertIn("A brand font can have no pin in `assets/versions.json`", skill)
        self.assertIn("list the brand font in the report as an upgrade candidate", skill)


if __name__ == "__main__":
    unittest.main()
