#!/usr/bin/env python3
"""sitebrowse: the browser checks B1-B14 on a built docs site (doc-site).

Usage:
    python3 sitebrowse.py BUILD_DIR [--url URL] [--profile manual|developer] [--config sitecheck.json]
                          [--axe axe.min.js] [--out DIR] [--checks B1,B2,...] [--format text|json]

It serves BUILD_DIR on a local port, or opens --url (the preview); the page list comes from
BUILD_DIR. It needs Playwright for Python with Chromium (else a Chromium on the PATH) and axe-core
(--axe, else node_modules/axe-core of the site or of the current folder). sitecheck.json can give
"search" ({"query", "expect"} items, B7), "templates" (routes, B13), and "exclude" (routes per
check). B13 writes to --out (default: screenshots/ of the site). B12 uses Lighthouse when found,
else it measures LCP and CLS in Chromium with a slow network and CPU.
Exit code: 0 pass, 1 errors, 2 bad usage, 3 Playwright, Chromium, or axe-core missing.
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
import sitecheck_rules as rules  # noqa: E402

AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]
START = re.compile(r"waar begin je|waar begint u|where do (?:you|i) start", re.IGNORECASE)
INSTALL = ("Install it: python3 -m pip install playwright && python3 -m playwright install chromium "
           "(use the pin of assets/versions.json)")
JS = {
    "overflow": "() => document.documentElement.scrollWidth - document.documentElement.clientWidth",
    "diagrams": """() => { const out = []; const main = document.querySelector('main') || document.body;
      const mr = main.getBoundingClientRect();
      for (const el of main.querySelectorAll('svg, img[src$=".svg"]')) {
        if (el.closest('[aria-hidden="true"]') || el.tagName === 'svg' && (el.parentElement.closest('svg')
            || !(el.getAttribute('role') === 'img' || el.querySelector('text')))) continue;
        const r = el.getBoundingClientRect(); if (!r.width) continue;
        let cut = r.right > mr.right + 1;
        for (let a = el.parentElement; a && a !== main; a = a.parentElement) if (a.scrollWidth > a.clientWidth + 1) cut = true;
        let min = null;
        if (el.tagName === 'svg') { const vb = el.viewBox.baseVal; const scale = vb && vb.width ? r.width / vb.width : 1;
          for (const t of el.querySelectorAll('text')) { const fs = parseFloat(getComputedStyle(t).fontSize) * scale; min = min === null ? fs : Math.min(min, fs); } }
        out.push({name: (el.querySelector && el.querySelector('title') || {}).textContent || el.getAttribute('alt') || el.getAttribute('src') || 'svg',
                  cut, min, src: el.tagName === 'IMG' ? el.src : null, width: r.width}); }
      return out; }""",
    "svgtext": """async ([src, width]) => { const t = await (await fetch(src)).text();
      const d = new DOMParser().parseFromString(t, 'image/svg+xml'); const s = d.documentElement;
      const vb = (s.getAttribute('viewBox') || '').split(/[ ,]+/).map(Number); const vw = vb[2] || parseFloat(s.getAttribute('width')) || width;
      const sizes = [...d.querySelectorAll('text, tspan')].map(e => parseFloat(e.getAttribute('font-size') || (e.getAttribute('style') || '').replace(/.*font-size:\\s*([\\d.]+).*/s, '$1'))).filter(x => x > 0);
      return sizes.length ? Math.min(...sizes) * width / vw : null; }""",
    "contrast": """() => { const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
      const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1);  // also oklch() and color()
        const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
      const lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
      const bg = el => { let col = [255, 255, 255], stack = [];
        for (let a = el; a; a = a.parentElement) { const s = getComputedStyle(a); if (s.backgroundImage !== 'none') return null;
          const c = rgb(s.backgroundColor); if (c[3] > 0) { stack.push(c); if (c[3] >= 1) break; } }
        if (!stack.length || stack[stack.length - 1][3] < 1) { const h = rgb(getComputedStyle(document.documentElement).backgroundColor); if (h[3] > 0) stack.push(h); }
        for (const c of stack.reverse()) col = col.map((v, i) => c[i] * c[3] + v * (1 - c[3])); return col; };
      const bad = [];
      for (const el of document.body.querySelectorAll('*')) {
        if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
        const r = el.getBoundingClientRect(), s = getComputedStyle(el);
        if (r.width < 2 || r.height < 2 || s.visibility === 'hidden' || +s.opacity === 0 || el.closest('[aria-hidden="true"], dialog:not([open])')) continue;
        const b = bg(el); if (!b) continue; const f = rgb(s.color); const a = f[3]; const fg = f.slice(0, 3).map((v, i) => v * a + b[i] * (1 - a));
        const [l1, l2] = [lum(fg), lum(b)].sort((x, y) => y - x); const ratio = (l1 + 0.05) / (l2 + 0.05);
        const size = parseFloat(s.fontSize), large = size >= 24 || (size >= 18.66 && +s.fontWeight >= 700);
        if (ratio < (large ? 3 : 4.5)) bad.push(el.tagName.toLowerCase() + ' "' + el.textContent.trim().slice(0, 40) + '" ' + ratio.toFixed(2)); }
      return bad; }""",
    "focus": """() => { const el = document.activeElement; if (!el || el === document.body) return null;
      const s = getComputedStyle(el), r = el.getBoundingClientRect();
      const ring = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none';
      const top = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 4));
      const bar = top && top.closest('header, [role="banner"]');
      const hidden = !!bar && !el.contains(top) && !top.contains(el) && ['sticky', 'fixed'].includes(getComputedStyle(bar).position);
      return {tag: el.tagName.toLowerCase(), text: (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 40),
              href: el.getAttribute('href'), ring, hidden}; }""",
    "targets": """() => { const els = [...document.querySelectorAll('nav a, header a, button, [role="tab"], summary')].filter(e => {
        const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('dialog:not([open])'); });
      const c = els.map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; });
      return els.flatMap((e, i) => { const [x, y, w, h] = c[i]; if (w >= 24 && h >= 24) return [];
        const near = c.some(([x2, y2], j) => j !== i && Math.hypot(x - x2, y - y2) < 24);
        return near ? [e.tagName.toLowerCase() + ' "' + (e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 30) + '" ' + Math.round(w) + 'x' + Math.round(h)] : []; }); }""",
    "clipped": """() => [...document.body.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e);
        if (!/hidden|clip/.test(s.overflowX + s.overflowY) || !e.textContent.trim() || e.clientWidth <= 2 || e.closest('pre, dialog:not([open])')) return false;
        return e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2; }).map(e => e.tagName.toLowerCase() + '.' + e.className).slice(0, 5)""",
    "print": """() => { const shown = e => { const r = e.getBoundingClientRect(); return getComputedStyle(e).display !== 'none' && r.width > 0 && r.height > 0; };
      const nav = [...document.querySelectorAll('nav, [role="navigation"]')].filter(shown).length;
      const w = document.documentElement.clientWidth;
      const cut = [...document.querySelectorAll('table')].filter(t => t.getBoundingClientRect().right > w + 1).length;
      const ext = [...document.querySelectorAll('main a[href^="http"]')];
      const shownUrl = ext.filter(a => /attr|http/.test(getComputedStyle(a, '::after').content) || a.textContent.includes(a.href)).length;
      return {nav, cut, ext: ext.length, shownUrl}; }""",
    "start": """(re) => { const rx = new RegExp(re, 'i'); const h = [...document.querySelectorAll('h1, h2, h3')].find(e => rx.test(e.textContent));
      if (!h) return null; const links = [...document.querySelectorAll('main a[href]')].filter(a => h.compareDocumentPosition(a) & 4);
      const first = links[0]; return {head: h.getBoundingClientRect().top, choice: first ? first.getBoundingClientRect().top : null, vh: innerHeight}; }""",
    "results": """() => { const d = document.querySelector('dialog[open], [role=dialog]'); if (!d) return [null, ''];
      const a = d.querySelector('.pagefind-ui__result-link') || d.querySelector('ul a[href], ol a[href]');
      return [a ? a.getAttribute('href') : null, d.innerText]; }""",
    "expanded": """b => b.hasAttribute('popovertarget') ? String(!!document.getElementById(b.getAttribute('popovertarget'))
      ?.matches(':popover-open')) : b.getAttribute('aria-expanded')""",  # the Starlight 0.43 menu button is a popover
    "dialog": "() => [...document.querySelectorAll('dialog[open], [role=dialog]')].some(d => d.getBoundingClientRect().height > 0)",
    "perf": """() => { window.__perf = {lcp: 0, cls: 0};
      new PerformanceObserver(l => { for (const e of l.getEntries()) window.__perf.lcp = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true});
      new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__perf.cls += e.value; }).observe({type: 'layout-shift', buffered: true}); }""",
}


class Run:
    """One browser run: the pages, the config, and the findings."""

    def __init__(self, args, browser, base: str, routes: list[str], cfg: dict, axe: str):
        self.args, self.browser, self.base, self.routes, self.cfg, self.axe = args, browser, base, routes, cfg, axe
        self.found: list[tuple] = []

    def add(self, route, sev, rule, msg):
        item = (route, 0, sev, rule, msg)
        if item not in self.found and not any(route.startswith(r) for r in self.cfg.get("exclude", {}).get(rule, [])):
            self.found.append(item)

    def page(self, width=1280, height=900, scheme="light", **kw):
        ctx = self.browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, **kw)
        return ctx, ctx.new_page()

    def goto(self, pg, route, theme=None):
        pg.goto(self.base + route, wait_until="load")
        if theme:  # Starlight and the fixture keep the theme in data-theme on the html element
            pg.evaluate("t => { if (document.documentElement.hasAttribute('data-theme')) "
                        "document.documentElement.dataset.theme = t; }", theme)


def b1_axe(run: Run):
    for theme in ("light", "dark"):
        ctx, pg = run.page(scheme=theme)
        for route in run.routes:
            run.goto(pg, route, theme)
            pg.add_script_tag(content=run.axe)
            res = pg.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}, "
                              "resultTypes: ['violations']})", AXE_TAGS)
            for v in res["violations"]:
                if v.get("impact") in ("serious", "critical"):
                    target = v["nodes"][0]["target"] if v["nodes"] else ""
                    run.add(route, "error", "B1", f"axe {v['id']} ({v['impact']}, {theme}): {len(v['nodes'])} "
                                                  f"elements, first {target}")
        ctx.close()


def b2_reflow(run: Run):
    ctx, pg = run.page(320, 800)
    for route in run.routes:
        run.goto(pg, route)
        if (extra := pg.evaluate(JS["overflow"])) > 0:
            run.add(route, "error", "B2", f"At 320 px the page scrolls sideways by {extra} px")
    ctx.close()


def b3_diagrams(run: Run):
    for width, floor in ((1440, 14), (820, None), (390, 12)):
        ctx, pg = run.page(width)
        for route in run.routes:
            run.goto(pg, route)
            for d in pg.evaluate(JS["diagrams"]):
                if d["src"] and d["min"] is None:
                    d["min"] = pg.evaluate(JS["svgtext"], [d["src"], d["width"]])
                if width >= 820 and d["cut"]:
                    run.add(route, "error", "B3", f"At {width} px the diagram '{d['name'][:40]}' does not fit its column")
                if floor and d["min"] is not None and d["min"] < floor:
                    run.add(route, "error", "B3", f"At {width} px the text of '{d['name'][:40]}' is {d['min']:.1f} px "
                                                  f"(at least {floor} px)")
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


def b6_menu(run: Run):
    ctx, pg = run.page(390, 844)
    for route in run.routes[:5]:  # a splash start page has no menu: take the first page with one
        run.goto(pg, route)
        button = pg.locator("header button[aria-expanded]:visible, button[popovertarget]:visible").first
        if button.count():
            break
    else:
        run.add(run.routes[0], "error", "B6", "At 390 px no visible menu button with aria-expanded")
        return ctx.close()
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


def b7_search(run: Run):
    ctx, pg = run.page()
    route = run.routes[0]
    for key in ("Control+k", "/"):
        run.goto(pg, route)
        pg.keyboard.press(key)
        pg.wait_for_timeout(300)
        if not pg.evaluate(JS["dialog"]):
            run.add(route, "error", "B7", f"{key} does not open the search")
    lang = pg.evaluate("() => document.documentElement.lang")
    for q in [*run.cfg.get("search", []), {"query": "zzqxjw"}]:  # the last query has no result: its message only
        run.goto(pg, route)
        pg.keyboard.press("Control+k")
        box = pg.locator("dialog[open] input:visible, [role=dialog] input:visible").first
        for _ in range(12):  # Pagefind loads its UI after the dialog opens: wait up to 3 s for the input
            box.count() or pg.wait_for_timeout(250)
        if not box.count():
            continue  # the shortcut check above reports a search that does not open
        box.fill(q.get("query", ""))
        first, text = None, ""
        for _ in range(20):
            pg.wait_for_timeout(250)
            first, text = pg.evaluate(JS["results"])
            if (first if q.get("expect") else q.get("query", "") in text):
                break
        if q.get("expect") and _path(first) != _path(q["expect"]):
            run.add(route, "error", "B7", f"Search '{q.get('query')}': first result {first}, expected {q['expect']}")
        if lang.lower().startswith("nl") and (m := rules.EN_PHRASES.search(text)):
            run.add(route, "error", "B7", f"Search '{q.get('query')}': English result text '{m.group(0)}' on a Dutch page")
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
    count = 0
    for theme in ("light", "dark"):
        for width in (390, 820, 1440):
            ctx, pg = run.page(width, 900, scheme=theme)
            for route in run.templates:
                run.goto(pg, route, theme)
                name = (route.strip("/").replace("/", "-").replace(".html", "") or "start")
                pg.screenshot(path=str(out / f"{name}-{width}-{theme}.png"), full_page=True)
                count += 1
            ctx.close()
    run.add("-", "info", "B13", f"{count} screenshots in {out}")


def b14_start(run: Run):
    if run.args.profile != "manual":
        return
    ctx, pg = run.page(390, 844)
    run.goto(pg, run.routes[0])
    r = pg.evaluate(JS["start"], START.pattern)
    if r is None:
        run.add(run.routes[0], "error", "B14", "The start page has no heading 'Waar begin je?' or 'Waar begint u?'")
    elif r["choice"] is None or r["head"] > r["vh"] or r["choice"] > r["vh"]:
        run.add(run.routes[0], "error", "B14", f"At 390 px the first choice is at {r['choice']} px, under the "
                                               f"first screen of {r['vh']} px")
    ctx.close()


CHECKS = {"B1": b1_axe, "B2": b2_reflow, "B3": b3_diagrams, "B4": b4_contrast, "B5": b5_keyboard, "B6": b6_menu,
          "B7": b7_search, "B8": b8_targets, "B9": b9_spacing, "B10": b10_print, "B11": b11_theme,
          "B12": b12_speed, "B13": b13_screens, "B14": b14_start}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # no log line for each request
        return


def serve(root: pathlib.Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    """Serve the build folder on a free local port. Return the server and its URL."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def find_axe(args, root: pathlib.Path) -> pathlib.Path | None:
    """Return axe.min.js: --axe, else node_modules/axe-core of the site, the build folder, or the current folder."""
    cands = [pathlib.Path(args.axe)] if args.axe else [
        b / "node_modules" / "axe-core" / "axe.min.js" for b in (root.parent, root, pathlib.Path.cwd())]
    return next((c for c in cands if c.is_file()), None)


def site_pages(root: pathlib.Path) -> tuple[list[str], dict[str, int], dict[str, str]]:
    """Return the routes (start page first), the HTML size of each route, and the doc type of each route."""
    routes, sizes, kinds = [], {}, {}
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
        m = re.search(r"<meta[^>]+name=[\"']?doc-type[\"']?[^>]+content=[\"']?([\w-]+)", html)
        kinds[route] = m.group(1) if m else ""
    routes.sort(key=lambda r: (r != "/", r))
    return routes, sizes, kinds


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("build_dir")
    for opt in ("--url", "--config", "--axe", "--out"):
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
        cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    except json.JSONDecodeError as e:
        print(f"sitebrowse: {cfg_path}: not valid JSON: {e}", file=sys.stderr)
        return 2
    try:
        from playwright.sync_api import Error as PlaywrightError, sync_playwright
    except ImportError:
        print(f"sitebrowse: Playwright for Python is missing. {INSTALL}", file=sys.stderr)
        return 3
    axe = find_axe(args, root)
    if axe is None:
        print("sitebrowse: axe-core is missing. Give --axe, or install it in the site: "
              "npm install --save-exact axe-core@<pin of assets/versions.json>", file=sys.stderr)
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
            run = Run(args, browser, base, routes, cfg, axe.read_text(encoding="utf-8"))
            run.sizes = sizes
            run.templates = ["/" + t.lstrip("/") for t in cfg.get("templates", [])] or list(dict.fromkeys(
                ["/"] + [next(r for r in routes if kinds[r] == k) for k in dict.fromkeys(kinds.values()) if k]
                + (["/404.html"] if (root / "404.html").is_file() else [])))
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
        print(f"sitebrowse: {sum(f[2] == 'error' for f in found)} errors | pages={len(routes)} checks={','.join(checks)}")
    return 1 if any(f[2] == "error" for f in found) else 0


if __name__ == "__main__":
    sys.exit(main())
