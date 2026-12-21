#!/usr/bin/env python3
"""scaffold: write the Starlight project of a docs site from a profile (doc-site, phase 2).

Usage:
    python3 scaffold.py --profile manual|developer --lang nl|en|both --out DIR
                        [--source nl|en] [--product NAME] [--title TITLE] [--accent HEX]
                        [--font inter|atkinson] [--site-url URL] [--version TEXT] [--owner NAME]
                        [--report-url URL] [--repo-url URL] [--meta DIR] [--pronoun je|u] [--samples]
                        [--dry-run] [--force] [--today YYYY-MM-DD]
    python3 scaffold.py --verify-fonts DIR

The script reads the templates in ../assets/ and writes:
    astro.config.mjs, ec.config.mjs, package.json (exact pins of assets/versions.json),
    .npmrc, .gitignore, sitecheck.json, tokens.json, src/ (content schema, route middleware,
    components, styles with tokens.css, i18n strings), public/ (favicon, robots.txt),
    scripts/ (the checkers), the start page and the 404 page of each language, and the
    CI workflows docs.yml and docs-links.yml. The workflows go into .github/workflows/
    of the Git repository of DIR, else into DIR/.github/workflows/.
--samples also writes example pages (how-to, process or concept, reference) with
status: draft, for the visual review of step 7. --meta reads plan.md of a doc set:
each old path of the column old_paths gets a redirect. --pronoun sets the Dutch form of the
start page ("Waar begin je?" or "Waar begint u?"). Without it, the script reads the key
pronoun of style.md in --meta, else it takes "je".
--dry-run writes nothing and prints the file list. The script never overwrites a page
in src/content/docs/. It overwrites another existing file only with --force.
--verify-fonts checks the SHA-256 of the font files in DIR/node_modules against
assets/versions.json. Python standard library only.
Exit code: 0 done, 1 a font file does not match, 2 bad usage or a missing asset.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sitetokens  # noqa: E402
import scaffold_pages as pages  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
BASE = ASSETS / "base"
LANG_LABEL = {"nl": "Nederlands", "en": "English"}
# The checkers that the CI of the site runs. They are copied from the scripts folder of the skill.
CHECKERS = ("doccheck.py", "pagecheck.py", "pagecheck_rules.py", "mdxstrip.py",
            "sitecheck.py", "sitecheck_rules.py", "sitebrowse.py")
CHECKER_SOURCES = (HERE, HERE.parents[2] / "shared", HERE.parents[4] / "shared")
PLACEHOLDER = re.compile(r"@@([A-Z_]+)@@")


class UsageError(Exception):
    """A bad option, a missing asset, or a file that the run must not overwrite."""


def render(text: str, values: dict[str, str], name: str) -> str:
    """Replace each @@KEY@@. A key without a value is an error, so no marker reaches the site."""
    def one(match: re.Match) -> str:
        key = match.group(1)
        if key not in values:
            raise UsageError(f"{name}: no value for @@{key}@@")
        return values[key]
    return PLACEHOLDER.sub(one, text)


def load_versions() -> dict:
    path = ASSETS / "versions.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(f"cannot read {path}: {exc}") from exc


def package_json(profile: str, product: str, versions: dict) -> str:
    """Return package.json with the exact pins of versions.json (no ^ or ~)."""
    pins = versions["packages"]
    deps = {name: pins[name]["version"] for name in sorted(versions["profiles"][profile])}
    dev = {name: pins[name]["version"] for name in sorted(versions["profiles"]["dev"])}
    data = {
        "name": pages.slug(product) + "-docs",
        "version": "0.0.0",
        "private": True,
        "type": "module",
        "scripts": {
            "dev": "astro dev",
            "build": "node scripts/check-i18n.mjs && astro build",
            "preview": "astro preview",
            "check": f"python3 scripts/sitecheck.py dist --profile {profile}",
        },
        "dependencies": deps,
        "devDependencies": dev,
        "engines": {"node": ">=22.12.0"},
    }
    return json.dumps(data, indent=2) + "\n"


def locales(lang: str, source: str) -> dict:
    if lang != "both":
        return {"root": {"label": LANG_LABEL[lang], "lang": lang}}
    other = "en" if source == "nl" else "nl"
    return {"root": {"label": LANG_LABEL[source], "lang": source}, other: {"label": LANG_LABEL[other], "lang": other}}


def languages(lang: str, source: str) -> list[str]:
    return [source, "en" if source == "nl" else "nl"] if lang == "both" else [lang]


def git_root(path: pathlib.Path) -> pathlib.Path | None:
    for folder in [path, *path.parents]:
        if (folder / ".git").exists():
            return folder
    return None


def read_redirects(meta: pathlib.Path | None) -> dict[str, str]:
    """Return {old URL: new URL} from the columns path and old_paths of plan.md (table Pages)."""
    if meta is None:
        return {}
    plan = meta / "plan.md"
    if not plan.is_file():
        raise UsageError(f"--meta: {plan} does not exist")
    redirects: dict[str, str] = {}
    for row in pages.table(plan.read_text(encoding="utf-8"), "Pages"):
        new = pages.url(row.get("path", ""))
        for old in (row.get("old_paths") or "").split(","):
            if old.strip() and new:
                redirects[pages.url(old.strip())] = new
    return redirects


def read_pronoun(meta: pathlib.Path | None) -> str:
    """Return the pronoun (je or u) of the Decisions table of style.md in the meta folder, else je."""
    style = meta / "style.md" if meta else None
    if style is None or not style.is_file():
        return "je"
    for row in pages.table(style.read_text(encoding="utf-8"), "Decisions"):
        if row.get("key") == "pronoun" and row.get("value", "").lower() in ("je", "u"):
            return row["value"].lower()
    return "je"


def favicon(accent: str, on_accent: str) -> str:
    """The favicon and logo mark: a rounded square in the accent with the task path motif (three steps)."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="32" height="32">'
            f'<rect width="32" height="32" rx="8" fill="{accent}"/>'
            f'<path d="M9 22 L16 16 L23 10" stroke="{on_accent}" stroke-width="2" stroke-linecap="round" '
            f'opacity="0.55" fill="none"/>'
            f'<circle cx="9" cy="22" r="3" fill="{on_accent}"/><circle cx="16" cy="16" r="3" fill="{on_accent}"/>'
            f'<circle cx="23" cy="10" r="3" fill="{on_accent}"/></svg>\n')


def action_values(versions: dict) -> dict[str, str]:
    values = {}
    for name, pin in versions["actions"].items():
        key = name.split("/")[-1].upper().replace("-", "_")
        values[f"SHA_{key}"], values[f"VER_{key}"] = pin["sha"], pin["version"]
    return values


def build_plan(args: argparse.Namespace) -> tuple[dict[pathlib.Path, str | pathlib.Path], list[str]]:
    """Return ({target path: text or source file}, notes). Nothing is written here."""
    versions = load_versions()
    out = args.out.resolve()
    product = args.product
    langs = languages(args.lang, args.source)
    font_package = sitetokens.FONTS[args.font][1]
    if font_package not in versions["packages"]:
        raise UsageError(f"--font {args.font}: pin {font_package} in assets/versions.json first (step 3)")
    themes = sitetokens.palette(args.accent)
    problems = sitetokens.check(themes)
    if problems:
        raise UsageError("contrast: " + "; ".join(problems))
    files: dict[pathlib.Path, str | pathlib.Path] = {}
    notes: list[str] = []
    root = git_root(out)
    site_dir = out.relative_to(root).as_posix() if root else "."
    site_dir = site_dir if site_dir != "" else "."
    titles = {lang: args.title or pages.default_title(args.profile, lang, product) for lang in langs}
    content = out / "src" / "content" / "docs"
    sample_files = pages.samples(args.profile, langs[0], content) if args.samples else {}
    sections = pages.sidebar(args.profile, langs, content, set(sample_files))
    values = {
        "PROFILE": args.profile, "SITE_URL": args.site_url.rstrip("/"),
        "TITLE": json.dumps(titles[langs[0]] if len(langs) == 1 else titles, ensure_ascii=False),
        "LOCALES": json.dumps(locales(args.lang, args.source), ensure_ascii=False),
        "SIDEBAR": json.dumps(sections, ensure_ascii=False, indent="\t").replace("\n", "\n\t\t\t"),
        "REDIRECTS": json.dumps(read_redirects(args.meta)),
        "LAST_UPDATED": "true" if args.profile == "developer" else "false",
        "EDIT_LINK": f"editLink: {{ baseUrl: {json.dumps(args.repo_url)} }},\n\t\t\t" if args.repo_url else "",
        "PLUGIN_IMPORTS": "import starlightLlmsTxt from 'starlight-llms-txt';\n" if args.profile == "developer" else "",
        "PLUGINS": ", starlightLlmsTxt()" if args.profile == "developer" else "",
        "SITE_DIR": site_dir,
        "PAGECHECK_PROFILE": "developer" if args.profile == "developer" else "end-user",
        "PLAYWRIGHT_PY": versions["tools"]["playwright"]["version"],
        "LYCHEE": versions["tools"]["lychee"]["version"],
        **action_values(versions),
    }
    for src in sorted(BASE.rglob("*")):
        if not src.is_file() or "__pycache__" in src.parts:
            continue
        rel = src.relative_to(BASE)
        name = rel.as_posix()
        if name == "_gitignore":
            files[out / ".gitignore"] = src
        elif name.startswith(".github/workflows/"):
            target_root = root or out
            files[target_root / ".github" / "workflows" / rel.name.removesuffix(".tmpl")] = render(
                src.read_text(encoding="utf-8"), values, name)
        elif name.endswith(".tmpl"):
            files[out / name.removesuffix(".tmpl")] = render(src.read_text(encoding="utf-8"), values, name)
        else:
            files[out / rel] = src
    light, dark = themes["light"], themes["dark"]
    files[out / "src" / "styles" / "tokens.css"] = sitetokens.tokens_css(themes, args.profile, args.font)
    files[out / "src" / "styles" / "code-light.json"] = json.dumps(sitetokens.code_theme(light, "light"), indent=2) + "\n"
    files[out / "src" / "styles" / "code-dark.json"] = json.dumps(sitetokens.code_theme(dark, "dark"), indent=2) + "\n"
    files[out / "tokens.json"] = json.dumps(sitetokens.tokens_json(themes, args.profile, args.font), indent=2) + "\n"
    files[out / "package.json"] = package_json(args.profile, product, versions)
    files[out / ".npmrc"] = "save-exact=true\nengine-strict=true\n"
    # Starlight makes a fallback page /<lang>/404/ from the root 404 page. It is no content page.
    extra = [f"/{lang}/404/" for lang in langs[1:]]
    exclude = {check: extra for check in ("A8", "A13", "A15", "A23")} if extra else {}
    files[out / "sitecheck.json"] = json.dumps({"exclude": exclude, "image_kb_warn": 300, "image_kb_fail": 600,
                                                "js_kb_warn": 200}, indent=2) + "\n"
    files[out / "src" / "site.json"] = json.dumps({
        "product": product, "profile": args.profile, "languages": langs, "version": args.version,
        "owner": args.owner, "report_url": args.report_url}, indent=2, ensure_ascii=False) + "\n"
    logo = favicon(light["accent"], light["on-accent"])
    files[out / "public" / "favicon.svg"] = logo
    files[out / "public" / "robots.txt"] = (f"User-agent: *\nAllow: /\n\n"
                                           f"Sitemap: {args.site_url.rstrip('/')}/sitemap-index.xml\n")
    page_values = {"PRODUCT": product, "OWNER": args.owner, "TODAY": args.today, "VERSION": args.version}
    pronoun = args.pronoun or read_pronoun(args.meta)
    for index, lang in enumerate(langs):
        folder = content if index == 0 else content / lang
        prefix = "/" if index == 0 else f"/{lang}/"
        start = pages.start_data(args.profile, langs[0], args.samples)
        files[folder / "index.mdx"] = pages.start_page(args.profile, lang, titles[lang], page_values, start, prefix,
                                                     pronoun)
        if index == 0:
            files[folder / "404.mdx"] = pages.not_found_page(args.profile, lang, page_values, start, prefix, pronoun)
    for target, text in sample_files.items():
        files[target] = render(text, page_values, target.name)
    for name in CHECKERS:
        found = next((folder / name for folder in CHECKER_SOURCES if (folder / name).is_file()), None)
        if found:
            files[out / "scripts" / name] = found
        else:
            notes.append(f"missing checker: {name} (copy it into scripts/ before the CI runs)")
    if args.site_url == DEFAULT_SITE_URL:
        notes.append(f"--site-url is the example {DEFAULT_SITE_URL}: set the real URL for the sitemap")
    return files, notes


def write_plan(files: dict, out: pathlib.Path, force: bool) -> tuple[list[str], list[str]]:
    """Write the files. Return (written, kept). A page in src/content/docs is never overwritten."""
    content = out / "src" / "content" / "docs"
    conflicts = [p for p in files if p.exists() and content not in p.parents and not force]
    if conflicts:
        raise UsageError("these files exist (use --force to overwrite): "
                         + ", ".join(str(p) for p in conflicts[:8]))
    written, kept = [], []
    for target, data in sorted(files.items()):
        if target.exists() and content in target.parents:
            kept.append(str(target))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, pathlib.Path):
            shutil.copyfile(data, target)
        else:
            target.write_text(data, encoding="utf-8")
        written.append(str(target))
    return written, kept


def verify_fonts(site: pathlib.Path) -> list[str]:
    """Return one line for each font file that is missing or has another SHA-256."""
    problems = []
    for package, checks in load_versions()["fonts"].items():
        for rel, expected in checks.items():
            path = site / "node_modules" / package / rel
            if not path.is_file():
                problems.append(f"missing: {path}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                problems.append(f"SHA-256 differs: {path}")
    return problems


DEFAULT_SITE_URL = "https://docs.example.com"


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Write the Starlight project of a docs site from a profile.")
    ap.add_argument("--verify-fonts", type=pathlib.Path, metavar="DIR")
    ap.add_argument("--profile", choices=["manual", "developer"])
    ap.add_argument("--lang", choices=["nl", "en", "both"])
    ap.add_argument("--source", choices=["nl", "en"], help="source language of --lang both (default nl)")
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--product", default="Planbord")
    ap.add_argument("--title")
    ap.add_argument("--accent", default=sitetokens.DEFAULT_ACCENT)
    ap.add_argument("--font", choices=sorted(sitetokens.FONTS), default="inter")
    ap.add_argument("--site-url", default=DEFAULT_SITE_URL)
    ap.add_argument("--version", default="1.0")
    ap.add_argument("--owner", default="Team Docs")
    ap.add_argument("--report-url", default="mailto:docs@example.com")
    ap.add_argument("--repo-url", help="the edit link base, for example https://github.com/org/repo/edit/main/docs-site/")
    ap.add_argument("--meta", type=pathlib.Path, help="the meta folder of the set (plan.md)")
    ap.add_argument("--pronoun", choices=["je", "u"], help="Dutch form of the start page (default: style.md, else je)")
    ap.add_argument("--samples", action="store_true", help="also write example pages for the visual review")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    args = ap.parse_args(argv)
    if args.verify_fonts is None and not (args.profile and args.lang and args.out):
        ap.error("--profile, --lang, and --out are required (or use --verify-fonts DIR)")
    if args.source and args.lang != "both":
        ap.error("--source applies only to --lang both")
    args.source = args.source or (args.lang if args.lang in ("nl", "en") else "nl")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.verify_fonts is not None:
            problems = verify_fonts(args.verify_fonts)
            for line in problems:
                print(f"error: {line}")
            print(f"{len(problems)} font problems.")
            return 1 if problems else 0
        files, notes = build_plan(args)
        out = args.out.resolve()
        if args.dry_run:
            for target in sorted(files):
                print(target.relative_to(out) if out in target.parents else target)
            pkg = json.loads(files[out / "package.json"])
            count = len(pkg.get("dependencies", {})) + len(pkg.get("devDependencies", {}))
            print(f"{len(files)} files (dry run, nothing written). package.json: {count} packages with exact versions.")
        else:
            written, kept = write_plan(files, out, args.force)
            print(f"{len(written)} files written to {out}, {len(kept)} pages kept.")
        for note in notes:
            print(f"note: {note}")
    except (UsageError, ValueError) as exc:
        print(f"scaffold: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
