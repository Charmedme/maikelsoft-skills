#!/usr/bin/env python3
"""site_variant: the design variants of doc-site (assets/variants).

    python3 site_variant.py --list
    python3 site_variant.py --check [NAME ...]
    python3 site_variant.py --report NAME

A variant is one complete look of a docs site: tokens.json (the colour roles of both themes, the fonts,
the radii), variant.css (the font faces, the type scale, the skin tokens), and its font files. skin.css
puts the skin tokens on the parts of both profiles. scaffold.py and build_site.py take a variant with
--variant NAME; without it they keep the base design of sitetokens.py (look).

--check runs each check of a variant: the contrast list of sitetokens.py, the pairs of the extra roles,
the font files against their SHA-256, check A35 on the CSS, and the rule "skin only" (no width, no grid,
no breakpoint). --report prints each contrast pair with its ratio. references/variants.md has the rules.
Exit code: 0 pass, 1 a check fails, 2 bad usage. Python standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sitecheck_css  # noqa: E402
import sitetokens  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "variants"
KEY = "doc-site.variant"  # the key of the variant data in $extensions of tokens.json
NAME = re.compile(r"[a-z][a-z0-9-]{1,30}")
MAX_LINES = 500
# The extra roles of a variant and the ratio that each one keeps (WCAG 2.2 AA: text 4.5:1, a control border
# and a focus ring 3:1; body text 7:1 as in sitetokens.RATIOS). A pair applies when the variant has both roles.
PAIRS = [("text", "tip-bg", 7.0), ("text", "caution-bg", 7.0), ("text", "danger-bg", 7.0),
         ("link", "bg", 4.5), ("link", "surface", 4.5), ("link", "sunken", 4.5), ("link", "note-bg", 4.5),
         ("link", "tip-bg", 4.5), ("link", "caution-bg", 4.5), ("link", "danger-bg", 4.5), ("link", "sun-soft", 4.5),
         ("focus", "bg", 3.0), ("focus", "surface", 3.0), ("focus", "sunken", 3.0), ("focus", "accent-soft", 3.0),
         ("on-brand", "brand", 4.5),
         ("heading", "bg", 4.5), ("heading", "surface", 4.5), ("heading", "sunken", 4.5), ("heading", "sun-soft", 4.5),
         ("header-text", "header-bg", 7.0), ("header-muted", "header-bg", 4.5), ("header-accent", "header-bg", 4.5),
         ("header-border-strong", "header-bg", 3.0), ("header-focus", "header-bg", 3.0),
         ("header-text", "header-surface", 7.0), ("header-muted", "header-surface", 4.5),
         ("code-text", "code-bg", 7.0), ("code-muted", "code-bg", 4.5), ("code-kw", "code-bg", 4.5),
         ("code-str", "code-bg", 4.5), ("code-num", "code-bg", 4.5), ("code-fn", "code-bg", 4.5), ("code-bg", "bg", 1.08)]
USE_MIN = 4.5  # "uses" of tokens.json: the text role and the background role that the skin puts together
# Skin only: a variant sets no width, no grid, and no breakpoint (references/layout.md has the layout).
LAYOUT = re.compile(r"(?:^|[;{\s])(?:(?:min-|max-)?(?:width|inline-size)|grid(?:-[a-z-]+)?)\s*:"
                    r"|@media[^{]*(?:width|inline-size)|@container", re.I)
GENERIC = {"serif", "sans-serif", "monospace", "system-ui", "ui-serif", "ui-sans-serif", "ui-monospace"}


def names(root: pathlib.Path = ROOT) -> list[str]:
    """The variants: each folder of assets/variants with a tokens.json."""
    return sorted(p.name for p in root.iterdir() if (p / "tokens.json").is_file()) if root.is_dir() else []


def load(name: str, root: pathlib.Path = ROOT) -> dict:
    """Return tokens.json of a variant. The name comes from a person, so only a name of names() passes."""
    if not NAME.fullmatch(name or "") or name not in names(root):
        raise ValueError(f"--variant {name}: no such variant. The variants are: {', '.join(names(root)) or 'none'}")
    try:
        return json.loads((root / name / "tokens.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"variant {name}: cannot read tokens.json: {exc}") from exc


def themes(tokens: dict) -> dict[str, dict[str, str]]:
    """{"light": {role: hex}, "dark": {role: hex}}: the shape of sitetokens.palette, with the extra roles."""
    return {theme: {role: node["$value"] for role, node in tokens["color"][theme].items()} for theme in ("light", "dark")}


def _stack(tokens: dict, key: str) -> str:
    return ", ".join(f if f in GENERIC else f"'{f}'" for f in tokens["font"][key]["$value"])


def tokens_css(name: str, profile: str = "manual", design: str = "calm", root: pathlib.Path = ROOT) -> str:
    """tokens.css of a site with this variant: the roles, the fonts, and the radii of the variant in the
    file that sitetokens.tokens_css makes, so each other token keeps its one source."""
    tokens = load(name, root)
    css = sitetokens.tokens_css(themes(tokens), profile, "inter", design)
    swaps = {"--sl-font": _stack(tokens, "body"), "--sl-font-mono": _stack(tokens, "code"),
             "--ds-font-display": _stack(tokens, "display")}
    for key in ("control", "block", "card"):
        swaps[f"--ds-radius-{key}"] = f"{tokens['radius'][key]['$value']['value']:g}px"
    for prop, value in swaps.items():
        css, count = re.subn(rf"(?m)^(\t{re.escape(prop)}): [^;\n]*;$", lambda m, v=value: f"{m.group(1)}: {v};", css)
        if count != 1:
            raise ValueError(f"variant {name}: tokens.css has {count} lines for {prop}, 1 expected")
    return css.replace("Design tokens of the docs site.", f"Design tokens of the docs site, design variant {name}.", 1)


def tokens_json(name: str, profile: str = "manual", root: pathlib.Path = ROOT) -> dict:
    """The DTCG copy for a site: tokens.json of the variant with the sizes of one profile."""
    tokens = load(name, root)
    return {**tokens, "size": tokens["size"][profile]}


def code_themes(tokens: dict) -> dict[str, dict]:
    """The two themes for Expressive Code from the code roles of the variant (sitetokens.code_theme)."""
    all_roles, out = themes(tokens), {}
    for kind, r in all_roles.items():
        ground = r.get("code-bg", r["surface"])
        select = all_roles["dark" if sitetokens.luminance(ground) < 0.18 else "light"]["accent-soft"]  # a dark window
        out[kind] = sitetokens.code_theme({
            "surface": ground, "text": r.get("code-text", r["text"]), "muted": r.get("code-muted", r["muted"]),
            "accent": r.get("code-kw", r["accent"]), "tip": r.get("code-str", r["tip"]),
            "caution": r.get("code-num", r["caution"]), "fn": r.get("code-fn", r["fn"]), "accent-soft": select}, kind)
    return out


# The layout options of references/layout.md: each group with its values. The first value is the base layout.
LAYOUT_GROUPS = {"header": ("bar", "tabs"), "sidebar": ("list", "labels", "boxed", "tree"), "outline": ("rail", "inline"),
                 "density": ("standard", "compact", "spacious"), "hero": ("image", "text", "search", "none"),
                 "topics": ("columns", "rows", "blocks"), "cards": ("grid", "rows", "large"),
                 "title": ("plain", "rule"), "lead": ("normal", "large")}
LAYOUT_ROOT = ROOT.parent / "layout"
OPTION = re.compile(r"^/\* @option (\w+)=(\w+):[^\n]*\*/\n(.*?)(?=^/\* @option |\Z)", re.M | re.S)


def layout(tokens: dict | None) -> dict[str, str]:
    """The value of each layout group for a variant (the base layout without one). ValueError: an unknown name."""
    chosen = ((tokens or {}).get("$extensions", {}).get(KEY, {}).get("layout") or {})
    for group, value in chosen.items():
        if value not in LAYOUT_GROUPS.get(group, ()):
            raise ValueError(f"layout: {group}={value} is not an option of layout.md")
    return {group: chosen.get(group, values[0]) for group, values in LAYOUT_GROUPS.items()}


def layout_css(options: dict[str, str]) -> str:
    """The blocks of assets/layout/options.css for each value that is not the base value."""
    blocks = {(g, v): body for g, v, body in OPTION.findall((LAYOUT_ROOT / "options.css").read_text(encoding="utf-8"))}
    want = [(g, v) for g, v in options.items() if v != LAYOUT_GROUPS[g][0]]
    missing = [f"{g}={v}" for g, v in want if (g, v) not in blocks]
    if missing:
        raise ValueError("layout: options.css has no block for " + ", ".join(missing))
    return "".join(f"/* {g}={v} */\n{blocks[(g, v)].strip()}\n\n" for g, v in want)


def static_css(name: str, root: pathlib.Path = ROOT) -> str:
    """skin.css, variant.css, and the layout options for site.css of the static profile (fonts in /assets/fonts/)."""
    tokens = load(name, root)
    css = (root / "skin.css").read_text(encoding="utf-8") + "\n" + (root / name / "variant.css").read_text(encoding="utf-8")
    return re.sub(r"url\((['\"]?)fonts/", r"url(\1/assets/fonts/", css) + "\n" + layout_css(layout(tokens))


def font_files(name: str, root: pathlib.Path = ROOT) -> list[pathlib.Path]:
    """The font files of a variant with the licence file of each font."""
    load(name, root)
    return sorted(p for p in (root / name / "fonts").iterdir() if p.is_file())


class Look:
    """The look of one site: the base design (variant None) or a variant."""

    def __init__(self, roles: dict, font_packages: list[str], variant: str | None = None):
        self.themes, self.font_packages, self.variant = roles, font_packages, variant
        # The stylesheets of customCss: after the design stylesheets, before layout.css and site.css.
        self.css = "".join(f"\n\t\t\t\t'./src/styles/variant/{f}'," for f in ("skin.css", "variant.css")) if variant else ""
        self.layout = layout(load(variant) if variant else None)
        self.structure = layout_css(self.layout)  # after layout.css in customCss
        self.layout_css = "\n\t\t\t\t'./src/styles/structure.css'," if self.structure else ""
        self.components = "\n\t\t\t\tHeader: './src/components/Header.astro'," if self.layout["header"] == "tabs" else ""
        self.site = {"variant": variant, "layout": self.layout} if variant else {}  # keys of src/site.json

    def sidebar(self, sections: list) -> list:
        """The sidebar of astro.config.mjs. With the option sidebar=labels, each group is open."""
        def unfold(items: list) -> list:
            return [{**i, "collapsed": False, "items": unfold(i["items"])} if isinstance(i, dict) and "items" in i else i
                    for i in items]
        return unfold(sections) if self.layout["sidebar"] == "labels" else sections

    def files(self, out: pathlib.Path, profile: str, font: str, design: str) -> dict:
        """{target: text or source file}: tokens.css, the code themes, tokens.json, and the files of the variant."""
        styles, t = out / "src" / "styles", self.themes

        def dump(data: dict) -> str:
            return json.dumps(data, indent=2) + "\n"
        if not self.variant:
            return {styles / "tokens.css": sitetokens.tokens_css(t, profile, font, design),
                    styles / "code-light.json": dump(sitetokens.code_theme(t["light"], "light")),
                    styles / "code-dark.json": dump(sitetokens.code_theme(t["dark"], "dark")),
                    out / "tokens.json": dump(sitetokens.tokens_json(t, profile, font, design))}
        code = code_themes(load(self.variant))
        files = {styles / "tokens.css": tokens_css(self.variant, profile, design),
                 styles / "code-light.json": dump(code["light"]), styles / "code-dark.json": dump(code["dark"]),
                 out / "tokens.json": dump(tokens_json(self.variant, profile)),
                 styles / "variant" / "skin.css": ROOT / "skin.css",
                 styles / "variant" / "variant.css": ROOT / self.variant / "variant.css"}
        for path in font_files(self.variant):
            files[styles / "variant" / "fonts" / path.name] = path
        if self.structure:
            files[styles / "structure.css"] = self.structure
        if self.components:
            files[out / "src" / "components" / "Header.astro"] = LAYOUT_ROOT / "Header.astro"
        return files


def look(args, pins: dict) -> Look:
    """The look that the options of scaffold.py ask for. ValueError: a bad option or a failed check."""
    variant = getattr(args, "variant", None)
    if variant:
        if args.font:
            raise ValueError("--font does not apply with --variant: a variant has its own fonts")
        problems = check(variant)
        if problems:
            raise ValueError(f"variant {variant}: " + "; ".join(problems[:6]))
        return Look(themes(load(variant)), [], variant)
    args.font = args.font or sitetokens.DESIGN_FONT[args.design]
    packages = sitetokens.font_packages(args.font, args.design)
    for package in packages:
        if package not in pins:
            raise ValueError(f"--font {args.font}: pin {package} in assets/versions.json first (step 3)")
    roles = sitetokens.palette(args.accent, args.design)
    problems = sitetokens.check(roles)
    if problems:
        raise ValueError("contrast: " + "; ".join(problems))
    return Look(roles, packages)


def _pairs(tokens: dict, theme: str, roles: dict) -> list[tuple[str, str, float]]:
    uses = tokens.get("$extensions", {}).get(KEY, {}).get("uses", {}).get(theme, {})
    return [p for p in PAIRS if p[0] in roles and p[1] in roles] + [(fg, bg, USE_MIN) for fg, bg in uses.values()]


def report(name: str, root: pathlib.Path = ROOT) -> list[str]:
    """One line for each contrast pair of each theme: the list of sitetokens.py, then the extra pairs."""
    tokens = load(name, root)
    roles = themes(tokens)
    lines = sitetokens.report(roles) + [sitetokens.warmest_hue(roles)]
    for theme, r in roles.items():
        for fg, bg, minimum in _pairs(tokens, theme, r):
            ratio = sitetokens.contrast(r[fg], r[bg])
            lines.append(f"{theme:5} {fg:>20} on {bg:<14} {r[fg]} {r[bg]} {ratio:5.2f} (min {minimum}) "
                         f"{'pass' if ratio >= minimum else 'FAIL'}")
    return lines


def font_problems(tokens: dict, folder: pathlib.Path) -> list[str]:
    """One line for each font file or licence file that is missing or has another SHA-256."""
    problems = []
    for family, font in tokens.get("$extensions", {}).get(KEY, {}).get("fonts", {}).items():
        if not (folder / pathlib.Path(font["licence-file"]).name).is_file():
            problems.append(f"{family}: the licence file {font['licence-file']} is missing")
        for file_name, expected in font["files"].items():
            path = folder / file_name
            if not path.is_file():
                problems.append(f"missing: {path}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                problems.append(f"SHA-256 differs: {path}")
    return problems


def verify_site(site: pathlib.Path) -> list[str]:
    """scaffold.py --verify-fonts: the font files of a site with a variant against tokens.json of the variant."""
    try:
        name = json.loads((site / "src" / "site.json").read_text(encoding="utf-8")).get("variant")
    except (OSError, json.JSONDecodeError):
        return []
    return font_problems(load(name), site / "src" / "styles" / "variant" / "fonts") if name else []


def check(name: str, root: pathlib.Path = ROOT) -> list[str]:
    """Return one line for each problem of a variant: roles, contrast, fonts, and CSS. An empty list passes."""
    tokens = load(name, root)
    roles, problems = themes(tokens), []
    need = {role for pair in sitetokens.RATIOS for role in pair[:2]} | set(sitetokens.NEUTRALS)
    for theme, r in roles.items():
        problems += [f"{theme}: the role {role} is missing" for role in sorted(need - set(r))]
        problems += [f"{theme}: {role} is not a hex colour: {value}" for role, value in r.items()
                     if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(value))]
    if set(roles["light"]) != set(roles["dark"]):
        problems.append("light and dark do not have the same roles: "
                        + ", ".join(sorted(set(roles["light"]) ^ set(roles["dark"]))))
    if problems:
        return problems
    problems += sitetokens.check(roles)
    for theme, r in roles.items():
        for fg, bg, minimum in _pairs(tokens, theme, r):
            if fg not in r or bg not in r:
                problems.append(f"{theme}: uses names the role {fg if fg not in r else bg}, and the variant does not have it")
            elif sitetokens.contrast(r[fg], r[bg]) < minimum:
                problems.append(f"{theme}: {fg} on {bg} is {sitetokens.contrast(r[fg], r[bg]):.2f}, needs {minimum}")
    folder = root / name
    problems += font_problems(tokens, folder / "fonts")
    listed = {f for font in tokens.get("$extensions", {}).get(KEY, {}).get("fonts", {}).values() for f in font["files"]}
    problems += [f"fonts/{p.name} is not in tokens.json" for p in sorted((folder / "fonts").glob("*.woff2")) if p.name not in listed]
    sheets = {"skin.css": root / "skin.css", "variant.css": folder / "variant.css", "tokens.json": folder / "tokens.json"}
    text = {label: path.read_text(encoding="utf-8") if path.is_file() else "" for label, path in sheets.items()}
    for label, body in text.items():
        if not body:
            problems.append(f"{label} is missing")
        if body.count("\n") >= MAX_LINES:
            problems.append(f"{label} has {body.count(chr(10))} lines, fewer than {MAX_LINES} allowed")
        if re.search(r"https?:|//[a-z0-9]", body, re.I):
            problems.append(f"{label} names another host: a variant loads each file from the own site")
    for label in ("skin.css", "variant.css"):
        bare = re.sub(r"/\*.*?\*/", "", text[label], flags=re.DOTALL)
        problems += [f"{label}: '{m.group(0).strip()[:40]}' is layout, and a variant is skin only" for m in LAYOUT.finditer(bare)]
    for url in re.findall(r"url\(['\"]?([^'\")]+)", text["variant.css"]):
        if not url.startswith("fonts/") or url[6:] not in listed:
            problems.append(f"variant.css loads {url}, which is not a font file of tokens.json")
    try:  # the layout options of the variant, and A35 on their rules too
        structure = layout_css(layout(tokens))
    except ValueError as exc:
        return problems + [str(exc)]
    problems += [f"A35 line {line}: {message}" for line, _, _, message in
                 sitecheck_css.check_css(text["skin.css"] + "\n" + text["variant.css"] + "\n" + structure)]
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="List and check the design variants of doc-site.")
    ap.add_argument("--list", action="store_true", help="the name and the use of each variant")
    ap.add_argument("--check", nargs="*", metavar="NAME", help="check these variants (each variant without a name)")
    ap.add_argument("--report", metavar="NAME", help="each contrast pair of one variant with its ratio")
    args = ap.parse_args(argv)
    try:
        if args.report:
            lines = report(args.report)
            print("\n".join(lines))
            return 1 if any(line.endswith("FAIL") for line in lines) else 0
        if args.check is not None:
            total = 0
            for name in args.check or names():
                problems = check(name)
                total += len(problems)
                print("\n".join(f"{name}: error: {line}" for line in problems) if problems else f"{name}: pass")
            return 1 if total else 0
        for name in names():
            print(f"{name}: {load(name).get('$extensions', {}).get(KEY, {}).get('best-for', '')}")
    except ValueError as exc:
        print(f"site_variant: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
