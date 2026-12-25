"""sitebrowse_page: the server of sitebrowse.py, the page checks B27 to B29, and the 44 px warning of B8 (doc-site).

- serve: the build folder on a free local port. A site under a sub-path (the canonical link of index.html is
  https://owner.example.io/repo/) also answers under /repo/, so its links work as on the host (A43).
- B27: at 390 x 844 px, the page text starts in the first screen: the first block of the text of main (a
  paragraph, a list, a table, code, or a figure) has its top inside the viewport. An open list of links or a
  large title block before the text pushes it out (an open page TOC before the text, for example).
- B28: the heading scale at 1280 px. The h1 is 1.25 times the h2 or more, and the h2 is 1.15 times the h3 or
  more. The space above an h2 is 2 times the space under it or more, so a heading binds to its text. The API
  reference page has the type scale of Scalar, so B28 leaves it out (B29 checks that page).
- B29: on the API reference page (Scalar, developer profile), at 1024 and 1280 px, two panes side by side (text and
  example) give the text pane 400 px or more, else the page shows one column (scalar.css). A pane under 400 px
  squeezes the text under the measure of B22 (AP7 of the study).
- target_warnings (B8): at 390 px, the menu button, the search button, and the theme control are 44 x 44 px or larger (a
  warning; under 24 px is the error of B8).
Python standard library only; sitebrowse.py runs the browser.
"""
from __future__ import annotations

import functools
import http.server
import pathlib
import re
import threading

SCREEN = (390, 844)
H1_H2, H2_H3, ABOVE_BELOW = 1.25, 1.15, 2.0
TARGET = 44
CONTROLS = ("starlight-menu-button button, .ds-menubtn, site-search button[data-open-modal], .ds-header .ds-searchbtn, "
            "starlight-theme-select select, #ds-theme")


class Quiet(http.server.SimpleHTTPRequestHandler):
    log_message = staticmethod(lambda *args: None)  # no log line for each request
    prefix = "/"

    def translate_path(self, path):
        if self.prefix != "/" and path.startswith(self.prefix):
            path = "/" + path[len(self.prefix):]
        return super().translate_path(path)


def base_of(root: pathlib.Path) -> str:
    """The sub-path of the site from the canonical link of index.html: '/' or '/repo/'."""
    index = root / "index.html"
    text = index.read_text(encoding="utf-8", errors="replace") if index.is_file() else ""
    m = re.search(r'<link rel="canonical" href="https?://[^/"]+(/[^"]*)?"', text)
    path = ((m.group(1) if m else "") or "/").strip("/")
    return f"/{path}/" if path else "/"


def serve(root: pathlib.Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    """Serve the build folder on a free local port. Return the server and its URL."""
    handler = type("Handler", (Quiet,), {"prefix": base_of(root)})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(handler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


FIRST_JS = r"""() => { const body = document.querySelector('.sl-markdown-content, main .ds-body');
  if (!body || document.querySelector('meta[name="doc-type"][content="start"]')) return null;
  for (const e of body.querySelectorAll('p, ul, ol, table, pre, figure, dl')) {
    if (e.closest('nav, details:not([open]), .ds-heading, .sl-heading-wrapper')) continue;
    const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
    return {top: Math.round(r.top + scrollY), text: (e.textContent || '').trim().slice(0, 40)}; }
  return null; }"""

SCALE_JS = r"""() => { const main = document.querySelector('main'); if (!main || document.querySelector('[data-ds-api]')) return null;
  const body = main.querySelector('.sl-markdown-content, .ds-body');
  const size = e => e ? parseFloat(getComputedStyle(e).fontSize) : 0;
  const h1 = main.querySelector('h1'), h2 = body && body.querySelector('h2'), h3 = body && body.querySelector('h3');
  let space = null;
  for (const h of body ? body.querySelectorAll('h2') : []) {
    const box = h.parentElement.matches('.sl-heading-wrapper, .ds-heading') ? h.parentElement : h;
    const prev = box.previousElementSibling, next = box.nextElementSibling;
    if (!prev || !next || !prev.matches('p, ul, ol, table, pre, figure, div') || !next.matches('p, ul, ol, table, figure')) continue;
    const r = h.getBoundingClientRect();
    space = {above: r.top - prev.getBoundingClientRect().bottom, below: next.getBoundingClientRect().top - r.bottom,
             text: (h.textContent || '').trim().slice(0, 30)}; break; }
  return {h1: size(h1), h2: size(h2), h3: size(h3), space}; }"""

TARGETS_JS = """(sel) => [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; })
  .map(e => { const r = e.getBoundingClientRect(); return [e.tagName.toLowerCase() + ' "' + (e.getAttribute('aria-label')
    || e.textContent || '').trim().slice(0, 30) + '"', Math.round(r.width), Math.round(r.height)]; })"""


def b27_first_screen(run) -> None:
    """B27: at 390 x 844 px the first block of the page text starts in the first screen."""
    ctx, pg = run.page(*SCREEN)
    for route in run.routes:
        run.goto(pg, route)
        first = pg.evaluate(FIRST_JS)
        if first and first["top"] >= SCREEN[1]:
            run.add(route, "error", "B27", f"At {SCREEN[0]} px the page text starts at {first['top']} px, under the first "
                                           f"screen ({SCREEN[1]} px): '{first['text']}'. Fold the list before it, or make the title block smaller")
    ctx.close()


def b28_headings(run) -> None:
    """B28: the heading scale and the space around an h2 at 1280 px."""
    ctx, pg = run.page(1280, 900)
    for route in run.routes:
        run.goto(pg, route)
        s = pg.evaluate(SCALE_JS)
        if not s:
            continue
        if s["h1"] and s["h2"] and s["h1"] < H1_H2 * s["h2"] - 0.5:
            run.add(route, "error", "B28", f"The h1 ({s['h1']:.0f} px) is less than {H1_H2} times the h2 ({s['h2']:.0f} px)")
        if s["h2"] and s["h3"] and s["h2"] < H2_H3 * s["h3"] - 0.5:
            run.add(route, "error", "B28", f"The h2 ({s['h2']:.0f} px) is less than {H2_H3} times the h3 ({s['h3']:.0f} px)")
        sp = s["space"]
        if sp and sp["above"] < ABOVE_BELOW * sp["below"] - 1:
            run.add(route, "error", "B28", f"The space above the h2 '{sp['text']}' ({sp['above']:.0f} px) is less than "
                                           f"{ABOVE_BELOW:g} times the space under it ({sp['below']:.0f} px)")
    ctx.close()


PANES_JS = r"""async () => { const wait = ms => new Promise(r => setTimeout(r, ms));
  if (!document.querySelector('[data-ds-api]')) return null;
  for (let i = 0; i < 100 && !document.querySelector('[data-ds-api] .section'); i++) await wait(100);
  const out = [];
  for (const row of document.querySelectorAll('[data-ds-api] .section-columns')) {
    const kids = [...row.children].map(k => k.getBoundingClientRect()).filter(r => r.width > 0 && r.height > 0);
    if (kids.length < 2 || Math.abs(kids[0].top - kids[1].top) > 4) continue;
    const text = Math.round(kids[0].width); if (text < PANE_MIN) out.push(text); }
  return out; }""".replace("PANE_MIN", "400")


def b29_api_panes(run) -> None:
    """B29: two panes of the API reference page side by side give the text pane 400 px or more."""
    for width in (1024, 1280):
        ctx, pg = run.page(width, 900)
        for route in run.routes:
            if getattr(run, "kinds", {}).get(route, "").split("+")[0] != "api-reference" and "reference/api" not in route:
                continue
            run.goto(pg, route)
            narrow = pg.evaluate(PANES_JS) or []
            if narrow:
                run.add(route, "error", "B29", f"At {width} px {len(narrow)} sections of the API page have two panes with a "
                                               f"text pane of {min(narrow)} px, 400 at least: show one column (scalar.css)")
        ctx.close()


def target_warnings(run) -> None:
    """B8 warning: at 390 px (a touch screen) the menu, search, and theme controls of each template are 44 x 44 px
    or larger."""
    for width in (390,):
        ctx, pg = run.page(width, 844)
        for route in run.templates:
            run.goto(pg, route)
            for name, w, h in pg.evaluate(TARGETS_JS, CONTROLS):
                if min(w, h) < TARGET:
                    run.add(route, "warning", "B8", f"At {width} px the control {name} is {w}x{h} px: {TARGET} x {TARGET} "
                                                    "px or larger is easier to hit with a thumb")
        ctx.close()
