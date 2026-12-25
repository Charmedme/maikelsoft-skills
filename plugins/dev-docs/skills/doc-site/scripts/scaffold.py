#!/usr/bin/env python3
"""scaffold: write the Starlight project of a docs site from a profile (doc-site, phase 2).

Usage:
    python3 scaffold.py --profile manual|developer --lang nl|en|both --out DIR
                        [--source nl|en] [--product NAME] [--title TITLE] [--accent HEX]
                        [--font inter|atkinson] [--site-url URL] [--version TEXT] [--owner NAME]
                        [--report-url URL] [--repo-url URL] [--meta DIR] [--pronoun je|u] [--samples]
                        [--openapi FILE] [--design calm|warm] [--variant NAME] [--pages DIR] [--dry-run] [--force]
                        [--today YYYY-MM-DD] [--meta-only]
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
the sidebar groups and their order follow its rows, a section of reader child stays a group of
its own (src/nav.json), and each old path of the column old_paths gets a redirect. The start page
comes from index.md of the set (--pages, the content folder, or docs/<set>/): the lead line, the
hero image, one card for each audience with its tasks, and the help line. --design warm gives the
warm look for consumer and family apps. --variant gives the site one design variant of assets/variants (its
colours, fonts, and shapes; references/variants.md). Owner, version, and the error link appear only when given. --pronoun sets the Dutch form of the
start page ("Waar begin je?" or "Waar begint u?"). Without it, the script reads the key
pronoun of style.md in --meta, else it takes "je".
--openapi (profile developer) adds the API reference page: Scalar inside the Starlight page
shell at /reference/api/ (and /<lang>/reference/api/), themed with the tokens, self-hosted.
scripts/copy-scalar.mjs copies the Scalar build and the OpenAPI file to public/ at each build,
so the OpenAPI file stays where it is and is never changed.
--meta-only (with --meta) writes again only the files that come from the doc set: the sidebar,
nav.json, search.json, the start page, and the 404 page. It keeps the fixes of the site and the
exclusions of sitecheck.json. Run it after a change to plan.md, index.md, or style.md.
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
import os
import pathlib
import re
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sitetokens  # noqa: E402
import site_variant as svariant  # noqa: E402
from scaffold_langs import LANG_CODE, extra_ui_strings, languages, locales, translate_sidebar  # noqa: E402
import scaffold_pages as pages  # noqa: E402
import scaffold_plan as splan  # noqa: E402
from scaffold_api import API_JS_KB, API_ROUTE, api_files, api_sidebar, api_start  # noqa: E402,F401

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
BASE = ASSETS / "base"

# The checkers that the CI of the site runs. They are copied from the scripts folder of the skill.
CHECKERS = ("doccheck.py", "pagecheck.py", "pagecheck_rules.py", "pagecheck_readers.py", "pagecheck_voice.py", "pagecheck_content.py", "pagecheck_states.py", "pagecheck_i18n.py",
            "mdxstrip.py", "sitecheck.py", "sitecheck_rules.py", "sitecheck_nav.py", "sitecheck_css.py", "sitebrowse.py", "sitebrowse_js.py",
            "sitebrowse_search.py", "sitebrowse_layout.py", "sitebrowse_sweep.py", "sitebrowse_chrome.py", "sitebrowse_page.py",
            "sitecheck_structure.py", "sitepublish.py", "pngcheck.py")
# --meta-only writes these files again after a change of plan.md or index.md, and no other file, so the
# fixes of a site (components, styles, the exclusions of sitecheck.json) stay (defect S4 of demo 2).
META_FILES = ("astro.config.mjs", "src/nav.json", "src/search.json")
# The fixes of one site go into src/styles/site.css: the scaffold writes it once and never again (D10 of run 2).
SITE_CSS = "site.css"
META_KEYS = ("plan", "task_test", "templates", "version")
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


def package_json(profile: str, product: str, versions: dict, openapi: bool = False,
                 fonts: list[str] | None = None) -> str:
    """Return package.json with the exact pins of versions.json (no ^ or ~). fonts: the font packages of the
    body font and the design (sitetokens.font_packages); without it, the fonts of the profile list."""
    pins = versions["packages"]
    names = versions["profiles"][profile] + (versions["profiles"]["openapi"] if openapi else [])
    if fonts is not None:
        names = [name for name in names if not name.startswith("@fontsource")] + fonts
    deps = {name: pins[name]["version"] for name in sorted(names)}
    copy = "node scripts/copy-scalar.mjs && " if openapi else ""
    dev = {name: pins[name]["version"] for name in sorted(versions["profiles"]["dev"])}
    data = {
        "name": pages.slug(product) + "-docs",
        "version": "0.0.0",
        "private": True,
        "type": "module",
        "scripts": {
            "dev": f"{copy}astro dev",
            "build": f"node scripts/check-i18n.mjs && {copy}astro build",
            "preview": "astro preview",
            "check": f"python3 scripts/sitecheck.py dist --profile {profile}",
        },
        "dependencies": deps,
        "devDependencies": dev,
        "engines": {"node": ">=22.12.0"},
    }
    return json.dumps(data, indent=2) + "\n"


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
    product = args.product = args.product or ("Planbord" if args.samples else "")  # Planbord: the sample product
    langs = languages(args.lang, args.source)
    look = svariant.look(args, versions["packages"])  # the base design, or the variant of --variant (variants.md)
    themes, font_packages = look.themes, look.font_packages
    files: dict[pathlib.Path, str | pathlib.Path] = {}
    notes: list[str] = []
    root = git_root(out)
    site_dir = out.relative_to(root).as_posix() if root else "."
    site_dir = site_dir if site_dir != "" else "."
    content = out / "src" / "content" / "docs"
    sample_files = pages.samples(args.profile, langs[0], content) if args.samples else {}
    page_values = page_values_of(args)
    plan_file, index_file = splan.meta_files(args, content, langs[0], ASSETS)
    plan_rows = splan.rows(render(plan_file.read_text(encoding="utf-8"), page_values, "plan.md")) if plan_file else []
    if plan_rows:  # the sidebar and previous and next follow plan.md (lesson 3)
        sections, nav = splan.sidebar(plan_rows, langs)
        translate_sidebar(sections, langs, content, plan_rows, nav["groups"])  # the titles of the translated pages
    else:
        sections, nav = pages.sidebar(args.profile, langs, content, set(sample_files)), {"readers": {}, "planned": []}
    start = None
    if args.profile == "manual" and index_file:
        start = splan.start_from_index(render(index_file.read_text(encoding="utf-8"), page_values, "index.md"))
    elif args.profile == "manual" and plan_rows:
        start = splan.start_from_plan(plan_rows)
    index_title = (start or {}).get("title") if index_file else None
    if not product:  # the title of index.md is "<product> handleiding" or "<product> manual"
        words = (index_title or "").rsplit(" ", 1)
        product = words[0] if len(words) == 2 and words[1].lower() in ("handleiding", "manual", "docs") else ""
        product = product or (root or out).name
        page_values["PRODUCT"] = args.product = product
    titles = {lang: args.title or (index_title if lang == langs[0] else splan.lang_title(index_file, lang))
              or pages.default_title(args.profile, lang, product) for lang in langs}
    if args.openapi:
        sections = api_sidebar(sections, langs)
    values = {
        "PROFILE": args.profile, "SITE_URL": args.site_url.rstrip("/"), "BASE": splan.base_path(args.site_url),
        "TITLE": json.dumps(titles[langs[0]] if len(langs) == 1 else titles, ensure_ascii=False),
        "LOCALES": json.dumps(locales(args.lang, args.source), ensure_ascii=False),
        "SIDEBAR": json.dumps(look.sidebar(sections), ensure_ascii=False, indent="\t").replace("\n", "\n\t\t\t"),
        "REDIRECTS": json.dumps(read_redirects(args.meta)),
        "LAST_UPDATED": "true" if args.profile == "developer" else "false",
        "EDIT_LINK": f"editLink: {{ baseUrl: {json.dumps(args.repo_url)} }},\n\t\t\t" if args.repo_url else "",
        "PLUGIN_IMPORTS": "import starlightLlmsTxt from 'starlight-llms-txt';\n" if args.profile == "developer" else "",
        "PLUGINS": ", starlightLlmsTxt()" if args.profile == "developer" else "",
        "SITE_DIR": site_dir,
        # The font stylesheets of the pinned packages, and the extra stylesheet of the warm design (site-rules.md, 6a).
        "FONT_CSS": "".join(f"'{name}/{sitetokens.FONT_CSS[name]}',\n\t\t\t\t" for name in font_packages),
        "DESIGN_CSS": ("\n\t\t\t\t'./src/styles/warm.css'," if args.design == "warm" else "") + look.css,
        "LAYOUT_CSS": look.layout_css, "COMPONENTS": look.components,  # the layout options (layout.md)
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
    light = themes["light"]
    files.update(look.files(out, args.profile, args.font, args.design))  # tokens.css, the code themes, tokens.json
    files[out / "src" / "styles" / SITE_CSS] = ("/* The fixes of this site (design rounds, a local style). scaffold.py writes this file once\n"
                                              "   and never again, also not with --force or --meta-only. */\n")
    files[out / "package.json"] = package_json(args.profile, product, versions, bool(args.openapi), font_packages)
    files[out / ".npmrc"] = "save-exact=true\nengine-strict=true\n"
    # /<lang>/404/ is the 404 page of a second language (pagefind: false). It is no content page.
    extra = [f"/{lang}/404/" for lang in langs[1:]]
    exclude = {check: list(extra) for check in ("A8", "A13", "A15", "A23")} if extra else {}
    config = {"exclude": exclude, "image_kb_warn": 300, "image_kb_fail": 600, "js_kb_warn": 200}
    if version := splan.version_info(args.meta, args.site_url, args.version):  # the banner of an old build (A42)
        nav["version"] = config["version"] = version
    nav["versions"] = splan.version_links(args.meta)  # the version picker of Footer.astro
    if plan_rows:  # sitecheck A29 and the screenshot set of B13 read these
        config["templates"] = splan.templates(plan_rows, nav.get("groups")) + [f"/{x}/" for x in langs[1:2]]  # D14
        if plan_file and args.meta:
            config["plan"] = os.path.relpath(plan_file.resolve(), out)
            if (args.meta / "task-test.md").is_file():
                config["task_test"] = os.path.relpath((args.meta / "task-test.md").resolve(), out)
    files[out / "src" / "nav.json"] = json.dumps(nav, indent=2, ensure_ascii=False) + "\n"
    files[out / "src" / "search.json"] = splan.search_json(BASE / "src" / "search.json", args.meta)
    if args.openapi:
        files.update(api_files(args, out, langs, page_values_of(args), render))
        routes = ["/" + API_ROUTE] + [f"/{lang}/{API_ROUTE}" for lang in langs[1:]]
        # Scalar writes its own h1 (A1), and the page is not in the search index (A15).
        for check in ("A1", "A15"):
            exclude[check] = exclude.get(check, []) + routes
        config["js_kb_routes"] = {route: API_JS_KB for route in routes}
        files[out / ".gitignore"] = (BASE / "_gitignore").read_text(encoding="utf-8") + "public/scalar/\npublic/openapi/\n"
    files[out / "sitecheck.json"] = json.dumps(config, indent=2) + "\n"
    files[out / "src" / "site.json"] = json.dumps({
        "product": product, "profile": args.profile, "design": args.design, "languages": langs,
        **look.site,
        "version": args.version or "", "owner": args.owner or "", "report_url": args.report_url or ""},
        indent=2, ensure_ascii=False) + "\n"
    logo = favicon(light.get("brand", light["accent"]), light.get("on-brand", light["on-accent"]))
    files[out / "public" / "favicon.svg"] = logo
    files[out / "public" / "robots.txt"] = (f"User-agent: *\nAllow: /\n\n"
                                           f"Sitemap: {args.site_url.rstrip('/')}/sitemap-index.xml\n")
    pronoun = args.pronoun or read_pronoun(args.meta)
    for index, lang in enumerate(langs):
        folder = content if index == 0 else content / lang
        prefix = "/" if index == 0 else f"/{lang}/"
        data = pages.start_data(args.profile, langs[0], args.samples)
        data = api_start(data, langs) if args.openapi else data
        if start:
            data = {**data, "start": start if index == 0 else splan.start_of(lang, prefix, start, index_file, lambda t: render(t, page_values, "index.md"))}
        data = {**data, "design": args.design,
                "topics": splan.topics(sections, prefix, nav.get("groups")) if plan_rows else []}
        files[folder / "index.mdx"] = splan.rebase_page(pages.start_page(args.profile, lang, titles[lang], page_values, data,
                                                                         prefix, pronoun), values["BASE"])
        files[folder / "404.mdx"] = splan.rebase_page(pages.not_found_page(args.profile, lang, page_values, data, prefix, pronoun, langs[1:] if index == 0 else ()), values["BASE"])
    if (content / "index.md").is_file():
        notes.append("src/content/docs/index.md exists: index.mdx replaces it. Remove index.md (git rm), "
                     "else the build has two start pages")
    if start is not None and not 8 <= splan.task_count(start) <= 12:
        notes.append(f"the start page has {splan.task_count(start)} task links: give 8 to 12 in index.md")
    for target, text in sample_files.items():
        files[target] = render(text.replace(" @@VERSION@@", "" if not args.version else " @@VERSION@@"),
                               {**page_values, "OWNER": args.owner or "Team Docs"}, target.name)
    for name in CHECKERS:
        found = next((folder / name for folder in CHECKER_SOURCES if (folder / name).is_file()), None)
        if found:
            files[out / "scripts" / name] = found
        else:
            notes.append(f"missing checker: {name} (copy it into scripts/ before the CI runs)")
    for code, text in extra_ui_strings(langs, BASE / "src" / "content" / "i18n").items():
        files[out / "src" / "content" / "i18n" / f"{code}.json"] = text
        notes.append(f"src/content/i18n/{code}.json is a copy of the English UI strings: translate it")
    if args.site_url == DEFAULT_SITE_URL:
        notes.append(f"--site-url is the example {DEFAULT_SITE_URL}: sitecheck.py --release fails on it (A30). "
                     "Ask the site URL in step 2, else write site_url = open in the Design table of style.md")
    return files, notes


def page_values_of(args: argparse.Namespace) -> dict[str, str]:
    """The values of the page templates. Owner and version only when the person gave them (lesson 14)."""
    return {"PRODUCT": args.product, "OWNER": args.owner or "", "TODAY": args.today, "VERSION": args.version or ""}


def meta_only(files: dict, out: pathlib.Path) -> dict:
    """Keep the files that follow plan.md and index.md. sitecheck.json keeps its other keys."""
    content = out / "src" / "content" / "docs"
    keep = {out / name for name in META_FILES}
    result = {p: d for p, d in files.items()
              if p in keep or (content in p.parents and p.name in ("index.mdx", "404.mdx") and p.parent in
                               (content, *[content / lang for lang in ("nl", "en")]))}
    config_path = out / "sitecheck.json"
    if not config_path.is_file():
        raise UsageError("--meta-only: sitecheck.json does not exist. Run scaffold.py without --meta-only first")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    fresh = json.loads(files[config_path])
    for key in META_KEYS:
        if key in fresh:
            config[key] = fresh[key]
    result[config_path] = json.dumps(config, indent=2) + "\n"
    return result


def write_plan(files: dict, out: pathlib.Path, force: bool, pages_too: bool = False) -> tuple[list[str], list[str]]:
    """Write the files. Return (written, kept). A page in src/content/docs is never overwritten,
    except the start page and the 404 page that the scaffold made, with --meta-only (pages_too)."""
    content = out / "src" / "content" / "docs"
    conflicts = [p for p in files if p.exists() and content not in p.parents and not force and p.name != SITE_CSS]
    if conflicts:
        raise UsageError("these files exist (use --force to overwrite): "
                         + ", ".join(str(p) for p in conflicts[:8]))
    written, kept = [], []
    for target, data in sorted(files.items()):
        if target.exists() and (target.name == SITE_CSS or content in target.parents and not (pages_too and _generated(target))):
            kept.append(str(target))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, pathlib.Path):
            shutil.copyfile(data, target)
        else:
            target.write_text(data, encoding="utf-8")
        written.append(str(target))
    return written, kept


def _generated(page: pathlib.Path) -> bool:
    """True for a start page or a 404 page that scaffold.py wrote (front matter type: start)."""
    return page.name in ("index.mdx", "404.mdx") and "\ntype: start\n" in page.read_text(encoding="utf-8")[:600]


def verify_fonts(site: pathlib.Path) -> list[str]:
    """Return one line for each font file that is missing or has another SHA-256."""
    problems = []
    pkg = site / "package.json"  # a site checks only the font packages that it installs
    used = set(json.loads(pkg.read_text(encoding="utf-8")).get("dependencies", {})) if pkg.is_file() else None
    for package, checks in load_versions()["fonts"].items():
        if used is not None and package not in used:
            continue
        for rel, expected in checks.items():
            path = site / "node_modules" / package / rel
            if not path.is_file():
                problems.append(f"missing: {path}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                problems.append(f"SHA-256 differs: {path}")
    return problems


DEFAULT_SITE_URL = "https://docs.example.com"


def install_size(versions: dict, profile: str, design: str, openapi: bool) -> int | None:
    """The measured number of packages with their dependencies (install_size of versions.json), or None."""
    sizes = versions.get("install_size", {})
    key = profile + ("+openapi" if openapi else "+warm" if design == "warm" else "")
    return sizes.get(key) or sizes.get(profile)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Write the Starlight project of a docs site from a profile.")
    ap.add_argument("--verify-fonts", type=pathlib.Path, metavar="DIR")
    ap.add_argument("--profile", choices=["manual", "developer"])
    ap.add_argument("--lang", help="nl, en, both (nl and en), or a comma list with the source first: nl,en,de")
    ap.add_argument("--source", choices=["nl", "en"], help="source language of more languages (default: the first)")
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--product", help="the product name (default: from index.md, else the Git folder name)")
    ap.add_argument("--title")
    ap.add_argument("--accent", default=sitetokens.DEFAULT_ACCENT)
    ap.add_argument("--font", choices=sorted(sitetokens.FONTS), default=None,
                    help="the body font (default: inter, with --design warm: atkinson)")
    ap.add_argument("--site-url", default=DEFAULT_SITE_URL)
    ap.add_argument("--version", help="the product version for the footer (default: none, so the footer shows none)")
    ap.add_argument("--owner", help="the owner of the doc set (default: none)")
    ap.add_argument("--report-url", help="the link to report an error (default: none, so no link)")
    ap.add_argument("--design", choices=["calm", "warm"], default="calm",
                    help="calm (default) or warm: illustration, icon cards, warmer palette (apps for families)")
    ap.add_argument("--variant", choices=svariant.names(), help="a design variant: its colours, fonts, and shapes "
                    "replace the look of the base design (references/variants.md); --accent and --font do not apply")
    ap.add_argument("--pages", type=pathlib.Path, help="the folder of the pages of the set, with index.md")
    ap.add_argument("--repo-url", help="the edit link base, for example https://github.com/org/repo/edit/main/docs-site/")
    ap.add_argument("--meta", type=pathlib.Path, help="the meta folder of the set (plan.md)")
    ap.add_argument("--pronoun", choices=["je", "u"], help="Dutch form of the start page (default: style.md, else je)")
    ap.add_argument("--samples", action="store_true", help="also write example pages for the visual review")
    ap.add_argument("--openapi", type=pathlib.Path, metavar="FILE",
                    help="profile developer: the OpenAPI file (JSON or YAML) of the API reference page")
    ap.add_argument("--meta-only", action="store_true",
                    help="write only astro.config.mjs, src/nav.json, the start and 404 pages, and the plan keys of "
                         "sitecheck.json, after a change of plan.md or index.md")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    args = ap.parse_args(argv)
    if args.verify_fonts is None and not (args.profile and args.lang and args.out):
        ap.error("--profile, --lang, and --out are required (or use --verify-fonts DIR)")
    codes = [c.strip() for c in (args.lang or "").split(",") if c.strip()] if args.lang != "both" else ["nl", "en"]
    if args.lang and not all(LANG_CODE.match(c) for c in codes):
        ap.error(f"--lang {args.lang}: give language codes such as nl, en, de, or both")
    if args.source and len(codes) < 2:
        ap.error("--source applies only to more than one language")
    if args.lang and (args.source or codes[0]) not in ("nl", "en"):
        ap.error("--lang: the source language (the first) is nl or en: the writing rules of doc-manual know these two")
    args.source = args.source or (codes[0] if codes else "nl")
    if args.openapi is not None:
        if args.profile != "developer":
            ap.error("--openapi applies only to --profile developer")
        if not args.openapi.is_file() or args.openapi.suffix.lower() not in (".json", ".yaml", ".yml"):
            ap.error(f"--openapi: {args.openapi} is not a .json, .yaml, or .yml file")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.verify_fonts is not None:
            problems = verify_fonts(args.verify_fonts) + svariant.verify_site(args.verify_fonts)
            for line in problems:
                print(f"error: {line}")
            print(f"{len(problems)} font problems.")
            return 1 if problems else 0
        files, notes = build_plan(args)
        out = args.out.resolve()
        if args.meta_only:
            files = meta_only(files, out)
        if args.dry_run:
            for target in sorted(files):
                print(target.relative_to(out) if out in target.parents else target)
            pkg = json.loads(files[out / "package.json"])
            count = len(pkg.get("dependencies", {})) + len(pkg.get("devDependencies", {}))
            total = install_size(load_versions(), args.profile, args.design, bool(args.openapi))
            print(f"{len(files)} files (dry run, nothing written). package.json: {count} packages with exact versions"
                  + (f", about {total} packages with their dependencies." if total else "."))
        else:
            written, kept = write_plan(files, out, args.force or args.meta_only, args.meta_only)
            print(f"{len(written)} files written to {out}, {len(kept)} pages kept.")
            if args.meta_only:  # D10: name each file that the run wrote again, so a fix in it is not lost silently
                print("written again: " + ", ".join(sorted(pathlib.Path(w).relative_to(out).as_posix() for w in written)))
        for note in notes:
            print(f"note: {note}")
    except (UsageError, ValueError) as exc:
        print(f"scaffold: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
