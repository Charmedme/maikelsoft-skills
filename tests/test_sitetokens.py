"""Tests for doc-site/scripts/sitetokens.py: the cool neutrals (R3-06, R3-09) and the scales of run 3."""
import pathlib
import sys
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import sitetokens  # noqa: E402


class CoolNeutralTests(unittest.TestCase):
    def test_each_accent_and_design_gives_cool_neutrals(self):
        for design in ("calm", "warm"):
            for hue in range(0, 360, 15):
                themes = sitetokens.palette(sitetokens.oklch_to_hex(0.55, 0.18, hue), design)
                self.assertEqual(sitetokens.check(themes), [], (design, hue))

    def test_a_warm_accent_does_not_tint_the_neutrals(self):
        orange = sitetokens.palette("#D9730D", "warm")
        violet = sitetokens.palette("#744ECF", "warm")
        for theme in ("light", "dark"):
            for role in sitetokens.NEUTRALS:
                self.assertEqual(orange[theme][role], violet[theme][role], (theme, role))

    def test_check_refuses_a_warm_or_tinted_neutral(self):
        themes = sitetokens.palette("#744ECF", "warm")
        themes["dark"]["surface"] = "#201B13"  # the dark surface of the old warm design
        themes["light"]["bg"] = "#FFFCF8"  # the old cream page
        problems = sitetokens.check(themes)
        self.assertTrue(any("dark: surface" in p and "COOL" in p for p in problems), problems)
        self.assertTrue(any("light: bg" in p and "COOL" in p for p in problems), problems)

    def test_the_report_names_the_warmest_neutral_hue(self):
        line = sitetokens.warmest_hue(sitetokens.palette("#744ECF", "warm"))
        self.assertTrue(line.startswith("warmest neutral hue:"), line)

    def test_dark_layers_step_up_and_lines_show(self):
        dark = sitetokens.palette("#744ECF", "warm")["dark"]
        lum = [sitetokens.rgb_to_oklch(sitetokens.hex_to_rgb(dark[r]))[0] for r in ("bg", "surface", "sunken")]
        self.assertTrue(lum[0] < lum[1] < lum[2], lum)
        self.assertGreaterEqual(sitetokens.contrast(dark["border"], dark["bg"]), 1.5)


class ScaleTests(unittest.TestCase):
    def test_the_type_scale_has_a_ratio_near_1_2(self):
        size = sitetokens.TYPE["manual"]
        steps = [size[k] for k in ("small", "body", "h3", "h2", "h1-mobile", "h1", "display")]
        for low, high in zip(steps, steps[1:]):
            self.assertTrue(1.125 <= high / low <= 1.25, (low, high))

    def test_tokens_css_has_the_space_scale_and_three_weights(self):
        css = sitetokens.tokens_css(sitetokens.palette(), "manual")
        self.assertIn("--ds-space-4: 1rem;", css)
        self.assertIn("--sl-line-height: var(--ds-leading-body);", css)
        self.assertEqual(len(sitetokens.WEIGHTS), 3)

if __name__ == "__main__":
    unittest.main()
