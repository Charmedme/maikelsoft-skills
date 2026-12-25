#!/usr/bin/env python3
"""Draw an SVG diagram from a JSON spec by the diagram rules, or check an SVG file.

Usage:
    diagram.py SPEC.json [--out DIR] [--layout wide|narrow|both] [--theme auto|light|dark|both]
                         [--tokens tokens.json|tokens.css] [--width N] [--narrow-width N]
    diagram.py --check FILE.svg [FILE.svg ...] [--column N]

A spec has "kind" (flow, lanes, board, or git), "title", "description" (the alt
text), "lang", the parts of its kind, and "legend": a list of {"sign", "meaning"}.
The skill file image-rules.md gives an example of each kind.

The colours come from the site tokens (the DTCG tokens.json or tokens.css of
doc-site), else from the defaults of the design file. Each colour is a hex value
in the SVG, and the SVG has a background rect, so that it renders the same in a
browser and in a renderer such as rsvg. Theme auto writes one file that follows
the colour scheme of the system (light outside a browser). Theme both writes a
light and a dark file.

The rules: DG-SPEC (the spec form), DG-TITLE (a title and an alt text; a board
title says one board), DG-GROUP (each board column has a group with a label),
DG-LEGEND (each sign has a legend entry, each card part a label), DG-ACCENT (one
accent element at most), DG-TEXT (the script draws text at 14 px; on the screen
no text is under 12 px; each word fits its box; no CLI flag as a label),
DG-WIDTH (720 px or less; the layout fits), DG-LINE (no line lies on the line of
another lane), DG-COLOR (contrast of the token colours), and in check mode
DG-SVG, DG-BG, and DG-VAR. A legend names only the signs that the drawing uses.

A diagram that is wider than its column shrinks to 86 % at most. The rest
scrolls sideways: the frame has overflow-x, the image a min-width (owner, trial
manual, 2026-12-24). DG-TEXT measures the text at that scale.

Exit code: 0 pass, 1 errors, 2 bad usage or a file that is missing or not valid.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from diagram_draw import ICONS, ROLES, SIZE, LayoutError, Svg, legend, title_block  # noqa: E402
from diagram_layouts import draw_board, draw_git, draw_steps  # noqa: E402

DEFAULTS = {  # design file, section 3: the default palette
    "light": {"bg": "#FCFDFF", "surface": "#F3F7FE", "border": "#D5DBE7", "border-strong": "#798090",
              "text": "#151A26", "muted": "#505869", "accent": "#1F4FD1", "accent-soft": "#EAF0FF"},
    "dark": {"bg": "#0D1017", "surface": "#161921", "border": "#323844", "border-strong": "#6D7584",
             "text": "#E6EAF0", "muted": "#AAB1C0", "accent": "#82A8FF", "accent-soft": "#1B2640"},
}
DRAW = {"flow": draw_steps, "lanes": draw_steps, "board": draw_board, "git": draw_git}
SIGNS = {"flow": {"number", "arrow", "branch", "back", "optional", "accent"},
         "board": {"card", "bracket", "accent"},
         "git": {"commit", "fork", "merge", "tag", "accent"}}
SIGNS["lanes"] = SIGNS["flow"] | {"lane"}
ONE_BOARD = re.compile(r"\b(één|eén|een|1|one|a single)\s+(bord|board)\b", re.I)
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_WIDTH = 720
COLUMN_390 = 358  # the text column at a 390 px screen: 390 - 2 x 16 px side padding
MIN_SHOWN = 12  # px: no text on the screen is smaller (owner, trial manual)
SHRINK = 0.86  # a wide diagram shrinks to this scale at most, then its frame scrolls sideways
FLAG = re.compile(r"(?:^|[\s(\[`])--?[A-Za-z][\w-]*")  # a CLI option such as --force or -n is no label for a reader


def labels_of(spec: dict) -> list[str]:
    """Each text of a spec that the drawing shows (not the title, the description, or the legend)."""
    out = []
    for key in ("steps", "lanes", "columns", "groups", "branches", "commits", "tags", "card"):
        for item in spec.get(key, []) if isinstance(spec.get(key), list) else []:
            for k in ("text", "actor", "label", "part", "example"):
                if isinstance(item, dict) and isinstance(item.get(k), str):
                    out.append(item[k])
            for card in item.get("cards", []) if isinstance(item, dict) else []:
                out += [card] if isinstance(card, str) else [v for v in card.values() if isinstance(v, str)] if isinstance(card, dict) else []
    return out


def luminance(hex_colour: str) -> float:
    def ch(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def load_tokens(path: pathlib.Path) -> tuple[dict, list[str]]:
    """Read the colour roles from tokens.json (DTCG) or tokens.css. A missing role keeps its default."""
    pal = {t: dict(v) for t, v in DEFAULTS.items()}
    found: dict[str, dict[str, str]] = {"light": {}, "dark": {}}
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        colours = json.loads(text).get("color", {})
        for theme in found:
            for role, tok in colours.get(theme, {}).items():
                if isinstance(tok, dict) and HEX.match(str(tok.get("$value", ""))):
                    found[theme][role] = tok["$value"].upper()
    else:
        for selector, body in re.findall(r"([^{}]*:root[^{}]*)\{([^}]*)\}", text):
            values = dict(re.findall(r"--(?:ds-)?([a-z-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", body))
            if "light" in selector:
                theme = "light"
            elif "dark" in selector:
                theme = "dark"
            elif "bg" in values:
                theme = "light" if luminance(values["bg"]) > 0.5 else "dark"
            else:
                continue
            found[theme].update({k: v.upper() for k, v in values.items()})
    notes = []
    for theme in pal:
        for role in ROLES:
            if role in found[theme]:
                pal[theme][role] = found[theme][role]
            else:
                notes.append(f"{path}: note: no {theme} {role} token, the default {pal[theme][role]} is used")
    return pal, notes


def check_palette(pal: dict) -> list[tuple[str, str]]:
    """DG-COLOR: text 4.5:1 on each fill, lines and the accent 3:1 on the background."""
    out = []
    for theme, p in pal.items():
        pairs = [("text", "bg", 4.5), ("text", "surface", 4.5), ("text", "accent-soft", 4.5),
                 ("muted", "bg", 3.0), ("accent", "bg", 3.0), ("accent", "surface", 3.0), ("border-strong", "bg", 3.0)]
        for fg, bg, need in pairs:
            ratio = contrast(p[fg], p[bg])
            if ratio < need:
                out.append(("DG-COLOR", f"{theme}: {fg} {p[fg]} on {bg} {p[bg]} is {ratio:.2f}:1, {need}:1 is the minimum"))
    return out


def validate(spec: dict) -> list[tuple[str, str]]:
    """The rules that the spec alone shows. Layout and text fit come from the drawing."""
    err: list[tuple[str, str]] = []
    kind = spec.get("kind")
    if kind not in DRAW:
        found = f"; the spec has no 'kind', and 'type' is {spec['type']!r}: rename the key" if kind is None and "type" in spec else ""
        return [("DG-SPEC", f'kind must be one of {", ".join(DRAW)}, not {kind!r}{found}')]
    if not str(spec.get("title", "")).strip():
        err.append(("DG-TITLE", "the spec has no title"))
    elif kind == "board" and not ONE_BOARD.search(spec["title"]):
        err.append(("DG-TITLE", f'a board title says that it is one board ("Eén bord met ...", "One board with ..."): {spec["title"]!r}'))
    desc = str(spec.get("description", "")).strip()
    if not desc or len(desc) > 155:
        err.append(("DG-TITLE", "the spec needs a description (the alt text) of 155 characters or fewer"))
    need = {"flow": ("steps",), "lanes": ("steps", "lanes"), "board": ("columns", "groups", "card"), "git": ("branches", "commits")}
    for key in need[kind]:
        if not isinstance(spec.get(key), list) or not spec[key]:
            err.append(("DG-SPEC", f"a {kind} spec needs a non-empty list {key!r}"))
    if err:
        return err
    entries = spec.get("legend", [])
    if not isinstance(entries, list) or any(not isinstance(e, dict) or not str(e.get("meaning", "")).strip() for e in entries):
        err.append(("DG-LEGEND", 'legend is a list of {"sign": ..., "meaning": ...} with a meaning in each entry'))
    for e in entries if isinstance(entries, list) else []:
        if isinstance(e, dict) and e.get("sign") not in SIGNS[kind]:
            err.append(("DG-LEGEND", f'{e.get("sign")!r} is not a sign of a {kind}: use {", ".join(sorted(SIGNS[kind]))}'))
    for text in labels_of(spec):
        if FLAG.search(text):
            err.append(("DG-TEXT", f'{text!r} has a CLI flag: say in words what the step does, and give the command on the page'))
    if kind in ("flow", "lanes"):
        err += _validate_steps(spec)
    elif kind == "board":
        groups = {g.get("id"): str(g.get("label", "")).strip() for g in spec["groups"]}
        for g, label in groups.items():
            if not label:
                err.append(("DG-GROUP", f"group {g!r} has no label"))
        seen: list[str] = []
        for c in spec["columns"]:
            if not str(c.get("label", "")).strip():
                err.append(("DG-SPEC", "each column needs a label, as the product shows it"))
            if c.get("group") not in groups:
                err.append(("DG-GROUP", f'column {c.get("label")!r} has no group of the groups list'))
            elif seen and c["group"] in seen and seen[-1] != c["group"]:
                err.append(("DG-GROUP", f'the columns of group {c["group"]!r} are not next to each other'))
            seen.append(c.get("group"))
        for p in spec["card"]:
            if not str(p.get("part", "")).strip() or not str(p.get("example", "")).strip():
                err.append(("DG-LEGEND", 'each card part needs a "part" label and an "example"'))
        a = spec.get("accent") or {}
        if a and not (0 <= a.get("column", -1) < len(spec["columns"]) and 0 <= a.get("card", -1) < len(spec["columns"][a["column"]].get("cards", []))):
            err.append(("DG-ACCENT", 'accent is {"column": i, "card": j} of a card that exists'))
    else:
        ids = {b.get("id") for b in spec["branches"]}
        seen_b: set = set()
        for c in spec["commits"]:
            if c.get("branch") not in ids:
                err.append(("DG-SPEC", f'commit {c.get("id")!r} is on an unknown branch'))
            if c.get("merge") and c["merge"] not in seen_b:
                err.append(("DG-SPEC", f'commit {c.get("id")!r} merges {c["merge"]!r}, which has no commit before it'))
            seen_b.add(c.get("branch"))
        order = [c.get("branch") for c in spec["commits"]]
        for b in spec["branches"]:
            if b.get("id") not in order:
                err.append(("DG-SPEC", f'branch {b.get("id")!r} has no commit'))
        for b in spec["branches"][1:]:
            if b.get("from") not in ids:
                err.append(("DG-SPEC", f'branch {b.get("id")!r} needs "from": the branch that it starts from'))
            elif b.get("id") in order and b["from"] not in order[:order.index(b["id"])]:
                err.append(("DG-SPEC", f'branch {b["id"]!r} starts at a commit dot of {b["from"]!r}: give {b["from"]!r} '
                                       "a commit before the first commit of the branch"))
        if spec.get("accent") and spec["accent"] not in {c.get("id") for c in spec["commits"]}:
            err.append(("DG-ACCENT", f'accent {spec["accent"]!r} is not a commit ID'))
    return err


def _validate_steps(spec: dict) -> list[tuple[str, str]]:
    err = []
    steps = spec["steps"]
    order = {s.get("id"): i for i, s in enumerate(steps)}
    lanes = {ln.get("id") for ln in spec.get("lanes", [])}
    if spec["kind"] == "lanes" and any(not str(ln.get("label", "")).strip() for ln in spec["lanes"]):
        err.append(("DG-SPEC", "each lane needs a label: the role"))
    for i, s in enumerate(steps):
        if not s.get("id") or not (s.get("text") or s.get("actor")):
            err.append(("DG-SPEC", f"step {i + 1} needs an id and a text or an actor"))
        if len(str(s.get("label", ""))) > 3:
            err.append(("DG-TEXT", f'step {s.get("id")!r}: the number label has 3 characters or fewer'))
        if s.get("accent") and s.get("optional"):  # the border would match no legend sample (demo 3, D11)
            err.append(("DG-SPEC", f'step {s.get("id")!r} is optional and accent: give one of the two'))
        if spec["kind"] == "lanes" and s.get("lane") not in lanes:
            err.append(("DG-SPEC", f'step {s.get("id")!r} needs a lane of the lanes list'))
        for n in s.get("next", []):
            if order.get(n, -1) <= i:
                err.append(("DG-SPEC", f'step {s.get("id")!r}: next {n!r} must be a later step. A loop back goes in "back"'))
    for b in spec.get("back", []):
        if order.get(b.get("to"), 99) >= order.get(b.get("from"), -1):
            err.append(("DG-SPEC", f"back {b} must go from a later step to an earlier step"))
    if sum(1 for s in steps if s.get("accent")) > 1:
        err.append(("DG-ACCENT", "one element is in accent at most: the element that the text is about"))
    return err


def render(spec: dict, narrow: bool, width: int, pal: dict, theme: str, used_out: set | None = None) -> tuple[str | None, list[tuple[str, str]]]:
    """Draw one variant. Returns the SVG text, or None and the errors. used_out gets the signs that the variant draws."""
    base = pal["dark" if theme == "dark" else "light"]
    svg = Svg(width, base)
    try:
        y = DRAW[spec["kind"]](svg, spec, narrow, title_block(svg, spec["title"]))
        meanings = {e["sign"]: e["meaning"] for e in spec.get("legend", [])}
        used = sorted(svg.signs)
        if used_out is not None:
            used_out.update(used)
        missing = [s for s in used if s not in meanings]
        if missing:
            return None, [("DG-LEGEND", f"sign {s!r} is in the drawing but has no legend entry") for s in missing]
        legend(svg, y + 8, [(s, meanings[s]) for s in sorted(used, key=list(ICONS).index)], spec.get("lang", "en"), spec["kind"], narrow)
    except LayoutError as e:
        return None, [(e.args[0], e.args[1])]
    return svg.render(spec["title"], spec["description"], spec.get("lang", "en"), pal["dark"] if theme == "auto" else None), []



def _font_size(el, rules: dict, root_size: float) -> float:
    style = el.get("style", "")
    m = re.search(r"font-size:\s*([\d.]+)", style)
    if m:
        return float(m.group(1))
    if el.get("font-size"):
        return float(re.sub(r"px$", "", el.get("font-size")))
    for cls in el.get("class", "").split():
        if f".{cls}" in rules:
            return rules[f".{cls}"]
    return rules.get("text", root_size)


SCROLL_MAX = 1440  # px: a scroll box shows a wider diagram, but not one wider than a desktop screen
NS = "{http://www.w3.org/2000/svg}"


def _segments(d: str) -> list[tuple[str, float, float, float]]:
    """The straight horizontal ('h', y, x1, x2) and vertical ('v', x, y1, y2) parts of a path with absolute commands."""
    out, x, y, sx, sy = [], 0.0, 0.0, 0.0, 0.0
    for cmd, args in re.findall(r"([MLHVCZmlhvcz])([^MLHVCZmlhvcz]*)", d):
        n = [float(v) for v in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", args)]
        if cmd.islower() and cmd not in "z":
            return out  # a relative path: not a line of the drawing (the tag shapes of the script)
        nx, ny = x, y
        if cmd == "M" and len(n) >= 2:
            nx, ny = n[-2], n[-1]
            sx, sy = nx, ny
        elif cmd == "L" and len(n) >= 2:
            nx, ny = n[-2], n[-1]
        elif cmd == "H" and n:
            nx = n[-1]
        elif cmd == "V" and n:
            ny = n[-1]
        elif cmd == "C" and len(n) >= 6:
            nx, ny = n[-2], n[-1]
            x, y = nx, ny
            continue
        elif cmd in "Zz":
            nx, ny = sx, sy
        if cmd in "LHVZz" and abs(ny - y) < 0.5 and abs(nx - x) > 0.5:
            out.append(("h", y, min(x, nx), max(x, nx)))
        elif cmd in "LHVZz" and abs(nx - x) < 0.5 and abs(ny - y) > 0.5:
            out.append(("v", x, min(y, ny), max(y, ny)))
        x, y = nx, ny
    return out


def line_overlaps(root) -> list[tuple[str, str]]:
    """DG-LINE: a line of the drawing that lies on a line of another lane (not the lines of the legend, not a filled
    shape). Two lines of the same lane (data-lane) may touch, and so may two lines of one colour without a lane (the
    shared stem of a split in a flow)."""
    legend_items = {id(el) for g in root.iter() if g.get("data-legend") for el in g.iter()}
    lines = []
    for el in root.iter():
        if id(el) in legend_items or el.get("fill", "none") != "none" or "s-border " in el.get("class", "") + " ":
            continue  # the legend, a filled shape, and the thin rule above the legend
        if el.tag == f"{NS}path":
            segs = _segments(el.get("d", ""))
        elif el.tag == f"{NS}line":
            segs = _segments(f'M{el.get("x1", 0)} {el.get("y1", 0)} L{el.get("x2", 0)} {el.get("y2", 0)}')
        else:
            continue
        lines += [(set(el.get("data-lane", "").split()), el.get("stroke", ""), s) for s in segs]
    for i, (lane_a, ink_a, a) in enumerate(lines):
        for lane_b, ink_b, b in lines[i + 1:]:
            other = (lane_a and lane_b and not (lane_a & lane_b)) or ink_a != ink_b  # a shared stem of one split is fine
            if other and a[0] == b[0] and abs(a[1] - b[1]) < 1 and min(a[3], b[3]) - max(a[2], b[2]) > 4:
                axis = "y" if a[0] == "h" else "x"
                return [("DG-LINE", f"two lines lie on each other at {axis}={a[1]:g} from {max(a[2], b[2]):g} to "
                                    f"{min(a[3], b[3]):g}: move one line to its own lane, or give the bend its own track")]
    return []


def check_svg(path: pathlib.Path, column: int, inline: bool = False, scroll: bool = False) -> list[tuple[str, str]]:
    """Check an SVG file: written by hand from the template, or by this script. inline: the page has the SVG in its
    HTML, so var() works (no DG-VAR). scroll: the page shows the SVG at its natural width in a box that scrolls
    sideways, so DG-TEXT measures the text at scale 1 and DG-WIDTH does not apply (image-rules.md). Without --scroll,
    a diagram that is wider than the column shrinks to 86 % at most and then scrolls (SHRINK)."""
    ns = NS
    root = ET.parse(path).getroot()
    err = []
    vb = [float(v) for v in root.get("viewBox", "0 0 0 0").replace(",", " ").split()]
    width = vb[2] if len(vb) == 4 else float(re.sub(r"px$", "", root.get("width", "0")))
    if root.get("role") != "img" or root.find(f"{ns}title") is None or root.find(f"{ns}desc") is None:
        err.append(("DG-SVG", 'the svg needs role="img", a title, and a desc'))
    if width > (SCROLL_MAX if scroll else MAX_WIDTH):
        err.append(("DG-WIDTH", f"the natural width is {width:g} px, {MAX_WIDTH} px is the maximum"))
    first = next((el for el in root if el.tag not in (f"{ns}title", f"{ns}desc", f"{ns}style", f"{ns}defs")), None)
    if first is None or first.tag != f"{ns}rect" or first.get("width") not in (f"{width:g}", "100%"):
        err.append(("DG-BG", "the first shape is not a background rect of the full width"))
    raw = path.read_text(encoding="utf-8")
    if re.search(r"var\(--[\w-]+\)", raw) and not inline:
        err.append(("DG-VAR", "var() without a hex fallback renders black outside a browser: write the hex value"))
    css = " ".join(el.text or "" for el in root.iter(f"{ns}style"))
    rules = {sel.strip(): float(size) for sel, size in re.findall(r"([.\w-]+)\s*\{[^}]*font-size:\s*([\d.]+)", css)}
    fit = column / width if width else 1.0
    scale = 1.0 if scroll else min(1.0, max(fit, SHRINK))
    root_size = float(re.sub(r"px$", "", root.get("font-size", "16")))
    legend_items = {id(el) for g in root.iter() if g.get("data-legend") for el in g.iter()}
    texts = [(el, "".join(el.itertext())) for el in root.iter(f"{ns}text")]
    small = sorted((_font_size(el, rules, root_size) * scale, t[:40]) for el, t in texts)
    small = [s for s in small if s[0] < MIN_SHOWN - 0.01]
    if small:
        where = "at the natural width" if scroll else f"in a {column} px column" + (
            f" at {SHRINK:.0%} (the frame scrolls sideways)" if fit < SHRINK else "")
        err.append(("DG-TEXT", f'{len(small)} text(s) under {MIN_SHOWN} px {where}, the smallest is {small[0][0]:.1f} px ("{small[0][1]}")'))
    flags = [t for el, t in texts if id(el) not in legend_items and FLAG.search(t)]
    if flags:
        err.append(("DG-TEXT", f'{len(flags)} label(s) with a CLI flag, for example {flags[0][:40]!r}: say in words what the step does'))
    signs = {el.get("data-sign") for el in root.iter() if el.get("data-sign")}
    entries = {el.get("data-legend") for el in root.iter() if el.get("data-legend")}
    for s in sorted(signs - entries):
        err.append(("DG-LEGEND", f"sign {s!r} has no legend entry"))
    for s in sorted(entries - signs):
        err.append(("DG-LEGEND", f"the legend names {s!r}, and the drawing has no such sign: remove the entry"))
    return err + line_overlaps(root)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--check", nargs="+", metavar="SVG")
    ap.add_argument("--column", type=int, default=COLUMN_390, help="the column width for the DG-TEXT check")
    ap.add_argument("--inline", action="store_true", help="check mode: the page inlines the SVG, so var() works")
    ap.add_argument("--scroll", action="store_true", help="check mode: the page shows the SVG at its natural width in a scroll box")
    ap.add_argument("--out", default="")
    ap.add_argument("--layout", choices=("wide", "narrow", "both"), default="both")
    ap.add_argument("--theme", choices=("auto", "light", "dark", "both"), default="auto")
    ap.add_argument("--tokens", default="")
    ap.add_argument("--width", type=int, default=680, help="width of the wide layout (720 or less)")
    ap.add_argument("--narrow-width", type=int, default=340, help=f"width of the narrow layout ({COLUMN_390} or less)")
    args = ap.parse_args(argv)
    if args.check:
        bad = 0
        for f in args.check:
            try:
                found = check_svg(pathlib.Path(f), args.column, args.inline, args.scroll)
            except (OSError, ET.ParseError) as e:
                print(f"{f}: {e}", file=sys.stderr)
                return 2
            for rule, msg in found:
                print(f"{f}: error {rule} {msg}")
            bad += len(found)
        print(f"{len(args.check)} file(s), {bad} error(s)")
        return 1 if bad else 0
    if not args.spec:
        ap.print_usage(sys.stderr)
        return 2
    spec_path = pathlib.Path(args.spec)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        pal, notes = load_tokens(pathlib.Path(args.tokens)) if args.tokens else ({t: dict(v) for t, v in DEFAULTS.items()}, [])
    except (OSError, ValueError) as e:
        print(f"{e}", file=sys.stderr)
        return 2
    for n in notes:
        print(n)
    errors = validate(spec) if isinstance(spec, dict) else [("DG-SPEC", "the spec is a JSON object")]
    errors += check_palette(pal)
    if args.width > MAX_WIDTH or args.narrow_width > COLUMN_390:
        errors.append(("DG-WIDTH", f"--width is {MAX_WIDTH} or less, --narrow-width {COLUMN_390} or less"))
    layouts = ["wide", "narrow"] if args.layout == "both" else [args.layout]
    themes = ["light", "dark"] if args.theme == "both" else [args.theme]
    outputs, used = {}, set()
    for layout in layouts if not errors else []:
        for theme in themes:
            text, found = render(spec, layout == "narrow", args.narrow_width if layout == "narrow" else args.width, pal, theme, used)
            found += line_overlaps(ET.fromstring(text)) if text else []
            errors += [e for e in found if e not in errors]
            suffix = f"-{layout}" + ("" if theme == "auto" else f"-{theme}")
            outputs[(spec_path.stem + suffix + ".svg")] = text
    unused = sorted({e.get("sign") for e in spec.get("legend", []) if isinstance(e, dict)} - used) if outputs and not errors else []
    errors += [("DG-LEGEND", f"the legend names {s!r}, and no variant draws it: remove the entry") for s in unused]
    for rule, msg in errors:
        print(f"{spec_path}: error {rule} {msg}")
    if errors:
        print(f"{len(errors)} error(s), no file written")
        return 1
    out = pathlib.Path(args.out) if args.out else spec_path.parent
    out.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (out / name).write_text(text, encoding="utf-8")
        size = re.search(r'width="(\d+)" height="(\d+)"', text)
        print(f"wrote {out / name} ({size.group(1)} x {size.group(2)} px)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
