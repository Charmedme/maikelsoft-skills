"""Tests for doc-site/scripts/scaffold.py, scaffold_pages.py, and sitetokens.py (package P6)."""
import contextlib
import hashlib
import io
import json
import re
import subprocess
import sys
import unittest

from _scaffold_helpers import (  # noqa: F401
    ASSETS, DOCCHECK, ROOT, SHA, ScaffoldTestCase, run, scaffold, scaffold_pages, scaffold_plan, sitetokens)


class DryRunTests(ScaffoldTestCase):
    def test_dry_run_writes_nothing_and_lists_the_files(self):
        out = self.dir / "site"
        code, stdout, _ = run("--profile", "manual", "--lang", "nl", "--out", str(out), "--dry-run")
        self.assertEqual(code, 0)
        self.assertFalse(out.exists())
        self.assertIn("package.json", stdout)
        self.assertIn("src/styles/tokens.css", stdout)
        self.assertIn("(dry run, nothing written)", stdout)

    def test_bad_usage_gives_exit_2(self):
        self.assertEqual(run("--profile", "manual", "--lang", "nl", "--out", str(self.dir / "x"),
                             "--accent", "blue")[0], 2)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            scaffold.main(["--profile", "manual"])
        self.assertEqual(stop.exception.code, 2)


class ProfileTests(ScaffoldTestCase):
    COMMON = ["astro.config.mjs", "ec.config.mjs", "package.json", ".npmrc", ".gitignore", "sitecheck.json",
              "tokens.json", "src/content.config.ts", "src/route-data.ts", "src/site.json",
              "src/styles/tokens.css", "src/styles/fonts.css", "src/styles/theme.css", "src/styles/content.css",
              "src/styles/components.css", "src/styles/print.css", "src/styles/code-light.json",
              "src/styles/code-dark.json", "src/content/i18n/nl.json", "src/content/i18n/en.json",
              "src/components/Head.astro", "src/components/Search.astro", "src/components/PageTitle.astro",
              "src/components/Footer.astro", "src/components/Card.astro", "src/components/TaskPath.astro",
              "src/components/FirstCallCard.astro", "public/favicon.svg", "public/robots.txt",
              "scripts/check-i18n.mjs", "scripts/doccheck.py", "scripts/pagecheck.py",
              "scripts/pagecheck_rules.py", "scripts/pagecheck_readers.py", "scripts/pagecheck_voice.py", "scripts/pagecheck_i18n.py",
              "scripts/sitecheck_nav.py", "scripts/sitecheck_css.py",
              "scripts/sitebrowse_js.py", "scripts/sitebrowse_layout.py", "scripts/sitebrowse_sweep.py", "src/styles/layout.css", "src/nav.json", "src/docs-html.mjs", "src/styles/start.css",
              "src/content/docs/index.mdx", "src/content/docs/404.mdx",
              ".github/workflows/docs.yml", ".github/workflows/docs-links.yml"]

    def test_manual_writes_its_file_list(self):
        out = self.make("manual", "nl")
        for rel in self.COMMON:
            self.assertTrue((out / rel).is_file(), rel)
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn("starlightLinksValidator", config)
        self.assertNotIn("starlightLlmsTxt", config)
        self.assertIn("'lang': 'nl'".replace("'", '"'), config)
        start = (out / "src/content/docs/index.mdx").read_text(encoding="utf-8")
        self.assertIn("## Wat wil je doen?", start)
        self.assertIn("status: draft", start)

    def test_developer_writes_its_file_list(self):
        out = self.make("developer", "en", "--samples")
        for rel in self.COMMON:
            self.assertTrue((out / rel).is_file(), rel)
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn("starlightLlmsTxt()", config)
        self.assertIn("lastUpdated: true", config)
        start = (out / "src/content/docs/index.mdx").read_text(encoding="utf-8")
        self.assertIn("<FirstCallCard", start)
        self.assertIn("<DevHero", start)
        self.assertTrue((out / "src/content/docs/api-reference/items.md").is_file())

    def test_both_languages_get_locales_and_a_second_start_page(self):
        out = self.make("manual", "both", "--source", "nl", "--samples")
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn('"root": {"label": "Nederlands", "lang": "nl"}', config)
        self.assertIn('"en": {"label": "English", "lang": "en"}', config)
        groups = json.loads((out / "src" / "nav.json").read_text(encoding="utf-8"))["groups"]
        self.assertIn({"en": "Reference"}, [g["translations"] for g in groups])
        self.assertTrue((out / "src/content/docs/en/index.mdx").is_file())
        en = (out / "src/content/docs/en/index.mdx").read_text(encoding="utf-8")
        self.assertIn("from '../../../components/", en)
        self.assertIn('"href": "/en/taken/een-project-instellen/"', en)

    def test_each_sample_set_exists(self):
        for profile, lang in (("manual", "nl"), ("manual", "en"), ("developer", "en"), ("developer", "nl")):
            with self.subTest(profile=profile, lang=lang):
                out = self.make(profile, lang, "--samples", name=f"{profile}-{lang}")
                pages = list((out / "src/content/docs").rglob("*.md"))
                self.assertGreaterEqual(len(pages), 3)

    def test_no_marker_is_left_in_a_written_file(self):
        out = self.make("developer", "both", "--source", "en", "--samples")
        for path in out.rglob("*"):
            if path.is_file() and path.suffix in {".mjs", ".ts", ".astro", ".json", ".md", ".mdx", ".yml", ".css"}:
                self.assertNotIn("@@", path.read_text(encoding="utf-8"), path)


class PinTests(ScaffoldTestCase):
    def test_package_json_has_the_exact_pins_of_versions_json(self):
        versions = json.loads((ASSETS / "versions.json").read_text(encoding="utf-8"))
        for profile in ("manual", "developer"):
            out = self.make(profile, "en", name=profile)
            data = json.loads((out / "package.json").read_text(encoding="utf-8"))
            deps = {**data["dependencies"], **data["devDependencies"]}
            self.assertEqual(set(data["dependencies"]), set(versions["profiles"][profile]))
            for name, version in deps.items():
                self.assertEqual(version, versions["packages"][name]["version"], name)
                self.assertRegex(version, r"^\d+\.\d+\.\d+$", name)

    def test_versions_json_has_a_url_and_a_fetch_date_for_each_pin(self):
        versions = json.loads((ASSETS / "versions.json").read_text(encoding="utf-8"))
        for group in ("packages", "tools", "actions"):
            for name, pin in versions[group].items():
                self.assertTrue(pin["url"].startswith("https://"), name)
                self.assertRegex(pin["fetched"], r"^\d{4}-\d{2}-\d{2}$", name)

    def test_each_action_is_pinned_to_a_commit_sha_and_the_jobs_only_read(self):
        out = self.make("manual", "nl")
        for name in ("docs.yml", "docs-links.yml"):
            text = (out / ".github/workflows" / name).read_text(encoding="utf-8")
            uses = [line for line in text.splitlines() if "uses:" in line]
            self.assertTrue(uses, name)
            for line in uses:
                self.assertRegex(line, SHA, line)
            self.assertIn("permissions:\n  contents: read", text)
        self.assertIn("fetch-depth: 0", (out / ".github/workflows/docs.yml").read_text(encoding="utf-8"))

    def test_verify_fonts_checks_the_sha256_of_each_font_file(self):
        site = self.dir / "fonts"
        versions = json.loads((ASSETS / "versions.json").read_text(encoding="utf-8"))
        problems = scaffold.verify_fonts(site)
        self.assertEqual(len(problems), sum(len(v) for v in versions["fonts"].values()))
        package, files = next(iter(versions["fonts"].items()))
        rel = next(iter(files))
        target = site / "node_modules" / package / rel
        target.parent.mkdir(parents=True)
        target.write_bytes(b"not a font")
        self.assertTrue(any("SHA-256 differs" in p for p in scaffold.verify_fonts(site)))
        self.assertEqual(hashlib.sha256(b"x").hexdigest()[:4], "2d71")


class SafetyTests(ScaffoldTestCase):
    def test_an_existing_file_needs_force_and_a_page_is_never_overwritten(self):
        out = self.make("manual", "nl")
        page = out / "src/content/docs/index.mdx"
        page.write_text("own start page\n", encoding="utf-8")
        code, _, err = run("--profile", "manual", "--lang", "nl", "--out", str(out))
        self.assertEqual(code, 2)
        self.assertIn("--force", err)
        code, stdout, _ = run("--profile", "manual", "--lang", "nl", "--out", str(out), "--force")
        self.assertEqual(code, 0)
        self.assertIn("pages kept", stdout)
        self.assertEqual(page.read_text(encoding="utf-8"), "own start page\n")

    def test_old_paths_of_plan_md_get_a_redirect(self):
        meta = self.dir / "meta"
        meta.mkdir()
        (meta / "plan.md").write_text(
            "# Plan\n\n## Pages\n\n| path | type | old_paths |\n|---|---|---|\n"
            "| taken/een-project-instellen.md | how-to | taken/project-maken.md, oud/project.md |\n",
            encoding="utf-8")
        out = self.make("manual", "nl", "--meta", str(meta))
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn('"/taken/project-maken/": "/taken/een-project-instellen/"', config)
        self.assertIn('"/oud/project/": "/taken/een-project-instellen/"', config)

    def test_the_dutch_start_page_follows_the_pronoun(self):
        start = self.make("manual", "nl", name="je") / "src/content/docs/index.mdx"
        self.assertIn("## Wat wil je doen?", start.read_text(encoding="utf-8"))
        formal = self.make("manual", "nl", "--pronoun", "u", name="u") / "src/content/docs/index.mdx"
        text = formal.read_text(encoding="utf-8")
        self.assertIn("## Wat wilt u doen?", text)
        self.assertNotRegex(text, r"\bje\b|\bjouw\b")
        meta = self.dir / "meta"
        meta.mkdir()
        (meta / "plan.md").write_text("## Pages\n\n| path | type |\n|---|---|\n", encoding="utf-8")
        (meta / "style.md").write_text("## Decisions\n\n| key | value |\n|---|---|\n| pronoun | u |\n",
                                       encoding="utf-8")
        from_style = self.make("manual", "nl", "--meta", str(meta), name="style") / "src/content/docs/index.mdx"
        self.assertIn("## Wat wilt u doen?", from_style.read_text(encoding="utf-8"))
        developer = self.make("developer", "nl", "--pronoun", "u", name="dev") / "src/content/docs/index.mdx"
        self.assertNotRegex(developer.read_text(encoding="utf-8"), r"\bje\b")

    def test_no_request_to_another_host_in_the_styles(self):
        out = self.make("manual", "nl")
        for css in (out / "src/styles").glob("*.css"):
            text = css.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"@import|url\(\s*['\"]?https?:", css.name)


class ContentTests(ScaffoldTestCase):
    def test_i18n_has_the_pagefind_keys_in_dutch(self):
        nl = json.loads((ASSETS / "base/src/content/i18n/nl.json").read_text(encoding="utf-8"))
        keys = [k for k in nl if k.startswith("pagefind.")]
        self.assertEqual(len(keys), 10)
        self.assertEqual(nl["pagefind.zero_results"], "Geen resultaten voor [SEARCH_TERM]")
        self.assertEqual(nl["tableOfContents.onThisPage"], "Op deze pagina")

    def test_the_schema_requires_status_not_draft(self):
        schema = (ASSETS / "base/src/content.config.ts").read_text(encoding="utf-8")
        self.assertIn("status: z.enum(['draft', 'ready'])", schema)
        for field in ("type", "owner", "last_validated", "audience"):
            self.assertIn(f"\t{field}: ", schema)

    def test_sample_pages_pass_doccheck_and_have_the_front_matter(self):
        for profile, lang in (("manual", "nl"), ("developer", "en")):
            out = self.make(profile, lang, "--samples", name=f"{profile}-{lang}")
            pages = sorted((out / "src/content/docs").rglob("*.md"))
            result = subprocess.run([sys.executable, str(DOCCHECK), "--level", "standard", *map(str, pages)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)
            for page in pages:
                head = page.read_text(encoding="utf-8").split("\n---\n", 1)[0]
                for field in ("title", "description", "type", "owner", "last_validated", "audience", "status"):
                    self.assertRegex(head, rf"(?m)^{field}: \S", f"{page.name}: {field}")
                description = re.search(r'(?m)^description: "?(.*?)"?$', head).group(1)
                self.assertTrue(100 <= len(description) <= 160, f"{page.name}: {len(description)}")

    def test_url_and_table_helpers(self):
        self.assertEqual(scaffold_pages.url("taken/index.md"), "/taken/")
        self.assertEqual(scaffold_pages.url("en/taken/x.mdx"), "/en/taken/x/")
        self.assertEqual(scaffold_pages.slug("Één Bord!"), "een-bord")


class OpenApiTests(ScaffoldTestCase):
    """--openapi: the API reference page with Scalar (package P8)."""

    def spec(self):
        path = self.dir / "contract" / "orders-api.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text((ROOT / "evals" / "dev-docs" / "fixtures" / "orders-api.json").read_text(encoding="utf-8"),
                        encoding="utf-8")
        return path

    def test_dry_run_lists_the_page_and_its_parts(self):
        code, stdout, _ = run("--profile", "developer", "--lang", "en", "--out", str(self.dir / "site"),
                              "--openapi", str(self.spec()), "--dry-run")
        self.assertEqual(code, 0)
        for name in ("src/pages/reference/api.astro", "src/components/ApiReference.astro", "src/styles/scalar.css",
                     "scripts/copy-scalar.mjs"):
            self.assertIn(name, stdout.splitlines())
        self.assertFalse((self.dir / "site").exists())

    def test_package_config_and_checks(self):
        spec = self.spec()
        out = self.make("developer", "both", "--source", "nl", "--openapi", str(spec))
        pkg = json.loads((out / "package.json").read_text(encoding="utf-8"))
        versions = json.loads((ASSETS / "versions.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["dependencies"]["@scalar/api-reference"],
                         versions["packages"]["@scalar/api-reference"]["version"])
        self.assertIn("node scripts/copy-scalar.mjs && astro build", pkg["scripts"]["build"])
        self.assertTrue((out / "src" / "pages" / "reference" / "api.astro").is_file())
        self.assertIn("lang=\"en\"", (out / "src" / "pages" / "en" / "reference" / "api.astro").read_text(encoding="utf-8"))
        copy = (out / "scripts" / "copy-scalar.mjs").read_text(encoding="utf-8")
        self.assertIn("const SPEC_SOURCE = '../contract/orders-api.json';", copy)
        self.assertNotIn("cdn.jsdelivr", copy + (out / "src" / "components" / "ApiReference.astro").read_text(encoding="utf-8"))
        cfg = json.loads((out / "sitecheck.json").read_text(encoding="utf-8"))
        for check in ("A1", "A15"):
            self.assertTrue({"/reference/api/", "/en/reference/api/"} <= set(cfg["exclude"][check]))
        self.assertEqual(cfg["js_kb_routes"]["/en/reference/api/"], scaffold.API_JS_KB)
        self.assertIn("public/scalar/", (out / ".gitignore").read_text(encoding="utf-8"))
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn('"link": "/reference/api/"', config)
        self.assertIn('"label": "API-naslag"', config)
        self.assertIn('"href":"/reference/api/"', (out / "src" / "content" / "docs" / "index.mdx").read_text(encoding="utf-8")
                      .replace(" ", ""))

    def test_theme_maps_the_design_file_variables_to_tokens(self):
        css = (ASSETS / "openapi" / "scalar.css").read_text(encoding="utf-8")
        for name, token in (("--scalar-color-1", "--ds-text"), ("--scalar-color-2", "--ds-muted"),
                            ("--scalar-background-1", "--ds-bg"), ("--scalar-background-2", "--ds-surface"),
                            ("--scalar-color-accent", "--ds-accent"), ("--scalar-font", "--sl-font"),
                            ("--scalar-font-code", "--sl-font-mono"), ("--scalar-radius", "--ds-radius-control")):
            self.assertRegex(css, rf"{name}: var\({token}\);")
        self.assertNotRegex(css, r"#[0-9a-fA-F]{3,8}\b", "the theme uses tokens, no own colours")

    def test_sidebar_group_is_made_when_the_folder_has_no_pages(self):
        groups = scaffold.api_sidebar([{"label": "Guides", "items": [{"autogenerate": {"directory": "guides"}}]},
                                       {"label": "SDKs", "items": [{"autogenerate": {"directory": "sdks"}}]}], ["en"])
        self.assertEqual([g["label"] for g in groups], ["Guides", "API reference", "SDKs"])
        self.assertEqual(groups[1]["items"], [{"label": "All endpoints", "link": "/reference/api/"}])

    def test_openapi_needs_the_developer_profile_and_a_spec_file(self):
        for extra in (["--profile", "manual", "--openapi", str(self.spec())],
                      ["--profile", "developer", "--openapi", str(self.dir / "nope.json")]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
                scaffold.main(["--lang", "en", "--out", str(self.dir / "x"), *extra])
            self.assertEqual(stop.exception.code, 2)


class StartTopicTests(unittest.TestCase):
    """Owner, run 1: after "Waar begin je?", one H2 for each main topic with a summary and a "read on" link."""

    SOURCE = ("---\ntitle: Household handleiding\n---\n\nPlan de klussen van je huishouden.\n\n## Waar begin je?\n\n"
              "- [Een klus plannen](klussen/een-klus-plannen.md)\n\n## Klussen\n\nEen klus is werk voor een kind. "
              "Je plant de klus en kijkt hem na.\n[Lees verder over klussen](klussen/index.md)\n\n"
              "## Hulp\n\nLukt iets niet? Lees [Problemen oplossen](problemen/index.md).\n")

    def test_topics_come_from_the_start_source_and_show_on_the_page(self):
        data = scaffold_plan.start_from_index(self.SOURCE)
        self.assertEqual([t["title"] for t in data["topics"]], ["Klussen"])
        self.assertEqual(data["topics"][0]["links"][0]["label"], "Lees verder over klussen")
        self.assertTrue(data["help"], "the help heading stays help, not a topic")
        page = scaffold_pages.start_page("manual", "nl", "Household handleiding", {"PRODUCT": "Household", "TODAY": "2026-12-22"},
                                         {"start": data}, "/")
        self.assertIn("## Klussen\n\nEen klus is werk voor een kind.", page)
        self.assertIn('<div class="ds-start-topics">', page)
        page_with_list = scaffold_pages.start_page("manual", "nl", "Household handleiding", {"PRODUCT": "Household", "TODAY": "2026-12-22"},
                                                   {"start": data, "topics": [{"label": "Klussen", "href": "/klussen/"}]}, "/")
        self.assertNotIn("<TopicList", page_with_list, "the topics replace the list of all topics (review C, run 1)")
        self.assertIn("[Lees verder over klussen](/klussen/", page)
        self.assertEqual(page.count("Lees verder over klussen"), 1, "the link text shows once (demo of run 1)")


class TokenTests(unittest.TestCase):
    DESIGN = {"light": {"bg": "#FDFDFF", "surface": "#F0F3F8", "sunken": "#E8EBF1", "border": "#CBCED4",
                        "border-strong": "#7B808A", "text": "#161B23", "muted": "#555B68", "accent": "#1F4FD1"},
              "dark": {"bg": "#101214", "surface": "#1A1C20", "sunken": "#212327", "border": "#3D4045",
                       "border-strong": "#767A84", "text": "#E9EBEF", "muted": "#B0B4BD", "accent": "#80A9FF"}}

    def test_the_default_accent_gives_the_palette_of_the_design_file(self):
        themes = sitetokens.palette()
        for theme, roles in self.DESIGN.items():
            for role, expected in roles.items():
                got = sitetokens.hex_to_rgb(themes[theme][role])
                want = sitetokens.hex_to_rgb(expected)
                self.assertTrue(all(abs(a - b) * 255 <= 5 for a, b in zip(got, want)),
                                f"{theme} {role}: {themes[theme][role]} is not {expected}")

    def test_each_hue_keeps_the_contrast_rules(self):
        for hue in range(0, 360, 15):
            accent = sitetokens.oklch_to_hex(0.55, 0.18, hue)
            self.assertEqual(sitetokens.check(sitetokens.palette(accent)), [], accent)
        for accent in ("#FFD400", "#111111", "#E11D48"):
            self.assertEqual(sitetokens.check(sitetokens.palette(accent)), [], accent)

    def test_the_warm_design_has_near_grey_surfaces_in_both_themes(self):
        # Run 1 of 2026-12-22: the cream and brown surfaces of the old warm design are gone (NEUTRAL)
        for hue in range(0, 360, 30):
            themes = sitetokens.palette(sitetokens.oklch_to_hex(0.55, 0.18, hue), "warm")
            self.assertEqual(sitetokens.check(themes), [])
            for theme in ("light", "dark"):
                for role in sitetokens.FLAT_ROLES:
                    chroma = sitetokens.rgb_to_oklch(sitetokens.hex_to_rgb(themes[theme][role]))[1]
                    self.assertLessEqual(chroma, sitetokens.NEUTRAL_MAX_CHROMA, (hue, theme, role))
        self.assertNotIn("#16120D", sitetokens.palette("#744ECF", "warm")["dark"].values())

    def test_check_refuses_a_brown_surface(self):
        themes = sitetokens.palette("#744ECF", "warm")
        themes["dark"]["bg"] = "#16120D"  # the dark page of the old warm design
        self.assertTrue(any("NEUTRAL" in line and "dark: bg" in line for line in sitetokens.check(themes)))

    def test_report_gives_each_pair_of_each_theme(self):
        lines = sitetokens.report(sitetokens.palette("#744ECF", "warm"))
        self.assertEqual(len(lines), 2 * len(sitetokens.RATIOS))
        self.assertTrue(all(line.endswith("pass") for line in lines))
        self.assertTrue(any(line.startswith("dark") and "text on sunken" in " ".join(line.split()) for line in lines))

    def test_contrast_formula(self):
        self.assertAlmostEqual(sitetokens.contrast("#000000", "#FFFFFF"), 21.0, places=2)
        self.assertGreaterEqual(sitetokens.contrast("#151A26", "#FCFDFF"), 16.9)

    def test_tokens_css_overrides_the_starlight_defaults(self):
        css = sitetokens.tokens_css(sitetokens.palette(), "manual")
        self.assertIn("--sl-color-accent: var(--ds-accent);", css)
        self.assertIn("--sl-font: 'Inter Variable', 'Inter Fallback';", css)
        self.assertIn("--ds-radius-card: 12px;", css)
        self.assertIn("--ds-text-body: 1.125rem;", css)
        self.assertIn("--ds-text-body: 1rem;", sitetokens.tokens_css(sitetokens.palette(), "developer"))

    def test_code_theme_comes_from_the_roles(self):
        roles = sitetokens.palette()["light"]
        theme = sitetokens.code_theme(roles, "light")
        colours = {rule["settings"]["foreground"] for rule in theme["tokenColors"]}
        self.assertTrue({roles["accent"], roles["tip"], roles["caution"], roles["fn"], roles["muted"]} <= colours)
        for colour in colours:
            self.assertGreaterEqual(sitetokens.contrast(colour, roles["surface"]), 4.5, colour)

    def test_dtcg_file_has_types_and_values(self):
        data = sitetokens.tokens_json(sitetokens.palette())
        self.assertEqual(data["color"]["light"]["accent"], {"$type": "color", "$value": "#1F4FD1"})
        self.assertEqual(data["radius"]["card"]["$value"], {"value": 12, "unit": "px"})
