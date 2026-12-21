#!/usr/bin/env python3
"""sitecheck: the stdlib checks A1-A28 on a built docs site (doc-site).

Usage:
    python3 sitecheck.py BUILD_DIR [--profile manual|developer] [--locales nl,en]
                         [--config sitecheck.json] [--source DIR] [--tokens tokens.css]
                         [--style style.md] [--site-url URL] [--base /]
                         [--today YYYY-MM-DD] [--format text|json]

BUILD_DIR is the built site (Starlight: dist/). The defaults read the site folder,
which is the parent of BUILD_DIR: sitecheck.json, src/content/docs (the Markdown
source for A24), and src/styles/tokens.css (A28). --locales gives the root locale
first; the default is the lang of index.html and each top folder with a language
code. --style is style.md of the set: its "Try-it servers" rows with sandbox yes
are hosts that A27 allows. --site-url gives the host of the site; the default is
the host of the canonical links.

The page checks are in sitecheck_rules.py, which must be in the same folder. A24
runs doccheck.py (and mdxstrip.py for .mdx) from the same folder, else from
the scripts/ folder of the site. The checks of
A9, A10, A11, A25, and A26 read only the text outside pre and code. sitecheck.json
excludes routes for each check: {"exclude": {"A1": ["/reference/api/"]}}.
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
except ImportError:  # a SKILL.md that names sitecheck.py must also name sitecheck_rules.py
    print("sitecheck: sitecheck_rules.py must be in the folder of sitecheck.py", file=sys.stderr)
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
        self.root_lang, self.folders = self._locales()
        self.locales = ([self.root_lang] if self.root_lang else []) + self.folders
        self.config = dict(DEFAULTS)
        cfg = pathlib.Path(args.config) if args.config else root.parent / "sitecheck.json"
        if cfg.is_file():
            try:
                self.config.update(json.loads(cfg.read_text(encoding="utf-8")))
            except json.JSONDecodeError as e:
                raise UsageError(f"{cfg}: not valid JSON: {e}") from e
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
        """The pages that are not a redirect and not the 404 page."""
        return [r for r, p in self.pages.items() if not p.redirect and r != "404.html"]

    def resolve(self, rel: str, href: str) -> tuple[str | None, str] | None:
        """Return (target file or None, fragment) for an internal link, or None for an external link."""
        parts = urlsplit(href.strip())
        if parts.scheme not in ("", "http", "https"):
            return None
        if parts.netloc and (parts.hostname or "").lower() not in self.hosts:
            return None
        path = unquote(urljoin(self.route(rel), parts.path)) if parts.path else self.route(rel)
        fragment = unquote(parts.fragment)
        if not path.startswith(self.base):
            return (None, fragment)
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
        want = len([r for r in site.content() if not site.excluded("A15", r)])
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


def check_pairs(site: Site, add) -> None:
    """A23: each translated page has its pair, with hreflang links both ways."""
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


def check_source(site: Site, add, source: pathlib.Path | None) -> None:
    """A24: doccheck shows 0 errors on each .md and .mdx page of the source."""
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
        if f.suffix == ".mdx":
            if strip is None:
                add(str(f), 0, "error", "A24", "mdxstrip.py is not found, so the .mdx page cannot be checked")
                continue
            text = subprocess.run([sys.executable, str(strip)], input=text, capture_output=True, text=True).stdout
        run = subprocess.run([sys.executable, str(doccheck), "--level", "standard", "--format", "json"],
                             input=text, capture_output=True, text=True)
        try:
            found = [x for entry in json.loads(run.stdout) for x in entry["findings"] if x["severity"] == "error"]
        except (json.JSONDecodeError, KeyError, TypeError):
            found = [{"line": 0, "rule": "?", "message": run.stderr.strip()[:120]}] if run.returncode else []
        for x in found:
            add(str(f), x["line"], "error", "A24", f"doccheck {x['rule']}: {x['message']}")


def run(args) -> tuple[list[tuple], int]:
    root = pathlib.Path(args.build_dir)
    if not root.is_dir():
        raise UsageError(f"no such folder: {root}")
    site = Site(root, args)
    found: list[tuple] = []

    def add(rel, line, sev, rule, msg):
        found.append((rel, line, sev, rule, msg))

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    seen: dict[tuple, str] = {}
    titles: dict[tuple, str] = {}
    cache: dict = {}
    for rel, p in site.pages.items():
        if p.redirect:
            continue
        ctx = {"lang": site.locale(rel), "profile": args.profile, "today": today, "hosts": site.allowed}
        for line, sev, rule, msg in rules.check_page(p, ctx):
            if not site.excluded(rule, rel) and not (rel == "404.html" and rule in ("A8", "A18", "A19")):
                add(rel, line, sev, rule, msg)
        h1 = next((h[2] for h in p.headings if h[1] == 1), "")
        lang = site.locale(rel)  # a page in another language can have the same title (a fallback page too)
        if (lang, p.title, h1) in seen and not site.excluded("A14", rel):
            add(rel, 0, "error", "A14", f"The same title and h1 as {seen[(lang, p.title, h1)]}")
        seen.setdefault((lang, p.title, h1), rel)
        if (lang, p.title) in titles and not site.excluded("A4", rel):
            add(rel, 0, "error", "A4", f"The title is not unique: also on {titles[(lang, p.title)]}")
        titles.setdefault((lang, p.title), rel)
        kb = page_js(site, rel, p, cache) / 1024
        if kb > site.config["js_kb_warn"] and not site.excluded("A17", rel):
            add(rel, 0, "warning", "A17", f"The page loads {kb:.0f} KB of JS (warning above {site.config['js_kb_warn']} KB)")
    for css in sorted(root.rglob("*.css")):
        for url in rules.css_urls(css.read_text(encoding="utf-8", errors="replace")):
            if rules.foreign(url, site.allowed):
                add(css.relative_to(root).as_posix(), 0, "error", "A27", f"The CSS loads a file from another host: {url[:90]}")
    check_links(site, add)
    check_site_files(site, add)
    check_pairs(site, add)
    source = pathlib.Path(args.source) if args.source else root.parent / "src" / "content" / "docs"
    check_source(site, add, source if source.is_dir() else None)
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
    ap.add_argument("--site-url", default="")
    ap.add_argument("--base", default="/")
    ap.add_argument("--today", default="")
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
        print(f"sitecheck: {errors} errors, {sum(f[2] == 'warning' for f in found)} warnings | "
              f"pages={pages}")
    return 1 if any(f[2] == "error" for f in found) else 0


if __name__ == "__main__":
    sys.exit(main())
