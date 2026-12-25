"""Tests for the site checks of doc-site/scripts/sitecheck.py: each test breaks one part of the fixture site (continues test_sitecheck.py)."""
import json
import pathlib
import shutil

from _sitecheck_helpers import SiteTest, check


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

    def test_a17_route_budget_of_js_kb_routes(self):
        self.edit("dist/_astro/site.js", "const pages", 'import "./chunk.js";\nconst pages')
        (self.dist / "_astro" / "chunk.js").write_text("//" + "x" * 210 * 1024, encoding="utf-8")
        self.edit("sitecheck.json", '"js_kb_warn": 200,', '"js_kb_warn": 200, "js_kb_routes": {"/": 300},')
        warned = {f["file"] for f in check(self.dist)[1] if f["rule"] == "A17"}
        self.assertNotIn("index.html", warned)
        self.assertTrue(warned)

    def test_a10_todo_comment_and_open_code(self):
        self.edit("dist/taken/index.html", '<h2 id="voorbereiding">',
                  '<!-- TODO: de knop heet nog anders (OPEN-6) -->\n<p>Dit wacht op OPEN-3.</p>\n<h2 id="voorbereiding">')
        found = [f for f in check(self.dist)[1] if f["rule"] == "A10"]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("HTML comment" in f["message"] for f in found))

    def test_a10_plain_comment_passes(self):
        self.edit("dist/taken/index.html", '<h2 id="voorbereiding">', '<!-- astro island -->\n<h2 id="voorbereiding">')
        self.assertEqual(check(self.dist), (0, []))

    def test_a30_example_domain(self):
        self.edit("dist/over/index.html", "Stuur dan een bericht naar Team Docs.",
                  'Mail naar <a href="mailto:support@example.com">support@example.com</a>.')
        found = [f for f in check(self.dist)[1] if f["rule"] == "A30"]
        self.assertEqual(len(found), 2, found)

    def test_a30_example_domain_in_code_passes(self):
        self.edit("dist/taken/index.html", "curl http://localhost:8080/api/taken", "curl https://api.example.com/taken")
        self.assertNotIn("A30", {f["rule"] for f in check(self.dist)[1]})

    def test_a31_title_that_repeats_the_site_name(self):
        self.edit("dist/index.html", "<title>", "<title>Planbord | ")
        start = check(self.dist)[1]
        self.assertFalse([f for f in start if f["rule"] == "A31"])
        self.edit("dist/over/index.html", "<title>Over deze handleiding", "<title>Planbord | Planbord")
        self.assertTrue([f for f in check(self.dist)[1] if f["rule"] == "A31"])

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
