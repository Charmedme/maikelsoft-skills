"""sitecheck_css: check A35 of sitecheck.py (doc-site): no curved bar on a rounded box.

A border of more than 1 px on one side of a box with a border-radius bends at the corners: the owner calls
the shape a "half banana" (owner, run 2 of the optimization loop). A callout or a card gets a full 1 px border
with a tint, an icon, and a bold label instead; a straight marker has no radius (a plain inset
text). The check reads each CSS file of the built site, also the CSS of Starlight and of the overrides. It joins
the rules of one selector, and a BEM modifier (.card--tasks) also gets the radius of its block (.card).
A rule with border-radius 0 or a full border of one width passes. An inset box-shadow with an offset of more than
1 px (inset 3px 0 0 accent) draws the same bar on one side, so it counts as a side border too (owner, trial manual).
An inset ring with offset 0 (inset 0 0 0 1px) is a full border and passes. Python standard library only.
"""
from __future__ import annotations

import re

RULE = re.compile(r"([^{}@;]+)\{([^{}]*)\}")
SIDE = re.compile(r"(?:^|;)\s*border-(?:left|right|top|bottom|inline-start|inline-end|block-start|block-end)"
                  r"(?:-width)?\s*:\s*([^;]+)", re.I)
RADIUS = re.compile(r"(?:^|;)\s*border(?:-[a-z]+)*-radius\s*:\s*([^;]+)", re.I)
WIDTH = re.compile(r"(-?[\d.]+)(px|rem|em)\b")
KEYWORD_WIDTH = {"thin": 1.0, "medium": 3.0, "thick": 5.0}


def _px(value: str) -> float:
    """The widest length in a border value, in px (1rem = 16px); a keyword width counts too."""
    best = 0.0
    for num, unit in WIDTH.findall(value):
        best = max(best, float(num) * (16 if unit in ("rem", "em") else 1))
    for word, px in KEYWORD_WIDTH.items():
        if re.search(rf"\b{word}\b", value):
            best = max(best, px)
    return best


def _radius(value: str) -> float:
    """The radius in px; a var() without a number counts as rounded (1), "0" and "none" as straight."""
    px = _px(value)
    if px == 0 and "var(" in value and not re.fullmatch(r"\s*0(px)?\s*(!important)?\s*", value):
        return 1.0
    return px


def _split(selectors: str) -> list[str]:
    """Split a selector list at the commas outside brackets: ':is(a, b) .c' stays one selector."""
    out, depth, cur = [], 0, ""
    for ch in selectors:
        depth += ch in "([" 
        depth -= ch in ")]"
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return out + [cur]


def _keys(selector: str) -> set[str]:
    """The selector and, for a BEM modifier class, the selector of its block."""
    sel = " ".join(selector.split())
    keys = {sel}
    block = re.sub(r"(\.[\w-]+?)--[\w-]+", r"\1", sel)
    if block != sel:
        keys.add(block)
    return keys


ALL = re.compile(r"(?:^|;)\s*border\s*:\s*([^;]+)", re.I)
DECL = re.compile(r"(?:^|;)\s*(border(?:-(?:left|right|top|bottom|inline-start|inline-end|block-start|block-end))?"
                  r"(?:-width)?|border(?:-[a-z]+)*-radius|box-shadow)\s*:\s*([^;]+)", re.I)


def inset_offset(value: str) -> float:
    """The largest x or y offset in px of an inset shadow in a box-shadow value (0: no one-side inset shadow)."""
    flat = value
    while re.search(r"\([^()]*\)", flat):  # var(), color-mix() and rgb() hold no offset
        flat = re.sub(r"[\w-]*\([^()]*\)", " c ", flat)
    best = 0.0
    for part in flat.split(","):
        if re.search(r"\binset\b", part, re.I):
            nums = [float(n) * (16 if u in ("rem", "em") else 1) for n, u in re.findall(r"(-?[\d.]+)(px|rem|em)?\b", part)
                    if n not in ("-", ".")]
            best = max([best] + [abs(n) for n in nums[:2]])
    return best


def _layers_first(css: str) -> str:
    """The CSS with the rules of each @layer block first: an unlayered rule wins over a layered rule, whatever the
    order in the file (Starlight puts its own rules in @layer starlight). Line breaks keep their count."""
    layered, rest, i = [], [], 0
    for m in re.finditer(r"@layer\b[^{;]*\{", css):
        if m.start() < i:
            continue
        depth, j = 1, m.end()
        while j < len(css) and depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        rest.append(css[i:m.start()] + "\n" * css.count("\n", m.start(), j))
        layered.append(css[m.end():j - 1])
        i = j
    rest.append(css[i:])
    return "".join(layered) + "".join(rest)


def check_css(css: str) -> list[tuple[int, str, str, str]]:
    """A35: (line, severity, rule, message) for each selector with a one-side border over 1 px and a radius.

    The declarations of one selector apply in file order, as the cascade does: a later full border (border: 1px)
    resets an earlier side bar, for example the bar of Starlight under the full border of content.css."""
    css = _layers_first(re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group().count("\n"), css, flags=re.S))
    state: dict[str, dict] = {}
    for m in RULE.finditer(css):
        line = css.count("\n", 0, m.start()) + 1
        for selector in _split(m.group(1)):
            sel = " ".join(selector.split())
            if not sel:
                continue
            s = state.setdefault(sel, {"radius": None, "side": 0.0, "line": line})
            for name, value in DECL.findall(m.group(2)):
                name = name.lower()
                if name.endswith("radius"):
                    s["radius"] = _radius(value)
                elif name == "box-shadow":
                    s["shadow"], s["shadow_line"] = inset_offset(value), line
                elif name in ("border", "border-width"):
                    s["side"] = 0.0  # one width for each side: no bar
                elif not re.search(r"\btransparent\b", value):
                    s["side"], s["line"] = _px(value), line
    out = []
    for sel, s in state.items():
        if s.get("shadow", 0) > 1 and s["radius"] != 0:
            bend = max((state[k]["radius"] or 0.0) for k in _keys(sel) if k in state)
            if bend > 0:
                out.append((s["shadow_line"], "error", "A35", f"'{sel[:60]}' has an inset box-shadow of {s['shadow']:g} px "
                                                              "on one side and a radius: a curved bar. Give no coloured "
                                                              "edge: a tint and bold text"))
        if s["side"] <= 1 or s["radius"] == 0:  # no bar, or this selector makes it a straight marker
            continue
        bend = max((state[k]["radius"] or 0.0) for k in _keys(sel) if k in state)
        if bend > 0:
            out.append((s["line"], "error", "A35", f"'{sel[:60]}' has a {s['side']:g} px border on one side and a radius: "
                                                   "a curved bar. Give a full 1 px border with a tint and an icon, "
                                                   "or a straight marker without radius"))
    return out
