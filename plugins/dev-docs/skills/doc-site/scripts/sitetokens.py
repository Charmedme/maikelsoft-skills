#!/usr/bin/env python3
"""sitetokens: the colour roles, tokens.css, tokens.json, and the code theme of a docs site.

    python3 sitetokens.py --accent "#1F4FD1" [--profile manual|developer] [--font inter|atkinson]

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

# (L, C) in OKLCH for each neutral role: light theme, dark theme (design.md, section 3).
NEUTRALS = {
    "bg": ((0.995, 0.003), (0.175, 0.014)),
    "surface": ((0.975, 0.010), (0.215, 0.016)),
    "sunken": ((0.950, 0.014), (0.250, 0.018)),
    "border": ((0.890, 0.018), (0.340, 0.022)),
    "border-strong": ((0.600, 0.025), (0.560, 0.025)),
    "text": ((0.220, 0.025), (0.935, 0.010)),
    "muted": ((0.460, 0.030), (0.760, 0.022)),
}
# (L, C) of the roles that follow the accent hue. The values reproduce the defaults
# of the design file for the accent #1F4FD1.
ACCENT_ROLES = {
    "accent-dark": (0.7400, 0.1333),
    "accent-soft": ((0.9550, 0.0212), (0.2723, 0.0510)),
    "note-bg": ((0.9639, 0.0169), (0.2514, 0.0501)),
    "note-dark": (0.7953, 0.1027),
}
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
          ("fn", "surface", 4.5)]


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


def palette(accent: str = DEFAULT_ACCENT) -> dict[str, dict[str, str]]:
    """Return {"light": {role: hex}, "dark": {role: hex}} for one accent colour."""
    rgb = hex_to_rgb(accent)
    acc_l, acc_c, hue = rgb_to_oklch(rgb)
    tint = 0.0 if acc_c < 0.03 else 1.0  # a grey accent gets grey accent roles
    themes: dict[str, dict[str, str]] = {"light": {}, "dark": {}}
    for role, (light, dark) in NEUTRALS.items():
        themes["light"][role] = oklch_to_hex(light[0], light[1], hue)
        themes["dark"][role] = oklch_to_hex(dark[0], dark[1], hue)
    light, dark = themes["light"], themes["dark"]
    light["accent-soft"] = _role("accent-soft", 0, hue, tint)
    dark["accent-soft"] = _role("accent-soft", 1, hue, tint)
    light["accent"] = _fit(acc_l, acc_c, hue, [light["bg"], light["surface"], light["accent-soft"]], 4.5, -0.02)
    dark["accent"] = _fit(ACCENT_ROLES["accent-dark"][0], ACCENT_ROLES["accent-dark"][1] * tint, hue, [dark["bg"], dark["surface"], dark["accent-soft"]],
                          4.5, 0.02)
    light["on-accent"] = "#FFFFFF" if contrast("#FFFFFF", light["accent"]) >= 4.5 else light["text"]
    dark["on-accent"] = dark["bg"]
    light["note"], dark["note"] = light["accent"], oklch_to_hex(ACCENT_ROLES["note-dark"][0], ACCENT_ROLES["note-dark"][1] * tint, hue)
    light["note-bg"] = _role("note-bg", 0, hue, tint)
    dark["note-bg"] = _role("note-bg", 1, hue, tint)
    for kind, ((lf, lb), (df, db)) in STATUS.items():
        light[kind], light[kind + "-bg"], dark[kind], dark[kind + "-bg"] = lf, lb, df, db
    light["fn"] = _fit(0.47, 0.16 * tint, (hue + 60) % 360, [light["surface"]], 4.5, -0.02)
    dark["fn"] = _fit(0.80, 0.11 * tint, (hue + 60) % 360, [dark["surface"]], 4.5, 0.02)
    return themes


def check(themes: dict[str, dict[str, str]]) -> list[str]:
    """Return one line for each contrast ratio under its minimum."""
    problems = []
    for name, roles in themes.items():
        for fg, bg, minimum in RATIOS:
            ratio = contrast(roles[fg], roles[bg])
            if ratio < minimum:
                problems.append(f"{name}: {fg} on {bg} is {ratio:.2f}, needs {minimum}")
    return problems


# Type sizes in px for each profile (design.md, section 4).
TYPE = {
    "manual": {"body": 18, "lead": 20, "h1": 36, "h1-mobile": 30, "h2": 26, "h3": 21, "small": 15, "code": 15,
               "nav": 16, "table": 15, "column": 680, "para-gap": 20},
    "developer": {"body": 16, "lead": 18, "h1": 32, "h1-mobile": 28, "h2": 25, "h3": 20, "small": 14, "code": 14.5,
                  "nav": 15, "table": 14, "column": 720, "para-gap": 16},
}
FONTS = {
    "inter": ("'Inter Variable', 'Inter Fallback'", "@fontsource-variable/inter"),
    "atkinson": ("'Atkinson Hyperlegible Next Variable', 'Inter Fallback'",
                 "@fontsource-variable/atkinson-hyperlegible-next"),
}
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


def tokens_css(themes: dict[str, dict[str, str]], profile: str = "manual", font: str = "inter") -> str:
    """Return tokens.css: the roles of both themes, the type scale, the shape, and the Starlight mapping."""
    size = TYPE[profile]
    family = FONTS[font][0]
    scale = "\n".join([
        f"\t--ds-text-body: {_px(size['body'])};", f"\t--ds-text-lead: {_px(size['lead'])};",
        f"\t--ds-text-h1: {_px(size['h1-mobile'])};", f"\t--ds-text-h2: {_px(size['h2'])};",
        f"\t--ds-text-h3: {_px(size['h3'])};", f"\t--ds-text-small: {_px(size['small'])};",
        f"\t--ds-text-code: {_px(size['code'])};", f"\t--ds-text-nav: {_px(size['nav'])};",
        f"\t--ds-text-table: {_px(size['table'])};", f"\t--ds-column: {_px(size['column'])};",
        f"\t--ds-para-gap: {_px(size['para-gap'])};",
    ])
    return f"""/* Design tokens of the docs site. Made by scaffold.py from design.md (profile {profile}).
   A brand changes the colour values and the font, never the roles or the scales.
   Frozen at G-design: verify.md keeps the SHA-256 of this file. */

:root {{
{_roles_css(themes["dark"], chr(9))}
{_starlight_css(True, chr(9))}
\t--sl-font: {family};
\t--sl-font-mono: {MONO};
\t--sl-text-body: var(--ds-text-body);
\t--sl-line-height: 1.7;
\t--sl-line-height-headings: 1.2;
\t--sl-text-h1: var(--ds-text-h1);
\t--sl-text-h2: var(--ds-text-h2);
\t--sl-text-h3: var(--ds-text-h3);
\t--sl-text-h4: 1.125rem;
\t--sl-text-code: var(--ds-text-code);
\t--sl-nav-height: 3.75rem;
\t--sl-sidebar-width: 17.5rem;
\t--sl-content-width: var(--ds-column);
{scale}
\t--ds-radius-control: 6px;
\t--ds-radius-block: 8px;
\t--ds-radius-card: 12px;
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


def tokens_json(themes: dict[str, dict[str, str]], profile: str = "manual", font: str = "inter") -> dict:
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
        },
        "size": {key: {"$type": "dimension", "$value": {"value": value, "unit": "px"}}
                 for key, value in size.items()},
        "radius": {key: {"$type": "dimension", "$value": {"value": value, "unit": "px"}}
                   for key, value in (("control", 6), ("block", 8), ("card", 12))},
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
    parser.add_argument("--font", choices=sorted(FONTS), default="inter")
    parser.add_argument("--format", choices=("text", "css", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        themes = palette(args.accent)
    except ValueError as exc:
        print(f"sitetokens: {exc}", file=sys.stderr)
        return 2
    if args.format == "css":
        print(tokens_css(themes, args.profile, args.font))
    elif args.format == "json":
        print(json.dumps(tokens_json(themes, args.profile, args.font), indent=2))
    else:
        for name, roles in themes.items():
            print(f"{name}: " + ", ".join(f"{role} {value}" for role, value in roles.items()))
    problems = check(themes)
    for line in problems:
        print(f"error: {line}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
