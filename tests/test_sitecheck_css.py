"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitecheck_css.py (check A35).

Run: python3 -m unittest tests.test_sitecheck_css. A border of more than 1 px on one side of a rounded box is an
error (the owner: no "half bananas"). A full border, a straight marker with radius 0, and a transparent side pass.
The CSS assets of the scaffold and the CSS of the static profile pass.
"""
import pathlib
import sys
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "plugins/dev-docs/skills/doc-site/scripts"
sys.path.insert(0, str(SCRIPTS))
import sitecheck_css  # noqa: E402
import site_theme  # noqa: E402


def rules(css):
    return [f[2] for f in sitecheck_css.check_css(css)]


class CurvedBar(unittest.TestCase):
    def test_one_side_border_on_a_rounded_box_fails(self):
        self.assertEqual(rules(".aside{border-inline-start:4px solid red;border-radius:8px}"), ["A35"])
        self.assertEqual(rules(".a{border-left-width:0.25rem;border-radius:var(--r, 6px)}"), ["A35"])
        self.assertEqual(rules(".a{border-inline-start:4px solid;border-radius:var(--ds-radius-block)}"), ["A35"])

    def test_an_unlayered_full_border_wins_over_a_layered_bar(self):
        css = ".aside{border:1px solid red;border-radius:8px}\n@layer starlight{.aside{border-inline-start:4px solid red}}"
        self.assertEqual(rules(css), [])

    def test_a_comma_inside_is_does_not_split_the_selector(self):
        self.assertEqual(rules(":is(*, #x) .a{border-radius:4px}\n:is(*, #x) .b{border-left:2px solid}"), [])

    def test_the_radius_of_another_rule_or_the_block_counts(self):
        self.assertEqual(rules(".card{border-radius:12px}\n.card--tasks{border-top:4px solid blue}"), ["A35"])
        self.assertEqual(rules(".x{border-radius:4px}\n.x{border-bottom:2px solid}"), ["A35"])

    def test_full_border_straight_marker_and_transparent_side_pass(self):
        self.assertEqual(rules(".a{border:1px solid red;border-radius:8px}"), [])
        self.assertEqual(rules(".a{border-inline-start:4px solid red;border-radius:0}"), [])
        self.assertEqual(rules(".a{border-left:1px solid red;border-radius:8px}"), [])
        self.assertEqual(rules(".a{border-left:2px solid transparent;border-radius:8px}"), [])
        self.assertEqual(rules("/* .a{border-left:4px solid;border-radius:8px} */ .b{color:red}"), [])

    def test_the_scaffold_css_and_the_static_theme_pass(self):
        assets = SCRIPTS.parent / "assets"
        for css in sorted(assets.rglob("*.css")):
            with self.subTest(css=css.name):
                self.assertEqual(sitecheck_css.check_css(css.read_text(encoding="utf-8")), [])
        theme = "\n".join(v for v in vars(site_theme).values() if isinstance(v, str) and "{" in v)
        self.assertEqual(sitecheck_css.check_css(theme), [])


if __name__ == "__main__":
    unittest.main()
