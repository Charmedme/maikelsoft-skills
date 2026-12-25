"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitecheck_rules.py: the page checks.

Each page check fires on its match examples and not on its no-match examples.
The A9 and A10 cases are the examples of grill.md (section "Checker rules"). The
cases F-01, F-02, and F-09 are the findings of the review of the Dutch manual.
Run: python3 -m unittest discover -s tests
"""
import datetime as dt
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills" / "doc-site"
                       / "scripts"))
import sitecheck_rules as rules  # noqa: E402

DESC = ("Op deze pagina lees je hoe je een taak maakt, hoe je de taak op het bord verplaatst en hoe je ziet dat het "
        "werk klaar is.")
HOSTS = {"docs.example.com"}


def html(body="<p>Een taak is een kaart op het bord.</p>", lang="nl", title="Taken beheren | Planbord",
         head='<meta name="doc-type" content="how-to"><meta name="last-validated" content="2026-12-01">'):
    return (f'<!doctype html><html lang="{lang}"><head><title>{title}</title>'
            f'<meta name="description" content="{DESC}">{head}</head>'
            f'<body><header><a href="/">Planbord</a></header><main><h1>Taken beheren</h1>\n{body}\n</main></body></html>')


def rules_of(page_html, lang="nl", profile="manual"):
    ctx = {"lang": lang, "profile": profile, "today": dt.date(2026, 12, 21), "hosts": HOSTS}
    return [f[2] for f in rules.check_page(rules.read(page_html), ctx)]


class CleanPage(unittest.TestCase):
    def test_clean_page_has_no_finding(self):
        self.assertEqual(rules_of(html()), [])

    def test_clean_developer_page_has_no_finding(self):
        body = '<pre data-language="sh"><code>npm run build</code></pre>'
        self.assertEqual(rules_of(html(body, lang="en"), lang="en", profile="developer"), [])


class Rules(unittest.TestCase):
    """(rule, match bodies, no-match bodies). Each body goes into main, after the h1."""

    CASES = [
        ("A1", ["<h1>Nog een titel</h1>"], ["<h2>Stappen</h2>"]),
        ("A2", ["<h2>Stappen</h2><h4>Detail</h4>"], ["<h2>Stappen</h2><h3>Detail</h3><h2>Zie ook</h2>"]),
        ("A5", ['<img src="/a.png" width="10" height="10">', '<img src="/a.png" alt="Het bord">',
                '<img src="/a.png" alt="Het bord" width="10" height="10" loading="lazy">'],
         ['<img src="/a.png" alt="Het bord" width="10" height="10">',
          '<img src="/a.png" alt="" role="presentation" width="10" height="10">',
          '<img src="/a.png" alt="" width="10" height="10">']),
        ("A6", ['<svg viewBox="0 0 10 10"><rect width="5" height="5"/></svg>', '<svg role="img"><rect/></svg>'],
         ['<svg aria-hidden="true"><path d="M0 0"/></svg>', '<svg role="img"><title>Het bord</title></svg>',
          '<svg role="img" aria-label="Het bord"></svg>',
          '<a href="#x"><span aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M0 0"/></svg></span></a>']),
        ("A9", ["<p>Open /home/ann/site/x.html</p>", "<code>cat /Users/ann/.ssh/id_rsa</code>",
                "<p>Ga naar http://localhost:3000</p>", "<pre>ghp_abcdefghijklmnopqrstuvwxyz0123</pre>",
                '<p><a href="file:///C:/docs/x.html">bron</a></p>', "<p>De sleutel is sk_live_abc123.</p>", "<p>Kopieer C:\\Users\\ann\\x.txt</p>"],
         ["<pre>curl http://localhost:8080</pre>", "<p>Use the example host api.example.com</p>",
          "<p>Zie https://example.com/home/start</p>"]),
        ("A10", ["<p>TODO: screenshot</p>", "<p>Deze afbeelding komt hier zodra hij klaar is</p>", "<p>Status TBD</p>",
                 "<p>Lorem ipsum dolor</p>", "<p>Waarde: {{ naam }}</p>"],
         ["<pre>token: ${{ secrets.TOKEN }}</pre>", "<code># TODO: add retry</code>", "<p>Todo-lijst van het team</p>"]),
        ("A11", ["<p><strong>Board:</strong> Awaiting` Go</p>", "<p>Kies **Opslaan**.</p>", "<p>Zie [de lijst]({x})</p>"],
         ["<p>Kies <strong>Opslaan</strong>.</p>", "<p>Gebruik <code>git commit -m \"x\"</code>.</p>"]),
        ("A20", ['<p><a href="/x/">hier</a></p>', '<p><a href="/x/">Klik hier</a></p>', '<p><a href="/x/">Lees meer</a></p>',
                 '<p><a href="/x/">Read more.</a></p>'],
         ['<p><a href="/x/">Lees hoe je een taak maakt</a></p>', '<p><a href="/x/" aria-label="Lees meer over taken">Lees meer</a></p>']),
        ("A21", ["<table><tr><td>a</td></tr></table>", "<table><tr><th></th><th>Naam</th></tr></table>"],
         ["<table><thead><tr><th>Kolom</th><th>Betekenis</th></tr></thead><tr><td>a</td><td>b</td></tr></table>",
          '<table><tr><th aria-label="Kies"></th><th>Naam</th></tr></table>']),
        ("A25", ["<p>&lt;!-- fact:F12 --&gt; Het bord heeft drie kolommen.</p>", "<p>Het bord (fact:F3) heeft kolommen.</p>",
                 "<p>{/* note */} Tekst</p>"],
         ["<p>Het bord heeft drie kolommen.</p>", "<!-- fact:F12 --><p>Het bord heeft drie kolommen.</p>",
          "<pre>&lt;!-- fact:F12 --&gt;</pre>"]),
        ("A26", ["<p>On this page</p>", '<button aria-label="Copy to clipboard"></button>', "<a href='/x/'><span>Next</span></a>",
                 '<p data-pagefind-ui="x">3 results for taak</p>'],
         ["<p>Op deze pagina</p>", "<p>Volgende</p>", "<pre>On this page</pre>", "<p>De Next.js-app start.</p>"]),
        ("A27", ['<img src="https://images.example.org/a.png" alt="x" width="1" height="1">',
                 '<div style="background: url(https://cdn.example.net/b.png)"></div>',
                 '<iframe src="//player.example.org/v"></iframe>'],
         ['<img src="/a.png" alt="x" width="1" height="1">', '<img src="https://docs.example.com/a.png" alt="x" width="1" height="1">',
          '<p><a href="https://example.com/hulp">de hulpsite</a></p>', '<img src="data:image/png;base64,AAAA" alt="x" width="1" height="1">']),
    ]

    def test_match_and_no_match(self):
        for rule, matches, nomatches in self.CASES:
            for body in matches:
                with self.subTest(rule=rule, match=body):
                    self.assertIn(rule, rules_of(html(body)))
            for body in nomatches:
                with self.subTest(rule=rule, nomatch=body):
                    self.assertNotIn(rule, rules_of(html(body)))

    def test_a5_empty_alt_is_a_decorative_image(self):
        # WCAG H67: alt="" without a role is the correct mark of a decorative image. No error, no warning.
        found = rules.check_page(rules.read(html('<img src="/a.png" alt="" width="1" height="1">')), {"lang": "nl"})
        self.assertEqual(found, [])

    def test_a26_only_on_a_dutch_page(self):
        self.assertNotIn("A26", rules_of(html("<p>On this page</p>", lang="en"), lang="en"))

    def test_a22_code_language_or_title_developer_only(self):
        bare = "<pre><code>npm run build</code></pre>"
        self.assertIn("A22", rules_of(html(bare), profile="developer"))
        self.assertNotIn("A22", rules_of(html(bare), profile="manual"))
        for body in ('<pre><code class="language-sh">npm run build</code></pre>',
                     '<figure class="frame"><figcaption class="header"><span class="title">build.sh</span></figcaption>'
                     '<pre data-language="plaintext"><code>npm run build</code></pre></figure>'):
            self.assertNotIn("A22", rules_of(html(body), profile="developer"))
        plain = '<pre data-language="plaintext"><code>npm run build</code></pre>'
        self.assertIn("A22", rules_of(html(plain), profile="developer"))


class HeadRules(unittest.TestCase):
    def test_a3_lang(self):
        self.assertIn("A3", rules_of(html(lang="en")))
        self.assertIn("A3", rules_of(html().replace(' lang="nl"', "")))
        self.assertNotIn("A3", rules_of(html(lang="nl-NL")))

    def test_a4_title_and_description(self):
        self.assertIn("A4", rules_of(html(title="T" * 61)))
        self.assertIn("A4", rules_of(html().replace(DESC, "Te kort.")))
        self.assertNotIn("A4", rules_of(html(title="T" * 60)))

    def test_a18_a19_meta(self):
        self.assertEqual(sorted(set(rules_of(html(head="")))), ["A18", "A19"])
        bad = '<meta name="doc-type" content="guide"><meta name="last-validated" content="2027-13-01">'
        self.assertEqual(sorted(set(rules_of(html(head=bad)))), ["A18", "A19"])
        old = '<meta name="doc-type" content="how-to"><meta name="last-validated" content="2025-11-30">'
        found = rules.check_page(rules.read(html(head=old)), {"lang": "nl", "today": dt.date(2026, 12, 21)})
        self.assertEqual([(f[1], f[2]) for f in found], [("warning", "A18")])
        under = '<meta name="type" content="reference"><meta name="last_validated" content="2026-06-01">'
        self.assertEqual(rules_of(html(head=under)), [])

    def test_a27_head_links(self):
        font = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">'
        self.assertIn("A27", rules_of(html(head=font + '<meta name="doc-type" content="how-to">')))
        alt = '<link rel="alternate" hreflang="en" href="https://other.example.org/en/">'
        self.assertNotIn("A27", rules_of(html(head=alt)))


class ReviewCases(unittest.TestCase):
    """F-01: local paths in the source table. F-02: a placeholder figure. F-09: markers and broken markup."""

    def test_f01_f02_f09(self):
        f01 = ("<table><tr><th>Bron</th></tr><tr><td>/home/maikel/.cache/tmp/claude-1000/s/x/scratchpad/processes/"
               "_common/backlog-process.md</td></tr></table>")
        f02 = "<figure><p>Illustratie: 04Backlog — Deze afbeelding komt hier zodra hij klaar is</p></figure>"
        f09 = "<p>Status Klaar (TEST-FIX: C12). <strong>Board:</strong> Awaiting` Go</p>"
        self.assertIn("A9", rules_of(html(f01)))
        self.assertIn("A10", rules_of(html(f02)))
        self.assertEqual(sorted(set(rules_of(html(f09)))), ["A10", "A11"])


class Tokens(unittest.TestCase):
    GOOD = ":root { --ds-accent: #1F4FD1; --sl-color-accent: var(--ds-accent); --sl-font: 'Inter Variable'; " \
           "--ds-radius-control: 6px; }"

    def test_good_tokens_pass(self):
        self.assertEqual(rules.check_tokens(self.GOOD), [])

    def test_default_accent_font_and_no_radius(self):
        for css in (":root { --sl-color-accent: hsl(224, 100%, 60%); --sl-font: x; --r-radius: 1px; }",
                    ":root { --ds-accent: hsl(234,90%,60%); --sl-color-accent: var(--ds-accent); --sl-font: x; --radius: 1px }",
                    ":root { --sl-color-accent: #123456; --sl-font: var(--sl-font-system); --radius: 1px }",
                    ":root { --sl-color-accent: #123456; --sl-font: x; }",
                    ":root { /* --sl-color-accent: #123456; */ --sl-font: x; --radius: 1px }"):
            with self.subTest(css=css):
                self.assertEqual({f[2] for f in rules.check_tokens(css)}, {"A28"})


class Reader(unittest.TestCase):
    def test_text_outside_code_and_ui_strings(self):
        p = rules.read(html('<p>Kies <code>npm</code> nu.</p><button title="Kopiëren">x</button>'
                            '<script>var a = "TODO";</script>'))
        self.assertIn("npm", "".join(t for _, t in p.code))
        self.assertNotIn("npm", "".join(t for _, t in p.text))
        self.assertNotIn("TODO", "".join(t for _, t in p.text))
        self.assertIn("Kopiëren", [t for _, t in p.ui])
        self.assertGreater(p.inline_js, 0)

    def test_redirect_and_hreflang(self):
        p = rules.read('<html><head><meta http-equiv="refresh" content="0;url=/x/">'
                       '<link rel="alternate" hreflang="en" href="/en/x/"></head></html>')
        self.assertTrue(p.redirect)
        self.assertEqual(p.hreflang, {"en": "/en/x/"})


# ---------- Q3b: A26 bold labels, A33 drafts, A34 breadcrumbs, --release, A32 crops (pngcheck.py, crops.py) ----------
import contextlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import struct  # noqa: E402
import tempfile  # noqa: E402
import zlib  # noqa: E402

import crops  # noqa: E402
import pngcheck  # noqa: E402

WHITE, INK, GREY = (255, 255, 255), (30, 30, 40), (200, 200, 210)


class ReleaseAndBreadcrumb(unittest.TestCase):
    def found(self, page_html, **ctx):
        base = {"lang": "nl", "profile": "manual", "today": dt.date(2026, 12, 21), "hosts": HOSTS, **ctx}
        p = rules.read(page_html)
        out = rules.check_page(p, base)
        return {(f[2], f[1]) for f in out + rules.check_release(page_html, out, base.get("release", False))}

    def test_a26_a_bold_ui_label_passes(self):
        self.assertNotIn(("A26", "error"), self.found(html("<p>Kies <strong>Cancel</strong> (annuleren).</p>")))
        self.assertIn(("A26", "error"), self.found(html("<p>Cancel</p>")))

    def test_a33_a_draft_page_fails_only_a_release_build(self):
        head = '<meta name="doc-type" content="how-to"><meta name="doc-status" content="draft">'
        self.assertNotIn(("A33", "error"), self.found(html(head=head)))
        self.assertIn(("A33", "error"), self.found(html(head=head), release=True))
        start = '<meta name="doc-type" content="start"><meta name="doc-status" content="draft">'
        self.assertNotIn(("A33", "error"), self.found(html(head=start), release=True))

    def test_release_reads_the_whole_html_for_example_domains_and_open_codes(self):
        head = ('<meta name="doc-type" content="how-to"><link rel="canonical" href="https://docs.example.com/x/">'
                '<meta name="x" content="blocked by OPEN-4">')
        self.assertEqual({r for r, _ in self.found(html(head=head))} & {"A30", "A10"}, set())
        self.assertTrue({("A30", "error"), ("A10", "error")} <= self.found(html(head=head), release=True))
        code = html("<pre><code>curl https://api.example.com</code></pre>")
        self.assertNotIn(("A30", "error"), self.found(code, release=True))

    def test_a34_each_breadcrumb_item_is_a_link_or_the_current_page(self):
        good = ('<nav class="ds-breadcrumb"><ol><li><a href="/">Start</a></li><li><a href="/kinderen/">Voor kinderen</a>'
                '</li></ol></nav>')
        here = '<nav class="ds-breadcrumb"><ol><li><a href="/">Start</a></li><li><span aria-current="page">X</span></li></ol></nav>'
        bad = '<nav class="ds-breadcrumb"><ol><li><a href="/">Start</a></li><li>Voor kinderen</li></ol></nav>'
        self.assertNotIn(("A34", "error"), self.found(html(good), sections=True))
        self.assertNotIn(("A34", "error"), self.found(html(here), sections=True))
        self.assertIn(("A34", "error"), self.found(html(bad), sections=True))
        self.assertNotIn(("A34", "error"), self.found(html(bad)))  # no sections in nav.json: no check


def png(path, rows, filt=0):
    """Write an RGB PNG with the standard library. filt 1 (Sub) or 2 (Up) tests the filters of the reader."""
    raw, prev = bytearray(), bytes(len(rows[0]) * 3)
    for row in rows:
        line = bytes(c for px in row for c in px)
        if filt == 1:
            line = bytes((line[i] - (line[i - 3] if i >= 3 else 0)) & 255 for i in range(len(line)))
        elif filt == 2:
            line, prev = bytes((line[i] - prev[i]) & 255 for i in range(len(line))), line
        raw += bytes([filt]) + line

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(bytes(raw)))
                     + chunk(b"IEND", b""))
    return path


def canvas(w, h, boxes):
    """A white image with text-like ink in each box (x0, y0, x1, y1)."""
    rows = [[WHITE] * w for _ in range(h)]
    for x0, y0, x1, y1 in boxes:
        for y in range(y0, y1):
            for x in range(x0, x1):
                if (x // 3 + y // 2) % 2 == 0:
                    rows[y][x] = INK
    return rows


class PngCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def rules(self, name, rows, filt=0):
        return [f[1] for f in pngcheck.findings(png(self.dir / name, rows, filt))]

    def test_a_complete_crop_at_scale_2_passes(self):
        for filt in (0, 1, 2):
            with self.subTest(filter=filt):
                self.assertEqual(self.rules("card-2x.png", canvas(120, 80, [(12, 12, 108, 68)]), filt), [])

    def test_a_crop_with_one_side_mostly_empty_fails(self):
        # One button at the end of a wide empty bar (review A of demo 2).
        self.assertIn("PNG-EMPTY", self.rules("bar-2x.png", canvas(200, 40, [(150, 10, 190, 30)])))
        self.assertIn("PNG-EMPTY", self.rules("empty-2x.png", canvas(100, 60, [])))

    def test_content_that_crosses_an_edge_fails(self):
        # The text runs on under the bottom edge (review C of demo 2).
        self.assertEqual(self.rules("cut-2x.png", canvas(120, 80, [(12, 12, 108, 80)])), ["PNG-CUT"])

    def test_a_border_on_the_edge_is_no_cut(self):
        rows = canvas(120, 80, [(12, 12, 108, 68)])
        for row in rows:
            row[0] = row[-1] = GREY
        rows[0], rows[-1] = [GREY] * 120, [GREY] * 120
        self.assertEqual(self.rules("frame-2x.png", rows), [])

    def test_scale_and_skip_warnings(self):
        found = pngcheck.findings(png(self.dir / "card.png", canvas(120, 80, [(12, 12, 108, 68)])))
        self.assertEqual([(f[0], f[1]) for f in found], [("warning", "PNG-SCALE")])
        bad = self.dir / "bad.png"
        bad.write_bytes(b"not a png")
        self.assertEqual([(f[0], f[1]) for f in pngcheck.findings(bad)], [("warning", "PNG-SKIP")])

    def test_main_gives_exit_1_on_an_error(self):
        good = png(self.dir / "a-2x.png", canvas(120, 80, [(12, 12, 108, 68)]))
        cut = png(self.dir / "b-2x.png", canvas(120, 80, [(12, 12, 108, 80)]))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pngcheck.main([str(good)]), 0)
            self.assertEqual(pngcheck.main([str(good), str(cut)]), 1)
        self.assertIn("pngcheck: 1 errors | files=2", out.getvalue())


class Crops(unittest.TestCase):
    def test_the_spec_is_checked_before_a_browser_starts(self):
        self.assertEqual(crops.validate([{"out": "a", "html": "b.html", "selector": "#x"}]), [])
        problems = " ".join(crops.validate([{"html": "b.html", "url": "http://x", "clip": [0, 0, 1, 1]},
                                            {"out": "c", "image": "d.png", "selector": "#x"},
                                            {"out": "e", "image": "f.png", "clip": [0, 0, 1, 1], "theme": "both"}]))
        for words in ("exactly one of html, url, image", "no out", "needs clip, not selector", "needs image_dark"):
            self.assertIn(words, problems)

    def test_output_names_follow_the_scale_and_the_theme(self):
        names = [p.name for _, p in crops.outputs({"out": "img/step-1", "html": "x", "theme": "both"})]
        self.assertEqual(names, ["step-1-2x.png", "step-1-dark-2x.png"])
        self.assertEqual([p.name for _, p in crops.outputs({"out": "s", "image": "x.png", "image_scale": 1})], ["s.png"])

    def test_check_only_reads_the_files_that_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            png(d / "ok-2x.png", canvas(120, 80, [(12, 12, 108, 68)]))
            png(d / "cut-2x.png", canvas(120, 80, [(12, 12, 108, 80)]))
            spec = d / "crops.json"
            spec.write_text(json.dumps([{"out": n, "html": "a.html", "selector": "#a"} for n in ("ok", "cut", "gone")]),
                            encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(crops.main([str(spec), "--check-only"]), 1)
            self.assertIn("PNG-CUT cut-2x.png", out.getvalue())
            self.assertIn("CROP-MISSING", out.getvalue())
            self.assertNotIn("ok-2x.png", out.getvalue())


# ---------- Q4 (demo 3): crops, the gradient edge, and the site schema of a draft ----------
import shutil  # noqa: E402

ASSETS = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills" / "doc-site" / "assets" / "base" / "src"


def site_rules(page_html, **ctx):
    base = {"lang": "nl", "profile": "manual", "today": dt.date(2026, 12, 21), "hosts": HOSTS, **ctx}
    return {f[2] for f in rules.check_page(rules.read(page_html), base)}


class Q4Crops(unittest.TestCase):
    def test_d3_crop_scroll_reads_the_overflow_of_the_element(self):
        self.assertIn("overflowY", crops.SCROLLS)
        self.assertIn("'hidden'", crops.SCROLLS)
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright for Python is not installed")
        page_html = ('<div id="deco" style="width:200px;height:100px"><i style="display:block;height:300px"></i></div>'
                     '<div id="list" style="width:200px;height:100px;overflow:auto"><i style="display:block;height:300px">'
                     '</i></div>')
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=shutil.which("chromium") or None)
                page = browser.new_page()
                page.set_content(page_html)
                self.assertFalse(page.locator("#deco").evaluate(crops.SCROLLS))
                self.assertTrue(page.locator("#list").evaluate(crops.SCROLLS))
                browser.close()
        except Exception as exc:  # noqa: BLE001 - no browser on this computer
            self.skipTest(f"Chromium does not start: {exc}")

    def test_d4_a_gradient_background_is_no_cut_edge(self):
        w, h = 240, 120
        grad = [[(240 - x // 6, 230 - y // 4, 250 - x // 8) for x in range(w)] for y in range(h)]
        for y in range(30, 90):
            for x in range(60, 180):
                grad[y][x] = (90, 70, 200) if (x // 4) % 2 else (255, 255, 255)
        cut = [row[:] for row in grad]
        for y in range(0, 20):
            for x in range(20, 220):
                cut[y][x] = (20, 20, 30) if (x // 3) % 2 else cut[y][x]
        with tempfile.TemporaryDirectory() as d:
            ok = png(pathlib.Path(d) / "ok-2x.png", grad)
            bad = png(pathlib.Path(d) / "bad-2x.png", cut)
            self.assertNotIn("PNG-CUT", {f[1] for f in pngcheck.findings(ok)})
            self.assertIn("PNG-CUT", {f[1] for f in pngcheck.findings(bad)})

    def test_a_step_crop_has_a_width_limit_and_a_replace_action(self):
        self.assertEqual(crops.MAX_WIDTH, 640)
        self.assertIn("createTreeWalker", crops.REPLACE)
        self.assertEqual(crops.validate([{"out": "a", "html": "b.html", "selector": "#x",
                                          "actions": [{"replace": {"Save": "Opslaan"}}]}]), [])


class SiteSchema(unittest.TestCase):
    def test_d6_a_draft_builds_without_last_validated(self):
        text = (ASSETS / "content.config.ts").read_text(encoding="utf-8")
        self.assertIn("last_validated: z.coerce.date().optional()", text)

    def test_d9_a18_skips_a_draft_and_needs_the_date_on_a_ready_page(self):
        draft = '<meta name="doc-type" content="how-to"><meta name="doc-status" content="draft">'
        ready = '<meta name="doc-type" content="how-to"><meta name="doc-status" content="ready">'
        self.assertNotIn("A18", site_rules(html(head=draft)))
        self.assertIn("A18", site_rules(html(head=ready)))

    def test_d10_a4_counts_the_page_part_of_the_tab_title(self):
        head = ('<meta name="doc-type" content="how-to"><meta name="last-validated" content="2026-12-01">'
                '<meta property="og:site_name" content="Household handleiding">')
        title = "Een klus elke week op dezelfde dag laten terugkomen"  # 51 characters, 75 with the site
        self.assertNotIn("A4", site_rules(html(title=f"{title} | Household handleiding", head=head)))
        self.assertIn("A4", site_rules(html(title=f"{title} en nog meer woorden | Household handleiding", head=head)))
