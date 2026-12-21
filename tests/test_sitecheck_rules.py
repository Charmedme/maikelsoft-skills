"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitecheck_rules.py: the page checks.

Each page check fires on its match examples and not on its no-match examples.
The A9 and A10 cases are the examples of grill.md (section "Checker rules"). The
cases F-01, F-02, and F-09 are the findings of the review of the Dutch manual.
Run: python3 -m unittest discover -s tests
"""
import datetime as dt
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


if __name__ == "__main__":
    unittest.main()
