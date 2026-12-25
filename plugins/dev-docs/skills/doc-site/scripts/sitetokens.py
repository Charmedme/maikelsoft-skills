#!/usr/bin/env python3
"""sitetokens: the colour roles, tokens.css, tokens.json, and the code theme of a docs site.

    python3 sitetokens.py --accent "#1F4FD1" [--profile manual|developer] [--font inter|atkinson] [--design calm|warm]

The module derives the palette of the design file (design.md, section 3) from one
accent colour. The neutrals take the hue of the accent and a fixed OKLCH lightness
and chroma for each role. The script checks each contrast ratio of the design file
and makes the accent darker (light theme) or lighter (dark theme) until it passes.
scaffold.py imports this module. Python standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

DEFAULT_ACCENT = "#1F4FD1"

# (L, C) in OKLCH for each neutral role: light theme, dark theme (site-rules.md, section 3). The neutrals are
# near-grey and slightly cool, on the logic of the cool grey scales of common design systems (chroma 0.004 or less for a surface,
# hue about 260 to 286): the page is bg, a raised panel is one step lighter in dark (surface, then sunken), and
# a line is a visible step (border 1.5:1 on bg). Run 1 of 2026-12-22: the cream and brown surfaces of the old warm
# design (chroma 0.02 at hue 75) read as "brownish grey" to the owner; run 3: the neutrals no longer take the hue
# of the accent, so an orange or olive brand never tints the page brown.
NEUTRAL_HUE = 268.0
NEUTRALS = {
    "bg": ((0.992, 0.0015), (0.183, 0.004)),
    "surface": ((0.962, 0.004), (0.222, 0.005)),
    "sunken": ((0.940, 0.005), (0.255, 0.006)),
    "border": ((0.852, 0.007), (0.370, 0.008)),
    "border-strong": ((0.600, 0.013), (0.585, 0.013)),
    "text": ((0.225, 0.012), (0.944, 0.004)),
    "muted": ((0.475, 0.016), (0.775, 0.011)),
}
NEUTRAL_MAX_CHROMA = 0.011  # bg, surface, sunken, border: more chroma tints the page (the old dark bg had 0.0118)
# Each neutral role (research-run3.md, R3-06 and R3-09): chroma 0.02 or less; a page bg 0.005 or less; and a role
# with chroma over 0.005 has a cool hue (the cool grey scales of common design systems: 244 to 286), never a warm one.
NEUTRAL_ROLE_MAX_CHROMA = 0.02
BG_MAX_CHROMA = 0.005
COOL_HUES = (240.0, 290.0)
FLAT_ROLES = ("bg", "surface", "sunken", "border")
# (L, C) of the roles that follow the accent hue. The values reproduce the defaults
# of the design file for the accent #1F4FD1.
ACCENT_ROLES = {
    "accent-dark": (0.7400, 0.1333),
    "accent-soft": ((0.9550, 0.0212), (0.2723, 0.0510)),
    "note-bg": ((0.9639, 0.0169), (0.2514, 0.0501)),
    "note-dark": (0.7953, 0.1027),
}
# The warm design (scaffold.py --design warm) keeps the neutrals. It adds a second accent for the second
# audience, a hero tint of the accent (HERO), and a sun colour for the illustrations only.
HERO = {"light": (0.948, 0.030), "dark": (0.255, 0.035)}
SECOND = {"light": (0.56, 0.16), "dark": (0.80, 0.11), "soft-light": (0.955, 0.030), "soft-dark": (0.290, 0.050)}
SUN = {"light": (0.86, 0.12), "dark": (0.80, 0.11)}  # the sun of an illustration; never a surface
RADIUS = {"calm": (6, 8, 12), "warm": (10, 14, 20)}
# The section colours tone-1 to tone-6 (site-rules.md, section 6a): tone 1 is the accent, tone 2 the second
# accent, and the others take the first 4 hues of this list that are 40 degrees or more from both.
# (L, C) of the colour and its soft tint.
TONE_HUES = (150, 205, 85, 250, 345, 20, 120, 300)
TONE = {"light": (0.52, 0.13), "dark": (0.80, 0.10), "soft-light": (0.955, 0.030), "soft-dark": (0.290, 0.050)}
# The status colours do not follow the brand (design.md, section 3).
STATUS = {
    "tip": (("#13703A", "#EAF7EF"), ("#74D39C", "#122A1D")),
    "caution": (("#8A5A00", "#FFF6E0"), ("#F0C35A", "#2D2310")),
    "danger": (("#B42318", "#FEF0EE"), ("#FF9C92", "#33171A")),
}
# The minimum contrast ratios that the palette must keep (design.md, sections 3 and 4).
RATIOS = [("text", "bg", 7.0), ("text", "surface", 7.0), ("muted", "bg", 4.5), ("muted", "surface", 4.5),
          ("border-strong", "bg", 3.0), ("accent", "bg", 4.5), ("accent", "surface", 4.5),
          ("accent", "accent-soft", 4.5), ("on-accent", "accent", 4.5), ("note", "note-bg", 4.5),
          ("tip", "tip-bg", 4.5), ("caution", "caution-bg", 4.5), ("danger", "danger-bg", 4.5),
          ("fn", "surface", 4.5), ("accent-2", "bg", 4.5), ("accent-2", "surface", 4.5),
          ("accent-2", "accent-2-soft", 4.5), ("text", "sun-soft", 7.0), ("muted", "sun-soft", 4.5),
          ("text", "sunken", 7.0), ("muted", "sunken", 4.5), ("accent", "sunken", 4.5), ("border-strong", "surface", 3.0),
          ("text", "accent-soft", 7.0), ("text", "note-bg", 7.0), ("accent", "sun-soft", 4.5),
          # The line between parts and the step from page to card: visible, not flat (review C of run 1: 1.35:1 and
          # cards almost white on white; a design system border of 1.43:1, Starlight gray-5 1.76:1, research-run2.md).
          ("border", "bg", 1.5), ("surface", "bg", 1.08)] + [
    (f"tone-{n}", bg, 4.5) for n in range(1, 7) for bg in ("bg", "surface", f"tone-{n}-soft")]


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    if len(value) != 6 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise ValueError(f"not a hex colour: #{value}")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    return "#" + "".join(f"{round(min(1.0, max(0.0, c)) * 255):02X}" for c in rgb)


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def rgb_to_oklch(rgb) -> tuple[float, float, float]:
    r, g, b = (_lin(c) for c in rgb)
    lms = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
           0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
           0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in lms)
    lum = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    bb = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return lum, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def _oklch_to_linear(lum: float, chroma: float, hue: float):
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    l_ = (lum + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lum - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lum - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)


def oklch_to_hex(lum: float, chroma: float, hue: float) -> str:
    """Convert OKLCH to sRGB hex. Lower the chroma until the colour is in the sRGB gamut."""
    for _ in range(60):
        lin = _oklch_to_linear(lum, chroma, hue)
        if all(-1e-4 <= c <= 1 + 1e-4 for c in lin):
            break
        chroma *= 0.95
    return rgb_to_hex(_gam(min(1.0, max(0.0, c))) for c in lin)


def luminance(value: str) -> float:
    r, g, b = (_lin(c) for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _fit(lum: float, chroma: float, hue: float, against: list[str], minimum: float, step: float) -> str:
    """Move the lightness in steps until the colour has the minimum ratio on each background."""
    colour = oklch_to_hex(lum, chroma, hue)
    while min(contrast(colour, b) for b in against) < minimum and 0.02 < lum < 0.98:
        lum += step
        colour = oklch_to_hex(lum, chroma, hue)
    return colour


def _role(role: str, theme: int, hue: float, tint: float) -> str:
    lum, chroma = ACCENT_ROLES[role][theme]
    return oklch_to_hex(lum, chroma * tint, hue)


def palette(accent: str = DEFAULT_ACCENT, design: str = "calm") -> dict[str, dict[str, str]]:
    """Return {"light": {role: hex}, "dark": {role: hex}} for one accent colour and a design (calm or warm)."""
    rgb = hex_to_rgb(accent)
    acc_l, acc_c, hue = rgb_to_oklch(rgb)
    tint = 0.0 if acc_c < 0.03 else 1.0  # a grey accent gets grey accent roles
    themes: dict[str, dict[str, str]] = {"light": {}, "dark": {}}
    for role, (light, dark) in NEUTRALS.items():
        themes["light"][role] = oklch_to_hex(light[0], light[1], NEUTRAL_HUE)
        themes["dark"][role] = oklch_to_hex(dark[0], dark[1], NEUTRAL_HUE)
    light, dark = themes["light"], themes["dark"]
    light["accent-soft"] = _role("accent-soft", 0, hue, tint)
    dark["accent-soft"] = _role("accent-soft", 1, hue, tint)
    light["accent"] = _fit(acc_l, acc_c, hue, [light["bg"], light["surface"], light["sunken"], light["accent-soft"]], 4.5, -0.02)
    dark["accent"] = _fit(ACCENT_ROLES["accent-dark"][0], ACCENT_ROLES["accent-dark"][1] * tint, hue, [dark["bg"], dark["surface"], dark["sunken"],
                                                                                                  dark["accent-soft"]], 4.5, 0.02)
    light["on-accent"] = "#FFFFFF" if contrast("#FFFFFF", light["accent"]) >= 4.5 else light["text"]
    dark["on-accent"] = dark["bg"]
    light["note"], dark["note"] = light["accent"], oklch_to_hex(ACCENT_ROLES["note-dark"][0], ACCENT_ROLES["note-dark"][1] * tint, hue)
    light["note-bg"] = _role("note-bg", 0, hue, tint)
    dark["note-bg"] = _role("note-bg", 1, hue, tint)
    for kind, ((lf, lb), (df, db)) in STATUS.items():
        light[kind], light[kind + "-bg"], dark[kind], dark[kind + "-bg"] = lf, lb, df, db
    light["fn"] = _fit(0.47, 0.16 * tint, (hue + 60) % 360, [light["surface"]], 4.5, -0.02)
    dark["fn"] = _fit(0.80, 0.11 * tint, (hue + 60) % 360, [dark["surface"]], 4.5, 0.02)
    _second_roles(light, dark, hue, design)
    _tones(light, dark, hue, design)
    return themes


def _tones(light: dict, dark: dict, hue: float, design: str) -> None:
    """The section colours: an icon, a border, and a breadcrumb link of a section use them (4.5:1)."""
    calm = 0.75 if design != "warm" else 1.0  # the calm design has less colour
    light["tone-1"], dark["tone-1"] = light["accent"], dark["accent"]
    light["tone-1-soft"], dark["tone-1-soft"] = light["accent-soft"], dark["accent-soft"]
    light["tone-2"], dark["tone-2"] = light["accent-2"], dark["accent-2"]
    light["tone-2-soft"], dark["tone-2-soft"] = light["accent-2-soft"], dark["accent-2-soft"]
    second = rgb_to_oklch(hex_to_rgb(light["accent-2"]))[2]
    def apart(a: float, b: float) -> bool:
        d = abs(a - b) % 360
        return min(d, 360 - d) >= 40
    far = [h for h in TONE_HUES if apart(h, hue) and apart(h, second)]
    for n, h in enumerate((far + list(TONE_HUES))[:4], start=3):
        light[f"tone-{n}-soft"] = oklch_to_hex(TONE["soft-light"][0], TONE["soft-light"][1] * calm, h)
        dark[f"tone-{n}-soft"] = oklch_to_hex(TONE["soft-dark"][0], TONE["soft-dark"][1] * calm, h)
        light[f"tone-{n}"] = _fit(TONE["light"][0], TONE["light"][1] * calm, h,
                                  [light["bg"], light["surface"], light[f"tone-{n}-soft"]], 4.5, -0.02)
        dark[f"tone-{n}"] = _fit(TONE["dark"][0], TONE["dark"][1] * calm, h,
                                 [dark["bg"], dark["surface"], dark[f"tone-{n}-soft"]], 4.5, 0.02)


def _second_roles(light: dict, dark: dict, hue: float, design: str) -> None:
    """accent-2 (the second audience) and sun (pictures only). Calm: the same as the accent roles."""
    if design != "warm":
        light["accent-2"], dark["accent-2"] = light["accent"], dark["accent"]
        light["accent-2-soft"], dark["accent-2-soft"] = light["accent-soft"], dark["accent-soft"]
        light["sun"], dark["sun"] = light["border"], dark["border"]
        light["sun-soft"], dark["sun-soft"] = light["surface"], dark["surface"]
        return
    second = 195.0 if 15 <= hue <= 110 else 38.0  # a warm brand gets teal, another brand gets coral
    light["accent-2-soft"] = oklch_to_hex(*SECOND["soft-light"], second)
    dark["accent-2-soft"] = oklch_to_hex(*SECOND["soft-dark"], second)
    light["accent-2"] = _fit(*SECOND["light"], second, [light["bg"], light["surface"], light["accent-2-soft"]], 4.5, -0.02)
    dark["accent-2"] = _fit(*SECOND["dark"], second, [dark["bg"], dark["surface"], dark["accent-2-soft"]], 4.5, 0.02)
    light["sun"], dark["sun"] = oklch_to_hex(*SUN["light"], 85.0), oklch_to_hex(*SUN["dark"], 85.0)
    light["sun-soft"], dark["sun-soft"] = oklch_to_hex(*HERO["light"], hue), oklch_to_hex(*HERO["dark"], hue)  # the hero


def check(themes: dict[str, dict[str, str]]) -> list[str]:
    """Return one line for each contrast ratio under its minimum."""
    problems = []
    for name, roles in themes.items():
        for fg, bg, minimum in RATIOS:
            ratio = contrast(roles[fg], roles[bg])
            if ratio < minimum:
                problems.append(f"{name}: {fg} on {bg} is {ratio:.2f}, needs {minimum}")
        for role in FLAT_ROLES:  # NEUTRAL: a page surface stays near grey, in light and dark
            chroma = rgb_to_oklch(hex_to_rgb(roles[role]))[1]
            if chroma > NEUTRAL_MAX_CHROMA:
                problems.append(f"{name}: {role} has chroma {chroma:.3f}, {NEUTRAL_MAX_CHROMA} at most (NEUTRAL)")
        for role in NEUTRALS:  # COOL: no neutral takes a warm or saturated tint
            _, chroma, hue = rgb_to_oklch(hex_to_rgb(roles[role]))
            limit = BG_MAX_CHROMA if role == "bg" else NEUTRAL_ROLE_MAX_CHROMA
            if chroma > limit:
                problems.append(f"{name}: {role} has chroma {chroma:.3f}, {limit} at most (COOL)")
            elif chroma > 0.005 and not COOL_HUES[0] <= hue <= COOL_HUES[1]:
                problems.append(f"{name}: {role} has hue {hue:.0f}, a neutral with chroma over 0.005 needs "
                                f"{COOL_HUES[0]:g} to {COOL_HUES[1]:g} (COOL)")
    return problems


def warmest_hue(themes: dict[str, dict[str, str]]) -> str:
    """Return the report line of the neutral role whose hue is farthest from the cool range (chroma over 0.005)."""
    centre = sum(COOL_HUES) / 2
    worst = (-1.0, "", "", 0.0)
    for name, roles in themes.items():
        for role in NEUTRALS:
            _, chroma, hue = rgb_to_oklch(hex_to_rgb(roles[role]))
            if chroma > 0.005:
                gap = min(abs(hue - centre), 360 - abs(hue - centre))
                worst = max(worst, (gap, name, role, hue))
    if worst[0] < 0:
        return "warmest neutral hue: none (each neutral has chroma 0.005 or less)"
    return f"warmest neutral hue: {worst[1]} {worst[2]} {worst[3]:.0f} (cool range {COOL_HUES[0]:g} to {COOL_HUES[1]:g})"


def report(themes: dict[str, dict[str, str]]) -> list[str]:
    """Return one line for each pair of RATIOS in each theme: theme, pair, colours, ratio, minimum, verdict."""
    lines = []
    for name, roles in themes.items():
        for fg, bg, minimum in RATIOS:
            ratio = contrast(roles[fg], roles[bg])
            verdict = "pass" if ratio >= minimum else "FAIL"
            lines.append(f"{name:5} {fg:>13} on {bg:<13} {roles[fg]} {roles[bg]} {ratio:5.2f} (min {minimum}) {verdict}")
    return lines


# Type sizes in px for each profile (design.md, section 4). One modular scale, ratio 1.2 (minor third), from the
# body size: manual 13, 15, 18, 22, 26, 31, 37, 44 (18 x 1.2^n, rounded); nav and lead take the half step
# (16, 20). The display size is the h1 of the start hero. The column keeps a line at 60 to 75 characters
# (Butterick, Baymard; run 2: 680 px gave about 80 characters of Atkinson at 18 px).
TYPE = {
    "manual": {"body": 18, "lead": 20, "h1": 37, "h1-mobile": 31, "h2": 26, "h3": 22, "small": 15, "xs": 13,
               "code": 15, "nav": 16, "table": 15, "display": 44, "column": 624, "para-gap": 20},
    "developer": {"body": 16, "lead": 18, "h1": 33, "h1-mobile": 28, "h2": 23, "h3": 19, "small": 14, "xs": 12,
                  "code": 14, "nav": 15, "table": 14, "display": 40, "column": 720, "para-gap": 16},
}
# The spacing scale on a 4 px base: --ds-space-N is N x 4 px (the common base of design systems). A margin, a padding,
# or a gap of the stylesheets takes one of these tokens, not a loose value.
SPACE = (1, 2, 3, 4, 5, 6, 8, 10, 12, 16)
# Line heights: text, headings, and the short lines of a control or a label (WCAG 1.4.12: 1.5 or more for text).
LEADING = {"body": 1.6, "heading": 1.2, "snug": 1.4}
# The font weights of the site: regular text, a label or a heading, and a strong heading. No other weight.
WEIGHTS = {"regular": 400, "medium": 600, "bold": 700}
FONTS = {
    "inter": ("'Inter Variable', 'Inter Fallback'", "@fontsource-variable/inter"),
    "atkinson": ("'Atkinson Hyperlegible Next Variable', 'Atkinson Fallback'",
                 "@fontsource-variable/atkinson-hyperlegible-next"),
}
# The body font of each design when --font is not given, and the heading font (site-rules.md, section 2).
# calm: the body font for the headings too. warm: Fraunces with the SOFT axis for h1 to h3 and the titles.
DESIGN_FONT = {"calm": "inter", "warm": "atkinson"}
DISPLAY = {"calm": None, "warm": ("'Fraunces Variable', 'Fraunces Fallback'", "@fontsource-variable/fraunces")}
CODE_FONT = "@fontsource-variable/jetbrains-mono"
# The stylesheet of each font package: only the axes that the site uses (soft.css of Fraunces: wght and SOFT).
FONT_CSS = {"@fontsource-variable/inter": "wght.css", "@fontsource-variable/atkinson-hyperlegible-next": "wght.css",
            "@fontsource-variable/fraunces": "soft.css", CODE_FONT: "wght.css"}


def font_packages(font: str, design: str) -> list[str]:
    """Return the font packages of a site: the body font, the heading font of the design, the code font."""
    display = DISPLAY[design]
    return [FONTS[font][1]] + ([display[1]] if display else []) + [CODE_FONT]
MONO = "'JetBrains Mono Variable', 'JetBrains Mono Fallback'"


def _px(value: float) -> str:
    return f"{value / 16:g}rem"


def _roles_css(roles: dict[str, str], indent: str) -> str:
    return "\n".join(f"{indent}--ds-{role}: {value};" for role, value in roles.items())


def _starlight_css(dark: bool, indent: str) -> str:
    """Map the roles to the Starlight variables. The roles hold the theme values."""
    pairs = {
        "--sl-color-white": "var(--ds-text)", "--sl-color-gray-1": "var(--ds-text)",
        "--sl-color-gray-2": "var(--ds-text)", "--sl-color-gray-3": "var(--ds-muted)",
        "--sl-color-gray-4": "var(--ds-border-strong)", "--sl-color-gray-5": "var(--ds-border)",
        "--sl-color-gray-6": "var(--ds-surface)", "--sl-color-gray-7": "var(--ds-surface)",
        "--sl-color-black": "var(--ds-bg)",
        "--sl-color-accent": "var(--ds-accent)", "--sl-color-accent-low": "var(--ds-accent-soft)",
        "--sl-color-accent-high": "var(--ds-accent)", "--sl-color-text": "var(--ds-text)",
        "--sl-color-text-accent": "var(--ds-accent)", "--sl-color-text-invert": "var(--ds-on-accent)",
        "--sl-color-bg": "var(--ds-bg)", "--sl-color-bg-nav": "var(--ds-bg)",
        "--sl-color-bg-sidebar": "var(--ds-surface)", "--sl-color-bg-inline-code": "var(--ds-sunken)",
        "--sl-color-bg-accent": "var(--ds-accent)", "--sl-color-hairline-light": "var(--ds-border)",
        "--sl-color-hairline": "var(--ds-border)", "--sl-color-hairline-shade": "var(--ds-border)",
        "--sl-color-backdrop-overlay": "rgb(13 16 23 / 55%)" if dark else "rgb(21 26 38 / 35%)",
    }
    return "\n".join(f"{indent}{name}: {value};" for name, value in pairs.items())


def tokens_css(themes: dict[str, dict[str, str]], profile: str = "manual", font: str = "inter",
               design: str = "calm") -> str:
    """Return tokens.css: the roles of both themes, the type scale, the shape, and the Starlight mapping."""
    size = TYPE[profile]
    family = FONTS[font][0]
    scale = "\n".join([
        f"\t--ds-text-body: {_px(size['body'])};", f"\t--ds-text-lead: {_px(size['lead'])};",
        f"\t--ds-text-h1: {_px(size['h1-mobile'])};", f"\t--ds-text-h2: {_px(size['h2'])};",
        f"\t--ds-text-h3: {_px(size['h3'])};", f"\t--ds-text-small: {_px(size['small'])};",
        f"\t--ds-text-xs: {_px(size['xs'])};", f"\t--ds-text-display: {_px(size['h1-mobile'])};",
        f"\t--ds-text-code: {_px(size['code'])};", f"\t--ds-text-nav: {_px(size['nav'])};",
        f"\t--ds-text-table: {_px(size['table'])};", f"\t--ds-column: {_px(size['column'])};",
        f"\t--ds-para-gap: {_px(size['para-gap'])};",
    ] + [f"\t--ds-space-{n}: {_px(n * 4)};" for n in SPACE]
      + [f"\t--ds-leading-{name}: {value};" for name, value in LEADING.items()]
      + [f"\t--ds-weight-{name}: {value};" for name, value in WEIGHTS.items()])
    return f"""/* Design tokens of the docs site. Made by scaffold.py from design.md (profile {profile}).
   A brand changes the colour values and the font, never the roles or the scales.
   Frozen at G-design: verify.md keeps the SHA-256 of this file. */

:root {{
{_roles_css(themes["dark"], chr(9))}
{_starlight_css(True, chr(9))}
\t--sl-font: {family};
\t--sl-font-mono: {MONO};
\t--ds-font-display: {DISPLAY[design][0] if DISPLAY[design] else "var(--sl-font)"};
\t--sl-text-body: var(--ds-text-body);
\t--sl-line-height: var(--ds-leading-body);
\t--sl-line-height-headings: var(--ds-leading-heading);
\t--sl-text-h1: var(--ds-text-h1);
\t--sl-text-h2: var(--ds-text-h2);
\t--sl-text-h3: var(--ds-text-h3);
\t--sl-text-h4: 1.125rem;
\t--sl-text-code: var(--ds-text-code);
\t--sl-nav-height: 3.75rem;
\t--sl-sidebar-width: 17.5rem;
\t--sl-content-width: var(--ds-column);
{scale}
\t--ds-radius-control: {RADIUS[design][0]}px;
\t--ds-radius-block: {RADIUS[design][1]}px;
\t--ds-radius-card: {RADIUS[design][2]}px;
\t--ds-text-child: {_px(size['body'] + 2 if profile == 'developer' else 20)};
\t--ds-design: {design};
\t--ds-shadow-hover: none;
\t--ds-motion: 150ms;
}}

:root[data-theme='light'] {{
{_roles_css(themes["light"], chr(9))}
{_starlight_css(False, chr(9))}
\t--ds-shadow-hover: 0 1px 2px rgb(16 24 40 / 6%), 0 4px 12px rgb(16 24 40 / 8%);
}}

@media (min-width: 50rem) {{
\t:root {{
\t\t--ds-text-h1: {_px(size['h1'])};
\t\t--ds-text-display: {_px(size['display'])};
\t\t--sl-text-h1: var(--ds-text-h1);
\t\t--sl-text-h2: var(--ds-text-h2);
\t\t--sl-text-h3: var(--ds-text-h3);
\t\t--sl-nav-height: 3.75rem;
\t}}
}}

@media (prefers-reduced-motion: reduce) {{
\t:root {{
\t\t--ds-motion: 0ms;
\t}}
}}
"""


def tokens_json(themes: dict[str, dict[str, str]], profile: str = "manual", font: str = "inter",
                design: str = "calm") -> dict:
    """Return the DTCG copy of the tokens (format 2025.10: $value, $type, $description)."""
    def colours(theme: str) -> dict:
        return {role: {"$type": "color", "$value": value} for role, value in themes[theme].items()}

    size = TYPE[profile]
    return {
        "$description": f"Design tokens of the docs site, profile {profile}. Made by scaffold.py from design.md.",
        "color": {"light": colours("light"), "dark": colours("dark")},
        "font": {
            "body": {"$type": "fontFamily", "$value": [f.strip(" '") for f in FONTS[font][0].split(",")]},
            "code": {"$type": "fontFamily", "$value": [f.strip(" '") for f in MONO.split(",")]},
            "display": {"$type": "fontFamily",
                        "$value": [f.strip(" '") for f in (DISPLAY[design] or FONTS[font])[0].split(",")]},
        },
        "size": {key: {"$type": "dimension", "$value": {"value": value, "unit": "px"}}
                 for key, value in size.items()},
        "radius": {key: {"$type": "dimension", "$value": {"value": value, "unit": "px"}}
                   for key, value in zip(("control", "block", "card"), RADIUS[design])},
    }


def code_theme(roles: dict[str, str], kind: str) -> dict:
    """Return a VS Code colour theme for Expressive Code, made from the roles (design.md, section 3)."""
    def rule(scopes: list[str], colour: str, style: str = "") -> dict:
        settings = {"foreground": colour}
        if style:
            settings["fontStyle"] = style
        return {"scope": scopes, "settings": settings}

    return {
        "name": f"docs-site-{kind}", "type": kind,
        "colors": {"editor.background": roles["surface"], "editor.foreground": roles["text"],
                   "editor.selectionBackground": roles["accent-soft"]},
        "tokenColors": [
            {"settings": {"foreground": roles["text"]}},
            rule(["comment", "punctuation.definition.comment"], roles["muted"], "italic"),
            rule(["keyword", "storage", "storage.type", "keyword.operator.new", "variable.language",
                  "entity.name.tag", "support.type.property-name"], roles["accent"]),
            rule(["string", "string.quoted", "markup.inline.raw", "punctuation.definition.string"], roles["tip"]),
            rule(["constant.numeric", "constant.language", "constant.character", "support.constant",
                  "constant.other"], roles["caution"]),
            rule(["entity.name.function", "support.function", "meta.function-call", "entity.other.attribute-name",
                  "variable.function"], roles["fn"]),
            rule(["punctuation", "meta.brace", "keyword.operator"], roles["text"]),
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Derive the colour roles and check each contrast ratio.")
    parser.add_argument("--accent", default=DEFAULT_ACCENT, help="brand accent colour, for example #1F4FD1")
    parser.add_argument("--profile", choices=sorted(TYPE), default="manual")
    parser.add_argument("--font", choices=sorted(FONTS), default=None, help="body font (default: inter, warm: atkinson)")
    parser.add_argument("--design", choices=sorted(RADIUS), default="calm")
    parser.add_argument("--format", choices=("text", "css", "json", "report"), default="text",
                        help="report: each contrast pair of each theme with its ratio")
    args = parser.parse_args(argv)
    args.font = args.font or DESIGN_FONT[args.design]
    try:
        themes = palette(args.accent, args.design)
    except ValueError as exc:
        print(f"sitetokens: {exc}", file=sys.stderr)
        return 2
    if args.format == "css":
        print(tokens_css(themes, args.profile, args.font, args.design))
    elif args.format == "json":
        print(json.dumps(tokens_json(themes, args.profile, args.font, args.design), indent=2))
    elif args.format == "report":
        print("\n".join(report(themes)))
        print(warmest_hue(themes))
    else:
        for name, roles in themes.items():
            print(f"{name}: " + ", ".join(f"{role} {value}" for role, value in roles.items()))
    problems = check(themes)
    for line in problems:
        print(f"error: {line}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
