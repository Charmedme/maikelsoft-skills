"""sitebrowse_chrome: the chrome budget B24, B25, and B26 of sitebrowse.py, and the Tab stops of B5 (doc-site).

The chrome is each part of a page that is not the text: the header, a bar, a banner, a box that stays on the screen.
On a phone, a header of 180 px and a fixed box take half of the first screen, so the budget is small:

- B24: at 390 and 1440 px, the header is one bar of 80 px or less.
- B25: at most one bar stays at the top of the screen: the header. The page navigation bar of a small screen
  (B21 keeps it at the top) joins the header as one band of 120 px or less. A second fixed or sticky bar is an error.
- B26: at 390 and 1440 px, at the top of the page and after a scroll, no fixed or sticky element covers the text
  of main (a banner, a consent box, a chat input, a feedback box). The header band, the sidebar, and the
  column "On this page" are not over the text: B20 and B23 check their edges.
- tab_stops (B5): at most 8 Tab stops come before the content. At 390 px, the count is the stops before the first
  stop in main. At 1440 px, the count is the stops of the header, because the sidebar comes before main.

Python standard library only; sitebrowse.py runs the browser.
"""
from __future__ import annotations

WIDTHS = (390, 1440)
HEADER_MAX = 80  # px: one bar
BAND_MAX = 120  # px: the header and the page navigation bar of a small screen
STOPS_MAX = 8
SKIP = "a.sl-skip-link, a.skip, a[href^='#']:first-child"

# The visible fixed and sticky elements that are a bar at the top: wide, low, and at the top of the viewport.
# The header band ends at the lowest bar that touches the header.
BARS_JS = r"""() => { const out = []; const vw = innerWidth, vh = innerHeight;
  const header = document.querySelector('header.header, body > header, header[role="banner"], header.top');
  const hr = header ? header.getBoundingClientRect() : null;
  for (const e of document.querySelectorAll('body *')) { const s = getComputedStyle(e);
    if (!['fixed', 'sticky'].includes(s.position) || s.display === 'none' || s.visibility === 'hidden' || !e.getClientRects().length) continue;
    if (e.matches('a[href^="#"]') || e.closest('dialog')) continue;
    if (header && header.contains(e) && e !== header) continue;
    if (out.some(o => o.el.contains(e))) continue;
    const r = e.getBoundingClientRect();
    if (r.width < vw * 0.6 || r.height >= vh * 0.4 || r.top > vh * 0.25 || r.bottom <= 0) continue;
    out.push({el: e, name: e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : ''),
              top: r.top, bottom: r.bottom, height: r.height, header: e === header}); }
  const head = out.find(o => o.header) || null;
  let band = head ? head.bottom : 0;
  const nav = out.filter(o => !o.header && head && Math.abs(o.top - band) <= 2 && o.el.querySelector('a[href^="#"], summary'));
  for (const o of nav) band = Math.max(band, o.bottom);
  return {header: head ? head.height : (hr ? hr.height : null), band,
          extra: out.filter(o => !o.header && !nav.includes(o)).map(o => o.name + ' (' + Math.round(o.height) + ' px)')}; }"""

# The text blocks of main that a fixed or sticky element covers. Each block is tested at a point near its start;
# a point under the header band is not tested.
COVER_JS = r"""(band) => { const out = [];
  const main = document.querySelector('main'); if (!main) return out;
  for (const e of main.querySelectorAll('p, li, h1, h2, h3, td, dt, dd')) { const r = e.getBoundingClientRect();
    if (!r.width || !r.height || r.top < band || r.top >= innerHeight - 4 || r.left < 0 || r.left >= innerWidth) continue;
    const x = r.left + Math.min(8, r.width / 2), y = r.top + Math.min(r.height / 2, 8);
    const top = document.elementFromPoint(x, y); if (!top || e.contains(top) || top.contains(e)) continue;
    let a = top; while (a && a !== document.body) { const s = getComputedStyle(a);
      if (['fixed', 'sticky'].includes(s.position)) { if (!main.contains(a) || !a.contains(e)) out.push(a.tagName.toLowerCase()
        + (typeof a.className === 'string' && a.className ? '.' + a.className.trim().split(/\s+/)[0] : '') + ' over "' + (e.textContent || '').trim().slice(0, 30) + '"'); break; }
      a = a.parentElement; } }
  return [...new Set(out)].slice(0, 3); }"""


def _bars(pg) -> dict:
    return pg.evaluate(BARS_JS)


def b24_header(run) -> None:
    """B24: at 390 and 1440 px, the header of each template is 80 px high or less."""
    for width in WIDTHS:
        ctx, pg = run.page(width, 900)
        for route in run.templates:
            run.goto(pg, route)
            height = _bars(pg)["header"]
            if height is not None and height > HEADER_MAX:
                run.add(route, "error", "B24", f"At {width} px the header is {height:.0f} px high, {HEADER_MAX} at most: "
                                               "one bar, without a second row, an announcement, or a sign-up item")
        ctx.close()


def b25_sticky(run) -> None:
    """B25: one bar at the top (the header, with the page navigation bar of a small screen), at the top of the page
    and after a scroll."""
    for width in WIDTHS:
        ctx, pg = run.page(width, 900)
        for route in run.templates:
            run.goto(pg, route)
            for state in ("top", "scroll"):
                if state == "scroll":
                    pg.mouse.wheel(0, 700)
                    pg.wait_for_timeout(150)
                bars = _bars(pg)
                for name in bars["extra"]:
                    run.add(route, "error", "B25", f"At {width} px ({state}) a second bar stays on the screen: {name}. "
                                                   "Only the header stays at the top")
                if bars["band"] > BAND_MAX:
                    run.add(route, "error", "B25", f"At {width} px ({state}) the header and the bar under it are "
                                                   f"{bars['band']:.0f} px high, {BAND_MAX} at most")
        ctx.close()


def b26_cover(run) -> None:
    """B26: no fixed or sticky element covers the text of main, at the top of the page and after a scroll."""
    for width in WIDTHS:
        ctx, pg = run.page(width, 900)
        for route in run.routes:
            run.goto(pg, route)
            for state in ("top", "scroll"):
                if state == "scroll":
                    pg.mouse.wheel(0, 700)
                    pg.wait_for_timeout(150)
                for item in pg.evaluate(COVER_JS, _bars(pg)["band"]):
                    run.add(route, "error", "B26", f"At {width} px ({state}) a fixed element covers the text: {item}")
        ctx.close()


STOP_JS = """(mode) => { const el = document.activeElement; if (!el || el === document.body) return 'none';
  if (el.closest('main')) return 'main';
  if (mode === 'header') { const h = el.closest('header'); if (!h && !el.matches('a[href^="#"]')) return 'out'; }
  return 'before'; }"""


def tab_stops(run, routes) -> None:
    """B5: at most 8 Tab stops before the content: at 390 px before main, at 1440 px in the header."""
    for width, mode in ((390, "main"), (1440, "header")):
        ctx, pg = run.page(width, 900)
        for route in routes:
            run.goto(pg, route)
            pg.evaluate("() => { window.scrollTo(0, 0); document.activeElement?.blur(); }")
            stops = 0
            for _ in range(60):
                pg.keyboard.press("Tab")
                where = pg.evaluate(STOP_JS, mode)
                if where in ("main", "out", "none"):
                    break
                stops += 1
            if stops > STOPS_MAX:
                place = "before the first stop in main" if mode == "main" else "in the header"
                run.add(route, "error", "B5", f"At {width} px {stops} Tab stops come {place}, {STOPS_MAX} at most")
        ctx.close()
