"""sitebrowse_sweep: the layout checks B20, B22, and B23 of sitebrowse.py, and the sweep sheets of B13 (doc-site).

The rules and the breakpoint table are in references/layout.md; the tokens are in layout.css of the scaffold
(Starlight) and in the layout block of site_theme.py (static profile). The checks read the tokens from the page
(a probe element with the width var(--ds-...)), so a site with other token values is checked against its own values.

B20 (edges): the content starts one gutter after the sidebar, or one gutter after the screen edge without the
sidebar, on each page. It ends one gutter before the TOC column, else one gutter before the screen edge, or at the
content maximum. B22 (measure): the longest full line of running text has 80 characters or less (WCAG 1.4.8; more
than 75 is a warning), and with room for the measure the average full line has 45 characters or more (the classic
range of 45 to 75 characters for a line of running text).
A text block is not wider than the measure. B23 (sweep): from 320 to 1920 px in steps of 40 px, at 200% and 400%
zoom, and with the text spacing of WCAG 1.4.12: no sideways scroll, no overlap of content, sidebar, and TOC, each
breakpoint state of layout.md, cards not narrower than the card minimum, a table that does not fit scrolls in its
own box. Python standard library only; sitebrowse.py runs the browser.
"""
from __future__ import annotations

import pathlib

TOLERANCE = 1.5  # px: sub-pixel rounding of the clamp() gutter
EDGE_WIDTHS = (390, 820, 1152, 1440, 1920)
MEASURE_WIDTHS = (390, 1024, 1152, 1280, 1440)  # 1024 and 1280: a TOC column or a panel beside the text (AP7)
SWEEP = tuple(range(320, 1921, 40))
SHEET_WIDTHS = (320, 390, 640, 800, 1024, 1152, 1280, 1440, 1920)
SHEET_SCALE = 0.3
MENU_BP = 800  # 50rem: the sidebar replaces the menu button; the search button shows its label (layout.md)
TOC_BP = 1152  # 72rem: the TOC column replaces the bar "On this page" (layout.md)
ZOOM = ((200, 1280, 720), (400, 1280, 720))  # WCAG 1.4.4 and 1.4.10: a 1280 px window at 200% and 400%
MAX_CHARS, WARN_CHARS, MIN_CHARS = 80, 75, 45
SPACING_CSS = ("*{line-height:1.5 !important;letter-spacing:0.12em !important;word-spacing:0.16em !important}"
               "p{margin-bottom:2em !important}")  # WCAG 1.4.12, the values of the Understanding page

PROBE_JS = r"""() => {
  const vis = e => { if (!e) return false; for (let a = e; a; a = a.parentElement) { const s = getComputedStyle(a);
      if (s.display === 'none' || s.visibility === 'hidden') return false; }
    const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const px = v => { const d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;height:0;width:' + v;
    document.body.append(d); const w = d.getBoundingClientRect().width; d.remove(); return w; };
  const content = document.querySelector('main .sl-container') || document.querySelector('main .ds-content') || document.querySelector('main');
  if (!content) return null;
  const md = document.querySelector('.sl-markdown-content') || document.querySelector('.ds-body') || content;
  const c = content.getBoundingClientRect();
  const sideEl = document.querySelector('.sidebar-pane, .ds-sidebar');
  const side = vis(sideEl) && sideEl.getBoundingClientRect().width < innerWidth * 0.6 ? sideEl.getBoundingClientRect().right : null;
  const tocEl = [...document.querySelectorAll('.right-sidebar-panel, .ds-toc')].find(e => vis(e) && e.querySelector('a'));
  const links = new Set([...document.querySelectorAll('starlight-toc a, mobile-starlight-toc a, .ds-toc a, .ds-tocbar a, .ds-outline a')]
    .map(a => a.getAttribute('href')).filter(h => h && h.startsWith('#') && !/^#_?top$/.test(h)));
  const name = e => (e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/)[0] : ''));
  const wide = [], prose = [], cards = [], tables = [];
  // Without the layout tokens (a site of an older scaffold), the values of layout.md.
  const measure = px('var(--ds-measure)') || 32 * parseFloat(getComputedStyle(md).fontSize), card = px('var(--ds-card-min)') || 224;
  for (const e of md.children) { if (!vis(e) || getComputedStyle(e).position === 'absolute') continue; const r = e.getBoundingClientRect();
    if (r.right > c.right + 1.5) wide.push(name(e) + ' ends at x ' + Math.round(r.right));
    if (e.matches('p, h2, h3, h4, blockquote, .starlight-aside') && measure && r.width > measure + 1.5) prose.push(name(e) + ' ' + Math.round(r.width) + ' px'); }
  for (const g of md.querySelectorAll('.ds-card-grid, .ds-topics, .ds-start-topics')) { if (!vis(g)) continue; const gw = g.getBoundingClientRect().width;
    for (const i of g.children) { const w = i.getBoundingClientRect().width;
      if (card && w && w < Math.min(card, gw) - 1.5) { cards.push(name(g) + ' card ' + Math.round(w) + ' px'); break; } } }
  for (const t of md.querySelectorAll('.ds-table, .ds-scroll')) { if (!vis(t)) continue; const s = getComputedStyle(t);
    if (t.scrollWidth > t.clientWidth + 1 && !/auto|scroll/.test(s.overflowX)) tables.push(name(t)); }
  const show = sel => [...document.querySelectorAll(sel)].some(vis);
  const barEl = [...document.querySelectorAll('mobile-starlight-toc summary .toggle, .ds-tocbar summary')].find(vis);
  return {left: c.left, right: c.right, vw: document.documentElement.clientWidth, side, toc: tocEl ? tocEl.getBoundingClientRect().left : null,
    sections: links.size, bar: show('mobile-starlight-toc nav, .ds-tocbar'), barLeft: barEl ? barEl.getBoundingClientRect().left : null, menu: show('.sl-menu-button, .ds-menubtn'),
    label: show('header site-search button[data-open-modal], .ds-header .ds-searchbtn')  // a start page can hide it: its hero has the search
      ? show('site-search button[data-open-modal] > span, .ds-header .ds-searchbtn .label') : null,
    gutter: px('var(--ds-gutter)') || Math.min(40, Math.max(16, 9.1429 + 0.021429 * innerWidth)), measure,
    outline: getComputedStyle(document.documentElement).getPropertyValue('--ds-outline').trim(),
    max: px('var(--ds-content-max)') || 960, card,
    hscroll: document.documentElement.scrollWidth - document.documentElement.clientWidth, wide, prose, cards, tables,
    api: !!document.querySelector('.scalar-app, [data-ds-api]')};
}"""

# Characters on each line of the 4 longest paragraphs of running text: one range for each character, grouped by
# the line box. The last line of a paragraph is not a full line.
LINES_JS = r"""() => {
  const md = document.querySelector('.sl-markdown-content') || document.querySelector('.ds-body'); if (!md) return [];
  const ps = [...md.querySelectorAll(':scope > p, :scope > ul > li, :scope > ol > li > p, .starlight-aside p')]
    .filter(p => p.getClientRects().length && !/^pre/.test(getComputedStyle(p).whiteSpace))  // pre-line: lines on purpose
    .sort((a, b) => b.textContent.length - a.textContent.length).slice(0, 4);
  return ps.map(p => { const lines = new Map(), walk = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); let n;
    while ((n = walk.nextNode())) for (let i = 0; i < n.length; i++) { if (/\s/.test(n.data[i])) continue;
      const rg = document.createRange(); rg.setStart(n, i); rg.setEnd(n, i + 1); const r = rg.getClientRects()[0]; if (!r) continue;
      const k = Math.round(r.bottom / 6); lines.set(k, (lines.get(k) || 0) + 1); }
    const words = p.textContent.trim().split(/\s+/).length, chars = [...lines.values()];
    const spaces = chars.length ? (words - 1) / chars.length : 0;  // a line also holds its spaces
    return {text: p.textContent.trim().slice(0, 40), lines: chars.map(x => Math.round(x + spaces))}; });
}"""

CLIP_JS = r"""() => { const out = [];
  for (const e of document.querySelectorAll('header *, nav *, main *')) { const s = getComputedStyle(e);
    const r = e.getBoundingClientRect();  // a visually hidden element (1 px, clip-path) is no cut text
    if (!/hidden|clip/.test(s.overflowY) || !e.textContent.trim() || r.width <= 2 || r.height <= 2 || s.clipPath !== 'none') continue;
    if (e.scrollHeight > e.clientHeight + 2 && s.textOverflow !== 'ellipsis' && !e.matches('.sr-only, .ds-sr, .sr-only *'))
      out.push(e.tagName.toLowerCase() + ' ' + e.textContent.trim().slice(0, 30)); if (out.length > 2) break; }
  return out; }"""

LINES_OVERLAY_JS = r"""(p) => { const add = (x, color) => { const i = document.createElement('i');
    i.style.cssText = 'position:fixed;top:0;bottom:0;width:2px;z-index:99999;pointer-events:none;left:' + x + 'px;background:' + color; document.body.append(i); };
  add(p.left, '#1565c0'); add(p.right - 2, '#d32f2f'); if (p.measure) add(p.left + p.measure, '#2e7d32'); }"""


def edge_findings(p: dict) -> list[str]:
    """Rule 1 and 2 of layout.md for one probe: the left edge and the right edge of the content."""
    out = []
    left = (p["side"] or 0) + p["gutter"]
    if p.get("barLeft") is not None and abs(p["barLeft"] - p["left"]) > TOLERANCE:
        out.append(f"the bar 'On this page' starts at x {p['barLeft']:.0f}, not at the content edge x {p['left']:.0f}")
    if abs(p["left"] - left) > TOLERANCE:
        where = f"the sidebar ends at x {p['side']:.0f}" if p["side"] is not None else "no sidebar"
        out.append(f"the content starts at x {p['left']:.0f}, not at x {left:.0f} ({where}, gutter {p['gutter']:.0f} px)")
    if p["toc"] is not None:
        right, why = p["toc"] - p["gutter"], f"one gutter before the TOC column at x {p['toc']:.0f}"
    else:
        right = min(p["vw"] - p["gutter"], p["left"] + p["max"]) if p["max"] else p["vw"] - p["gutter"]
        why = "the content maximum" if p["max"] and right == p["left"] + p["max"] else "one gutter before the screen edge"
    if abs(p["right"] - right) > TOLERANCE:
        out.append(f"the content ends at x {p['right']:.0f}, not at x {right:.0f} ({why})")
    return out


def state_findings(width: int, p: dict) -> list[str]:
    """Rule 4 of layout.md: the state of each breakpoint, and the blocks in the content area, at one CSS width."""
    out = []
    wide = width >= MENU_BP
    if (p["side"] is not None) != wide or p["menu"] == wide:
        out.append(f"the sidebar is {'shown' if p['side'] is not None else 'hidden'} and the menu button "
                   f"{'shown' if p['menu'] else 'hidden'}; from {MENU_BP} px the sidebar, under it the menu button")
    if p["label"] is not None and p["label"] != wide:
        out.append(f"the search button {'shows' if p['label'] else 'hides'} its label; it shows it from {MENU_BP} px")
    if p["sections"] >= 2:
        inline = p.get("outline") == "inline"  # the layout option outline=inline (layout.md): a list under the title
        rail = width >= TOC_BP and not inline
        if (p["toc"] is not None) != rail or (p["bar"] == rail and not inline) or (inline and p["bar"]):
            out.append(f"the TOC column is {'shown' if p['toc'] is not None else 'hidden'} and the bar "
                       f"{'shown' if p['bar'] else 'hidden'}; "
                       + ("this site has the list under the title, and no column and no bar" if inline
                          else f"from {TOC_BP} px the column, under it the bar"))
    if p["hscroll"] > 0:
        out.append(f"the page scrolls sideways by {p['hscroll']} px (WCAG 1.4.10)")
    if p["side"] is not None and p["left"] < p["side"] - TOLERANCE:
        out.append(f"the content (x {p['left']:.0f}) is under the sidebar (to x {p['side']:.0f})")
    if p["toc"] is not None and p["right"] > p["toc"] + TOLERANCE:
        out.append(f"the content (to x {p['right']:.0f}) is under the TOC column (from x {p['toc']:.0f})")
    out += [f"a block runs out of the content area: {w}" for w in p["wide"][:2]]
    out += [f"a text block is wider than the measure ({p['measure']:.0f} px): {w}" for w in p["prose"][:2]]
    out += [f"a card is narrower than the card minimum ({p['card']:.0f} px): {c}" for c in p["cards"][:1]]
    out += [f"a table is wider than its box and does not scroll in it: {t}" for t in p["tables"][:1]]
    return out


def measure_findings(paragraphs: list[dict], room: bool) -> list[tuple[str, str]]:
    """Rule 3 of layout.md: (severity, message) for the full lines of the longest paragraphs."""
    out = []
    for par in paragraphs:
        full = par["lines"][:-1]
        if len(full) < 2:
            continue
        longest, avg = max(full), sum(full) / len(full)
        if longest > MAX_CHARS:
            out.append(("error", f"a line of '{par['text']}' has {longest} characters, {MAX_CHARS} at most (WCAG 1.4.8)"))
        elif longest > WARN_CHARS:
            out.append(("warning", f"a line of '{par['text']}' has {longest} characters; the measure gives {WARN_CHARS} at most"))
        if room and avg < MIN_CHARS:
            out.append(("error", f"the lines of '{par['text']}' have {avg:.0f} characters on average, {MIN_CHARS} at least"))
    return out


def _probe(run, pg, route, scheme=None):
    run.goto(pg, route, scheme)
    p = pg.evaluate(PROBE_JS)
    return p if p and not p["api"] else None  # the API reference page has the layout of Scalar


def b20_edges(run) -> None:
    for width in EDGE_WIDTHS:
        for scheme in ("light", "dark"):
            ctx, pg = run.page(width, 900, scheme)
            for route in dict.fromkeys(run.routes if scheme == "light" else run.templates):
                if p := _probe(run, pg, route, scheme):
                    for msg in edge_findings(p):
                        run.add(route, "error", "B20", f"{scheme}, {width} px: {msg}")
            ctx.close()


def b22_measure(run) -> None:
    for width in MEASURE_WIDTHS:
        ctx, pg = run.page(width, 900)
        for route in run.routes:
            if not (p := _probe(run, pg, route)):
                continue
            for sev, msg in measure_findings(pg.evaluate(LINES_JS), p["right"] - p["left"] >= p["measure"] - 1):
                run.add(route, sev, "B22", f"{width} px: {msg}")
            for msg in p["prose"][:2]:
                run.add(route, "error", "B22", f"{width} px: a text block is wider than the measure ({p['measure']:.0f} px): {msg}")
        ctx.close()


def _sweep_one(run, pg, route, width, label, spacing=False) -> None:
    if not (p := _probe(run, pg, route)):
        return
    if spacing:
        pg.add_style_tag(content=SPACING_CSS)
        p = pg.evaluate(PROBE_JS)
        for clip in pg.evaluate(CLIP_JS):
            run.add(route, "error", "B23", f"{label}: text is cut with the text spacing of WCAG 1.4.12: {clip}")
    for msg in state_findings(width, p) + ([] if spacing else edge_findings(p)):
        run.add(route, "error", "B23", f"{label}: {msg}")


def b23_sweep(run) -> None:
    ctx, pg = run.page(SWEEP[0], 900)
    for width in SWEEP:
        pg.set_viewport_size({"width": width, "height": 900})
        for route in run.templates:
            _sweep_one(run, pg, route, width, f"{width} px")
    ctx.close()
    for zoom, w, h in ZOOM:
        css = w * 100 // zoom
        ctx, pg = run.page(css, h * 100 // zoom, device_scale_factor=zoom / 100)
        for route in run.templates:
            _sweep_one(run, pg, route, css, f"{zoom}% zoom ({css} CSS px)")
        ctx.close()
    for width in (320, 1280):
        ctx, pg = run.page(width, 900)
        for route in run.templates:
            _sweep_one(run, pg, route, width, f"{width} px, text spacing", spacing=True)
        ctx.close()


def sweep_sheets(run, out: pathlib.Path, shots: list[tuple[str, str]]) -> list[str]:
    """B13: one sheet for each theme. A row for each template, a column for each width of SHEET_WIDTHS, the top
    900 px of the page at 30%. Blue line: the content left edge; red: the content right edge; green: the measure."""
    names = []
    tmp = out / "sweep-tiles"
    tmp.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        ctx, pg = run.page(SHEET_WIDTHS[0], 900, theme)
        rows = []
        for route, name in shots:
            cells = []
            for width in SHEET_WIDTHS:
                pg.set_viewport_size({"width": width, "height": 900})
                run.goto(pg, route, theme)
                if p := pg.evaluate(PROBE_JS):
                    pg.evaluate(LINES_OVERLAY_JS, p)
                tile = tmp / f"{name}-{width}-{theme}.png"
                pg.screenshot(path=str(tile))
                cells.append(f'<td><img src="{tile.name}" width="{int(width * SHEET_SCALE)}"></td>')
            rows.append(f"<tr><th>{name}</th>{''.join(cells)}</tr>")
        head = "".join(f"<th>{w} px</th>" for w in SHEET_WIDTHS)
        sheet = tmp / f"sweep-{theme}.html"
        sheet.write_text("<!doctype html><style>body{margin:8px;background:#777;font:14px sans-serif;color:#fff}"
                         "td,th{vertical-align:top;padding:4px;text-align:left}img{display:block;height:auto}</style>"
                         f"<p>Blue: content left edge. Red: content right edge. Green: the measure.</p>"
                         f"<table><tr><th></th>{head}</tr>{''.join(rows)}</table>", encoding="utf-8")
        pg.set_viewport_size({"width": int(sum(SHEET_WIDTHS) * SHEET_SCALE) + 300, "height": 900})
        pg.goto(sheet.resolve().as_uri())
        pg.screenshot(path=str(out / f"sweep-{theme}.png"), full_page=True)
        names.append(f"sweep-{theme}.png")
        ctx.close()
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    return names
