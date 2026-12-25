"""Tests for doc-site/scripts/build_site.py: the navigation data, --meta-only, docs-html.mjs, and the visual assets (continues test_build_site.py)."""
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
from _build_site_helpers import PLAN  # noqa: E402

# ---------- Q3b: the navigation data of scaffold_plan.py, --meta-only, docs-html.mjs, the section colours ----------
import shutil  # noqa: E402

import scaffold  # noqa: E402
import scaffold_plan as splan  # noqa: E402
import sitetokens  # noqa: E402

PLAN_Q3 = PLAN.replace("| naslag/statussen.md |", "| taken/c-taak.md | how-to | C-taak | Taken | end-user | Docs | doc-howto | | ready | | |\n"
                       "| naslag/statussen.md |")
STYLE = """# Style

## Decisions

| key | value |
|---|---|
| source_language | nl |

## Terms

| term_nl | term_en | definition | explain | banned |
|---|---|---|---|---|
| punten | points | Wat een kind krijgt. | no | munten, credits |
"""


class PlanNavigation(unittest.TestCase):
    def test_a_section_of_one_page_is_a_link_and_each_section_has_nav_data(self):
        items, nav = splan.sidebar(splan.rows(PLAN_Q3))
        self.assertEqual([i.get("label") for i in items], ["Taken", "Voor kinderen", "Statussen"])  # run 2: one page, one link
        self.assertEqual(items[2], {"label": "Statussen", "link": "/naslag/statussen/"})
        groups = {g["label"]: g for g in nav["groups"]}
        self.assertEqual(groups["Taken"]["href"], "/taken/")
        self.assertEqual(groups["Voor kinderen"]["tone"], 2)  # the colour of the second audience
        self.assertFalse(groups["Voor kinderen"]["small"])  # a section for a child stays a group
        self.assertTrue(groups["Naslag"]["small"])  # one page: no overview page
        kept, _ = splan.sidebar(splan.rows(PLAN_Q3), min_group=0)  # the static profile keeps each group
        self.assertTrue(all("items" in g for g in kept))

    def test_topics_link_a_section_to_its_overview_and_a_section_of_one_page_to_its_page(self):
        items, nav = splan.sidebar(splan.rows(PLAN_Q3))
        topics = {t["label"]: t for t in splan.topics(items, "/", nav["groups"])}
        self.assertEqual(topics["Taken"]["href"], "/taken/")
        self.assertEqual(topics["Naslag"]["href"], "/naslag/statussen/")
        self.assertEqual(topics["Taken"]["count"], 3)
        self.assertIn("/kinderen/", splan.templates(splan.rows(PLAN_Q3), nav["groups"]))  # the child overview first

    def test_search_json_has_a_synonym_for_each_banned_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "style.md").write_text(STYLE, encoding="utf-8")
            data = json.loads(splan.search_json(SCRIPTS.parent / "assets/base/src/search.json", pathlib.Path(tmp)))
        self.assertEqual(data["synonyms"]["nl"], {"munten": "punten", "credits": "punten"})
        self.assertIn("waarom", data["stop"]["nl"])

    def test_search_json_takes_the_synonyms_table_of_task_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "style.md").write_text(STYLE, encoding="utf-8")
            (pathlib.Path(tmp) / "task-test.md").write_text("# Task test\n\n## Synonyms\n\n| word | synonyms |\n|---|---|\n"
                                                            "| klus | taak, klusje |\n", encoding="utf-8")
            data = json.loads(splan.search_json(SCRIPTS.parent / "assets/base/src/search.json", pathlib.Path(tmp)))
        self.assertEqual(data["synonyms"]["nl"]["taak"], "klus")
        self.assertEqual(data["synonyms"]["nl"]["munten"], "punten")

    def test_search_json_gives_the_synonyms_of_each_language(self):  # D11 of run 2
        with tempfile.TemporaryDirectory() as tmp:
            style = STYLE.replace("| term_nl |", "| term_nl |", 1)
            (pathlib.Path(tmp) / "style.md").write_text(style, encoding="utf-8")
            (pathlib.Path(tmp) / "task-test.md").write_text("# Task test\n\n## Synonyms\n\n| word | synonyms | lang |\n"
                                                            "|---|---|---|\n| klus | taak |  |\n| chore | task, job | en |\n",
                                                            encoding="utf-8")
            data = json.loads(splan.search_json(SCRIPTS.parent / "assets/base/src/search.json", pathlib.Path(tmp)))
        self.assertEqual(data["synonyms"]["nl"]["taak"], "klus")
        self.assertEqual(data["synonyms"]["en"], {"task": "chore", "job": "chore"})

    def test_the_section_colours_keep_the_contrast(self):
        for accent in ("#7F5BDD", "#1F4FD1", "#E07A1F", "#777777"):
            for design in ("calm", "warm"):
                themes = sitetokens.palette(accent, design)
                self.assertEqual(sitetokens.check(themes), [], (accent, design))
                self.assertEqual(len({themes["light"][f"tone-{n}"] for n in range(3, 7)}), 4)

    def test_meta_only_writes_the_set_files_and_keeps_the_fixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            meta = d / "docs" / "_meta" / "manual"
            meta.mkdir(parents=True)
            (meta / "plan.md").write_text(PLAN_Q3, encoding="utf-8")
            out = d / "site"
            args = ["--profile", "manual", "--lang", "nl", "--out", str(out), "--meta", str(meta)]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(scaffold.main(args), 0)
            config = json.loads((out / "sitecheck.json").read_text(encoding="utf-8"))
            config["exclude"] = {"A26": ["/x/"]}
            (out / "sitecheck.json").write_text(json.dumps(config), encoding="utf-8")
            (out / "src/styles/theme.css").write_text("/* a fix of the site */\n", encoding="utf-8")
            (meta / "plan.md").write_text(PLAN_Q3.replace("| C-taak |", "| Een C-taak |"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(scaffold.main(args + ["--meta-only"]), 0)
            self.assertIn("6 files written", stdout.getvalue())
            self.assertEqual(json.loads((out / "sitecheck.json").read_text(encoding="utf-8"))["exclude"], {"A26": ["/x/"]})
            self.assertEqual((out / "src/styles/theme.css").read_text(encoding="utf-8"), "/* a fix of the site */\n")
            self.assertIn("Een C-taak", (out / "astro.config.mjs").read_text(encoding="utf-8"))
            self.assertIn("<TaskLinks links=", (out / "src/content/docs/404.mdx").read_text(encoding="utf-8"))

    def test_docs_html_rewrites_links_sharp_images_and_screen_pairs(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        html = ('<html><body><div class="sl-markdown-content"><p><a href="../naslag/statussen.md#done">S</a></p>'
                '<p><img src="/_astro/a-2x.H.webp" width="720" height="400" alt="a"></p>'
                '<p><img src="/_astro/b.H.webp" alt="b" width="10" height="10"> '
                '<img src="/_astro/b-dark.H.webp" alt="b" width="10" height="10"></p></div><footer></footer></body></html>')
        script = ("import { rewrite } from '" + (SCRIPTS.parent / "assets/base/src/docs-html.mjs").as_uri() + "';"
                  "process.stdout.write(rewrite(process.argv[1], { source: 'taken/a-taak.md', base: '/' }));")
        out = subprocess.run([node, "--input-type=module", "-e", script, html], capture_output=True, text=True).stdout
        self.assertIn('href="/naslag/statussen/#done"', out)
        self.assertIn('width="360" height="200"', out)
        self.assertIn('class="ds-figure ds-figure--screen ds-figure--pair"', out)
        self.assertIn('<img class="ds-figure__dark"', out)

    def test_the_search_box_drops_question_words_and_replaces_synonyms(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        words = json.dumps({"stop": {"nl": ["waarom", "ik"]}, "synonyms": {"nl": {"munten": "punten"}}})
        script = ("import { clean } from '" + (SCRIPTS.parent / "assets/base/src/search-clean.mjs").as_uri() + "';"
                  "const w = JSON.parse(process.argv[1]); process.stdout.write([clean('Waarom krijg ik geen munten?', 'nl', w),"
                  "clean('waarom ik', 'nl', w)].join('|'));")
        out = subprocess.run([node, "--input-type=module", "-e", script, words], capture_output=True, text=True).stdout
        self.assertEqual(out, "krijg geen punten|waarom ik")


# ---------- Q4 (demo 3): docs-html.mjs, the hero caption, and the causes of the visual score 2.33 ----------
import shutil  # noqa: E402

import scaffold_plan  # noqa: E402

SITE = SCRIPTS.parent
ASSETS = SITE / "assets" / "base" / "src"
NODE = shutil.which("node")


def rewrite(body, source="klussen/een-klus-maken.md"):
    page = f'<html><div class="sl-markdown-content">{body}</div><footer></footer></html>'
    script = ("import { rewrite } from '" + (ASSETS / "docs-html.mjs").as_uri() + "';"
              f"process.stdout.write(rewrite(process.argv[1], {{ source: '{source}', base: '/' }}));")
    return subprocess.run([NODE, "--input-type=module", "-e", script, page], capture_output=True, text=True).stdout


@unittest.skipUnless(NODE, "node is not installed")
class DocsHtml(unittest.TestCase):
    def test_d7_a_relative_md_link_becomes_the_route(self):
        out = rewrite('<p><a href="../naslag/begrippen.md">B</a> <a href="een-klus-nakijken.md#x">N</a></p>')
        self.assertIn('href="/naslag/begrippen/"', out)
        self.assertIn('href="/klussen/een-klus-nakijken/#x"', out)

    def test_d14_an_image_under_a_list_step_becomes_a_screen_figure(self):
        out = rewrite('<ol><li>Kies X.\n<img src="/_astro/a-2x.H.webp" width="720" height="400" alt="a" '
                      'title="Ontwerp"></li></ol>')
        self.assertIn('<figure class="ds-figure ds-figure--screen">', out)
        self.assertIn('width="360" height="200"', out)
        self.assertIn("<figcaption>Ontwerp</figcaption>", out)


class StartPage(unittest.TestCase):
    def test_d16_the_hero_keeps_its_caption(self):
        index = ("---\ntitle: Household\ndescription: x\ntype: start\n---\n\nMet Household plan je klussen.\n\n"
                 '![Het scherm Vandaag](img/start-2x.png "Ontwerp")\n')
        self.assertEqual(scaffold_plan.start_from_index(index)["hero"]["caption"], "Ontwerp")
        hero = (ASSETS / "components" / "StartHero.astro").read_text(encoding="utf-8")
        self.assertIn("<figcaption>{caption}</figcaption>", hero)
        pages = (SITE / "scripts" / "scaffold_pages.py").read_text(encoding="utf-8")
        self.assertIn('caption={_js(hero[\'caption\'])}', pages)


class EnglishReview(unittest.TestCase):
    """Fixes of the scaffold strings from the English review of doc-manual."""

    def test_the_start_page_has_no_path_label_without_steps(self):
        pages = (SITE / "scripts" / "scaffold_pages.py").read_text(encoding="utf-8")
        self.assertIn("steps={{{_js(steps)}}} \" if steps else \"\")", pages)
        hero = (ASSETS / "components" / "StartHero.astro").read_text(encoding="utf-8")
        self.assertIn("{steps.length > 0 && <TaskPath", hero)

    def test_the_english_404_heading_is_common_tasks(self):
        start = json.loads((SITE / "assets" / "pages" / "start.json").read_text(encoding="utf-8"))
        self.assertNotIn("Frequent tasks", json.dumps(start))
        self.assertIn("Common tasks", json.dumps(start))
        import site_html
        self.assertEqual(site_html.STRINGS["en"]["nf_tasks"], "Common tasks")

    def test_a_long_inline_outline_is_folded(self):  # B27 on a glossary page with outline=inline
        title = (ASSETS / "components" / "PageTitle.astro").read_text(encoding="utf-8")
        self.assertIn("const fold = outline.length > 6;", title)
        self.assertIn('<details class="ds-outline__fold">', title)
        import site_html
        self.assertIn("ds-outline__fold", (SITE / "scripts" / "site_html.py").read_text(encoding="utf-8"))
        self.assertTrue(hasattr(site_html, "doc_body"))

    def test_a_wide_diagram_shrinks_to_86_percent_then_scrolls(self):
        css = (ASSETS / "styles" / "sections.css").read_text(encoding="utf-8")
        self.assertIn(".ds-figure--diagram picture {\n\toverflow-x: auto;", css)
        self.assertIn("min-width: calc(var(--ds-natural, 0px) * 0.86);", css)
        mjs = (ASSETS / "docs-html.mjs").read_text(encoding="utf-8")
        self.assertIn("--ds-natural: ", mjs)
        self.assertIn("data-scroll-figure", mjs)


class VisualAssets(unittest.TestCase):
    """The causes of the visual score 2.33 of demo 3, fixed in the site assets."""

    def test_a_screen_stands_under_its_step_in_the_text_column(self):
        css = (ASSETS / "styles" / "sections.css").read_text(encoding="utf-8")
        self.assertNotIn("minmax(0, 19rem)", css)
        self.assertIn(".sl-markdown-content > ol > li > .ds-figure--screen {\n\tmargin-top: 0.75rem;\n\tmax-width: 100%;", css)

    def test_one_arrow_one_tint_and_one_alignment(self):
        cards = (ASSETS / "styles" / "components.css").read_text(encoding="utf-8")
        self.assertNotIn("content: '→'", cards)
        self.assertIn("M5 12h14", cards)  # the Lucide arrow-right of the tiles
        css = (ASSETS / "styles" / "sections.css").read_text(encoding="utf-8")
        self.assertIn("background: var(--ds-accent-soft);\n\tcolor: var(--ds-tone);", css)
        self.assertIn("justify-content: space-between !important;", css)

    def test_a_diagram_shows_at_its_natural_width_and_the_start_page_has_one_accent(self):
        css = (ASSETS / "styles" / "sections.css").read_text(encoding="utf-8")
        self.assertIn(".ds-figure--pair picture:has(source) img {\n\t\twidth: 680px;", css)
        start = (ASSETS / "styles" / "start.css").read_text(encoding="utf-8")
        self.assertIn(".ds-card--tone2 { --ds-tone: var(--ds-accent);", start)
        self.assertNotIn("radial-gradient", start)

    def test_a_table_of_contents_needs_3_headings_and_each_page_has_a_breadcrumb(self):
        route = (ASSETS / "route-data.ts").read_text(encoding="utf-8")
        self.assertIn("heads < 3", route)
        crumb = (ASSETS / "components" / "Breadcrumb.astro").read_text(encoding="utf-8")
        self.assertNotIn("items.length > 0 &&", crumb)

    def test_the_warm_design_has_its_type_pair_and_its_stylesheet(self):
        for design, body, extra in (("calm", "inter", None), ("warm", "atkinson-hyperlegible-next", "fraunces")):
            args = scaffold.parse_args(["--profile", "manual", "--lang", "nl", "--out", "/tmp/x", "--design", design])
            files = {k.name: v for k, v in scaffold.build_plan(args)[0].items() if isinstance(v, str)}
            deps = json.loads(files["package.json"])["dependencies"]
            self.assertIn(f"@fontsource-variable/{body}", deps)
            self.assertEqual(f"@fontsource-variable/{extra}" in deps, bool(extra))
            self.assertEqual("warm.css" in files["astro.config.mjs"], bool(extra))
            self.assertIn("Fraunces Variable" if extra else "--ds-font-display: var(--sl-font)", files["tokens.css"])

if __name__ == "__main__":
    unittest.main()
