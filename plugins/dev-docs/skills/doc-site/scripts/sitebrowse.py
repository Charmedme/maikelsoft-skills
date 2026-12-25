#!/usr/bin/env python3
"""sitebrowse: the browser checks B1-B29 on a built docs site (doc-site).

Usage:
    python3 sitebrowse.py BUILD_DIR [--url URL] [--profile manual|developer] [--config sitecheck.json]
                          [--axe axe.min.js] [--out DIR] [--checks B1,B2,...] [--task-test task-test.md]
                          [--format text|json]

It serves BUILD_DIR on a local port, or opens --url (the preview); the page list comes from
BUILD_DIR. It needs Playwright for Python with Chromium (else a Chromium on the PATH), and for B1 axe-core
(--axe, else node_modules/axe-core of the site or of the current folder; the exit 3 message gives the way without Node). sitecheck.json can give
"search" ({"query", "expect"} items, B7), "templates" (routes of B6 and B13), "task_test" (the
path of task-test.md for B16, else --task-test), and "exclude" (routes per check). B16 searches each
search term of a page (meta search-terms) and each search word of the question set. B17 types the
whole questions and the synonyms of src/search.json in the search box. B7, B16, and B17 are in
sitebrowse_search.py. B13 writes to --out (default: screenshots/ of the site). B18 checks that each screen image shows whole. B21 (the page
navigation) is in sitebrowse_layout.py; B20, B22, and B23 (the layout system) are in sitebrowse_sweep.py; B24 to B26 (the chrome budget)
and the Tab stops of B5 are in sitebrowse_chrome.py; B27 to B29, the 44 px warning of B8, and the server (also under
the sub-path of the site URL) are in sitebrowse_page.py. B12 uses Lighthouse when found,
else it measures LCP and CLS in Chromium with a slow network and CPU.
B2 checks 320 and 1440 px, and B14 also the hero height at 1440 px. Paths of sitecheck.json are relative to its folder.
Exit code: 0 pass, 1 errors, 2 bad usage, 3 Playwright or Chromium missing, or axe-core with B1.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
from urllib.parse import urlsplit

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sitebrowse_js  # noqa: E402
from sitebrowse_layout import b2_reflow, b3_diagrams, b21_page_nav  # noqa: E402
from sitebrowse_chrome import b24_header, b25_sticky, b26_cover, tab_stops  # noqa: E402
from sitebrowse_page import b27_first_screen, b28_headings, b29_api_panes, serve, target_warnings  # noqa: E402
from sitebrowse_sweep import b20_edges, b22_measure, b23_sweep, sweep_sheets  # noqa: E402
from sitebrowse_search import b16_terms, b17_sentences, b7_search  # noqa: E402
import sitecheck_nav as nav  # noqa: E402
import sitecheck_rules as rules  # noqa: E402

AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]
START = re.compile(r"wat wilt? (?:je|u) doen|what do you want to do|waar begin je|waar begint u|where do (?:you|i) start",
                   re.IGNORECASE)
ROW_LIMIT = 200  # B15: the highest table row at 390 px
START_MAX_HEIGHT = 3200  # B14: the start page at 390 px (run 1: 4351 px, demo 3b about 2390 px)
PHASE_MAX_HEIGHT = 48  # B14: the draft line of a preview build at 390 px (run 1: a bar of about 130 px)
HERO_MAX_HEIGHT = 360  # B14: the hero of the start page at 1440 px (site-rules.md, section 8; a trial: 870 px)
HERO = "() => { const h = document.querySelector('.ds-hero, .ds-start-hero'); return h ? h.getBoundingClientRect().height : 0; }"
INSTALL = ("Install it: python3 -m pip install playwright && python3 -m playwright install chromium "
           "(use the pin of assets/versions.json)")
JS = sitebrowse_js.JS
NO_EXCLUDE = {"B1", "B2", "B4", "B5", "B6", "B8", "B9", "B21", "B23"}  # WCAG 2.2 AA and the keyboard: never an owner choice


class Run:
    """One browser run: the pages, the config, and the findings."""

    def __init__(self, args, browser, base: str, routes: list[str], cfg: dict, axe: str):
        self.args, self.browser, self.base, self.routes, self.cfg, self.axe = args, browser, base, routes, cfg, axe
        self.found: list[tuple] = []

    def add(self, route, sev, rule, msg):
        item = (route, 0, sev, rule, msg)
        if item not in self.found and (rule in NO_EXCLUDE  # an accessibility check has no exclusion: an error stays
                                       or not any(route.startswith(r) for r in self.cfg.get("exclude", {}).get(rule, []))):
            self.found.append(item)

    def page(self, width=1280, height=900, scheme="light", **kw):
        ctx = self.browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, **kw)
        return ctx, ctx.new_page()

    def goto(self, pg, route, theme=None):
        pg.goto(self.base + route, wait_until="load")
        if theme:  # Starlight and the fixture keep the theme in data-theme on the html element
            pg.evaluate("t => { if (document.documentElement.hasAttribute('data-theme')) "
                        "document.documentElement.dataset.theme = t; }", theme)
        pg.evaluate(JS["lazy"])  # the API reference page: wait for Scalar, and render its lazy sections


def b1_axe(run: Run):
    for theme in ("light", "dark"):
        ctx, pg = run.page(scheme=theme)
        for route in run.routes:
            run.goto(pg, route, theme)
            pg.add_script_tag(content=run.axe)
            res = pg.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}, "
                              "resultTypes: ['violations']})", AXE_TAGS)
            for v in res["violations"]:  # each violation of a WCAG A or AA tag is an error, whatever its impact
                target = v["nodes"][0]["target"] if v["nodes"] else ""
                run.add(route, "error", "B1", f"axe {v['id']} ({v['impact']}, {theme}): {len(v['nodes'])} "
                                              f"elements, first {target}")
        ctx.close()


def b4_contrast(run: Run):
    for theme in ("light", "dark"):
        ctx, pg = run.page(scheme=theme)
        for route in run.routes:
            run.goto(pg, route, theme)
            for item in pg.evaluate(JS["contrast"])[:5]:
                run.add(route, "error", "B4", f"Low contrast ({theme}): {item}")
        ctx.close()


def b5_keyboard(run: Run):
    ctx, pg = run.page()
    for route in run.routes[:2]:
        run.goto(pg, route)
        pg.keyboard.press("Tab")
        first = pg.evaluate(JS["focus"])
        if not first or first["tag"] != "a" or not (first["href"] or "").startswith("#"):
            run.add(route, "error", "B5", f"The first Tab stop is not a skip link: {first}")
        for _ in range(30):
            info = pg.evaluate(JS["focus"])
            if info and (not info["ring"] or info["hidden"]):
                why = "the focus is under the sticky header" if info["ring"] else "no visible focus"
                run.add(route, "error", "B5", f"{info['tag']} '{info['text']}': {why}")
            pg.keyboard.press("Tab")
    ctx.close()
    tab_stops(run, run.templates)  # at most 8 Tab stops before the content (sitebrowse_chrome.py)


def b6_menu(run: Run):
    """At 390 px each template has a menu button that opens with Enter and closes with Escape."""
    ctx, pg = run.page(390, 844)
    for route in run.templates:
        run.goto(pg, route)
        button = pg.locator("header button[aria-expanded]:visible, button[popovertarget]:visible").first
        if not button.count():
            run.add(route, "error", "B6", "At 390 px this template has no visible menu button")
            continue
        button.focus()
        pg.keyboard.press("Enter")
        opened = pg.evaluate(JS["expanded"], button.element_handle())
        pg.keyboard.press("Escape")
        closed = pg.evaluate(JS["expanded"], button.element_handle())
        back = pg.evaluate("b => document.activeElement === b || b.contains(document.activeElement)", button.element_handle())
        if (opened, closed) != ("true", "false") or not back:
            run.add(route, "error", "B6", f"Menu: Enter gives expanded={opened}, Escape gives {closed}, "
                                          f"focus back on the button: {back}")
    ctx.close()


def _path(url) -> str:
    return re.sub(r"index\.html$", "", urlsplit(url or "").path)


def b8_targets(run: Run):
    for width in (390, 1280):
        ctx, pg = run.page(width, 844)
        for route in run.routes:
            run.goto(pg, route)
            for item in pg.evaluate(JS["targets"])[:5]:
                run.add(route, "error", "B8", f"At {width} px a target is smaller than 24 x 24 px: {item}")
        ctx.close()
    target_warnings(run)


def b9_spacing(run: Run):
    ctx, pg = run.page()
    for route in run.routes:
        run.goto(pg, route)
        pg.add_style_tag(content="* { line-height: 1.5 !important; letter-spacing: 0.12em !important; "
                                 "word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }")
        for item in pg.evaluate(JS["clipped"]):
            run.add(route, "error", "B9", f"The text spacing of WCAG 1.4.12 clips the text of {item}")
    ctx.close()


def b10_print(run: Run):
    ctx, pg = run.page(794, 1123)
    pg.emulate_media(media="print")
    for route in run.routes:
        run.goto(pg, route)
        r = pg.evaluate(JS["print"])
        if r["nav"]:
            run.add(route, "error", "B10", f"Print shows {r['nav']} navigation elements")
        if r["cut"]:
            run.add(route, "error", "B10", f"Print cuts {r['cut']} tables")
        if r["ext"] and r["shownUrl"] < r["ext"]:
            run.add(route, "error", "B10", "Print does not show the target of each external link")
    ctx.close()


def b11_theme(run: Run):
    if len(run.routes) < 2:
        return
    ctx, pg = run.page()
    run.goto(pg, run.routes[0])
    select = pg.locator("starlight-theme-select select, select[aria-label*='hema' i], select[aria-label*='heme' i]")
    if not select.count():
        run.add(run.routes[0], "error", "B11", "No theme control (a select with the label theme or thema)")
        return ctx.close()
    select.first.select_option("dark")  # the value of the Starlight theme select
    pg.add_init_script("document.addEventListener('DOMContentLoaded', () => "
                       "{ window.__first = document.documentElement.dataset.theme; });")
    run.goto(pg, run.routes[1])
    first, now = pg.evaluate("() => [window.__first, document.documentElement.dataset.theme]")
    if first != "dark" or now != "dark":
        run.add(run.routes[1], "error", "B11", f"The theme choice dark does not stay: first {first}, then {now}")
    ctx.close()


def b12_speed(run: Run):
    for route in dict.fromkeys([run.routes[0], max(run.routes, key=lambda r: run.sizes.get(r, 0))]):
        if run.lighthouse:
            try:
                out = subprocess.run([run.lighthouse, run.base + route, "--output=json", "--quiet", "--form-factor=mobile",
                                      "--only-categories=performance", "--chrome-flags=--headless=new"],
                                     capture_output=True, text=True, env=run.lh_env, timeout=300)
                audits = json.loads(out.stdout)["audits"]
                lcp = audits["largest-contentful-paint"]["numericValue"] / 1000
                cls = audits["cumulative-layout-shift"]["numericValue"]
            except (json.JSONDecodeError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
                run.add(route, "error", "B12", f"Lighthouse gave no result ({type(e).__name__})")
                continue
            how = "Lighthouse"
        else:
            ctx, pg = run.page(412, 823, device_scale_factor=2.625, is_mobile=True, has_touch=True)
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Network.enable")
            cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150,
                     "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8})
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            pg.add_init_script(f"({JS['perf']})()")
            run.goto(pg, route)
            pg.wait_for_timeout(1500)
            perf = pg.evaluate("() => window.__perf")
            lcp, cls, how = perf["lcp"] / 1000, perf["cls"], "Chromium measure, no Lighthouse"
            ctx.close()
        if lcp > 2.5 or cls > 0.1:
            run.add(route, "error", "B12", f"LCP {lcp:.2f} s (limit 2.5), CLS {cls:.3f} (limit 0.1) ({how})")


def b13_screens(run: Run):
    out = run.out
    out.mkdir(parents=True, exist_ok=True)
    count, names = 0, []
    for theme in ("light", "dark"):
        for width in (390, 820, 1440):
            ctx, pg = run.page(width, 900, scheme=theme)
            for route in run.templates:
                run.goto(pg, route, theme)
                pg.evaluate(JS["eager"])  # a full-page shot must not show a lazy image as an empty box
                name = (route.strip("/").replace("/", "-").replace(".html", "") or "start")
                # The viewport takes the height of the page, so a fixed sidebar shows whole: a full-page
                # shot of a 900 px viewport cuts it, and the reviewer reads that as a fault of the site.
                height = min(int(pg.evaluate("document.documentElement.scrollHeight")), 12000)
                pg.set_viewport_size({"width": width, "height": max(height, 900)})
                pg.screenshot(path=str(out / f"{name}-{width}-{theme}.png"), full_page=True)
                pg.set_viewport_size({"width": width, "height": 900})
                count += 1
                names.append(f"{name}-{width}-{theme}.png")
            if width == 390:  # the open menu: a full-page shot does not show the sidebar of a phone
                run.goto(pg, run.templates[min(1, len(run.templates) - 1)], theme)
                pg.evaluate(JS["menu_shot"])
                pg.wait_for_timeout(200)
                pg.screenshot(path=str(out / f"menu-390-{theme}.png"))
                count += 1
                names.append(f"menu-390-{theme}.png")
            ctx.close()
    names += sweep_sheets(run, out, [(r, (r.strip("/").replace("/", "-").replace(".html", "") or "start")) for r in run.templates])
    # The reviewer opens each file of this list and names it in the report (site-rules.md, section 9).
    (out / "shots.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    run.add("-", "info", "B13", f"{len(names)} screenshots in {out}, listed in shots.txt")


def b14_start(run: Run):
    if run.args.profile != "manual":
        return
    ctx, pg = run.page(390, 844)
    starts = [run.routes[0]] + [x for x in run.routes if re.fullmatch(r"/[a-z]{2,3}(-[A-Z]{2})?/", x) and x != run.routes[0]]
    for route in starts:  # the start page of each language (demo of run 3, D13)
        run.goto(pg, route)
        r = pg.evaluate(JS["start"], START.pattern) if route == run.routes[0] else {"choice": 0, "head": 0, "vh": 1}
        if r is None:
            run.add(route, "error", "B14", "The start page has no heading 'Waar begin je?' or 'Waar begint u?'")
        elif r["choice"] is None or r["head"] > r["vh"] or r["choice"] > r["vh"]:
            run.add(route, "error", "B14", f"At 390 px the first choice is at {r['choice']} px, under the "
                                           f"first screen of {r['vh']} px")
        size = pg.evaluate("() => [Math.max(document.documentElement.scrollHeight, document.body.scrollHeight), "
                           "document.querySelector('[data-ds-draft-bar]')?.getBoundingClientRect().height ?? 0]")
        if size[0] > START_MAX_HEIGHT:  # run 1: 4351 px; demo 3b, the layout of the owner: about 2390 px
            run.add(route, "warning", "B14", f"At 390 px the start page is {size[0]} px high, {START_MAX_HEIGHT} at "
                                             "most: give fewer main topics or shorter summaries")
        if size[1] > PHASE_MAX_HEIGHT:  # a slim phase banner: one row
            run.add(route, "warning", "B14", f"At 390 px the draft line is {size[1]:.0f} px high, "
                                             f"{PHASE_MAX_HEIGHT} at most: one tag and one short sentence")
    ctx.close()
    ctx, pg = run.page(1440, 900)
    run.goto(pg, run.routes[0])
    if (height := pg.evaluate(HERO)) > HERO_MAX_HEIGHT:
        run.add(run.routes[0], "error", "B14", f"At 1440 px the hero of the start page is {height:.0f} px high, "
                f"{HERO_MAX_HEIGHT} at most: limit the hero image (max-height) and the lead to one or two lines")
    ctx.close()


def b15_tables(run: Run):
    ctx, pg = run.page(390, 844)
    for route in run.routes:
        run.goto(pg, route)
        for item in pg.evaluate(JS["tables"], ROW_LIMIT)[:3]:
            run.add(route, "error", "B15", f"At 390 px {item}")
    ctx.close()


def b18_whole(run: Run):
    """B18: at 390, 820, and 1440 px each screen image of main shows whole: no ancestor cuts it, no other
    element paints over it, and no part is outside the viewport (D19 of demo 4: no check saw a cut image)."""
    for width in (390, 820, 1440):
        ctx, pg = run.page(width, 900)
        for route in run.routes:
            run.goto(pg, route)
            pg.evaluate(JS["eager"])
            for item in pg.evaluate(JS["whole"])[:5]:
                run.add(route, "error", "B18", f"At {width} px a screen image does not show whole: {item}")
        ctx.close()


BARS = ("() => [...document.querySelectorAll('body *')].filter((e) => { const s = getComputedStyle(e);"
        " const w = ['Top', 'Right', 'Bottom', 'Left'].map((k) => parseFloat(s['border' + k + 'Width']) || 0);"
        " const r = ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].some((k) => parseFloat(s['border' + k + 'Radius']) > 0);"
        " const sh = s.boxShadow.split(/,(?![^()]*\\))/).some((p) => /inset/.test(p) && (p.replace(/\\([^()]*\\)/g, '')"
        ".match(/-?[\\d.]+px/g) || []).slice(0, 2).some((n) => Math.abs(parseFloat(n)) > 1));"
        " return r && (sh || (Math.max(...w) > 1 && new Set(w).size > 1)) && e.getClientRects().length; })"
        ".slice(0, 5).map((e) => e.tagName.toLowerCase() + '.' + [...e.classList].join('.'))")


def b19_bars(run: Run):
    """B19: no element with a border-radius has a border of more than 1 px on one side, in light and dark. Such a
    border bends at the corners into a curved bar (owner, run 2). A35 of sitecheck.py checks the CSS text."""
    for scheme in ("light", "dark"):
        ctx, pg = run.page(1280, 900, scheme)
        for route in run.routes:
            run.goto(pg, route, scheme)
            for item in pg.evaluate(BARS):
                run.add(route, "error", "B19", f"{scheme}: {item} has a thick border on one side of a rounded box")
        ctx.close()


CHECKS = {f"B{i}": f for i, f in enumerate([b1_axe, b2_reflow, b3_diagrams, b4_contrast, b5_keyboard, b6_menu, b7_search,
                                            b8_targets, b9_spacing, b10_print, b11_theme, b12_speed, b13_screens, b14_start,
                                            b15_tables, b16_terms, b17_sentences, b18_whole, b19_bars, b20_edges,
                                            b21_page_nav, b22_measure, b23_sweep, b24_header, b25_sticky, b26_cover,
                                            b27_first_screen, b28_headings, b29_api_panes], 1)}


def find_axe(args, root: pathlib.Path) -> pathlib.Path | None:
    """Return axe.min.js: --axe, else node_modules/axe-core of the site, the build folder, or the current folder."""
    cands = [pathlib.Path(args.axe)] if args.axe else [
        b / "node_modules" / "axe-core" / "axe.min.js" for b in (root.parent, root, pathlib.Path.cwd())]
    return next((c for c in cands if c.is_file()), None)


def axe_help() -> str:
    """How to get axe.min.js of the pin of assets/versions.json, also without Node (the static profile)."""
    try:
        pin = json.loads((HERE.parent / "assets" / "versions.json").read_text())["packages"]["axe-core"]["version"]
    except (OSError, KeyError, ValueError):
        pin = "<pin of assets/versions.json>"
    return (f"Give --axe FILE. Without Node: curl -fsSLO https://registry.npmjs.org/axe-core/-/axe-core-{pin}.tgz "
            f"&& tar -xzf axe-core-{pin}.tgz package/axe.min.js, then --axe package/axe.min.js. With npm: npm install "
            f"--save-exact axe-core@{pin}. Or leave B1 out of --checks")


def _meta(html: str, name: str) -> str:
    m = re.search(r"<meta[^>]+name=[\"']?" + name + r"[\"']?[^>]+content=\"([^\"]*)\"", html)
    return m.group(1) if m else ""


def site_pages(root: pathlib.Path) -> tuple[list[str], dict[str, int], dict[str, str]]:
    """Return the routes (start page first), the HTML size of each route, and the doc type of each route.
    A page for a child gets the type "<type>+child". site_pages.terms has the search terms of each route."""
    routes, sizes, kinds = [], {}, {}
    site_pages.terms = {}
    for f in sorted(root.rglob("*.html")):
        rel = f.relative_to(root).as_posix()
        if rel == "404.html" or {"pagefind", "_astro"} & set(rel.split("/")):
            continue
        html = f.read_text(encoding="utf-8", errors="replace")
        if re.search(r"<meta[^>]+http-equiv=[\"']?refresh", html, re.IGNORECASE):
            continue
        route = "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
        routes.append(route)
        sizes[route] = len(html)
        kinds[route] = _meta(html, "doc-type") + ("+child" if _meta(html, "doc-reader") == "child" else "")
        if _meta(html, "search-terms"):
            site_pages.terms[route] = _meta(html, "search-terms")
    routes.sort(key=lambda r: (r != "/", r))
    return routes, sizes, kinds


TEMPLATE_KINDS = (("how-to",), ("process",), ("reference", "glossary"),
                  ("how-to+child", "tutorial+child", "troubleshooting+child"), ("api-reference",))


def default_templates(root: pathlib.Path, routes: list[str], kinds: dict[str, str]) -> list[str]:
    """The screenshot set of site-rules.md section 9: start, a how-to, a process or concept page, a
    reference page, a page for a child when the site has one, the API reference, and the 404 page."""
    picks = ["/"] + [next((r for r in routes if kinds[r] in group), None)
                     or (next((r for r in routes if kinds[r] == "explanation"), None) if group == ("process",) else None)
                     for group in TEMPLATE_KINDS]
    api = next((r for r in routes if r.endswith("/reference/api/")), None)
    return list(dict.fromkeys(p for p in picks + [api] if p)) + (["/404.html"] if (root / "404.html").is_file() else [])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("build_dir")
    for opt in ("--url", "--config", "--axe", "--out", "--task-test"):
        ap.add_argument(opt, default="")
    ap.add_argument("--profile", choices=["manual", "developer"], default="manual")
    ap.add_argument("--checks", default=",".join(CHECKS))
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    root = pathlib.Path(args.build_dir)
    checks = [c.strip().upper() for c in args.checks.split(",") if c.strip()]
    if not root.is_dir() or not (root / "index.html").is_file() or set(checks) - set(CHECKS):
        print(f"sitebrowse: give a build folder with index.html and checks of {', '.join(CHECKS)}", file=sys.stderr)
        return 2
    cfg_path = pathlib.Path(args.config) if args.config else root.parent / "sitecheck.json"
    try:
        cfg = {**json.loads(cfg_path.read_text(encoding="utf-8")), "_dir": str(cfg_path.parent)} if cfg_path.is_file() else {}
    except json.JSONDecodeError as e:
        print(f"sitebrowse: {cfg_path}: not valid JSON: {e}", file=sys.stderr)
        return 2
    try:
        from playwright.sync_api import Error as PlaywrightError, sync_playwright
    except ImportError:
        print(f"sitebrowse: Playwright for Python is missing. {INSTALL}", file=sys.stderr)
        return 3
    axe = find_axe(args, root) if "B1" in checks else None  # only B1 runs axe-core
    if axe is None and "B1" in checks:
        print(f"sitebrowse: axe-core is missing, and B1 needs it. {axe_help()}", file=sys.stderr)
        return 3
    routes, sizes, kinds = site_pages(root)
    server, base = (None, args.url.rstrip("/")) if args.url else serve(root)
    try:
        with sync_playwright() as p:
            exe = None
            try:
                browser = p.chromium.launch()
            except PlaywrightError as e:  # no browser of this Playwright version: try a Chromium on the PATH
                exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
                try:
                    browser = p.chromium.launch(executable_path=exe) if exe else None
                except PlaywrightError:
                    browser = None
                if browser is None:
                    print(f"sitebrowse: Chromium does not start: {str(e).splitlines()[0]}. {INSTALL}", file=sys.stderr)
                    return 3
            run = Run(args, browser, base, routes, cfg, axe.read_text(encoding="utf-8") if axe else "")
            run.sizes, run.kinds = sizes, kinds
            run.templates = ["/" + t.lstrip("/") for t in cfg.get("templates", [])] or default_templates(root, routes, kinds)
            run.terms = site_pages.terms
            run.task_search = nav.task_searches(root, cfg, args.task_test)
            run.root = root
            run.lang = re.search(r'<html[^>]*\slang="([^"]+)"', (root / "index.html").read_text(encoding="utf-8"))
            run.lang = run.lang.group(1) if run.lang else ""
            local = root.parent / "node_modules" / ".bin" / "lighthouse"
            run.lighthouse = shutil.which("lighthouse") or (str(local) if local.is_file() else None)
            run.lh_env = {**os.environ, "CHROME_PATH": exe or p.chromium.executable_path}
            run.out = pathlib.Path(args.out) if args.out else root.parent / "screenshots"
            for check in checks:
                CHECKS[check](run)
            browser.close()
    finally:
        if server:
            server.shutdown()
    found = run.found
    if args.format == "json":
        print(json.dumps([dict(zip(("file", "line", "severity", "rule", "message"), f)) for f in found],
                         indent=2, ensure_ascii=False))
    else:
        for route, line, sev, rule, msg in found:
            print(f"{route}: {sev.upper()} {rule} {msg}")
        print(f"sitebrowse: {sum(f[2] == 'error' for f in found)} errors | pages={len(routes)} (no 404.html, no redirect) checks={','.join(checks)}")
    return 1 if any(f[2] == "error" for f in found) else 0


if __name__ == "__main__":
    sys.exit(main())
