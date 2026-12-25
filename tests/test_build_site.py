"""Tests for doc-site/scripts/build_site.py and its modules: the static profile (package P10)."""
import contextlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_site  # noqa: E402
import site_markdown as smd  # noqa: E402
import site_search as search  # noqa: E402
import sitecheck_nav  # noqa: E402

STRINGS = build_site.sh.STRINGS["nl"]
FENCE = "\x60\x60\x60"
import sitetokens  # noqa: E402
from _build_site_helpers import PLAN  # noqa: E402
DESC = "Een beschrijving van precies genoeg tekens voor de meta description van deze pagina, met een paar woorden extra."


def page(title, kind, body, status="ready", terms=""):
    return (f"---\ntitle: {title}\ndescription: {DESC}\ntype: {kind}\nowner: Docs\nlast_validated: 2026-12-01\n"
            f"audience: end-user\nstatus: {status}\nsearch_terms: {terms}\n---\n\n{body}\n")


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = build_site.main([str(a) for a in argv])
    return code, out.getvalue() + err.getvalue()


class SiteCase(unittest.TestCase):
    """A small set: a start page, two how-to pages in the other file order, a child page, a reference page."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(self.tmp.name)
        self.pages, self.meta, self.out = d / "docs" / "manual", d / "docs" / "_meta" / "manual", d / "site"
        files = {
            "index.md": "---\ntitle: Bordje handleiding\ndescription: " + DESC + "\ntype: start\nowner: Docs\n"
                        "last_validated: 2026-12-01\naudience: end-user\nstatus: ready\n---\n\n"
                        "Met Bordje plant je het werk.\n\n## Wat wil je doen?\n\n### Voor teamleden\n\n"
                        "- [Een taak doen](taken/a-taak.md)\n- [De statussen zien](naslag/statussen.md#klaar)\n",
            "taken/a-taak.md": page("A-taak", "how-to", ":::note[In het kort]\n**Doel:** een doel.\n**Voor wie:** "
                                    "iedereen.\n:::\n\n## Stappen\n\n1. Klik op **Nieuw**.\n\n   Je ziet een leeg "
                                    "item.\n2. Druk op <kbd>Enter</kbd>.\n\n<!-- TODO: een notitie -->\n\n:::tip\n"
                                    "Een tip.\n:::\n\nZie [Statussen](../naslag/statussen.md).", terms="nieuwe kolommen"),
            "taken/b-taak.md": page("B-taak", "how-to", "## Stappen\n\n1. Een stap.\n\n![Het proces](img/flow-wide-light.svg "
                                    "\"De stappen\")"),
            "kinderen/punten.md": page("Punten halen", "how-to", "## Stappen\n\n1. Doe je klusje."),
            "naslag/statussen.md": page("Statussen", "reference", "| Status | Betekenis | Wie |\n|---|---|---|\n"
                                        "| Klaar | Af | Iedereen |\n\n## Klaar\n\n" + FENCE + "csv title=\"items.csv\"\n"
                                        "a,b\n" + FENCE + "\n\n" + FENCE + "python\ndef f(x):\n    return \"s\"  # note\n"
                                        + FENCE),
            "concept/ontwerp.md": page("Ontwerp", "explanation", "Een concept.", status="draft"),
        }
        for rel, text in files.items():
            (self.pages / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.pages / rel).write_text(text, encoding="utf-8")
        img = self.pages / "taken" / "img"
        img.mkdir()
        for width, w in (("wide", 680), ("narrow", 340)):
            for theme in ("light", "dark"):
                (img / f"flow-{width}-{theme}.svg").write_text(
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="200" viewBox="0 0 {w} 200"></svg>')
        self.meta.mkdir(parents=True)
        (self.meta / "plan.md").write_text(PLAN, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, *extra):
        return run("--pages", self.pages, "--meta", self.meta, "--out", self.out, "--today", "2026-12-22", *extra)

    def html(self, route):
        return (self.out / "dist" / route.strip("/") / "index.html").read_text(encoding="utf-8")


class Build(SiteCase):
    def test_build_writes_the_site_and_the_meta_files(self):
        code, out = self.build()
        self.assertEqual(code, 0, out)
        dist = self.out / "dist"
        for rel in ("index.html", "404.html", "taken/a-taak/index.html", "sitemap.xml", "robots.txt", "favicon.svg",
                    "assets/site.css", "assets/site.js", "assets/tokens.css", "pagefind/pagefind.js"):
            self.assertTrue((dist / rel).is_file(), rel)
        for rel in ("nav.json", "sitecheck.json", "tokens.css", "tokens.json"):
            self.assertTrue((self.out / rel).is_file(), rel)

    def test_the_sidebar_follows_plan_md_not_the_file_order(self):
        self.build()
        nav = json.loads((self.out / "nav.json").read_text())
        self.assertEqual([g["label"] for g in nav["groups"]], ["Taken", "Voor kinderen", "Naslag"])
        self.assertEqual([i["label"] for i in nav["groups"][0]["items"]], ["B-taak", "A-taak"])
        self.assertEqual(nav["readers"], {"Voor kinderen": "child"})
        side = sitecheck_nav.sidebar(self.html("/"))
        self.assertEqual([p for _, p in side], ["/taken/b-taak/", "/taken/a-taak/", "/kinderen/punten/", "/naslag/statussen/"])

    def test_a29_reads_only_the_sidebar(self):
        self.build()
        self.assertEqual(sitecheck_nav.check_order(self.html("/taken/a-taak/"), PLAN), [])
        swapped = PLAN.replace("| taken/b-taak.md", "| taken/X.md").replace("| taken/a-taak.md", "| taken/b-taak.md")
        swapped = swapped.replace("| taken/X.md", "| taken/a-taak.md")
        self.assertTrue(sitecheck_nav.check_order(self.html("/"), swapped))

    def test_previous_and_next_stay_inside_one_reader(self):
        self.build()
        child = self.html("/kinderen/punten/")
        self.assertNotIn('class="ds-pager"', child)
        self.assertIn('data-reader="child"', child)
        self.assertIn('href="/naslag/statussen/"><small>Volgende', self.html("/taken/a-taak/"))

    def test_a_draft_page_needs_drafts(self):
        self.build()
        self.assertFalse((self.out / "dist" / "concept").exists())
        self.build("--drafts")
        self.assertTrue((self.out / "dist" / "concept" / "ontwerp" / "index.html").is_file())

    def test_search_index_counts_each_content_page(self):
        self.build()
        entry = json.loads((self.out / "dist" / "pagefind" / "pagefind-entry.json").read_text())
        self.assertEqual(entry["languages"]["nl"]["page_count"], 5)
        index = json.loads((self.out / "dist" / "pagefind" / "index.json").read_text())
        a = next(e for e in index if e["u"] == "/taken/a-taak/")
        self.assertIn("kolom", a["s"]["k"])

    def test_sitecheck_passes_on_the_output(self):
        self.assertEqual(self.build()[0], 0)
        res = subprocess.run([sys.executable, str(SCRIPTS / "sitecheck.py"), str(self.out / "dist"), "--profile",
                              "manual", "--source", str(self.pages), "--tokens", str(self.out / "tokens.css"),
                              "--today", "2026-12-22"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("0 errors", res.stdout)

    def test_sitecheck_json_has_the_plan_and_the_templates(self):
        self.build()
        cfg = json.loads((self.out / "sitecheck.json").read_text())
        self.assertTrue((self.out / cfg["plan"]).resolve().samefile(self.meta / "plan.md"))
        self.assertEqual(cfg["templates"][:2], ["/", "/taken/b-taak/"])
        self.assertEqual(cfg["templates"][-1], "/404.html")

    def test_a_dist_folder_of_another_tool_needs_force(self):
        (self.out / "dist").mkdir(parents=True)
        (self.out / "dist" / "index.html").write_text("starlight")
        self.assertEqual(self.build()[0], 2)
        self.assertEqual(self.build("--force")[0], 0)

    def test_a_missing_image_gives_exit_1(self):
        (self.pages / "taken" / "img" / "flow-narrow-light.svg").unlink()
        (self.pages / "taken" / "img" / "flow-wide-light.svg").unlink()
        code, out = self.build()
        self.assertEqual(code, 1)
        self.assertIn("missing image", out)

    def test_fonts_are_checked_against_versions_json(self):
        fonts = self.out.parent / "fonts"
        fonts.mkdir()
        (fonts / "inter-latin-wght-normal.woff2").write_bytes(b"not the font")
        code, out = self.build("--fonts", fonts)
        self.assertEqual(code, 1)
        self.assertIn("SHA-256", out)

    def test_samples_build(self):
        code, out = run("--samples", "--out", self.out, "--today", "2026-12-22")
        self.assertEqual(code, 0, out)
        self.assertIn("Planbord", (self.out / "dist" / "index.html").read_text(encoding="utf-8"))


class Pages(SiteCase):
    def test_start_page_has_the_cards_of_index_md(self):
        self.build()
        start = self.html("/")
        self.assertIn("<h2>Wat wil je doen?</h2>", start)
        self.assertIn('href="/naslag/statussen/#klaar"', start)
        self.assertIn("<strong>Bordje</strong>", start)
        self.assertIn("<title>Bordje handleiding</title>", start)

    def test_doc_page_parts(self):
        self.build()
        a = self.html("/taken/a-taak/")
        self.assertIn('<aside class="ds-summary" aria-label="In het kort">', a)
        self.assertIn("<br>", a.split('<aside class="ds-summary"')[1].split("</aside>")[0])
        self.assertIn('<ol class="ds-steps">', a)
        self.assertIn("<kbd>Enter</kbd>", a)
        self.assertIn('class="ds-callout ds-callout--tip"', a)
        self.assertIn('href="/naslag/statussen/"', a)
        self.assertNotIn("TODO", a)
        self.assertIn('<meta name="doc-type" content="how-to">', a)
        self.assertIn("Gecontroleerd op 1 december 2026", a)

    def test_diagram_pair_is_a_picture_for_each_theme(self):
        self.build()
        b = self.html("/taken/b-taak/")
        self.assertIn('<picture class="ds-figure__light"><source media="(min-width: 72rem)" '
                      'srcset="/taken/img/flow-wide-light.svg" width="680" height="200">', b)
        self.assertIn('src="/taken/img/flow-narrow-dark.svg"', b)
        self.assertIn('width="340" height="200" style="--ds-natural: 340px" loading="eager"', b)
        self.assertIn('class="ds-figure ds-figure--pair ds-figure--diagram" data-scroll-figure', b)  # the frame scrolls (B3)
        self.assertTrue((self.out / "dist" / "taken" / "img" / "flow-wide-dark.svg").is_file())

    def test_table_and_code(self):
        self.build()
        s = self.html("/naslag/statussen/")
        self.assertIn('class="ds-table ds-table--stack" role="region" tabindex="0" aria-label="Tabel: Status, '
                      'Betekenis, Wie"', s)
        self.assertIn('<td data-label="Betekenis">Af</td>', s)
        self.assertIn('<span class="title">items.csv</span>', s)
        self.assertIn('<span class="tk-k">def</span>', s)
        self.assertIn('<span class="tk-c"># note</span>', s)


class Markdown(unittest.TestCase):
    def render(self, md):
        return smd.Renderer(STRINGS).render(md)

    def test_slug_keeps_letters_with_accents(self):
        self.assertEqual(smd.slug("Statussen in een importbestand"), "statussen-in-een-importbestand")
        self.assertEqual(smd.slug("Wat is één item?"), "wat-is-één-item")

    def test_text_is_escaped(self):
        html = self.render("Een <script>alert(1)</script> en **vet** en a < b.")
        self.assertNotIn("<script>", html)
        self.assertIn("<strong>vet</strong>", html)

    def test_nested_list_and_loose_step(self):
        html = self.render("1. Een\n   - sub\n2. Twee\n\n   Resultaat.")
        self.assertIn("<li>Een<ul><li>sub</li></ul></li>", html.replace("\n", ""))
        self.assertIn("<p>Resultaat.</p>", html)

    def test_image_size(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "a.png"
            f.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + (640).to_bytes(4, "big") + (480).to_bytes(4, "big"))
            self.assertEqual(smd.image_size(f), (640, 480))


class Search(unittest.TestCase):
    def test_dutch_stems(self):
        for word, want in (("kolommen", "kolom"), ("projecten", "project"), ("statussen", "status"), ("bordje", "bord"),
                           ("maken", "mak"), ("maak", "mak"), ("mogelijkheden", "mogelijkheid"), ("status", "status")):
            self.assertEqual(search.stem(word), want, word)

    def test_accents_fold(self):
        self.assertEqual(search.words("Één bord"), ["een", "bord"])

    def test_each_word_must_match_and_stop_words_drop(self):
        e = search.page_entry("/a/", "Een project instellen", "nieuw project", "Stappen", "Klik op Opslaan. Sprintdoel.")
        self.assertGreater(search.score(e, "Hoe stel ik projecten in?"), 0)
        self.assertEqual(search.score(e, "project zzqxjw"), 0)
        self.assertGreater(search.score(e, "projecten"), search.score(e, "doel"))
        self.assertGreater(search.score(e, "doel"), 0)  # a part of the compound word sprintdoel

    def test_the_script_gets_the_rules_of_python(self):
        js = search.module_js()
        self.assertIn(json.dumps(search.ENDINGS), js)
        self.assertIn("export async function search", js)
        self.assertNotIn("__RULES__", js)


class Theme(unittest.TestCase):
    def test_css_has_the_breakpoints_and_print_rules(self):
        css = build_site.theme.css("--ds-bg: #fff;", "", True)
        for part in ("max-width:49.99rem", "max-width:71.99rem", "@media print", "url(/assets/fonts/inter-latin-wght",
                     "prefers-color-scheme: light"):
            self.assertIn(part, css)
        self.assertNotIn("//", css.replace("://", ""))  # no request to another host (A27)

    def test_versions_json_has_each_font_file(self):
        versions = json.loads((SCRIPTS.parent / "assets" / "versions.json").read_text())
        names = {k.split("/")[-1] for pkg in versions["fonts"].values() for k in pkg}
        static = {f for _, a, b in build_site.theme.FONT_FILES.values() for f in (a, b)}
        self.assertLessEqual(static, names)  # the static profile uses Inter and JetBrains Mono only
        self.assertEqual(set(versions["fonts"]), set(sitetokens.FONT_CSS))  # each font package has its stylesheet
