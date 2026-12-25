"""Tests for doc-site/scripts/site_variant.py and the option --variant of scaffold.py and build_site.py.

Each variant of assets/variants gets each test of VariantTests: one test method for each variant and each
subject (the checks, the report, tokens.css, the Starlight scaffold, the static build).
"""
import contextlib
import io
import json
import re
import shutil
import unittest

from _scaffold_helpers import ASSETS, ScaffoldTestCase, run, sitetokens
import build_site  # noqa: E402
import site_variant  # noqa: E402
import sitecheck_css  # noqa: E402
import sitecheck_rules  # noqa: E402

NAMES = site_variant.names()
KEY = site_variant.KEY


def quiet(main, argv):
    """Run a main function and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def fonts_of(name):
    return [f for font in site_variant.load(name)["$extensions"][KEY]["fonts"].values() for f in font["files"]]


class VariantSetTests(unittest.TestCase):
    def test_there_are_six_variants_with_a_use(self):
        self.assertEqual(len(NAMES), 6, NAMES)
        code, out, _ = quiet(site_variant.main, ["--list"])
        self.assertEqual(code, 0)
        for name in NAMES:
            self.assertRegex(out, rf"(?m)^{name}: \S")

    def test_a_name_that_is_no_variant_is_refused(self):
        for bad in ("nope", "../base", "", "Folio", "folio/..", None):
            with self.assertRaises(ValueError, msg=bad):
                site_variant.load(bad)

    def test_the_command_line_checks_each_variant(self):
        code, out, _ = quiet(site_variant.main, ["--check"])
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count(": pass"), len(NAMES))
        self.assertEqual(quiet(site_variant.main, ["--report", "nope"])[0], 2)

    def test_the_variants_differ_in_accent_and_fonts(self):
        accents = {site_variant.themes(site_variant.load(n))["light"]["accent"] for n in NAMES}
        bodies = {site_variant.load(n)["font"]["body"]["$value"][0] for n in NAMES}
        self.assertEqual(len(accents), len(NAMES))
        self.assertEqual(len(bodies), len(NAMES))


class PlantedFaultTests(ScaffoldTestCase):
    """check() finds each kind of fault in a copy of a variant."""

    def plant(self, name="folio"):
        root = self.dir / "variants"
        shutil.copytree(ASSETS / "variants" / name, root / name)
        shutil.copyfile(ASSETS / "variants" / "skin.css", root / "skin.css")
        self.assertEqual(site_variant.check(name, root), [])
        return root, root / name

    def tokens(self, folder, change):
        data = json.loads((folder / "tokens.json").read_text(encoding="utf-8"))
        change(data)
        (folder / "tokens.json").write_text(json.dumps(data), encoding="utf-8")

    def test_a_low_contrast_accent(self):
        root, folder = self.plant()
        self.tokens(folder, lambda d: d["color"]["light"]["accent"].update({"$value": "#C0C0C0"}))
        self.assertTrue(any("light: accent on bg" in p for p in site_variant.check("folio", root)))

    def test_a_low_contrast_extra_role(self):
        root, folder = self.plant("meadow")
        self.tokens(folder, lambda d: d["color"]["dark"]["code-str"].update({"$value": d["color"]["dark"]["code-bg"]["$value"]}))
        self.assertTrue(any("dark: code-str on code-bg" in p for p in site_variant.check("meadow", root)))

    def test_a_warm_surface(self):
        root, folder = self.plant()
        self.tokens(folder, lambda d: d["color"]["light"]["surface"].update({"$value": "#F5EEDC"}))
        self.assertTrue(any("(COOL)" in p or "(NEUTRAL)" in p for p in site_variant.check("folio", root)))

    def test_a_missing_role_and_a_bad_colour(self):
        root, folder = self.plant()
        self.tokens(folder, lambda d: (d["color"]["dark"].pop("muted"), d["color"]["light"]["text"].update({"$value": "black"})))
        problems = site_variant.check("folio", root)
        self.assertTrue(any("dark: the role muted is missing" in p for p in problems), problems)
        self.assertTrue(any("text is not a hex colour" in p for p in problems), problems)

    def test_a_changed_font_file_and_a_font_that_is_not_listed(self):
        root, folder = self.plant()
        font = sorted((folder / "fonts").glob("*.woff2"))[0]
        font.write_bytes(font.read_bytes() + b"x")
        (folder / "fonts" / "other.woff2").write_bytes(b"x")
        problems = site_variant.check("folio", root)
        self.assertTrue(any("SHA-256 differs" in p for p in problems), problems)
        self.assertTrue(any("other.woff2 is not in tokens.json" in p for p in problems), problems)

    def test_a_layout_rule_a_curved_bar_and_another_host(self):
        root, folder = self.plant()
        with (folder / "variant.css").open("a", encoding="utf-8") as f:
            f.write(".ds-body { max-width: 40rem; }\n@media (min-width: 50rem) { .ds-card { color: red; } }\n"
                    ".ds-callout { border-left: 4px solid red; border-radius: 8px; }\n"
                    "@font-face { font-family: X; src: url(https://fonts.example.com/x.woff2); }\n")
        problems = "\n".join(site_variant.check("folio", root))
        self.assertIn("is layout, and a variant is skin only", problems)
        self.assertIn("A35", problems)
        self.assertIn("names another host", problems)
        self.assertIn("is not a font file of tokens.json", problems)


class LayoutOptionTests(ScaffoldTestCase):
    """The layout options of layout.md: the groups, the blocks of options.css, and what the scripts write."""

    def test_each_value_but_the_base_value_has_a_block(self):
        text = (site_variant.LAYOUT_ROOT / "options.css").read_text(encoding="utf-8")
        blocks = {(g, v) for g, v, _ in site_variant.OPTION.findall(text)}
        want = {(g, v) for g, values in site_variant.LAYOUT_GROUPS.items() for v in values[1:]}
        self.assertEqual(blocks, want)
        self.assertLess(text.count("\n"), 500)
        self.assertEqual(sitecheck_css.check_css(text), [])  # A35: no bar on one side of a rounded box

    def test_the_base_layout_has_no_rules_and_a_bad_name_is_refused(self):
        base = site_variant.layout(None)
        self.assertEqual(base, {g: values[0] for g, values in site_variant.LAYOUT_GROUPS.items()})
        self.assertEqual(site_variant.layout_css(base), "")
        for bad in ({"header": "mega"}, {"footer": "bar"}):
            with self.assertRaises(ValueError):
                site_variant.layout({"$extensions": {KEY: {"layout": bad}}})

    def test_the_variants_differ_in_structure(self):
        layouts = {name: site_variant.layout(site_variant.load(name)) for name in NAMES}
        for a in NAMES:
            self.assertGreaterEqual(sum(v != site_variant.LAYOUT_GROUPS[g][0] for g, v in layouts[a].items()), 3, a)
            for b in NAMES:
                if a < b:
                    differ = [g for g in layouts[a] if layouts[a][g] != layouts[b][g]]
                    self.assertGreaterEqual(len(differ), 3, f"{a} and {b} differ only in {differ}")

    def test_a_block_sets_no_width_on_the_text(self):
        for name in NAMES:  # the measure and the content width stay tokens of layout.css
            css = site_variant.layout_css(site_variant.layout(site_variant.load(name)))
            self.assertNotRegex(css, r"--ds-(measure|content-max|gutter)\s*:")

    def test_the_base_scaffold_has_no_option_file(self):
        out = self.make("manual", "en")
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertNotIn("structure.css", config)
        self.assertNotIn("Header:", config)
        self.assertFalse((out / "src" / "styles" / "structure.css").exists())
        self.assertFalse((out / "src" / "components" / "Header.astro").exists())
        self.assertNotIn("layout", json.loads((out / "src" / "site.json").read_text(encoding="utf-8")))

    def test_tabs_and_open_groups_reach_the_starlight_site(self):
        out = self.make("manual", "en", "--variant", "signal", "--samples")
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn("Header: './src/components/Header.astro'", config)
        self.assertIn('class="ds-tabs', (out / "src" / "components" / "Header.astro").read_text(encoding="utf-8"))
        self.assertIn("/* header=tabs */", (out / "src" / "styles" / "structure.css").read_text(encoding="utf-8"))
        self.assertNotIn('"collapsed": false', config)
        labels = next(n for n in NAMES if site_variant.layout(site_variant.load(n))["sidebar"] == "labels")
        out = self.make("manual", "en", "--variant", labels, "--samples", "--force")
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        self.assertIn('"collapsed": false', config)
        self.assertNotIn('"collapsed": true', config)
        self.assertNotIn("Header:", config)

    def test_the_list_under_the_title_reaches_both_profiles(self):
        name = next(n for n in NAMES if site_variant.layout(site_variant.load(n))["outline"] == "inline")
        out = self.make("manual", "en", "--variant", name, "--samples")
        site = json.loads((out / "src" / "site.json").read_text(encoding="utf-8"))
        self.assertEqual(site["layout"]["outline"], "inline")
        self.assertIn('class="ds-outline"', (out / "src" / "components" / "PageTitle.astro").read_text(encoding="utf-8"))
        self.assertIn("--ds-outline: inline", (out / "src" / "styles" / "structure.css").read_text(encoding="utf-8"))
        for variant, wanted in ((name, True), (None, False)):
            static = self.dir / f"static-{variant}"
            argv = ["--samples", "--lang", "en", "--out", str(static), "--today", "2026-12-24"]
            code, _, err = quiet(build_site.main, argv + (["--variant", variant] if variant else []))
            self.assertEqual(code, 0, err)
            pages = [p.read_text(encoding="utf-8") for p in sorted((static / "dist").rglob("index.html"))]
            listed = [html for html in pages if '<nav class="ds-outline"' in html]
            self.assertEqual(bool(listed), wanted, variant)
            for html in listed:  # the list replaces the bar and the column
                self.assertNotIn('class="ds-tocbar"', html)
                self.assertNotIn('class="ds-toc"', html)
                self.assertRegex(html, r'<nav class="ds-outline" aria-label="[^"]+"><p class="ds-outline__label" aria-hidden="true">')

    def test_tabs_reach_the_static_site(self):
        out = self.dir / "static"
        code, _, err = quiet(build_site.main, ["--samples", "--lang", "en", "--out", str(out), "--variant", "signal",
                                               "--today", "2026-12-24"])
        self.assertEqual(code, 0, err)
        page = next(p for p in sorted((out / "dist").rglob("index.html")) if 'aria-current="page"' in p.read_text(encoding="utf-8"))
        html = page.read_text(encoding="utf-8")
        self.assertRegex(html, r'<nav class="ds-tabs" aria-label="[^"]+"><a href="/[^"]*"')
        self.assertEqual(html.count("aria-current=true"), 1)
        self.assertIn("/* header=tabs */", (out / "dist" / "assets" / "site.css").read_text(encoding="utf-8"))


class VariantTests(ScaffoldTestCase):
    """One method for each variant and each subject: see the loop under the class."""

    def checks(self, name):
        self.assertEqual(site_variant.check(name), [])

    def report(self, name):
        lines = site_variant.report(name)
        self.assertGreater(len(lines), 120)
        self.assertEqual([line for line in lines if line.endswith("FAIL")], [])
        tokens = site_variant.load(name)
        for theme in ("light", "dark"):  # the skin names the roles that it puts together, so the check knows them
            self.assertIn("nav-active", tokens["$extensions"][KEY]["uses"][theme])

    def tokens_css(self, name):
        tokens = site_variant.load(name)
        roles = site_variant.themes(tokens)
        for profile in ("manual", "developer"):
            css = site_variant.tokens_css(name, profile)
            self.assertEqual(sitecheck_rules.check_tokens(css), [])
            self.assertIn(f"\t--ds-accent: {roles['dark']['accent']};", css.split(":root[data-theme='light']")[0])
            self.assertIn(f"\t--ds-accent: {roles['light']['accent']};", css.split(":root[data-theme='light']")[1])
            self.assertIn(f"--sl-font: '{tokens['font']['body']['$value'][0]}'", css)
            self.assertIn(f"--ds-radius-card: {tokens['radius']['card']['$value']['value']}px;", css)
            self.assertNotIn("Inter", css)
            self.assertEqual(site_variant.tokens_json(name, profile)["size"]["body"]["$value"]["value"],
                             sitetokens.TYPE[profile]["body"])

    def scaffold(self, name):
        out = self.make("manual", "en", "--variant", name, "--design", "warm")
        styles = out / "src" / "styles"
        for font in fonts_of(name):
            self.assertTrue((styles / "variant" / "fonts" / font).is_file(), font)
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        order = [config.index(f"'./src/styles/{f}'") for f in
                 ("sections.css", "warm.css", "variant/skin.css", "variant/variant.css", "layout.css", "site.css")]
        self.assertEqual(order, sorted(order))  # the skin is after the base and the design, before the layout and the site fixes
        structure = site_variant.layout_css(site_variant.layout(site_variant.load(name)))
        self.assertEqual((styles / "structure.css").read_text(encoding="utf-8"), structure)
        self.assertLess(config.index("'./src/styles/layout.css'"), config.index("'./src/styles/structure.css'"))
        self.assertLess(config.index("'./src/styles/structure.css'"), config.index("'./src/styles/site.css'"))
        self.assertNotIn("@@", config)
        self.assertNotIn("@fontsource", config + (out / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((out / "src" / "site.json").read_text(encoding="utf-8"))["variant"], name)
        roles = site_variant.themes(site_variant.load(name))
        site_tokens = json.loads((out / "tokens.json").read_text(encoding="utf-8"))
        self.assertEqual(site_tokens["color"]["light"]["accent"]["$value"], roles["light"]["accent"])
        for kind in ("light", "dark"):
            theme = json.loads((styles / f"code-{kind}.json").read_text(encoding="utf-8"))
            self.assertEqual(theme["colors"]["editor.background"], roles[kind]["code-bg"])
        # the code block of Starlight gets the code roles, also a dark ground in the light theme
        skin = (styles / "variant" / "skin.css").read_text(encoding="utf-8")
        for hook in ("--ec-codeBg: var(--ds-code-bg,", "--ec-frm-edBg: var(--ds-code-bg,", "--ec-codeFg: var(--ds-code-text,"):
            self.assertIn(hook, skin)
        ec = (out / "ec.config.mjs").read_text(encoding="utf-8")
        self.assertRegex(ec, r"if \(site\.variant\) theme\.bg = theme\.colors\['editor\.background'\] = grounds\[theme\.type\]")
        self.assertEqual((styles / "tokens.css").read_text(encoding="utf-8"), site_variant.tokens_css(name, "manual", "warm"))
        self.assertIn(roles["light"]["brand"], (out / "public" / "favicon.svg").read_text(encoding="utf-8"))
        self.assertEqual(run("--verify-fonts", str(out))[0], 0)
        font = styles / "variant" / "fonts" / fonts_of(name)[0]
        font.write_bytes(b"changed")
        code, stdout, _ = run("--verify-fonts", str(out))
        self.assertEqual(code, 1)
        self.assertIn("SHA-256 differs", stdout)

    def static_build(self, name):
        out = self.dir / "static"
        code, _, err = quiet(build_site.main, ["--samples", "--lang", "en", "--out", str(out), "--variant", name,
                                               "--today", "2026-12-24"])
        self.assertEqual(code, 0, err)
        css = (out / "dist" / "assets" / "site.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"url\(['\"]?fonts/")
        for font in fonts_of(name):
            self.assertIn(f"/assets/fonts/{font}", css)
            self.assertTrue((out / "dist" / "assets" / "fonts" / font).is_file(), font)
        self.assertNotIn("Inter Variable", css)
        self.assertEqual(sitecheck_css.check_css(css), [])  # A35 on the whole stylesheet of the site
        roles = site_variant.themes(site_variant.load(name))
        self.assertIn(f"--ds-accent: {roles['light']['accent']};", (out / "dist" / "assets" / "tokens.css").read_text(encoding="utf-8"))
        self.assertIn(f"--ds-link: {roles['light']['link']};", css)  # the light roles for a browser without JavaScript
        self.assertEqual(json.loads((out / "tokens.json").read_text(encoding="utf-8"))["$extensions"][KEY]["name"], name)


for _name in NAMES:
    for _subject in ("checks", "report", "tokens_css", "scaffold", "static_build"):
        setattr(VariantTests, f"test_{_name}_{_subject}",
                lambda self, n=_name, s=_subject: getattr(VariantTests, s)(self, n))


class BaseDesignTests(ScaffoldTestCase):
    """Without --variant a site keeps the base design."""

    def test_the_scaffold_writes_nothing_of_a_variant(self):
        out = self.make("manual", "nl")
        self.assertFalse((out / "src" / "styles" / "variant").exists())
        self.assertNotIn("variant", (out / "astro.config.mjs").read_text(encoding="utf-8"))
        self.assertNotIn("variant", json.loads((out / "src" / "site.json").read_text(encoding="utf-8")))
        themes = sitetokens.palette(sitetokens.DEFAULT_ACCENT, "calm")
        self.assertEqual((out / "src" / "styles" / "tokens.css").read_text(encoding="utf-8"),
                         sitetokens.tokens_css(themes, "manual", "inter", "calm"))
        self.assertIn("@fontsource-variable/inter", (out / "package.json").read_text(encoding="utf-8"))

    def test_a_variant_with_a_font_or_an_unknown_variant_is_bad_usage(self):
        code, _, err = run("--profile", "manual", "--lang", "nl", "--out", str(self.dir / "x"), "--variant", NAMES[0],
                           "--font", "inter")
        self.assertEqual(code, 2)
        self.assertIn("--font does not apply with --variant", err)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run("--profile", "manual", "--lang", "nl", "--out", str(self.dir / "y"), "--variant", "nope")

    def test_the_static_build_has_no_skin(self):
        out = self.dir / "static"
        code, _, err = quiet(build_site.main, ["--samples", "--lang", "en", "--out", str(out), "--today", "2026-12-24"])
        self.assertEqual(code, 0, err)
        self.assertNotIn("--ds-nav-active-bg", (out / "dist" / "assets" / "site.css").read_text(encoding="utf-8"))
        self.assertFalse(re.search(r"design variant", (out / "dist" / "assets" / "tokens.css").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
