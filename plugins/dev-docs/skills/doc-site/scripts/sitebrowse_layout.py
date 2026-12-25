"""sitebrowse_layout: the layout checks B2, B3, and B21 of sitebrowse.py (doc-site).

B2: no page scrolls sideways at 320 px and at 1440 px (a wide hero image ran out of the hero at 1440 px only).
B3: each diagram fits its column, and its SVG text has the minimum size. The message names the file of the
SVG. One wide SVG in its scroll box (ds-figure--scroll) scrolls on purpose: B3 measures its text at the width
that the box shows, its natural width.

The checks of the layout system (B20, B22, B23) are in sitebrowse_sweep.py. B21: the page navigation
("Op deze pagina") of a page with 2 or more sections is visible and in the Tab order at the top of the page at
390, 820, and 1440 px (owner, run 3: a bar that waited for a scroll is an accessibility failure, never a design
choice). Python standard library only; sitebrowse.py runs
the browser.
"""
from __future__ import annotations

from sitebrowse_js import JS

REFLOW_WIDTHS = (320, 1440)  # B2: WCAG 1.4.10 at 320 px, and the desktop width of the screenshot set
NAV_WIDTHS = (390, 820, 1440)
TAB_LIMIT = 20  # Tab presses after the last focusable element before the page navigation (a sidebar of any size)
SECTIONS = 3  # route-data.ts and site_html.py give a page navigation from 3 sections (h2)
NAV = ("mobile-starlight-toc summary, starlight-toc a, .ds-toc a, .ds-tocbar summary, .ds-outline a, "
       ".ds-outline summary")  # .ds-outline: outline=inline; a long list is folded (B27)

# The main column, the sidebar, and the number of section links of the page navigation (the link to the top of the
# page does not count). B21 reads it.
COLUMN_JS = """() => { const c = document.querySelector('main .sl-container') || document.querySelector('.sl-markdown-content')
    || document.querySelector('main .ds-content') || document.querySelector('main'); if (!c) return null; const r = c.getBoundingClientRect();
  const nav = document.querySelector('nav.sidebar, .sidebar-pane, .ds-sidebar');
  const side = !!nav && nav.getClientRects().length > 0 && nav.getBoundingClientRect().width > 0;
  const links = new Set([...document.querySelectorAll('starlight-toc a, mobile-starlight-toc a, .ds-toc a, .ds-tocbar a, .ds-outline a')]
    .map(a => a.getAttribute('href')).filter(h => h && h.startsWith('#') && !/^#_?top$/.test(h)));
  const heads = document.querySelectorAll('main h2[id], main .sl-heading-wrapper > h2').length;
  const kind = document.querySelector('meta[name="doc-type"]')?.content || '';
  const landing = ['start', 'overview'].includes(kind) || !!document.querySelector('.ds-start, .ds-start-topics, .ds-start-hero');
  return {left: r.left, width: r.width, side, toc: links.size, heads, landing, api: !!document.querySelector('.scalar-app, [data-ds-api]')}; }"""

# The visible page navigation elements at the top of the page: on screen, not hidden, not under another element.
VISIBLE_JS = """(sel) => { const out = [];
  for (const e of document.querySelectorAll(sel)) { const r = e.getBoundingClientRect();
    if (!r.width || !r.height || r.bottom <= 0 || r.top >= innerHeight || r.right <= 0 || r.left >= innerWidth) continue;
    let hidden = false; for (let a = e; a; a = a.parentElement) { const s = getComputedStyle(a);
      if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity === 0) { hidden = true; break; } }
    if (hidden) continue;
    const x = Math.min(innerWidth - 1, Math.max(0, r.left + Math.min(8, r.width / 2)));
    const y = Math.min(innerHeight - 1, Math.max(0, r.top + r.height / 2)); const top = document.elementFromPoint(x, y);
    if (top && (e.contains(top) || top.contains(e))) out.push(e.tagName.toLowerCase() + ' ' + (e.textContent || '').trim().slice(0, 30)); }
  return out; }"""


def b2_reflow(run) -> None:
    for width in REFLOW_WIDTHS:
        ctx, pg = run.page(width, 800)
        for route in run.routes:
            run.goto(pg, route)
            if (extra := pg.evaluate(JS["overflow"])) > 0:
                run.add(route, "error", "B2", f"At {width} px the page scrolls sideways by {extra} px")
        ctx.close()


def b3_diagrams(run) -> None:
    for width, floor in ((1440, 14), (820, None), (390, 12)):
        ctx, pg = run.page(width)
        for route in run.routes:
            run.goto(pg, route)
            for d in pg.evaluate(JS["diagrams"]):
                if d["src"] and d["min"] is None:
                    d["min"] = pg.evaluate(JS["svgtext"], [d["src"], d["width"]])
                name = f"'{d['name'][:40]}' ({d['file']}{', scroll box' if d['scroll'] else ''})"
                if width >= 820 and d["cut"]:
                    run.add(route, "error", "B3", f"At {width} px the diagram {name} does not fit its column")
                if floor and d["min"] is not None and d["min"] < floor:
                    run.add(route, "error", "B3", f"At {width} px the text of {name} is {d['min']:.1f} px "
                                                  f"(at least {floor} px)")
        ctx.close()


def b21_page_nav(run) -> None:
    """B21: a page with 3 or more sections (h2) shows its page navigation at the top of the page, and Tab reaches it.
    A page with the sections and no page navigation in the HTML fails too."""
    pages = []
    ctx, pg = run.page(1440, 900)
    for route in run.routes:
        run.goto(pg, route)
        col = pg.evaluate(COLUMN_JS)
        if col and (col["toc"] >= 2 or col["heads"] >= SECTIONS and not col["api"] and not col["landing"]):  # a start
            pages.append(route)  # or overview page lists topics, not sections: it has no page navigation at any width
    ctx.close()
    picks = [r for r in run.templates if r in pages] or pages[:1]
    for width in NAV_WIDTHS:
        ctx, pg = run.page(width, 900)
        for route in pages:
            run.goto(pg, route)
            if not pg.evaluate(VISIBLE_JS, NAV):
                run.add(route, "error", "B21", f"At {width} px the page navigation of this page with sections is not "
                        "visible at the top of the page: show it from the start, at each screen size")
            elif route in picks and not _tab_reaches(pg):
                run.add(route, "error", "B21", f"At {width} px Tab from the top of the page does not reach the page "
                        "navigation")
        ctx.close()


def _tab_reaches(pg) -> bool:
    pg.evaluate("() => { window.scrollTo(0, 0); document.activeElement?.blur(); }")
    for _ in range(pg.evaluate("() => document.querySelectorAll('a[href], button, input, select, summary, [tabindex]').length") + TAB_LIMIT):
        pg.keyboard.press("Tab")
        if pg.evaluate(f"() => !!document.activeElement?.matches({NAV!r})"):
            return True
    return False
