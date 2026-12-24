#!/usr/bin/env python3
"""build_site: the static profile of doc-site. A docs site without Node, with the Python standard library.

Usage:
    python3 build_site.py --pages docs/manual --meta docs/_meta/manual --out docs-site
                          [--profile manual|developer] [--lang nl|en] [--title TEXT] [--product NAME]
                          [--accent HEX] [--design calm|warm] [--variant NAME] [--site-url URL] [--version TEXT]
                          [--report-url URL] [--fonts DIR] [--drafts] [--samples] [--force] [--today YYYY-MM-DD]

Use it when the project allows no Node toolchain, with one language and fewer than about 60 pages
(references/profiles.md). It reads the Markdown pages of the set (--pages; the start page is --start, else
index.md, else 00-start.md or another name of foreignset.py with a warning) and plan.md of --meta, and writes into --out: dist/ (the site), nav.json (the sidebar from
plan.md), sitecheck.json (the templates, plan, and task test for the checks), tokens.css, and
tokens.json. The site has the design system of site-rules.md, light and dark, print styles, the
picture pair of diagram.py, and a stdlib search index with the Pagefind file names and API
(site_search.py), so that sitecheck.py and sitebrowse.py check it as they check a Starlight site.
A page with status draft is left out, unless --drafts. --fonts is a folder with the woff2 files of
the pinned @fontsource-variable packages; build_site.py checks their SHA-256 against
assets/versions.json. --variant gives the site one design variant of assets/variants with its own fonts
(references/variants.md). --samples builds the sample manual of assets/samples/ (the visual review); the
filled sample set goes into sample-set/ of --out.
A foreign set (not made by doc-manual) works too: foreignset.py maps its front matter keys and type values
(the Decisions fm_map and type_map of style.md come first), a page without a title takes its H1 with a
warning, and a blockquote callout ("> **Let op**") renders as a callout. One warning line for each missing
front matter field gives the count of pages. images.md of --meta (kind screenshot or mockup) marks a screen
image; without a row, a name with -2x or @2x, or a screenshots/ folder, marks it.
Needs scaffold_pages.py, scaffold_plan.py, sitetokens.py, site_markdown.py, site_search.py, site_html.py,
site_theme.py, sitecheck_rules.py, and foreignset.py in its folder. Exit code: 0 built, 1 a missing image, a
font file that does not match, or a page without a title and an H1, 2 bad usage or a failed contrast ratio.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scaffold_pages as sp  # noqa: E402
import scaffold_plan as plan  # noqa: E402
import site_markdown as smd  # noqa: E402
import site_search as search  # noqa: E402
import site_html as sh  # noqa: E402
import site_theme as theme  # noqa: E402
import sitetokens  # noqa: E402
import site_variant as svariant  # noqa: E402
import foreignset  # noqa: E402
from sitecheck_rules import TYPES  # noqa: E402  (the types of page-types.md, check A19)

ASSETS = HERE.parent / "assets"
MARKER = ".build_site"
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="{a}"/>'
           '<path d="M9 22 15 16M17 14l6-6" stroke="#fff" stroke-width="3" stroke-linecap="round"/></svg>\n')
SCREEN_KINDS = {"screenshot", "mockup", "screen"}  # the kinds of images.md that show a screen (ds-figure--screen)
FIELDS = (("description", "A4"), ("type", "A19"), ("last_validated", "A18"), ("search_terms", "B16"))
TITLE_LINES = 5  # warning lines for pages that take the H1 as the title; one line counts the rest


class UsageError(Exception):
    pass


class Page:
    def __init__(self, rel: str, text: str, maps: tuple[str, str] = ("", "")):
        self.rel, self.raw = rel, text
        front, self.md = smd.front_matter(text)
        self.front, _, self.renamed, (self.raw_type, mapped) = foreignset.map_front_matter(front, {}, *maps, TYPES)
        if self.raw_type:
            self.front["type"] = mapped  # "" when no map gives a type of page-types.md: no wrong meta value
        lines = self.md.split("\n")
        at, self.h1 = foreignset.h1_title(lines)
        if at:  # the h1 of the site comes from the title, so the H1 of the body goes
            self.md = "\n".join(lines[:at - 1] + lines[at:])
        self.route = sp.url(rel)
        self.title = self.front.get("title") or self.h1
        self.html, self.headings, self.text, self.asset = "", [], "", None


def decisions(meta) -> tuple[str, str]:
    """fm_map and type_map of the Decisions table of style.md ("old=new, old=new"), else empty."""
    style = meta / "style.md" if meta else None
    if not style or not style.is_file():
        return "", ""
    rows = {r.get("key", ""): r.get("value", "") for r in sp.table(style.read_text(encoding="utf-8"), "Decisions")}
    return rows.get("fm_map", ""), rows.get("type_map", "")


def find_start(args) -> tuple[str, str]:
    """The path of the start page relative to --pages, and a warning ("" for index.md)."""
    path, note = foreignset.find_start(args.pages, args.start)
    if path is None:
        raise UsageError(f"build_site: {note}" if note else f"build_site: {args.pages} has no start page (index.md, "
                         "00-start.md, start.md, README.md): give --start FILE")
    try:
        rel = path.resolve().relative_to(args.pages.resolve()).as_posix()
    except ValueError:
        raise UsageError(f"build_site: the start page {path} is not in {args.pages}") from None
    return rel, (f"build_site: warning: {note}" if note else "")


def front_report(pages: dict) -> tuple[list[str], list[str]]:
    """(errors, warnings and notes) on the front matter: a missing title, the fields, the mapped keys and types."""
    no_title = [p for p in pages.values() if not p.front.get("title")]
    errors = [f"build_site: error: {p.rel} has no 'title' and no H1: give the page a title" for p in no_title if not p.h1]
    h1s = [p for p in no_title if p.h1]
    out = [f"build_site: warning: {p.rel} has no 'title': the H1 '{p.h1}' is the title" for p in h1s[:TITLE_LINES]]
    if len(h1s) > TITLE_LINES:
        out.append(f"build_site: warning: {len(h1s) - TITLE_LINES} more pages have no 'title': each H1 is the title")
    for field, check in FIELDS:
        live = [p for p in pages.values() if field != "last_validated" or p.front.get("status") != "draft"]
        if n := sum(not p.front.get(field) for p in live):
            out.append(f"build_site: warning: {n} of {len(live)} pages have no '{field}' ({check} needs it)")
    keys = Counter(f"{a}={b}" for p in pages.values() for a, b in p.renamed)
    if keys:
        out.append("build_site: note: foreign front matter keys mapped: " + ", ".join(f"{k} ({n})" for k, n in keys.items()))
    types = Counter((p.raw_type, p.front["type"]) for p in pages.values() if p.raw_type and p.raw_type != p.front["type"])
    if done := [f"{a}={b} ({n})" for (a, b), n in types.items() if b]:
        out.append("build_site: note: foreign types mapped: " + ", ".join(done))
    if bad := [f"{a} ({n})" for (a, b), n in types.items() if not b]:
        out.append("build_site: warning: a type that page-types.md does not have: " + ", ".join(bad)
                   + ". Give type_map in the Decisions of style.md. The meta tag doc-type stays empty")
    return errors, out


def image_kinds(args) -> dict:
    """The kind of each image of images.md in --meta (table Images, columns file and kind), by resolved path."""
    images = args.meta / "images.md" if args.meta else None
    if not images or not images.is_file():
        return {}
    return {(args.pages / r["file"]).resolve(): r.get("kind", "").strip().lower()
            for r in sp.table(images.read_text(encoding="utf-8"), "Images") if r.get("file")}


def read_set(args) -> tuple[dict[str, Page], list[dict], dict]:
    """The pages (by path), the sidebar groups in the order of plan.md, and the nav data."""
    pages, maps = {}, decisions(args.meta)
    for f in sorted(args.pages.rglob("*.md")):
        rel = f.relative_to(args.pages).as_posix()
        if rel.startswith(("_", ".")) or "/_" in rel or "/." in rel:
            continue
        page = Page(rel, f.read_text(encoding="utf-8"), maps)
        if page.front.get("status") == "draft" and not args.drafts and rel != args.start_rel:
            continue
        pages[rel] = page
    if args.start_rel != "index.md" and "index.md" in pages:
        raise UsageError(f"build_site: {args.pages} has index.md and the start page {args.start_rel}: give one start page")
    pages[args.start_rel].route = "/"
    routes = {p.route: p for p in pages.values()}
    plan_file = args.meta / "plan.md" if args.meta and (args.meta / "plan.md").is_file() else None
    if plan_file:
        groups, data = plan.sidebar(plan.rows(plan_file.read_text(encoding="utf-8")), min_group=0)
    else:  # one group for each section folder of the profile, then the other folders
        groups, data = [], {"readers": {}, "planned": []}
        folders = [(f[args.lang], nl if args.lang == "nl" else en) for f, nl, en in sp.SECTIONS[args.profile]]
        known = {f for f, _ in folders}
        rest = sorted({r.split("/")[0] for r in pages if "/" in r} - known)
        for folder, label in folders + [(d, d.replace("-", " ").capitalize()) for d in rest]:
            items = [{"label": p.title, "link": p.route} for r, p in sorted(pages.items()) if r.startswith(folder + "/")]
            if items:
                groups.append({"label": label, "items": items})
    for g in groups:
        g["items"] = [{**i, "label": routes[i["link"]].front.get("sidebar_label") or i["label"]}
                      for i in g["items"] if i["link"] in routes]
    groups = [g for g in groups if g["items"]]
    data["planned"] = [i["link"] for g in groups for i in g["items"]]
    return pages, groups, {**data, "plan": plan_file}


def assets_for(args, page: Page, dist: pathlib.Path, missing: list[str], kinds: dict | None = None):
    """The asset hook of the renderer: copy an image next to its route, and find the diagram variants.
    kinds gets the images.md kind of each copied file by its URL (the screen hook of the renderer reads it)."""
    base = (args.pages / page.rel).parent
    kinds = {} if kinds is None else kinds
    known = getattr(args, "image_kinds", {})

    def copy(src_path: pathlib.Path) -> tuple[str, tuple[int, int] | None]:
        rel = os.path.relpath(src_path, args.pages).replace(os.sep, "/")
        if rel.startswith("../"):
            rel = "assets/img/" + src_path.name
        (dist / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_path, dist / rel)
        kinds["/" + rel] = known.get(src_path.resolve(), "")
        return "/" + rel, smd.image_size(src_path)

    def asset(src: str):
        if re.match(r"^(https?:)?//|^data:", src):
            return src, None, {}
        path = args.pages / src.lstrip("/") if src.startswith("/") else (base / src.split("#")[0]).resolve()
        if not path.is_file():
            missing.append(f"{page.rel}: {src}")
            return src, None, {}
        url, size = copy(path)
        m = smd.VARIANT.search(path.name)
        if not m:
            return url, size, {}
        stem, variants = path.name[:m.start()], {}
        for theme_name in ("light", "dark"):
            found = {}
            for width in ("narrow", "wide"):
                for name in (f"{stem}-{width}-{theme_name}.svg", f"{stem}-{width}.svg"):
                    if (path.parent / name).is_file():
                        found[width] = copy(path.parent / name)
                        break
            if found:
                variants[theme_name] = found
        return url, size, variants if variants.get("light") else {}
    return asset


def link_for(args, page: Page):
    """The link hook of the renderer: a link to a page file (x.md#a) becomes the route of the page."""
    base = (args.pages / page.rel).parent

    def link(href: str) -> str:
        m = re.match(r"^([^#?:]+\.mdx?)(#.*)?$", href)
        if not m:
            return href
        try:
            rel = (base / m.group(1)).resolve().relative_to(args.pages.resolve()).as_posix()
        except ValueError:
            return href
        return ("/" if rel == args.start_rel else sp.url(rel)) + (m.group(2) or "")
    return link


def news_of(pages: dict) -> list[tuple[str, str, str]]:
    """The last 3 entries of the what's new page: (heading, first sentence, link)."""
    page = next((p for p in pages.values() if p.front.get("type") in ("whats-new", "changelog")), None)
    if page is None:
        return []
    out = []
    for m in re.finditer(r"^##\s+(.+)\n+(.+)", page.md, re.MULTILINE):
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m.group(2)).replace("**", "").replace("\x60", "").strip()
        first = re.split(r"(?<=[.!?])\s", text)[0].rstrip(".")
        out.append((m.group(1).strip(), first, page.route + "#" + smd.slug(m.group(1))))
    return out[:3]


class FontError(Exception):
    pass


def fonts(args, dist: pathlib.Path, notes: list[str]) -> bool:
    """Copy the woff2 files of --fonts after the SHA-256 check of versions.json. False without --fonts.
    A variant has its own font files and font faces (svariant.check compared their SHA-256), so False too."""
    if args.variant:
        (dist / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
        for path in svariant.font_files(args.variant):
            shutil.copyfile(path, dist / "assets" / "fonts" / path.name)
        return False
    if not args.fonts:
        notes.append("note: no --fonts, so the site shows the fallback faces (Arial metrics), not Inter")
        return False
    want = {k.split("/")[-1]: v for pkg in json.loads((ASSETS / "versions.json").read_text())["fonts"].values()
            for k, v in pkg.items()}
    (dist / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for name, sha in want.items():
        found = next(iter(sorted(args.fonts.rglob(name))), None)
        if found is None or hashlib.sha256(found.read_bytes()).hexdigest() != sha:
            raise FontError(f"{name}: {'not found' if found is None else 'the SHA-256 does not match versions.json'}")
        shutil.copyfile(found, dist / "assets" / "fonts" / name)
    return True


def samples(args) -> None:
    """--samples: the sample manual of assets/samples/ in a temporary folder, with the placeholders filled."""
    src = ASSETS / "samples" / args.profile / args.lang
    if not (src / "_meta" / "plan.md").is_file():
        raise SystemExit(f"build_site: no sample set with plan.md for {args.profile}/{args.lang}")
    tmp = args.out / "sample-set"  # next to dist/, so that sitecheck.py finds plan.md and the pages (A24, A29)
    shutil.rmtree(tmp, ignore_errors=True)
    args.product = args.product or "Planbord"
    values = {"PRODUCT": args.product, "OWNER": "Team Docs", "TODAY": args.today, "VERSION": args.version or ""}

    def fill(text: str) -> str:
        return re.sub(r" +\n", "\n", re.sub(r"@@(\w+)@@", lambda m: values.get(m.group(1), ""), text))
    for f in src.rglob("*.md.tmpl"):
        dest = tmp / "pages" / f.relative_to(src).as_posix().removesuffix(".tmpl")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(fill(f.read_text(encoding="utf-8")), encoding="utf-8")
    (tmp / "meta").mkdir(parents=True)
    (tmp / "meta" / "plan.md").write_text(fill((src / "_meta" / "plan.md").read_text(encoding="utf-8")), encoding="utf-8")
    (tmp / "pages" / "index.md").write_text(fill((src / "_meta" / "index.md").read_text(encoding="utf-8")), encoding="utf-8")
    args.pages, args.meta, args.drafts = tmp / "pages", tmp / "meta", True


def neighbours(groups: list[dict], readers: dict, route: str):
    """Previous and next in the order of the sidebar, inside the pages of one reader (a child or an adult)."""
    group_of = {i["link"]: g["label"] for g in groups for i in g["items"]}
    if route not in group_of:
        return None, None, ""
    child = readers.get(group_of[route]) == "child"
    order = [(i["link"], i["label"]) for g in groups for i in g["items"] if (readers.get(g["label"]) == "child") == child]
    k = [r for r, _ in order].index(route)
    return (order[k - 1] if k else None), (order[k + 1] if k + 1 < len(order) else None), group_of[route]


def build(args) -> tuple[int, list[str]]:
    """Build the site into args.out. Return (exit code, report lines)."""
    s = sh.STRINGS[args.lang]
    themes = svariant.themes(svariant.load(args.variant)) if args.variant else sitetokens.palette(args.accent, args.design)
    problems = svariant.check(args.variant) if args.variant else sitetokens.check(themes)
    if problems:
        return 2, ["build_site: a contrast ratio fails: " + "; ".join(problems)]
    dist = args.out / "dist"
    if dist.exists() and any(dist.iterdir()) and not (dist / MARKER).is_file() and not args.force:
        return 2, [f"build_site: {dist} exists and build_site.py did not make it. Give --force to replace it"]
    try:
        args.start_rel, start_note = find_start(args)
        pages, groups, nav = read_set(args)
    except UsageError as e:
        return 2, [str(e)]
    errors, report = front_report(pages)
    if errors:
        return 1, errors
    args.image_kinds = image_kinds(args)
    shutil.rmtree(dist, ignore_errors=True)
    (dist / "assets").mkdir(parents=True)
    (dist / MARKER).write_text("made by build_site.py\n", encoding="utf-8")
    notes, missing = [start_note] if start_note else [], []
    try:
        with_fonts = fonts(args, dist, notes)
    except FontError as e:
        return 1, [f"build_site: font {e}"]
    tokens = tokens_css(args, themes)
    faces = re.sub(r"/\*.*?\*/", "", (ASSETS / "base" / "src" / "styles" / "fonts.css").read_text(encoding="utf-8"),
                   flags=re.DOTALL).strip() + "\n"
    light = "\n".join(f"\t--ds-{k}: {v};" for k, v in themes["light"].items()) + "\n"
    skin = svariant.static_css(args.variant) if args.variant else ""  # after the rules of the base, so the skin wins
    options = svariant.layout(svariant.load(args.variant) if args.variant else None)  # the layout options of layout.md
    tabbed = options["header"] == "tabs"
    files = {"tokens.css": tokens, "site.css": theme.css(light, faces, with_fonts) + skin, "site.js": theme.JS}
    for name, text in files.items():
        (dist / "assets" / name).write_text(text, encoding="utf-8")
    index = pages[args.start_rel]
    start_data = plan.start_from_index(index.raw, "/")
    if not start_data["cards"]:
        notes.append(f"build_site: warning: the start page {index.rel} has no heading 'Wat wil je doen?' ('What do you "
                     "want to do?') with lists of links: the start page shows no task cards")
    words = index.title.split()
    product = args.product or (words[0] if len(words) == 2 and words[1].lower() in ("handleiding", "manual", "docs") else "")
    site = {"title": args.title or index.title, "product": product, "url": args.site_url, "version": args.version,
            "report_url": args.report_url, "outline": options["outline"]}
    kinds: dict[str, str] = {}
    screen = lambda url: kinds[url] in SCREEN_KINDS if kinds.get(url) else smd.is_screen(url)  # noqa: E731
    for page in pages.values():
        page.asset = assets_for(args, page, dist, missing, kinds)
        r = smd.Renderer(s, link_for(args, page), page.asset, screen)
        page.html = r.render(page.md) if page is not index else ""
        page.headings = r.headings
    entries, sitemap = [], []
    for page in pages.values():
        prev, nxt, group = neighbours(groups, nav["readers"], page.route)
        start = page is index
        body = sh.start_body(s, site, page, groups, news_of(pages)) if start else \
            sh.doc_body(s, site, page, group, prev and (pages_by(pages, prev[0]), prev[1]),
                        nxt and (pages_by(pages, nxt[0]), nxt[1]))
        child = nav["readers"].get(group) == "child"
        meta = {"doc-type": "start" if start else page.front.get("type", ""), "doc-status": page.front.get("status", ""),
                "last-validated": page.front.get("last_validated", ""), "search-terms": page.front.get("search_terms", ""),
                "doc-reader": "child" if child or page.front.get("reader") == "child" else ""}
        title = site["title"] if start else f"{page.title} | {site['title']}"
        out = dist / page.route.strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sh.shell(args.lang, s, site, page.route, body, sh.sidebar(groups, page.route), title,
                                page.front.get("description", ""), meta,
                                sh.tabs(groups, page.route, site["title"]) if tabbed else ""), encoding="utf-8")
        plain = re.sub(r"</?(?:strong|em|code|a|kbd|span|mark|b|i|small)\b[^>]*>", "", page.html if not start else body)
        plain = re.sub(r"<[^>]+>", " ", plain)
        entries.append(search.page_entry(page.route, page.title, page.front.get("search_terms", ""),
                                         " ".join(t for _, t, _ in page.headings), html.unescape(plain)))
        sitemap.append(site["url"].rstrip("/") + page.route)
    tasks = [x for c in start_data["cards"] for x in c["links"]]
    (dist / "404.html").write_text(sh.shell(args.lang, s, site, "/404.html", sh.not_found_body(s, site, tasks),
                                            sh.sidebar(groups, ""), f"{s['nf_title']} | {site['title']}",
                                            s["nf_desc"], {}, sh.tabs(groups, "", site["title"]) if tabbed else ""), encoding="utf-8")
    (dist / "pagefind").mkdir()
    (dist / "pagefind" / "pagefind-entry.json").write_text(search.entry_json(args.lang, len(entries)), encoding="utf-8")
    (dist / "pagefind" / "index.json").write_text(json.dumps(entries, ensure_ascii=False, separators=(",", ":")),
                                                  encoding="utf-8")
    (dist / "pagefind" / "pagefind.js").write_text(search.module_js(), encoding="utf-8")
    (dist / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/'
                                      'schemas/sitemap/0.9">' + "".join(f"<url><loc>{sh.esc(u)}</loc></url>" for u in sitemap)
                                      + "</urlset>\n", encoding="utf-8")
    (dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {args.site_url.rstrip('/')}/sitemap.xml\n",
                                     encoding="utf-8")
    mark = themes["light"]  # a variant has a brand colour with its own text colour
    (dist / "favicon.svg").write_text(FAVICON.replace("{a}", mark.get("brand", mark["accent"])).replace("#fff", mark.get("on-brand", "#fff")),
                                      encoding="utf-8")
    write_meta(args, themes, groups, nav, site["title"])
    if start_data["cards"] and not 8 <= plan.task_count(start_data) <= 12:
        notes.append("note: the start page has fewer than 8 or more than 12 tasks (site-rules.md, section 8)")
    if len(entries) > 60:
        notes.append(f"note: {len(entries)} pages. Above about 60 pages, the Starlight profile is the better choice")
    lines = report + notes + [f"missing image: {m}" for m in missing]
    lines.append(f"build_site: {len(entries)} pages, {len(groups)} sidebar groups, search index of {len(entries)} "
                 f"pages | {dist}")
    return (1 if missing else 0), lines


def pages_by(pages: dict, route: str):
    return next(p for p in pages.values() if p.route == route)


def site_path(path: pathlib.Path, out: pathlib.Path) -> str:
    """A path for sitecheck.json: relative to the site folder (--out, the folder of sitecheck.json), or absolute
    when the two folders have no common folder below the root."""
    a, b = path.resolve(), out.resolve()
    common = pathlib.Path(os.path.commonpath([a, b]))
    return os.path.relpath(a, b).replace(os.sep, "/") if common != pathlib.Path(common.anchor) else a.as_posix()


def tokens_css(args, themes: dict) -> str:
    """tokens.css of the base design, or of the variant of --variant."""
    if args.variant:
        return svariant.tokens_css(args.variant, args.profile, args.design)
    return sitetokens.tokens_css(themes, args.profile, "inter", args.design)


def write_meta(args, themes: dict, groups: list[dict], nav: dict, title: str = "") -> None:
    """nav.json, sitecheck.json (the keys of build_site.py; other keys stay), tokens.css, and tokens.json.
    The paths in sitecheck.json are relative to its folder (site_path)."""
    out = args.out
    data = {"groups": groups, "readers": nav["readers"], "planned": nav["planned"]}
    (out / "nav.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    cfg_file = out / "sitecheck.json"
    cfg = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.is_file() else {"exclude": {}}
    if title:
        cfg["site_title"] = title  # A4 counts the page part of the tab title, before " | <site title>"
    if nav["plan"]:
        cfg["plan"] = site_path(nav["plan"], out)
        cfg["templates"] = plan.templates(plan.rows(nav["plan"].read_text(encoding="utf-8")))
        task_test = nav["plan"].parent / "task-test.md"
        if task_test.is_file():
            cfg["task_test"] = site_path(task_test, out)
    cfg_file.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "tokens.css").write_text(tokens_css(args, themes), encoding="utf-8")
    data = svariant.tokens_json(args.variant, args.profile) if args.variant else sitetokens.tokens_json(themes, args.profile, "inter", args.design)
    (out / "tokens.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def parse_args(argv):
    ap = argparse.ArgumentParser(description="Build the static docs site (doc-site, static profile).")
    ap.add_argument("--pages", type=pathlib.Path, help="the folder of the pages of the set, with its start page")
    ap.add_argument("--start", help="the start page in --pages (default index.md, else 00-start.md and more names)")
    ap.add_argument("--meta", type=pathlib.Path, help="the meta folder of the set (plan.md, task-test.md)")
    ap.add_argument("--out", type=pathlib.Path, required=True, help="the site folder; the site goes into dist/")
    ap.add_argument("--profile", choices=["manual", "developer"], default="manual")
    ap.add_argument("--lang", choices=["nl", "en"], default="nl")
    ap.add_argument("--title")
    ap.add_argument("--product")
    ap.add_argument("--accent", default=sitetokens.DEFAULT_ACCENT)
    ap.add_argument("--design", choices=["calm", "warm"], default="calm")
    ap.add_argument("--variant", choices=svariant.names(), help="a design variant with its own fonts (references/variants.md)")
    ap.add_argument("--site-url", default="https://docs.example.com")
    ap.add_argument("--version")
    ap.add_argument("--report-url")
    ap.add_argument("--fonts", type=pathlib.Path, help="a folder with the woff2 files of the pinned font packages")
    ap.add_argument("--drafts", action="store_true", help="also build the pages with status draft")
    ap.add_argument("--samples", action="store_true", help="build the sample manual of assets/samples/")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    args = ap.parse_args(argv)
    if args.samples:
        samples(args)
    if not args.pages or not args.pages.is_dir():
        ap.error("give --pages DIR (the folder of the pages), or --samples")
    if args.meta and not args.meta.is_dir():
        ap.error(f"--meta {args.meta} is not a folder")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", args.accent):
        ap.error("--accent must be a hex colour, for example #1F4FD1")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    code, lines = build(args)
    for line in lines:
        err = code != 0 or line.startswith(("build_site: warning", "build_site: error"))
        print(line, file=sys.stderr if err else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
