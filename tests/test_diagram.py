"""Tests for plugins/dev-docs/skills/doc-manual/scripts/diagram.py. Run: python3 -m unittest discover -s tests

A good spec of each kind (flow, lanes, board, git) gives an SVG with role=img,
a title, a description, a background rect, hex colours, and text of 14 px or
more in the narrow layout. Each DG rule has a case that fails. The check mode
reads hand-written SVG files too, so the template of image-rules.md is tested.
"""
import contextlib
import copy
import io
import json
import pathlib
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "skills" / "doc-manual" / "scripts"))
import diagram  # noqa: E402
import diagram_draw  # noqa: E402
import diagram_layouts  # noqa: E402

FLOW = {"kind": "flow", "lang": "nl", "title": "Een beloning in vier stappen", "description": "Vier stappen van een beloning.",
        "steps": [{"id": "a", "label": "1", "actor": "Ouder", "text": "zet een beloning in de lijst"},
                  {"id": "b", "label": "2", "actor": "Kind", "text": "wisselt de beloning in", "accent": True},
                  {"id": "c", "label": "3", "actor": "Kind", "text": "wacht op de ouder", "next": ["d", "e"]},
                  {"id": "d", "label": "4a", "actor": "Ouder", "text": "geeft de beloning", "next": []},
                  {"id": "e", "label": "4b", "actor": "Ouder", "text": "annuleert", "next": []}],
        "back": [{"from": "e", "to": "c"}],
        "legend": [{"sign": s, "meaning": f"Betekenis van {s}."} for s in ("number", "arrow", "branch", "back", "accent")]}
LANES = {"kind": "lanes", "lang": "en", "title": "Who does what", "description": "Two roles and three steps.",
         "lanes": [{"id": "p", "label": "Parent"}, {"id": "c", "label": "Child"}],
         "steps": [{"id": "a", "label": "1", "lane": "p", "text": "makes a chore"},
                   {"id": "b", "label": "2", "lane": "c", "text": "finishes the chore", "accent": True},
                   {"id": "d", "label": "3", "lane": "p", "text": "approves the chore"}],
        "legend": [{"sign": s, "meaning": f"Meaning of {s}."} for s in ("number", "arrow", "lane", "accent")]}
BOARD = {"kind": "board", "lang": "nl", "title": "Eén bord met vier kolommen", "description": "Een bord met vier kolommen in twee delen.",
         "groups": [{"id": "b", "label": "Backlog"}, {"id": "o", "label": "Ontwikkeling"}],
         "columns": [{"label": "Nieuw", "group": "b", "cards": ["Inlogscherm"]}, {"label": "Klaar voor werk", "group": "b"},
                     {"label": "Bezig", "group": "o", "cards": ["Zoeken"]}, {"label": "Klaar", "group": "o"}],
         "card": [{"part": "Titel", "example": "Zoeken"}, {"part": "Persoon", "example": "Sanne"}],
         "accent": {"column": 2, "card": 0},
         "legend": [{"sign": s, "meaning": f"Betekenis van {s}."} for s in ("card", "bracket", "accent")]}
GIT = {"kind": "git", "lang": "en", "title": "A hotfix on main", "description": "A hotfix branch and its merge.",
       "branches": [{"id": "main", "label": "main"}, {"id": "fix", "label": "hotfix/login", "from": "main"}],
       "commits": [{"id": "a", "branch": "main", "label": "A"}, {"id": "f", "branch": "fix", "label": "fix"},
                   {"id": "m", "branch": "main", "label": "merge", "merge": "fix"}],
       "tags": [{"commit": "m", "label": "v1.2.1"}], "accent": "f",
       "legend": [{"sign": s, "meaning": f"Meaning of {s}."} for s in ("commit", "fork", "merge", "tag", "accent")]}
SPECS = {"flow": FLOW, "lanes": LANES, "board": BOARD, "git": GIT}
PAL = diagram.DEFAULTS


def rules_of(errors):
    return {rule for rule, _ in errors}


def render(spec, narrow=True, theme="light"):
    return diagram.render(spec, narrow, 340 if narrow else 680, PAL, theme)


class OwnerDiagramRules(unittest.TestCase):
    """The diagram rules of the owner (trial manual, 2026-12-24): a legend with only the signs that the drawing uses,
    no CLI flag as a label, a branch that starts at a commit dot, no line on the line of another lane, and text of
    12 px or more after a shrink to 86 %."""

    def test_legend_entry_without_a_sign_fails(self):
        spec = dict(GIT, legend=GIT["legend"] + [{"sign": "tag", "meaning": "x"}][:0])
        spec["tags"] = []
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "g.json"
            path.write_text(json.dumps(spec), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(diagram.main([str(path), "--out", tmp]), 1)
            self.assertIn("the legend names 'tag'", out.getvalue())
        text, _ = render(GIT)
        extra = text.replace("</svg>", '<g data-legend="fork"><text x="1" y="1">x</text></g></svg>').replace('data-sign="fork"', "")
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.svg"
            path.write_text(extra, encoding="utf-8")
            self.assertTrue(any("the drawing has no such sign" in m for _, m in diagram.check_svg(path, 680)))

    def test_no_cli_flag_as_a_label(self):
        spec = json.loads(json.dumps(GIT))
        spec["commits"][1]["label"] = "push --force"
        self.assertIn("DG-TEXT", rules_of(diagram.validate(spec)))
        spec["commits"][1]["label"] = "e-mail fix"
        self.assertNotIn("DG-TEXT", rules_of(diagram.validate(spec)))

    def test_a_branch_starts_at_a_commit_dot(self):
        spec = json.loads(json.dumps(GIT))
        spec["commits"] = [spec["commits"][1], spec["commits"][0], spec["commits"][2]]  # the fix before any main commit
        self.assertTrue(any("starts at a commit dot" in m for _, m in diagram.validate(spec)))

    def test_a_line_on_the_line_of_another_lane(self):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 300 100" width="300"><title>T</title>'
               '<desc>D</desc><rect width="300" height="100" fill="#FFFFFF"/>'
               '<path d="M10 40 H200" stroke="#111111" fill="none"/><path d="M100 40 H280" stroke="#2255DD" fill="none"/></svg>')
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.svg"
            path.write_text(svg, encoding="utf-8")
            self.assertIn("DG-LINE", rules_of(diagram.check_svg(path, 300)))
            path.write_text(svg.replace("M100 40 H280", "M100 60 H280"), encoding="utf-8")
            self.assertNotIn("DG-LINE", rules_of(diagram.check_svg(path, 300)))

    def test_text_at_86_percent_and_a_scroll_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.svg"
            path.write_text(TEMPLATE.replace("font-size: 14px", "font-size: 13px"), encoding="utf-8")
            msg = [m for r, m in diagram.check_svg(path, diagram.COLUMN_390) if r == "DG-TEXT"]
            self.assertTrue(msg and "under 12 px" in msg[0] and "scrolls sideways" in msg[0], msg)


class GoodSpecs(unittest.TestCase):
    def test_each_kind_renders_in_both_layouts_and_passes_the_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            for kind, spec in SPECS.items():
                self.assertEqual(diagram.validate(spec), [], kind)
                for narrow in (True, False):
                    text, errors = render(spec, narrow)
                    self.assertEqual(errors, [], kind)
                    path = pathlib.Path(tmp) / f"{kind}-{narrow}.svg"
                    path.write_text(text, encoding="utf-8")
                    column = diagram.COLUMN_390 if narrow else 680
                    self.assertEqual(diagram.check_svg(path, column), [], f"{kind} narrow={narrow}")

    def test_svg_has_role_title_description_and_background(self):
        text, _ = render(FLOW)
        self.assertIn('role="img"', text)
        self.assertIn('<title id="dg-t">Een beloning in vier stappen</title>', text)
        self.assertIn('<desc id="dg-d">Vier stappen van een beloning.</desc>', text)
        self.assertIn('data-role="background"', text)
        self.assertNotIn("var(", text)

    def test_colours_are_hex_values_from_the_palette(self):
        light, _ = render(FLOW, theme="light")
        dark, _ = render(FLOW, theme="dark")
        self.assertIn(f'fill="{PAL["light"]["bg"]}"', light)
        self.assertIn(f'fill="{PAL["dark"]["bg"]}"', dark)
        self.assertNotIn("prefers-color-scheme", light)

    def test_auto_theme_follows_the_system_with_hex_dark_values(self):
        text, _ = render(FLOW, theme="auto")
        self.assertIn("@media (prefers-color-scheme: dark)", text)
        self.assertIn(f'.f-bg{{fill:{PAL["dark"]["bg"]}}}', text)

    def test_legend_names_each_sign_including_the_accent(self):
        text, _ = render(FLOW)
        drawn = set(re.findall(r'data-sign="([\w-]+)"', text))
        legend = set(re.findall(r'data-legend="([\w-]+)"', text))
        self.assertIn("accent", drawn)
        self.assertEqual(drawn, legend)

    def test_wide_layout_is_720_px_or_less(self):
        for spec in SPECS.values():
            text, _ = render(spec, narrow=False)
            self.assertLessEqual(int(re.search(r'width="(\d+)"', text).group(1)), diagram.MAX_WIDTH)


class SpecRules(unittest.TestCase):
    def changed(self, spec, **kw):
        out = copy.deepcopy(spec)
        out.update(kw)
        return out

    def test_unknown_kind(self):
        self.assertEqual(rules_of(diagram.validate({"kind": "pie"})), {"DG-SPEC"})

    def test_board_title_without_one_board(self):
        self.assertIn("DG-TITLE", rules_of(diagram.validate(self.changed(BOARD, title="Het bord"))))

    def test_english_board_title_passes(self):
        self.assertEqual(diagram.validate(self.changed(BOARD, title="One board with four columns")), [])

    def test_missing_description(self):
        self.assertIn("DG-TITLE", rules_of(diagram.validate(self.changed(FLOW, description=""))))

    def test_group_without_label(self):
        spec = self.changed(BOARD, groups=[{"id": "b", "label": ""}, {"id": "o", "label": "Ontwikkeling"}])
        self.assertIn("DG-GROUP", rules_of(diagram.validate(spec)))

    def test_column_without_group(self):
        spec = copy.deepcopy(BOARD)
        spec["columns"][0]["group"] = "x"
        self.assertIn("DG-GROUP", rules_of(diagram.validate(spec)))

    def test_group_columns_not_next_to_each_other(self):
        spec = copy.deepcopy(BOARD)
        spec["columns"][3]["group"] = "b"
        self.assertIn("DG-GROUP", rules_of(diagram.validate(spec)))

    def test_card_part_without_label(self):
        spec = self.changed(BOARD, card=[{"part": "", "example": "Zoeken"}])
        self.assertIn("DG-LEGEND", rules_of(diagram.validate(spec)))

    def test_sign_without_legend_entry(self):
        for spec in SPECS.values():
            for sign in ("accent", spec["legend"][0]["sign"]):
                cut = self.changed(spec, legend=[e for e in spec["legend"] if e["sign"] != sign])
                text, errors = render(cut)
                self.assertIsNone(text)
                self.assertEqual(rules_of(errors), {"DG-LEGEND"}, (spec["kind"], sign))

    def test_legend_sign_of_another_kind(self):
        spec = self.changed(FLOW, legend=FLOW["legend"] + [{"sign": "tag", "meaning": "Een tag."}])
        self.assertIn("DG-LEGEND", rules_of(diagram.validate(spec)))

    def test_two_accent_elements(self):
        spec = copy.deepcopy(FLOW)
        spec["steps"][0]["accent"] = True
        self.assertIn("DG-ACCENT", rules_of(diagram.validate(spec)))

    def test_accent_card_that_does_not_exist(self):
        self.assertIn("DG-ACCENT", rules_of(diagram.validate(self.changed(BOARD, accent={"column": 1, "card": 0}))))

    def test_next_must_be_a_later_step(self):
        spec = copy.deepcopy(FLOW)
        spec["steps"][2]["next"] = ["a"]
        self.assertIn("DG-SPEC", rules_of(diagram.validate(spec)))

    def test_arrow_through_a_step(self):
        spec = copy.deepcopy(FLOW)
        spec["steps"][2]["next"] = ["d", "e"]
        spec["steps"][3]["next"] = ["e"]
        spec["steps"][1]["next"] = ["c", "e"]
        text, errors = render(spec)
        self.assertIsNone(text)
        self.assertIn("DG-SPEC", rules_of(errors))

    def test_merge_of_a_branch_with_no_commit(self):
        spec = copy.deepcopy(GIT)
        spec["commits"][2]["merge"] = "main2"
        self.assertIn("DG-SPEC", rules_of(diagram.validate(spec)))


class TextAndWidth(unittest.TestCase):
    def test_width_estimate_is_characters_x_055_x_size_with_10_percent(self):
        self.assertAlmostEqual(diagram_draw.width_of("abcdefghij"), 10 * 0.55 * 14 * 1.1)

    def test_word_wider_than_its_box_fails(self):
        spec = copy.deepcopy(FLOW)
        spec["steps"][0]["text"] = "Kinderbijslagaanvraagformulierenstapel"
        text, errors = render(spec)
        self.assertIsNone(text)
        self.assertEqual(rules_of(errors), {"DG-TEXT"})

    def test_too_many_steps_for_the_wide_layout(self):
        spec = copy.deepcopy(LANES)
        spec["steps"] = [{"id": f"s{i}", "label": str(i), "lane": "p", "text": "a step"} for i in range(9)]
        text, errors = render(spec, narrow=False)
        self.assertIsNone(text)
        self.assertEqual(rules_of(errors), {"DG-WIDTH"})

    def test_main_refuses_widths_over_the_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = pathlib.Path(tmp) / "flow.json"
            spec.write_text(json.dumps(FLOW), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(diagram.main([str(spec), "--narrow-width", "390"]), 1)
            self.assertIn("DG-WIDTH", out.getvalue())


TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-labelledby="t">
  <title id="t">Eén bord</title>
  <style>:root { --text: #151A26; } text { font-size: 14px; fill: var(--text); }</style>
  <text x="16" y="28">Eén bord</text>
</svg>"""


class CheckMode(unittest.TestCase):
    def check(self, svg, column=diagram.COLUMN_390):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.svg"
            path.write_text(svg, encoding="utf-8")
            return rules_of(diagram.check_svg(path, column))

    def test_old_template_fails_background_var_desc_and_text_at_390(self):
        self.assertEqual(self.check(TEMPLATE), {"DG-SVG", "DG-BG", "DG-VAR"})  # 14 px at 86 % is 12 px: it scrolls
        self.assertIn("DG-TEXT", self.check(TEMPLATE.replace("font-size: 14px", "font-size: 13px")))

    def test_wide_svg_passes_text_in_a_wide_column(self):
        self.assertNotIn("DG-TEXT", self.check(TEMPLATE, column=720))

    def test_too_wide(self):
        self.assertIn("DG-WIDTH", self.check(TEMPLATE.replace("0 0 720 300", "0 0 900 300"), column=900))

    def test_sign_without_legend(self):
        text, _ = render(FLOW)
        self.assertIn("DG-LEGEND", self.check(re.sub(r'<g data-legend="accent">', "<g>", text)))

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = pathlib.Path(tmp) / "bad.svg"
            bad.write_text(TEMPLATE, encoding="utf-8")
            good = pathlib.Path(tmp) / "good.svg"
            good.write_text(render(FLOW)[0], encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(diagram.main(["--check", str(good)]), 0)
                self.assertEqual(diagram.main(["--check", str(bad)]), 1)
                self.assertEqual(diagram.main(["--check", str(pathlib.Path(tmp) / "none.svg")]), 2)
                self.assertEqual(diagram.main([]), 2)


class Tokens(unittest.TestCase):
    def test_tokens_json(self):
        data = {"color": {"light": {"bg": {"$type": "color", "$value": "#FDFDFF"}, "accent": {"$type": "color", "$value": "#744ECF"}},
                          "dark": {"accent": {"$type": "color", "$value": "#AD9AF8"}}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "tokens.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            pal, notes = diagram.load_tokens(path)
        self.assertEqual(pal["light"]["accent"], "#744ECF")
        self.assertEqual(pal["dark"]["accent"], "#AD9AF8")
        self.assertEqual(pal["dark"]["bg"], diagram.DEFAULTS["dark"]["bg"])
        self.assertTrue(any("dark bg" in n for n in notes))

    def test_tokens_css_with_dark_root_and_light_theme_block(self):
        css = (":root {\n --ds-bg: #100F16; --ds-accent: #AD9AF8;\n --sl-color-accent: var(--ds-accent);\n}\n"
               ":root[data-theme='light'] {\n --ds-bg: #FDFDFF; --ds-accent: #744ECF;\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "tokens.css"
            path.write_text(css, encoding="utf-8")
            pal, _ = diagram.load_tokens(path)
        self.assertEqual((pal["light"]["bg"], pal["light"]["accent"]), ("#FDFDFF", "#744ECF"))
        self.assertEqual((pal["dark"]["bg"], pal["dark"]["accent"]), ("#100F16", "#AD9AF8"))

    def test_default_palette_passes_the_contrast_check(self):
        self.assertEqual(diagram.check_palette(PAL), [])

    def test_low_contrast_token_fails(self):
        pal = copy.deepcopy(PAL)
        pal["light"]["text"] = "#DDDDDD"
        self.assertIn("DG-COLOR", rules_of(diagram.check_palette(pal)))


class VisibleSigns(unittest.TestCase):
    """Demo 2 (S14): the number circle shows on a warm box fill, and the legend icon of a branch has the split dot."""

    def test_number_circle_has_an_accent_outline(self):
        for narrow in (True, False):
            text, _ = render(FLOW, narrow)
            circles = re.findall(r'<circle[^>]*data-sign="number"[^>]*/>', text)
            self.assertTrue(circles)
            self.assertTrue(all('stroke="%s"' % PAL["light"]["accent"] in c for c in circles))

    def test_branch_legend_icon_has_the_dot_of_the_drawing(self):
        for narrow in (True, False):
            text, _ = render(FLOW, narrow)
            legend = re.search(r'<g data-legend="branch">(.*?)</g>', text, re.S).group(1)
            self.assertIn("<circle", legend)


class OptionalAccent(unittest.TestCase):
    def test_d11_a_step_is_optional_or_accent_not_both(self):
        spec = {"kind": "flow", "lang": "nl", "title": "Twee stappen", "description": "Twee stappen.",
                "steps": [{"id": "a", "text": "begin"}, {"id": "b", "text": "eind", "optional": True, "accent": True}],
                "legend": [{"sign": s, "meaning": "x."} for s in ("arrow", "optional", "accent")]}
        self.assertIn("DG-SPEC", {r for r, _ in diagram.validate(spec)})
        spec["steps"][1].pop("optional")
        self.assertNotIn("DG-SPEC", {r for r, _ in diagram.validate(spec)})


KLUS_LANES = {  # demo 4, D18: the process of a chore as lanes, 2 roles, a branch in one lane, and a step back
    "kind": "lanes", "lang": "nl", "title": "Een klus van plannen tot punten", "description": "De ouder plant, het kind doet, de ouder keurt.",
    "lanes": [{"id": "o", "label": "Ouder"}, {"id": "k", "label": "Kind"}],
    "steps": [{"id": "plannen", "label": "1", "lane": "o", "text": "plant de klus"},
              {"id": "doen", "label": "2", "lane": "k", "text": "doet de klus en meldt hem klaar"},
              {"id": "nakijken", "label": "3", "lane": "o", "text": "kijkt de klus na", "accent": True, "next": ["goed", "opnieuw"]},
              {"id": "goed", "label": "4a", "lane": "o", "text": "keurt goed: punten erbij", "next": []},
              {"id": "opnieuw", "label": "4b", "lane": "o", "text": "vraagt om het opnieuw te doen", "next": []}],
    "back": [{"from": "opnieuw", "to": "doen"}],
    "legend": [{"sign": s, "meaning": f"Betekenis van het teken {s} in deze tekening."} for s in ("number", "arrow", "branch", "back", "lane", "accent")]}
THREE_LANES = {
    "kind": "lanes", "lang": "en", "title": "A chore with three roles", "description": "The parent plans, the child does, the app counts.",
    "lanes": [{"id": "p", "label": "Parent"}, {"id": "c", "label": "Child"}, {"id": "a", "label": "App"}],
    "steps": [{"id": "plan", "label": "1", "lane": "p", "text": "plans the chore"},
              {"id": "do", "label": "2", "lane": "c", "text": "does the chore and marks it done"},
              {"id": "check", "label": "3", "lane": "p", "text": "checks the chore", "accent": True, "next": ["ok", "again"]},
              {"id": "ok", "label": "4a", "lane": "a", "text": "adds the points", "next": []},
              {"id": "again", "label": "4b", "lane": "c", "text": "does the chore again", "next": []}],
    "back": [{"from": "again", "to": "do"}],
    "legend": [{"sign": s, "meaning": f"Meaning of {s}."} for s in ("number", "arrow", "branch", "back", "lane", "accent")]}
STEP_SPECS = {"flow": FLOW, "lanes": LANES, "klus": KLUS_LANES, "three": THREE_LANES}


def boxes(text):
    """The step boxes (rx 8) as (x, y, w, h)."""
    return [tuple(float(v) for v in m) for m in
            re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="8"', text)]


def segments(d):
    """The straight parts of a path of M, H, and V commands."""
    out, x, y = [], 0.0, 0.0
    for cmd, a, b in re.findall(r"([MHV])\s*([-\d.]+)(?:\s+([-\d.]+))?", d):
        nx, ny = (float(a), float(b)) if cmd == "M" else ((float(a), y) if cmd == "H" else (x, float(a)))
        if cmd != "M":
            out.append((x, y, nx, ny))
        x, y = nx, ny
    return out


class LanesWithBranch(unittest.TestCase):
    """Demo 4, D18: a lanes diagram with 2 or 3 roles and one branch fits the wide and the narrow variant."""

    def test_d18_two_and_three_roles_with_a_branch_pass_both_variants_and_the_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, spec in (("klus", KLUS_LANES), ("three", THREE_LANES)):
                self.assertEqual(diagram.validate(spec), [], name)
                for narrow, width, column in ((False, 680, 680), (True, 340, diagram.COLUMN_390)):
                    text, errors = diagram.render(spec, narrow, width, PAL, "auto")
                    self.assertEqual(errors, [], (name, narrow))
                    path = pathlib.Path(tmp) / f"{name}-{narrow}.svg"
                    path.write_text(text, encoding="utf-8")
                    self.assertEqual(diagram.check_svg(path, column), [], (name, narrow))
                    self.assertTrue(all(w >= diagram_layouts.MIN_BOX for _, _, w, _ in boxes(text)), (name, narrow))

    def test_d18_a_branch_in_one_lane_takes_a_second_row_not_a_new_step_in_the_row(self):
        rank, slot, rows = diagram_layouts._place(KLUS_LANES)
        self.assertEqual(rank["goed"], rank["opnieuw"])
        self.assertNotEqual(slot["goed"], slot["opnieuw"])
        self.assertEqual(rows, [2, 1])

    def test_too_many_steps_in_a_row_names_the_number_that_fits(self):
        spec = copy.deepcopy(LANES)
        spec["steps"] = [{"id": f"s{i}", "label": str(i), "lane": "pc"[i % 2], "text": "a step"} for i in range(6)]
        text, errors = render(spec, narrow=False)
        self.assertIsNone(text)
        self.assertRegex(errors[0][1], r"6 steps in a row, \d fit")

    def test_no_arrow_runs_through_a_box(self):
        for name, spec in STEP_SPECS.items():
            for narrow in (False, True):
                text, _ = render(spec, narrow)
                rects = boxes(text)
                for d in re.findall(r'<path d="([^"]+)"[^>]*marker-end', text):
                    for x1, y1, x2, y2 in segments(d):
                        for bx, by, bw, bh in rects:
                            inside_x = max(x1, x2) > bx + 3 and min(x1, x2) < bx + bw - 3
                            inside_y = max(y1, y2) > by + 3 and min(y1, y2) < by + bh - 3
                            self.assertFalse(inside_x and inside_y, (name, narrow, d))


class NarrowFullWidth(unittest.TestCase):
    """Review C, P5: the narrow variant uses the full width, with one row for each step."""

    def test_one_row_for_each_step_and_each_box_the_full_width(self):
        for name, spec in STEP_SPECS.items():
            text, _ = render(spec)
            rects = boxes(text)
            self.assertEqual(len(rects), len(spec["steps"]), name)
            self.assertEqual(len({x for x, _, _, _ in rects}), 1, name)
            self.assertEqual(len({y for _, y, _, _ in rects}), len(rects), name)
            self.assertTrue(all(w >= 0.7 * 340 for _, _, w, _ in rects), (name, rects))

    def test_the_text_of_a_step_takes_two_rows_at_most(self):
        text, _ = render(KLUS_LANES)
        width = boxes(text)[0][2]
        for step in KLUS_LANES["steps"]:
            shown = dict(step, actor="Ouder")
            self.assertLessEqual(len(diagram_layouts._box_rows(shown, width)[1]), 2, step["id"])

    def test_narrow_lanes_show_the_role_in_each_box_and_draw_no_bands(self):
        text, _ = render(KLUS_LANES)
        roles = re.findall(r'font-weight="600"[^>]*>(Ouder|Kind)</text>', text)
        self.assertEqual(len(roles), len(KLUS_LANES["steps"]))
        self.assertNotIn('data-sign="lane"', text)
        self.assertNotIn('data-legend="lane"', text)

    def test_narrow_legend_entry_takes_the_rows_of_its_text_only(self):
        text, _ = render(KLUS_LANES)
        groups = re.findall(r'<g data-legend="(\w+)">(.*?)</g>', text, re.S)
        meanings = {e["sign"]: e["meaning"] for e in KLUS_LANES["legend"]}
        tops = []
        for sign, body in groups:
            rows = diagram_draw.wrap(meanings[sign], 340 - 2 * diagram_draw.PAD - 44)
            self.assertEqual(len(re.findall(r"<text", body)) - (sign == "number"), len(rows), sign)
            tops.append((float(re.findall(r'<text x="60" y="([\d.]+)"', body)[0]), len(rows)))
        for (y1, n), (y2, _) in zip(tops, tops[1:]):
            self.assertEqual(y2 - y1, max(28, n * diagram_draw.LINE + 8))


if __name__ == "__main__":
    unittest.main()
