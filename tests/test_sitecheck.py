"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitecheck.py: the site checks.

Run: python3 -m unittest discover -s tests

build_site() writes a small fixture site: 3 Dutch pages and a 404 page in dist/,
the sitemap, robots.txt, the Pagefind entry, the CSS and JS, sitecheck.json,
tokens.css, and the Markdown source. The clean site passes each check. Each test
breaks one part and expects the check of that part. test_sitebrowse.py uses the
same site. The match and no-match cases of the page checks are in
test_sitecheck_rules.py.
"""
import contextlib
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import sitecheck  # noqa: E402

DESC = {
    "/": "Deze handleiding laat zien hoe je met het Planbord werkt: je maakt taken, je verplaatst ze op het bord en je "
         "meldt een fout.",
    "/taken/": "Op deze pagina lees je hoe je een taak maakt, hoe je de taak op het bord verplaatst en hoe je ziet dat "
               "het werk klaar is.",
    "/over/": "Op deze pagina lees je wie de eigenaar van deze handleiding is, welke versie je leest en hoe je een fout "
              "in de tekst meldt.",
    "/404.html": "Deze pagina bestaat niet. Ga terug naar de startpagina van de handleiding van het Planbord en kies "
                 "daar een onderwerp.",
}
HEAD_JS = ('(() => { const t = localStorage.getItem("theme") || "auto"; document.documentElement.dataset.theme = '
           't === "auto" ? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light") : t; })();')


def page(route, title, h1, kind, body, lang="nl", host="https://docs.example.com"):
    """Return one page in the form of a Starlight page: header, sidebar, main, search dialog."""
    meta = (f'<meta name="doc-type" content="{kind}">\n<meta name="last-validated" content="2026-12-01">\n'
            if kind else "")
    pagefind = " data-pagefind-body" if kind else ""
    return f"""<!doctype html>
<html lang="{lang}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{DESC.get(route, DESC['/'])}">
{meta}<link rel="canonical" href="{host}{route}">
<link rel="stylesheet" href="/_astro/site.css">
<script>{HEAD_JS}</script>
<script type="module" src="/_astro/site.js"></script>
</head>
<body>
<a class="skip" href="#inhoud">Naar de inhoud</a>
<header class="top">
<a class="brand" href="/">Planbord</a>
<button class="search-open" type="button" aria-label="Zoeken (Ctrl+K)">Zoeken</button>
<select class="theme" aria-label="Thema kiezen"><option value="auto">Automatisch</option><option value="light">Licht</option><option value="dark">Donker</option></select>
<button class="menu" type="button" aria-expanded="false" aria-controls="zijbalk">Menu</button>
</header>
<nav id="zijbalk" aria-label="Hoofdmenu"><ul>
<li><a href="/">Start</a></li>
<li><a href="/taken/">Taken beheren</a></li>
<li><a href="/over/">Over deze handleiding</a></li>
</ul></nav>
<main id="inhoud" tabindex="-1"{pagefind}>
<h1 id="_top">{h1}</h1>
{body}
</main>
<dialog class="search" aria-label="Zoeken">
<input type="search" aria-label="Zoek in de handleiding">
<p class="status" role="status"></p>
<ul class="results"></ul>
<button type="button" class="close">Sluiten</button>
</dialog>
</body>
</html>
"""


START = """<p class="lead">Met het Planbord plan je het werk van je team.</p>
<h2 id="waar-begin-je">Waar begin je?</h2>
<div class="cards">
<a class="card" href="/taken/"><strong>Taken beheren</strong><br><span>Maak een taak en verplaats de taak op het bord.</span></a>
<a class="card" href="/over/"><strong>Over deze handleiding</strong><br><span>Lees wie de eigenaar is en hoe je een fout meldt.</span></a>
</div>"""
TASKS = """<p>Een taak is een kaart op het bord. Lees ook <a href="/over/#fout-melden">hoe je een fout meldt</a>.</p>
<figure>
<svg role="img" viewBox="0 0 320 120" width="320" height="120" aria-labelledby="bord-titel">
<title id="bord-titel">Het bord met drie kolommen</title>
<rect x="0" y="0" width="100" height="120" fill="none" stroke="currentColor"></rect>
<text x="10" y="24" font-size="14" fill="currentColor">Te doen</text>
<text x="120" y="24" font-size="14" fill="currentColor">Bezig</text>
<text x="230" y="24" font-size="14" fill="currentColor">Klaar</text>
</svg>
<figcaption>Het bord: een taak gaat van links naar rechts.</figcaption>
</figure>
<h2 id="voorbereiding">Voorbereiding</h2>
<p>Je hebt een account op het Planbord nodig.</p>
<h2 id="stappen">Stappen</h2>
<ol>
<li>Kies <strong>Nieuwe taak</strong>.</li>
<li>Typ de naam van de taak.</li>
<li>Sleep de kaart naar de kolom <em>Bezig</em>.</li>
</ol>
<img src="/_astro/bord.svg" alt="Het bord met een kaart in de kolom Bezig" width="320" height="120">
<div class="table-wrap"><table>
<thead><tr><th>Kolom</th><th>Betekenis</th></tr></thead>
<tbody><tr><td>Te doen</td><td>Het werk is nog niet begonnen.</td></tr>
<tr><td>Klaar</td><td>Het werk is af en getest.</td></tr></tbody>
</table></div>
<p>Je kunt de taken ook met de API lezen:</p>
<div class="expressive-code"><figure class="frame"><figcaption class="header"><span class="title">Terminal</span></figcaption><pre data-language="sh"><code>curl http://localhost:8080/api/taken
token: ${{ secrets.TOKEN }}</code></pre></figure></div>
<p>Meer hulp vind je op <a href="https://example.com/hulp">de hulpsite van het Planbord</a>.</p>"""
ABOUT = """<h2 id="eigenaar-en-versie">Eigenaar en versie</h2>
<p>Team Docs is de eigenaar van deze handleiding. Je leest versie 4.2.</p>
<h2 id="fout-melden">Een fout melden</h2>
<p>Zie je een fout? Stuur dan een bericht naar Team Docs.</p>"""
CSS = """:root { --bg: #FCFDFF; --text: #151A26; --muted: #505869; --accent: #1F4FD1; --surface: #F3F7FE; color-scheme: light; }
:root[data-theme="dark"] { --bg: #0D1017; --text: #E6EAF0; --muted: #AAB1C0; --accent: #82A8FF; --surface: #161921; color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 18px/1.7 system-ui, sans-serif; }
a { color: var(--accent); }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.skip { position: absolute; left: -9999px; }
.skip:focus { left: 8px; top: 8px; z-index: 20; padding: 8px; background: var(--bg); }
header.top { position: sticky; top: 0; z-index: 10; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; padding: 8px 16px; background: var(--surface); }
header button, header select { min-width: 32px; min-height: 32px; font: inherit; color: var(--text); background: var(--bg); border: 1px solid var(--muted); border-radius: 6px; }
.brand { display: inline-block; min-height: 24px; font-weight: 700; }
nav ul { margin: 0; padding: 8px 16px; list-style: none; }
nav a { display: inline-block; min-height: 24px; padding: 4px 0; }
main { max-width: 680px; margin: 0 auto; padding: 16px; }
[id] { scroll-margin-top: 96px; }
.menu { display: none; }
@media (max-width: 1023px) { header .menu { display: inline-block; } nav { display: none; } nav.open { display: block; } }
.table-wrap { overflow-x: auto; }
table { border-collapse: collapse; }
th, td { padding: 4px 8px; text-align: left; border: 1px solid var(--muted); }
pre { overflow-x: auto; padding: 12px; background: var(--surface); border-radius: 8px; }
figure { margin: 16px 0; }
figure svg, main img { max-width: 100%; height: auto; }
.cards { display: grid; gap: 12px; }
.card { display: block; padding: 12px; color: var(--text); text-decoration: none; border: 1px solid var(--muted); border-radius: 12px; }
dialog { color: var(--text); background: var(--bg); }
.results a { display: inline-block; min-height: 24px; }
@media print { header.top, nav, dialog { display: none; } main a[href^="http"]::after { content: " (" attr(href) ")"; } }
"""
JS = """const pages = [
  { url: "/", title: "Planbord: de handleiding", words: "start begin handleiding planbord" },
  { url: "/taken/", title: "Taken beheren", words: "taak taken maken bord kaart kolom" },
  { url: "/over/", title: "Over deze handleiding", words: "eigenaar versie fout melden" },
];
const dlg = document.querySelector("dialog.search");
const input = dlg.querySelector("input");
const list = dlg.querySelector(".results");
const status = dlg.querySelector(".status");
function openSearch() { if (!dlg.open) { dlg.showModal(); input.focus(); } }
function search() {
  const q = input.value.trim().toLowerCase();
  const key = q.slice(0, 4);
  const hits = q ? pages.filter((p) => p.words.split(" ").some((w) => w.startsWith(key))) : [];
  list.innerHTML = hits.map((p) => '<li><a href="' + p.url + '">' + p.title + "</a></li>").join("");
  status.textContent = q ? (hits.length ? hits.length + " resultaten voor " + q : "Geen resultaten voor " + q) : "";
}
input.addEventListener("input", search);
document.addEventListener("keydown", (e) => {
  const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName);
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openSearch(); }
  else if (e.key === "/" && !dlg.open && !typing) { e.preventDefault(); openSearch(); }
});
document.querySelector(".search-open").addEventListener("click", openSearch);
dlg.querySelector(".close").addEventListener("click", () => dlg.close());
const btn = document.querySelector("button.menu");
const nav = document.getElementById("zijbalk");
function setMenu(open) { btn.setAttribute("aria-expanded", String(open)); nav.classList.toggle("open", open); }
btn.addEventListener("click", () => setMenu(btn.getAttribute("aria-expanded") !== "true"));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") { setMenu(false); btn.focus(); }
});
const sel = document.querySelector("select.theme");
sel.value = localStorage.getItem("theme") || "auto";
sel.addEventListener("change", () => {
  localStorage.setItem("theme", sel.value);
  const dark = sel.value === "dark" || (sel.value === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
});
"""
SVG = """<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 320 120" width="320" height="120"><title>Het bord met een kaart</title><rect x="110" y="40" width="100" height="40" fill="#EAF0FF" stroke="#1F4FD1"/><text x="120" y="66" font-size="14" fill="#151A26">Kaart</text></svg>
"""
TOKENS = """:root {
\t--ds-accent: #1F4FD1;
\t--sl-color-accent: var(--ds-accent);
\t--sl-font: "Inter Variable", system-ui, sans-serif;
\t--ds-radius-control: 6px;
\t--ds-radius-block: 8px;
\t--ds-radius-card: 12px;
}
"""
SITEMAP = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           + "".join(f"<url><loc>https://docs.example.com{r}</loc></url>" for r in ("/", "/taken/", "/over/"))
           + "</urlset>\n")
SEARCH = [{"query": "taken", "expect": "/taken/"}, {"query": "taak", "expect": "/taken/"},
          {"query": "fout", "expect": "/over/"}]


def source(title, kind, body):
    desc = {"start": DESC["/"], "how-to": DESC["/taken/"], "about": DESC["/over/"]}[kind]
    return f'---\ntitle: "{title}"\ndescription: {desc}\ntype: {kind}\n---\n{body}'


def build_site(root) -> pathlib.Path:
    """Write the clean fixture site under root. Return the build folder (root/dist)."""
    root = pathlib.Path(root)
    files = {
        "dist/index.html": page("/", "Planbord: de handleiding", "Planbord: de handleiding", "start", START),
        "dist/taken/index.html": page("/taken/", "Taken beheren | Planbord", "Taken beheren", "how-to", TASKS),
        "dist/over/index.html": page("/over/", "Over deze handleiding | Planbord", "Over deze handleiding", "about",
                                     ABOUT),
        "dist/404.html": page("/404.html", "Pagina niet gevonden | Planbord", "Pagina niet gevonden", "",
                              '<p>Deze pagina bestaat niet. Ga naar <a href="/">de startpagina</a>.</p>'),
        "dist/_astro/site.css": CSS, "dist/_astro/site.js": JS, "dist/_astro/bord.svg": SVG,
        "dist/robots.txt": "User-agent: *\nAllow: /\nSitemap: https://docs.example.com/sitemap-index.xml\n",
        "dist/sitemap-index.xml": '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/'
                                  'schemas/sitemap/0.9"><sitemap><loc>https://docs.example.com/sitemap-0.xml</loc>'
                                  '</sitemap></sitemapindex>\n',
        "dist/sitemap-0.xml": SITEMAP,
        "dist/pagefind/pagefind-entry.json": json.dumps({"version": "1.6.0", "languages": {
            "nl": {"hash": "nl_fixture", "wasm": "nl", "page_count": 3}}}),
        "sitecheck.json": json.dumps({"exclude": {}, "image_kb_warn": 300, "image_kb_fail": 600, "js_kb_warn": 200,
                                      "search": SEARCH}, indent=2),
        "src/styles/tokens.css": TOKENS,
        "src/content/docs/index.mdx": source("Planbord: de handleiding", "start", (
            "import { Card, CardGrid } from '@astrojs/starlight/components';\n\n"
            "Met het Planbord plan je het werk van je team.\n\n## Waar begin je?\n\n<CardGrid>\n"
            '  <Card title="Taken beheren">\n    Maak een taak en verplaats de taak op het bord.\n  </Card>\n'
            "</CardGrid>\n")),
        "src/content/docs/taken.md": source("Taken beheren", "how-to", (
            "\nEen taak is een kaart op het bord.\n\n## Voorbereiding\n\nJe hebt een account op het Planbord nodig."
            "\n\n## Stappen\n\n1. Kies **Nieuwe taak**.\n2. Typ de naam van de taak.\n"
            "3. Sleep de kaart naar de kolom *Bezig*.\n")),
        "src/content/docs/over.md": source("Over deze handleiding", "about", (
            "\n## Eigenaar en versie\n\nTeam Docs is de eigenaar van deze handleiding. Je leest versie 4.2.\n\n"
            "## Een fout melden\n\nZie je een fout? Stuur dan een bericht naar Team Docs.\n")),
    }
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    (root / "scripts").mkdir(exist_ok=True)
    shutil.copy(ROOT / "shared" / "doccheck.py", root / "scripts" / "doccheck.py")
    shutil.copy(ROOT / "plugins" / "dev-docs" / "shared" / "mdxstrip.py", root / "scripts" / "mdxstrip.py")
    return root / "dist"


def check(build, *extra):
    """Run sitecheck on the build folder. Return (exit code, findings as dicts)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = sitecheck.main([str(build), "--today", "2026-12-21", "--format", "json", *extra])
    return code, (json.loads(out.getvalue()) if out.getvalue().strip() else [])


class SiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dist = build_site(self.tmp)

    def edit(self, rel, old, new):
        f = self.tmp / rel
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new), encoding="utf-8")

    def rules(self, *extra):
        code, found = check(self.dist, *extra)
        return code, {(f["rule"], f["severity"]) for f in found}, found


class CleanSite(SiteTest):
    def test_clean_site_passes_each_check(self):
        code, found = check(self.dist)
        self.assertEqual((code, found), (0, []))

    def test_text_output_and_page_count(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sitecheck.main([str(self.dist), "--today", "2026-12-21"])
        self.assertEqual(code, 0)
        self.assertIn("sitecheck: 0 errors, 0 warnings | pages=4", out.getvalue())

    def test_usage_errors_give_exit_2(self):
        self.assertEqual(check(self.tmp / "nothing")[0], 2)
        self.assertEqual(check(self.tmp)[0], 2)  # no index.html: not the build folder
        (self.tmp / "sitecheck.json").write_text("{", encoding="utf-8")
        self.assertEqual(check(self.dist)[0], 2)


class SiteChecks(SiteTest):
    def test_a4_title_not_unique_and_a14_duplicate(self):
        self.edit("dist/over/index.html", "<title>Over deze handleiding | Planbord</title>", "<title>Taken beheren | Planbord</title>")
        self.edit("dist/over/index.html", '<h1 id="_top">Over deze handleiding</h1>', '<h1 id="_top">Taken beheren</h1>')
        code, found, _ = self.rules()
        self.assertEqual(code, 1)
        self.assertTrue({("A4", "error"), ("A14", "error")} <= found)

    def test_a7_broken_link_and_anchor(self):
        self.edit("dist/taken/index.html", 'href="/over/#fout-melden"', 'href="/over/#bestaat-niet"')
        self.edit("dist/over/index.html", "<p>Zie je een fout?", '<p><a href="../weg/">De oude pagina</a>. Zie je een fout?')
        _, _, found = self.rules()
        msgs = [f["message"] for f in found if f["rule"] == "A7"]
        self.assertEqual(len(msgs), 2, found)
        self.assertTrue(any("#bestaat-niet" in m for m in msgs) and any("../weg/" in m for m in msgs))

    def test_a8_orphan_page(self):
        (self.dist / "los").mkdir()
        shutil.copy(self.dist / "over" / "index.html", self.dist / "los" / "index.html")
        self.edit("dist/los/index.html", "Over deze handleiding | Planbord", "Een losse pagina | Planbord")
        found = self.rules()[2]
        self.assertIn(("los/index.html", "A8"), {(f["file"], f["rule"]) for f in found})
        self.assertIn(("los/index.html", "A13"), {(f["file"], f["rule"]) for f in found})  # also not in the sitemap
        self.assertIn("A15", {f["rule"] for f in found})  # and not in the Pagefind count

    def test_a12_404_page(self):
        self.edit("dist/404.html", '<a href="/">de startpagina</a>', "de startpagina")
        self.assertIn(("A12", "error"), self.rules()[1])
        (self.dist / "404.html").unlink()
        self.assertIn(("A12", "error"), self.rules()[1])

    def test_a13_sitemap_and_robots(self):
        self.edit("dist/sitemap-0.xml", "<url><loc>https://docs.example.com/over/</loc></url>", "")
        (self.dist / "robots.txt").unlink()
        found = self.rules()[2]
        self.assertEqual(sorted(f["file"] for f in found if f["rule"] == "A13"), ["over/index.html", "robots.txt"])

    def test_a15_pagefind_count(self):
        self.edit("dist/pagefind/pagefind-entry.json", '"page_count": 3', '"page_count": 2')
        self.assertIn(("A15", "error"), self.rules()[1])

    def test_a16_image_weight_and_a17_js_weight(self):
        (self.dist / "_astro" / "middel.png").write_bytes(b"\0" * 400 * 1024)
        (self.dist / "_astro" / "groot.png").write_bytes(b"\0" * 700 * 1024)
        self.edit("dist/_astro/site.js", "const pages", 'import "./chunk.js";\nconst pages')
        (self.dist / "_astro" / "chunk.js").write_text("//" + "x" * 210 * 1024, encoding="utf-8")
        _, found, _ = self.rules()
        self.assertTrue({("A16", "warning"), ("A16", "error"), ("A17", "warning")} <= found)

    def test_a23_translated_pairs(self):
        for rel in ("index.html", "taken/index.html"):
            (self.dist / "en" / rel).parent.mkdir(parents=True, exist_ok=True)
            text = (self.dist / rel).read_text(encoding="utf-8").replace('lang="nl"', 'lang="en"')
            (self.dist / "en" / rel).write_text(text, encoding="utf-8")
        found = [f for f in check(self.dist, "--locales", "nl,en")[1] if f["rule"] == "A23"]
        self.assertIn("The page has no pair in 'en'", {f["message"] for f in found})  # over/ has no English page
        self.assertTrue(any(f["file"] == "en/taken/index.html" and "hreflang" in f["message"] for f in found))
        for rel, other in (("taken/index.html", "en/taken/"), ("en/taken/index.html", "taken/")):
            self.edit(f"dist/{rel}", '<link rel="canonical"',
                      f'<link rel="alternate" hreflang="{other[:2] if other.startswith("en") else "nl"}" href="/{other}">\n'
                      '<link rel="canonical"')
        files = {f["file"] for f in check(self.dist, "--locales", "nl,en")[1] if f["rule"] == "A23"}
        self.assertNotIn("taken/index.html", files)
        self.assertNotIn("en/taken/index.html", files)

    def test_a4_a14_same_title_in_another_language(self):
        (self.dist / "en" / "over").mkdir(parents=True)
        text = (self.dist / "over" / "index.html").read_text(encoding="utf-8").replace('lang="nl"', 'lang="en"')
        (self.dist / "en" / "over" / "index.html").write_text(text, encoding="utf-8")
        rules = {f["rule"] for f in check(self.dist, "--locales", "nl,en")[1]}
        self.assertFalse({"A4", "A14"} & rules)

    def test_a3_locale_folder(self):
        (self.dist / "en").mkdir()
        shutil.copy(self.dist / "over" / "index.html", self.dist / "en" / "index.html")
        found = check(self.dist, "--locales", "nl,en")[1]
        self.assertIn(("en/index.html", "A3"), {(f["file"], f["rule"]) for f in found})

    def test_a24_doccheck_on_md_and_mdx_source(self):
        self.edit("src/content/docs/over.md", "Stuur dan een bericht naar Team Docs.",
                  "Het bericht wordt door het team dat de handleiding beheert en elke week alle nieuwe meldingen van "
                  "de lezers bekijkt en daarna met de eigenaar bespreekt zo snel mogelijk gelezen en beantwoord.")
        self.edit("src/content/docs/index.mdx", "Met het Planbord plan je het werk van je team.",
                  "Het werk wordt door het team dat het bord gebruikt en elke week alle nieuwe taken van de klanten "
                  "bekijkt en daarna met de eigenaar bespreekt zo snel mogelijk gepland en uitgevoerd.")
        found = [f for f in check(self.dist)[1] if f["rule"] == "A24"]
        self.assertEqual({pathlib.Path(f["file"]).name for f in found}, {"over.md", "index.mdx"})
        self.assertTrue(all(f["line"] > 4 for f in found))

    def test_a24_without_source_is_a_warning(self):
        shutil.rmtree(self.tmp / "src" / "content")
        code, found, _ = self.rules()
        self.assertEqual((code, found), (0, {("A24", "warning")}))

    def test_a27_font_service_and_sandbox_host(self):
        self.edit("dist/_astro/site.css", ":root {", '@import url("https://fonts.googleapis.com/css2?family=Inter");\n:root {')
        self.edit("dist/taken/index.html", "<p>Je kunt de taken",
                  '<iframe src="https://sandbox.example.net/try" title="Probeer de API"></iframe>\n<p>Je kunt de taken')
        found = [f for f in check(self.dist)[1] if f["rule"] == "A27"]
        self.assertEqual(sorted(f["file"] for f in found), ["_astro/site.css", "taken/index.html"])
        style = self.tmp / "style.md"
        style.write_text("# Stijl\n\n## Try-it servers\n\n| url | sandbox |\n|---|---|\n"
                         "| https://sandbox.example.net/ | yes |\n| https://api.example.net/ | no |\n", encoding="utf-8")
        found = [f for f in check(self.dist, "--style", str(style))[1] if f["rule"] == "A27"]
        self.assertEqual([f["file"] for f in found], ["_astro/site.css"])

    def test_a28_default_accent_and_missing_tokens(self):
        self.edit("src/styles/tokens.css", "--ds-accent: #1F4FD1;", "--ds-accent: hsl(224, 100%, 60%);")
        self.assertIn(("A28", "error"), self.rules()[1])
        (self.tmp / "src" / "styles" / "tokens.css").unlink()
        self.assertIn(("A28", "error"), self.rules()[1])

    def test_exclude_routes_of_a_check(self):
        self.edit("dist/taken/index.html", "<p>Je hebt een account", "<p>TODO: Je hebt een account")
        self.assertIn(("A10", "error"), self.rules()[1])
        (self.tmp / "sitecheck.json").write_text(json.dumps({"exclude": {"A10": ["/taken/"]}}), encoding="utf-8")
        self.assertEqual(check(self.dist), (0, []))

    def test_a7_with_a_base_path_and_a_sandbox_link(self):
        code, found = check(self.dist, "--base", "/docs/")
        self.assertIn("A7", {f["rule"] for f in found})  # the links of the fixture have no /docs/ base
        for rel in ("index.html", "taken/index.html", "over/index.html", "404.html"):
            self.edit(f"dist/{rel}", 'href="/', 'href="/docs/')
        self.edit("dist/over/index.html", "<p>Zie je een fout?", '<p><a href="https://sandbox.example.net/try">De '
                  'proefomgeving</a>. Zie je een fout?')
        style = self.tmp / "style.md"
        style.write_text("## Try-it servers\n\n| url | sandbox |\n|---|---|\n| https://sandbox.example.net/ | yes |\n",
                         encoding="utf-8")
        found = check(self.dist, "--base", "/docs/", "--style", str(style))[1]
        self.assertNotIn("A7", {f["rule"] for f in found}, found)

    def test_a17_import_cycle_counts_each_file_once(self):
        self.edit("dist/_astro/site.js", "const pages", 'import "./a.js";\nconst pages')
        (self.dist / "_astro" / "a.js").write_text('import "./b.js";\n//' + "x" * 120 * 1024, encoding="utf-8")
        (self.dist / "_astro" / "b.js").write_text('import "./a.js";\nimport "../../../x.js";\n', encoding="utf-8")
        self.assertNotIn("A17", {f["rule"] for f in check(self.dist)[1]})

    def test_a23_region_locale_and_no_root_locale(self):
        for lang in ("nl", "pt-br"):
            for rel in ("index.html", "taken/index.html", "over/index.html"):
                text = (self.dist / rel).read_text(encoding="utf-8").replace('lang="nl"', f'lang="{lang}"')
                other = "pt-br" if lang == "nl" else "nl"
                text = text.replace('<link rel="canonical"', f'<link rel="alternate" hreflang="{other}" '
                                    f'href="/{other}/{rel.replace("index.html", "")}">\n<link rel="canonical"')
                (self.dist / lang / rel).parent.mkdir(parents=True, exist_ok=True)
                (self.dist / lang / rel).write_text(text, encoding="utf-8")
        for rel in ("taken/index.html", "over/index.html"):
            shutil.rmtree(self.dist / rel.split("/")[0])
        (self.dist / "index.html").write_text('<!doctype html><html><head><meta http-equiv="refresh" content="0;url=/nl/">'
                                              '</head><body></body></html>', encoding="utf-8")
        found = [f for f in check(self.dist)[1] if f["rule"] in ("A3", "A23")]
        self.assertEqual(found, [])
        self.edit("dist/pt-br/taken/index.html", 'hreflang="nl"', 'hreflang="de"')
        found = [f["file"] for f in check(self.dist)[1] if f["rule"] == "A23"]
        self.assertEqual(found, ["pt-br/taken/index.html"])

    def test_a27_inline_style_element(self):
        self.edit("dist/taken/index.html", "</head>", "<style>@import url('https://fonts.bunny.net/css?family=inter');"
                  "</style>\n</head>")
        self.assertIn("A27", {f["rule"] for f in check(self.dist)[1]})

    def test_redirect_page_is_skipped(self):
        (self.dist / "oud").mkdir()
        (self.dist / "oud" / "index.html").write_text(
            '<!doctype html><html><head><meta http-equiv="refresh" content="0;url=/taken/"><title>Taken beheren | '
            'Planbord</title></head><body><a href="/taken/">/taken/</a></body></html>', encoding="utf-8")
        self.assertEqual(check(self.dist), (0, []))


if __name__ == "__main__":
    unittest.main()
