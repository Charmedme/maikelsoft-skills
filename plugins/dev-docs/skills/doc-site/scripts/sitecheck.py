#!/usr/bin/env python3
"""sitecheck: the stdlib checks A1-A45 on a built docs site (doc-site).

Usage:
    python3 sitecheck.py BUILD_DIR [--profile manual|developer] [--locales nl,en]
                         [--config sitecheck.json] [--source DIR] [--tokens tokens.css]
                         [--style style.md] [--plan plan.md] [--site-url URL] [--base /]
                         [--today YYYY-MM-DD] [--release] [--format text|json]

BUILD_DIR is the built site (Starlight: dist/). The defaults read the site folder,
which is the parent of BUILD_DIR: sitecheck.json, src/content/docs (the Markdown
source for A24), and src/styles/tokens.css (A28). --locales gives the root locale
first; the default is the lang of index.html and each top folder with a language
code. --style is style.md of the set: its "Try-it servers" rows with sandbox yes
are hosts that A27 allows. --site-url gives the host of the site; the default is
the host of the canonical links.

--plan is plan.md of the set (A29: the sidebar follows it); the default is the key "plan" of
sitecheck.json. The page checks are in sitecheck_rules.py, and A29 is in sitecheck_nav.py. Both
must be in the same folder. A24
runs doccheck.py (and mdxstrip.py for .mdx) from the same folder, else from
the scripts/ folder of the site. The checks of
A9, A10, A11, A25, and A26 read only the text outside pre and code. sitecheck.json
excludes routes for each check: {"exclude": {"A1": ["/reference/api/"]}}, and
"js_kb_routes" gives a route its own A17 budget in KB: {"/reference/api/": 3740}.
--release checks a release build: a draft page or the draft bar (A33), an example domain anywhere in the HTML,
robots.txt, or the sitemap (A30), the placeholder of a missing screen (A10), and
an OPEN-n code anywhere in the HTML (A10) are errors. A32 reads each PNG file of the source that a page
shows as a screen image (ds-figure--screen, img data-zoom) with pngcheck.py (same folder): a near-empty
or a cut screen crop is an error. A24 masks the confirmed labels of labels.md in the meta folder (the
folder of plan.md) with mdxstrip.py --labels. A4 counts the tab title without " | <site title>" (og:site_name,
else the key site_title of sitecheck.json). The paths of sitecheck.json are relative to its folder.
A34 reads src/nav.json: when it has sections, each breadcrumb item is a link. A38 to A45 are in sitecheck_structure.py.
Without --base, the base path is the path of the canonical link of index.html (a site under /repo/).
Python standard library only. Exit code: 0 pass, 1 errors, 2 bad usage.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
from urllib.parse import unquote, urljoin, urlsplit

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import sitecheck_rules as rules  # noqa: E402
    import sitecheck_nav as nav  # noqa: E402
    import sitecheck_css  # noqa: E402
    import sitecheck_structure as structure  # noqa: E402
except ImportError:  # a SKILL.md that names sitecheck.py must also name sitecheck_rules.py, sitecheck_nav.py, sitecheck_css.py
    print("sitecheck: sitecheck_rules.py, sitecheck_nav.py, sitecheck_css.py, and sitecheck_structure.py must be in the folder of sitecheck.py",
          file=sys.stderr)
    sys.exit(2)

RASTER = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif"}
SKIP_DIRS = {"pagefind", "_astro", "_pagefind"}
DEFAULTS = {"exclude": {}, "image_kb_warn": 300, "image_kb_fail": 600, "js_kb_warn": 200}
LOCALE = re.compile(r"^[a-z]{2}(?:-[a-z]{2,4})?$", re.IGNORECASE)


class UsageError(Exception):
    """Bad usage or a missing input. The script exits with code 2."""


class Site:
    """The built site: its pages by file, and the context of the checks."""

    def __init__(self, root: pathlib.Path, args):
        self.root = root
        self.args = args
        self.base = "/" + args.base.strip("/") + "/" if args.base.strip("/") else "/"
        self.pages: dict[str, rules.Page] = {}
        for f in sorted(root.rglob("*.html")):
            rel = f.relative_to(root).as_posix()
            if not SKIP_DIRS & set(rel.split("/")[:-1]):
                self.pages[rel] = rules.read(f.read_text(encoding="utf-8", errors="replace"))
        if "index.html" not in self.pages:
            raise UsageError(f"no index.html in {root}: give the build folder")
        if self.base == "/":  # the sub-path of the site URL in the canonical link of the start page (A7, A43)
            self.base = structure.base_of(self.pages["index.html"].canonical)
        self.root_lang, self.folders = self._locales()
        self.locales = ([self.root_lang] if self.root_lang else []) + self.folders
        self.config = dict(DEFAULTS)
        cfg = pathlib.Path(args.config) if args.config else root.parent / "sitecheck.json"
        self.cfg_dir = cfg.parent  # the paths of sitecheck.json are relative to its folder (sitecheck_nav.py)
        if cfg.is_file():
            try:
                self.config.update(json.loads(cfg.read_text(encoding="utf-8")))
            except json.JSONDecodeError as e:
                raise UsageError(f"{cfg}: not valid JSON: {e}") from e
            self.config["_dir"] = str(cfg.parent)
        elif args.config:
            raise UsageError(f"no such file: {cfg}")
        self.hosts = self._hosts()  # the site hosts: a link to one is internal (A7)
        self.allowed = self.hosts | (sandbox_hosts(pathlib.Path(args.style)) if args.style else set())  # A27

    def _locales(self) -> tuple[str, list[str]]:
        """Return the root locale ("" when index.html is a redirect to a locale folder) and the locale folders."""
        index = self.pages["index.html"]
        given = [x.strip() for x in self.args.locales.split(",") if x.strip()]
        if given:
            return ("", given) if index.redirect else (given[0], given[1:])
        root_lang = "" if index.redirect else (index.lang.split("-")[0].lower() or "en")
        folders = [d.name for d in sorted(self.root.iterdir()) if d.is_dir() and LOCALE.match(d.name)
                   and d.name.split("-")[0].lower() != root_lang and d.name + "/index.html" in self.pages
                   and self.pages[d.name + "/index.html"].lang.split("-")[0].lower() == d.name.split("-")[0].lower()]
        return root_lang, folders

    def _hosts(self) -> set[str]:
        if self.args.site_url:
            return {rules.host_of(self.args.site_url)}
        return {rules.host_of(p.canonical) for p in self.pages.values() if rules.host_of(p.canonical)}

    def route(self, rel: str) -> str:
        return self.base + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)

    def locale(self, rel: str) -> str:
        first = rel.split("/")[0]
        return first if first in self.folders else self.root_lang

    def key(self, rel: str) -> str:
        """The page path without its locale folder: the key of a translated pair."""
        first, _, rest = rel.partition("/")
        return rest if first in self.folders and rest else rel

    def excluded(self, rule: str, rel: str) -> bool:
        """True when sitecheck.json excludes the route (without the base path) for the check."""
        path = "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
        return any(path.startswith(r) for r in self.config.get("exclude", {}).get(rule, []))

    def content(self) -> list[str]:
        """The pages that are not a redirect, not the 404 page, and not an overview page of a section
        (the overview page is not in the search index: its pages are)."""
        return [r for r, p in self.pages.items()
                if not p.redirect and r != "404.html" and p.meta.get("doc-type") != "overview"]

    def resolve(self, rel: str, href: str) -> tuple[str | None, str] | None:
        """Return (target file or None, fragment) for an internal link, or None for an external link."""
        parts = urlsplit(href.strip())
        if parts.scheme not in ("", "http", "https"):
            return None
        if parts.netloc and (parts.hostname or "").lower() not in self.hosts:
            return None
        path = unquote(urljoin(self.route(rel), parts.path)) if parts.path else self.route(rel)
        fragment = unquote(parts.fragment)
        if not path.startswith(self.base):  # a full URL outside the base path is another build (an other version)
            return None if parts.netloc else (None, fragment)
        local = path[len(self.base):]
        cands = [local + "index.html"] if not local or local.endswith("/") else \
            [local, local + "/index.html", local + ".html"]
        return (next((c for c in cands if (self.root / c).is_file()), None), fragment)


def sandbox_hosts(style: pathlib.Path) -> set[str]:
    """The hosts of the rows with sandbox yes in the table "Try-it servers" of style.md."""
    if not style.is_file():
        raise UsageError(f"no such file: {style}")
    hosts, in_table = set(), False
    for line in style.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_table = line[3:].strip().lower() == "try-it servers"
        elif in_table and line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[1].lower() == "yes" and rules.host_of(cells[0]):
                hosts.add(rules.host_of(cells[0]))
    return hosts


def check_links(site: Site, add) -> None:
    """A7 (each internal link and anchor resolves) and A8 (no orphan page)."""
    linked: set[str] = set()
    for rel, p in site.pages.items():
        for link in p.links:
            hit = site.resolve(rel, link["href"])
            if hit is None:
                continue
            target, fragment = hit
            if target is None:
                if not site.excluded("A7", rel):
                    add(rel, link["line"], "error", "A7", f"The link {link['href']} has no target")
                continue
            if target != rel:
                linked.add(target)
            page = site.pages.get(target)
            if fragment and page is not None and fragment not in page.ids and fragment != "top" \
                    and not site.excluded("A7", rel):
                add(rel, link["line"], "error", "A7", f"The link {link['href']} has no anchor #{fragment}")
    for rel in site.content():
        if rel != "index.html" and rel not in linked and not site.excluded("A8", rel):
            add(rel, 0, "error", "A8", "No page links to this page, and it is not in the sidebar")


def check_site_files(site: Site, add) -> None:
    """A12 (404 page), A13 (sitemap, robots.txt), A15 (Pagefind count), A16 (image weight)."""
    root, pages = site.root, site.pages
    notfound = pages.get("404.html")
    if notfound is None:
        add("404.html", 0, "error", "A12", "The site has no 404.html")
    else:
        if site.root_lang and notfound.lang.split("-")[0].lower() != site.root_lang.split("-")[0].lower():
            add("404.html", 0, "error", "A12", f"The 404 page has lang '{notfound.lang}', not '{site.root_lang}'")
        links = [ln for ln in notfound.links if ln["main"] or not notfound.has_main]  # the text, not the header
        if not any((site.resolve("404.html", ln["href"]) or (None,))[0] == "index.html" for ln in links):
            add("404.html", 0, "error", "A12", "The text of the 404 page has no link to the start page")
    for lang in site.folders:  # R3-24: each language has its own 404 page, with its own lang
        own = pages.get(f"{lang}/404/index.html") or pages.get(f"{lang}/404.html")
        if own is None or own.lang.split("-")[0].lower() != lang.split("-")[0].lower():
            add(f"{lang}/404/index.html", 0, "warning", "A12", f"No 404 page in '{lang}': scaffold.py writes one for each language")
    listed = sitemap_paths(root)
    if listed is None:
        add("sitemap.xml", 0, "error", "A13", "The site has no sitemap.xml or sitemap-index.xml")
    else:
        for rel in site.content():
            route = site.route(rel)
            if not {route, route.rstrip("/"), route + "/"} & listed and not site.excluded("A13", rel):
                add(rel, 0, "error", "A13", f"The sitemap does not list {route}")
    if not (root / "robots.txt").is_file():
        add("robots.txt", 0, "error", "A13", "The site has no robots.txt")
    entry = root / "pagefind" / "pagefind-entry.json"
    if not entry.is_file():
        add("pagefind/pagefind-entry.json", 0, "error", "A15", "The site has no Pagefind index")
    else:
        try:
            count = sum(x.get("page_count", 0) for x in json.loads(entry.read_text(encoding="utf-8"))["languages"].values())
        except (json.JSONDecodeError, KeyError, AttributeError):
            count = -1
        fallback = lambda r: site.locale(r) != site.root_lang and "data-pagefind-body" not in (root / r).read_text(  # noqa: E731
            encoding="utf-8", errors="ignore")  # D5 of run 2: a page that is not translated yet stays out of the index
        want = len([r for r in site.content() if not site.excluded("A15", r) and not fallback(r)])
        if count != want:
            add("pagefind/pagefind-entry.json", 0, "error", "A15",
                f"The Pagefind index has {count} pages, the site has {want} content pages")
    cfg = site.config
    for f in sorted(root.rglob("*")):
        if f.suffix.lower() in RASTER and f.is_file():
            kb = f.stat().st_size / 1024
            rel = f.relative_to(root).as_posix()
            if kb > cfg["image_kb_fail"]:
                add(rel, 0, "error", "A16", f"The image is {kb:.0f} KB (limit {cfg['image_kb_fail']} KB)")
            elif kb > cfg["image_kb_warn"]:
                add(rel, 0, "warning", "A16", f"The image is {kb:.0f} KB (warning above {cfg['image_kb_warn']} KB)")


def sitemap_paths(root: pathlib.Path) -> set[str] | None:
    """Return the URL paths of sitemap.xml or sitemap-index.xml and its child sitemaps, or None."""
    todo = [root / n for n in ("sitemap.xml", "sitemap-index.xml") if (root / n).is_file()]
    if not todo:
        return None
    paths, seen = set(), set()
    while todo:
        f = todo.pop()
        if f in seen or not f.is_file():
            continue
        seen.add(f)
        for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", f.read_text(encoding="utf-8")):
            path = unquote(urlsplit(loc).path)
            if path.endswith(".xml"):
                todo.append(root / path.rsplit("/", 1)[-1])
            else:
                paths.add(path)
    return paths


def page_js(site: Site, rel: str, p: rules.Page, cache: dict) -> int:
    """A17: the bytes of the inline scripts, the local script files, and their static imports."""
    total, todo, seen, top = p.inline_js, [], set(), site.root.resolve()
    for src in p.scripts:
        hit = site.resolve(rel, src)
        if hit and hit[0]:
            todo.append((site.root / hit[0]).resolve())
    while todo:
        f = todo.pop()
        if f in seen or not f.is_file() or not f.is_relative_to(top):
            continue
        seen.add(f)
        if f not in cache:
            cache[f] = f.read_text(encoding="utf-8", errors="replace")
        total += len(cache[f].encode("utf-8"))
        for m in re.finditer(r"""(?:\bfrom|\bimport)\s*["'](\.{1,2}/[^"']+)["']""", cache[f]):
            todo.append((f.parent / m.group(1)).resolve())
    return total


def check_search_languages(site: Site, add) -> None:
    """A36: Pagefind has an index for each language of the site (it splits the index by the lang of each page)."""
    entry = site.root / "pagefind" / "pagefind-entry.json"
    if len(site.locales) < 2 or not entry.is_file():
        return
    have = {k.split("-")[0].lower() for k in json.loads(entry.read_text(encoding="utf-8")).get("languages", {})}
    for lang in site.locales:
        if lang.split("-")[0].lower() not in have:
            add("pagefind/pagefind-entry.json", 0, "error", "A36", f"No search index for '{lang}': check the lang of its pages")


def check_pairs(site: Site, add) -> None:
    """A23: each translated page has its pair, with hreflang links both ways."""
    check_search_languages(site, add)
    if len(site.locales) < 2:
        return
    by_key: dict[str, dict[str, str]] = {}
    for rel in site.content():
        by_key.setdefault(site.key(rel), {})[site.locale(rel)] = rel
    for key, langs in sorted(by_key.items()):
        for lang, rel in langs.items():
            if site.excluded("A23", rel):
                continue
            for other in site.locales:
                if other == lang:
                    continue
                pair = langs.get(other)
                if pair is None:
                    add(rel, 0, "error", "A23", f"The page has no pair in '{other}'")
                    continue
                links = site.pages[rel].hreflang
                href = links.get(other.lower()) or next((h for k, h in links.items()
                                                         if k.split("-")[0] == other.split("-")[0].lower()), None)
                hit = site.resolve(rel, href) if href else None
                if not hit or hit[0] != pair:
                    add(rel, 0, "error", "A23", f"No hreflang link to the '{other}' page {pair}")


def check_source(site: Site, add, source: pathlib.Path | None, labels: pathlib.Path | None = None) -> None:
    """A24: doccheck shows 0 errors on each .md and .mdx page of the source. With labels.md, mdxstrip.py masks
    each confirmed label in bold first: a word of the product is no text of the writer."""
    if source is None:
        add("-", 0, "warning", "A24", "No Markdown source found: give --source. A24 did not run")
        return
    folders = [HERE, site.root.parent / "scripts"]  # the skill folder, then the scripts/ folder of the site
    doccheck = next((d / "doccheck.py" for d in folders if (d / "doccheck.py").is_file()), None)
    strip = next((d / "mdxstrip.py" for d in folders if (d / "mdxstrip.py").is_file()), None)
    if doccheck is None:
        add("-", 0, "error", "A24", f"doccheck.py is not in {HERE} or in the scripts/ folder of the site")
        return
    for f in sorted([*source.rglob("*.md"), *source.rglob("*.mdx")]):
        text = f.read_text(encoding="utf-8")
        if f.suffix == ".mdx" or labels:
            if strip is None:
                add(str(f), 0, "error", "A24", "mdxstrip.py is not found, so the page cannot be checked")
                continue
            opts = ["--labels", str(labels)] if labels else []
            text = subprocess.run([sys.executable, str(strip), *opts], input=text, capture_output=True, text=True).stdout
        run = subprocess.run([sys.executable, str(doccheck), "--level", "standard", "--format", "json"],
                             input=text, capture_output=True, text=True)
        try:
            found = [x for entry in json.loads(run.stdout) for x in entry["findings"] if x["severity"] == "error"]
        except (json.JSONDecodeError, KeyError, TypeError):
            found = [{"line": 0, "rule": "?", "message": run.stderr.strip()[:120]}] if run.returncode else []
        for x in found:
            add(str(f), x["line"], "error", "A24", f"doccheck {x['rule']}: {x['message']}")


SCREEN_FIG = re.compile(r'<figure[^>]*class="[^"]*ds-figure--screen[^"]*"[^>]*>(.*?)</figure>', re.DOTALL)
IMG_SRC = re.compile(r'<img\b[^>]*?\ssrc="([^"]+)"')
ZOOM_SRC = re.compile(r'<img\b(?=[^>]*\sdata-zoom)[^>]*?\ssrc="([^"]+)"')


def screen_names(root: pathlib.Path) -> set[str]:
    """The file names of the screen images that the pages show. A hash of the build (name.Ab12.png) goes."""
    names = set()
    for f in root.rglob("*.html"):
        text = f.read_text(encoding="utf-8", errors="replace")
        srcs = [s for fig in SCREEN_FIG.findall(text) for s in IMG_SRC.findall(fig)] + ZOOM_SRC.findall(text)
        for src in srcs:
            name = unquote(urlsplit(src).path).rsplit("/", 1)[-1]
            names.add(re.sub(r"\.[\w-]{6,12}(\.png)$", r"\1", name, flags=re.IGNORECASE))
    return names


def check_crops(site: Site, add, source: pathlib.Path | None) -> None:
    """A32: each PNG of the source that a page shows as a screen image is complete: not near-empty, not cut
    (pngcheck.py). An illustration or a PNG that no page shows is no screen crop."""
    if source is None:
        return
    shown = screen_names(site.root)
    try:
        import pngcheck  # noqa: PLC0415 (the same folder; a missing file is a warning, not a stop)
    except ImportError:
        add("-", 0, "warning", "A32", f"pngcheck.py is not in {HERE}: A32 did not run")
        return
    for png in sorted(p for p in source.rglob("*.png") if p.name in shown):
        for sev, rule, msg in pngcheck.findings(png):
            add(png.relative_to(source).as_posix(), 0, sev, "A32", f"{rule}: {msg}")


def run(args) -> tuple[list[tuple], int]:
    root = pathlib.Path(args.build_dir)
    if not root.is_dir():
        raise UsageError(f"no such folder: {root}")
    site = Site(root, args)
    found: list[tuple] = []

    def add(rel, line, sev, rule, msg):
        found.append((rel, line, sev, rule, msg))

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    nav_file = root.parent / "src" / "nav.json"  # Starlight only: the static profile has no breadcrumb links
    sections = bool(nav_file.is_file() and json.loads(nav_file.read_text(encoding="utf-8")).get("groups"))
    seen: dict[tuple, str] = {}
    titles: dict[tuple, str] = {}
    cache: dict = {}
    for rel, p in site.pages.items():
        if p.redirect:
            continue
        ctx = {"lang": site.locale(rel), "profile": args.profile, "today": today, "hosts": site.allowed,
               "release": args.release, "sections": sections, "site_title": site.config.get("site_title", "")}
        page_found = rules.check_page(p, ctx)
        page_found += rules.check_release((root / rel).read_text(encoding="utf-8", errors="replace"), page_found, args.release)
        for line, sev, rule, msg in page_found:
            if not site.excluded(rule, rel) and not (rel == "404.html" and rule in ("A8", "A18", "A19")):
                add(rel, line, sev, rule, msg)
        h1 = next((h[2] for h in p.headings if h[1] == 1), "")
        lang = site.locale(rel)  # a page in another language can have the same title (a fallback page too)
        if (lang, p.title, h1) in seen and not site.excluded("A14", rel):
            add(rel, 0, "error", "A14", f"The same title and h1 as {seen[(lang, p.title, h1)]}")
        seen.setdefault((lang, p.title, h1), rel)
        if " | " in p.title and len(set(p.title.split(" | "))) < len(p.title.split(" | ")):
            add(rel, 0, "error", "A31", f"The title repeats a part: '{p.title}'")
        if (lang, p.title) in titles and not site.excluded("A4", rel):
            add(rel, 0, "error", "A4", f"The title is not unique: also on {titles[(lang, p.title)]}")
        titles.setdefault((lang, p.title), rel)
        kb, path = page_js(site, rel, p, cache) / 1024, "/" + rel.removesuffix("index.html")
        limit = site.config.get("js_kb_routes", {}).get(path, site.config["js_kb_warn"])
        if kb > limit and not site.excluded("A17", rel):
            add(rel, 0, "warning", "A17", f"The page loads {kb:.0f} KB of JS (warning above {limit} KB)")
    for css in sorted(root.rglob("*.css")):
        text = css.read_text(encoding="utf-8", errors="replace")
        for url in rules.css_urls(text):
            if rules.foreign(url, site.allowed):
                add(css.relative_to(root).as_posix(), 0, "error", "A27", f"The CSS loads a file from another host: {url[:90]}")
        for line, sev, rule, msg in sitecheck_css.check_css(text):  # A35: no curved bar on a rounded box
            add(css.relative_to(root).as_posix(), line, sev, rule, msg)
    check_links(site, add)
    check_site_files(site, add)
    if args.release:  # A30: the site URL of robots.txt and the sitemap is the real URL (D16 of demo 4)
        for f in [root / "robots.txt", *sorted(root.glob("sitemap*.xml"))]:
            m = rules.EXAMPLE.search(f.read_text(encoding="utf-8", errors="replace")) if f.is_file() else None
            if m:
                add(f.name, 0, "error", "A30", f"The site URL is an example domain: '{m.group(0)}'. Give scaffold.py --site-url")
    check_pairs(site, add)
    nav.check_plan(root, site.config, args.plan, site.base, add)
    nav.check_ui_language(site, add)  # A37: the menu and the breadcrumb in the language of the page
    structure.check_site(site, add)  # A38 to A42: landmarks, copy buttons, overviews, tracks, the old-version banner
    source = pathlib.Path(args.source) if args.source else root.parent / "src" / "content" / "docs"
    plan = pathlib.Path(args.plan) if args.plan else (nav.config_path(root, site.config, site.config["plan"]) if site.config.get("plan") else None)
    labels = plan.parent / "labels.md" if plan and (plan.parent / "labels.md").is_file() else None
    check_source(site, add, source if source.is_dir() else None, labels)
    check_crops(site, add, source if source.is_dir() else None)
    tokens = pathlib.Path(args.tokens) if args.tokens else root.parent / "src" / "styles" / "tokens.css"
    if not tokens.is_file():
        add(str(tokens), 0, "error", "A28", "No tokens.css found: give --tokens")
    else:
        for line, sev, rule, msg in rules.check_tokens(tokens.read_text(encoding="utf-8")):
            add(str(tokens), line, sev, rule, msg)
    return found, len(site.pages)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("build_dir")
    ap.add_argument("--profile", choices=["manual", "developer"], default="manual")
    ap.add_argument("--locales", default="")
    ap.add_argument("--config", default="")
    ap.add_argument("--source", default="")
    ap.add_argument("--tokens", default="")
    ap.add_argument("--style", default="")
    ap.add_argument("--plan", default="")
    ap.add_argument("--site-url", default="")
    ap.add_argument("--base", default="/")
    ap.add_argument("--today", default="")
    ap.add_argument("--release", action="store_true", help="a release build: drafts, example domains, and OPEN codes stop it")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    try:
        found, pages = run(args)
    except (UsageError, ValueError) as e:
        print(f"sitecheck: {e}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps([dict(zip(("file", "line", "severity", "rule", "message"), f)) for f in found],
                         indent=2, ensure_ascii=False))
    else:
        for f, line, sev, rule, msg in found:
            print(f"{f}:{line}: {sev.upper()} {rule} {msg}")
        errors = sum(f[2] == "error" for f in found)
        extra = " (with 404.html)" if (pathlib.Path(args.build_dir) / "404.html").is_file() else ""
        print(f"sitecheck: {errors} errors, {sum(f[2] == 'warning' for f in found)} warnings | "
              f"pages={pages}{extra}")
    return 1 if any(f[2] == "error" for f in found) else 0


if __name__ == "__main__":
    sys.exit(main())
