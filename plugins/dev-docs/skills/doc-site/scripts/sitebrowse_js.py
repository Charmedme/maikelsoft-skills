"""sitebrowse_js: the JavaScript snippets that sitebrowse.py runs in the page (doc-site).

Each value is the source of one function for Playwright page.evaluate. Python standard library only.
"""
JS = {
    "overflow": "() => document.documentElement.scrollWidth - document.documentElement.clientWidth",
    "diagrams": """() => { const out = []; const main = document.querySelector('main') || document.body;
      const mr = main.getBoundingClientRect();
      for (const el of main.querySelectorAll('svg, img[src$=".svg"]')) {
        if (el.closest('[aria-hidden="true"]') || el.tagName === 'svg' && (el.parentElement.closest('svg')
            || !(el.getAttribute('role') === 'img' || el.querySelector('text')))) continue;
        const r = el.getBoundingClientRect(); if (!r.width) continue;
        const box = el.closest('.ds-figure--scroll, [data-scroll-figure]');  // one wide SVG in its scroll box: scrolls on purpose
        let cut = !box && r.right > mr.right + 1;
        for (let a = el.parentElement; a && a !== main && !box; a = a.parentElement) if (a.scrollWidth > a.clientWidth + 1) cut = true;
        let min = null;
        if (el.tagName === 'svg') { const vb = el.viewBox.baseVal; const scale = vb && vb.width ? r.width / vb.width : 1;
          for (const t of el.querySelectorAll('text')) { const fs = parseFloat(getComputedStyle(t).fontSize) * scale; min = min === null ? fs : Math.min(min, fs); } }
        out.push({name: (el.querySelector && el.querySelector('title') || {}).textContent || el.getAttribute('alt') || el.getAttribute('src') || 'svg',
                  cut, min, src: el.tagName === 'IMG' ? el.src : null, width: r.width, scroll: !!box,
                  file: el.tagName === 'IMG' ? decodeURIComponent(new URL(el.src).pathname.split('/').pop()) : 'inline svg'}); }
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
    "lazy": "async () => { if (!document.querySelector('[data-ds-api]')) return; const wait = ms => new Promise(r => setTimeout(r, ms)); for (let i = 0; i < 200 && !document.querySelector('[data-ds-api] .section'); i++) await wait(100); for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) { scrollTo(0, y); await wait(60); } scrollTo(0, 0); await wait(300); }",
    "print": """() => { const shown = e => { const r = e.getBoundingClientRect(); return getComputedStyle(e).display !== 'none' && r.width > 0 && r.height > 0; };
      const nav = [...document.querySelectorAll('nav, [role="navigation"]')].filter(shown).length;
      const w = document.documentElement.clientWidth;
      const cut = [...document.querySelectorAll('table')].filter(t => t.getBoundingClientRect().right > w + 1).length;
      const ext = [...document.querySelectorAll('main a[href^="http"]')].filter(shown);  // a hidden link prints no target
      const shownUrl = ext.filter(a => /attr|http/.test(getComputedStyle(a, '::after').content) || a.textContent.includes(a.href)).length;
      return {nav, cut, ext: ext.length, shownUrl}; }""",
    "start": """(re) => { const rx = new RegExp(re, 'i'); const h = [...document.querySelectorAll('h1, h2, h3')].find(e => rx.test(e.textContent));
      if (!h) return null; const links = [...document.querySelectorAll('main a[href]')].filter(a => h.compareDocumentPosition(a) & 4);
      const first = links[0]; return {head: h.getBoundingClientRect().top, choice: first ? first.getBoundingClientRect().top : null, vh: innerHeight}; }""",
    "results": """() => { const d = document.querySelector('dialog[open], [role=dialog]'); if (!d) return [null, ''];
      const a = d.querySelector('.pagefind-ui__result-link') || d.querySelector('ul a[href], ol a[href]');
      return [a ? a.getAttribute('href') : null, d.innerText]; }""",
    # B17: the result links of the search dialog, best first.
    "result_links": """() => { const d = document.querySelector('dialog[open]'); if (!d) return [];
      const pf = [...d.querySelectorAll('.pagefind-ui__result-link')].filter(a => !a.closest('.pagefind-ui__result-nested'));
      return (pf.length ? pf : [...d.querySelectorAll('ul a[href], ol a[href]')]).map(a => a.getAttribute('href')); }""",
    "expanded": """b => b.hasAttribute('popovertarget') ? String(!!document.getElementById(b.getAttribute('popovertarget'))
      ?.matches(':popover-open')) : b.getAttribute('aria-expanded')""",  # the Starlight 0.43 menu button is a popover
    "dialog": "() => [...document.querySelectorAll('dialog[open], [role=dialog]')].some(d => d.getBoundingClientRect().height > 0)",
    "perf": """() => { window.__perf = {lcp: 0, cls: 0};
      new PerformanceObserver(l => { for (const e of l.getEntries()) window.__perf.lcp = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true});
      new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__perf.cls += e.value; }).observe({type: 'layout-shift', buffered: true}); }""",
    # B15: at 390 px each table fits its box, or its box scrolls; a row shown as a table row is not
    # higher than the limit, and no cell is narrower than 80 px (a stacked row is a card: no limit).
    "tables": """(limit) => [...document.querySelectorAll('main table')].flatMap((t, i) => {
        const box = t.closest('.ds-table') || t.parentElement; const bs = getComputedStyle(box);
        const out = []; const scrolls = /auto|scroll/.test(bs.overflowX);
        if (t.getBoundingClientRect().width > box.clientWidth + 1 && !scrolls) out.push('table ' + (i + 1) + ' is wider than its box and does not scroll');
        if (getComputedStyle(t).display === 'table') {
          for (const tr of t.querySelectorAll('tr')) { const h = tr.getBoundingClientRect().height;
            if (h > limit) { out.push('table ' + (i + 1) + ': a row is ' + Math.round(h) + ' px high (limit ' + limit + ')'); break; } }
          for (const c of t.querySelectorAll('td')) { const w = c.getBoundingClientRect().width;
            if (w && w < 80 && !scrolls) { out.push('table ' + (i + 1) + ': a cell is ' + Math.round(w) + ' px wide'); break; } } }
        return out; })""",
    # B16: one search with the Pagefind API of the site. Returns the result URLs, best first.
    "pagefind": """async (q) => { if (!window.__pf) { window.__pf = await import('/pagefind/pagefind.js'); await window.__pf.init(); }
        const r = await window.__pf.search(q); const data = await Promise.all(r.results.slice(0, 5).map(x => x.data()));
        return {count: r.results.length, top: data.map(d => d.url)}; }""",
    "eager": """async () => { for (const i of document.querySelectorAll('img[loading="lazy"]')) i.loading = 'eager';
        await Promise.all([...document.images].map(i => i.complete ? null : new Promise(r => { i.onload = i.onerror = r; })));
        await new Promise(r => setTimeout(r, 100)); }""",
    # B18: each screen image of main shows whole. For each image: an ancestor that clips it (overflow
    # hidden or clip, clip-path, contain paint), a part outside the viewport, or another element that
    # paints over a point of a 5 x 5 grid inside it (the zoom sign of demo 4 over the corner cut "Belonin").
    # Each grid row is scrolled to the middle of the viewport, so the sticky header is not in the way.
    # pointer-events is set to auto for the check, so an overlay with pointer-events none is found too.
    "whole": """async () => { const out = []; const main = document.querySelector('main') || document.body;
      const st = document.createElement('style'); st.textContent = 'main *, main *::before, main *::after { pointer-events: auto !important; }';
      document.head.append(st); const wait = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const shown = e => { for (let a = e; a && a !== document.documentElement; a = a.parentElement) { const s = getComputedStyle(a);
        if (+s.opacity === 0 || s.visibility === 'hidden' || s.display === 'none') return false; } return true; };
      const imgs = [...main.querySelectorAll('.ds-figure--screen img, img[data-zoom]')].filter(i => i.getBoundingClientRect().width > 0 && shown(i));
      for (const img of imgs) { const name = (img.getAttribute('src') || '').split('/').pop().slice(0, 60); const why = new Set();
        img.scrollIntoView({block: 'center'}); scrollTo(0, scrollY); await wait(); let r = img.getBoundingClientRect();
        if (r.left < -1 || r.right > document.documentElement.clientWidth + 1) why.add('outside the viewport (' + Math.round(r.left) + ' to ' + Math.round(r.right) + ' px)');
        for (let a = img.parentElement; a && a !== document.documentElement; a = a.parentElement) { const s = getComputedStyle(a); const b = a.getBoundingClientRect();
          const clips = /hidden|clip/.test(s.overflowX + s.overflowY) || s.clipPath !== 'none' || /paint|strict|content/.test(s.contain);
          if (clips && (r.left < b.left - 1 || r.right > b.right + 1 || r.top < b.top - 1 || r.bottom > b.bottom + 1))
            why.add('cut by ' + a.tagName.toLowerCase() + (a.className && typeof a.className === 'string' ? '.' + a.className.trim().split(/\\s+/)[0] : '')); }
        for (const fy of [0.04, 0.27, 0.5, 0.73, 0.96]) { const absY = r.top + scrollY + r.height * fy; scrollTo(0, absY - innerHeight / 2); await wait();
          const rr = img.getBoundingClientRect(); const y = rr.top + rr.height * fy;
          for (const fx of [0.04, 0.27, 0.5, 0.73, 0.96]) { const x = rr.left + rr.width * fx; if (x < 0 || x >= innerWidth) continue;
            for (const top of document.elementsFromPoint(x, y)) { if (top === img) break;
              if (top.contains(img) || !shown(top)) continue;
              why.add('under ' + top.tagName.toLowerCase() + (typeof top.className === 'string' && top.className ? '.' + top.className.trim().split(/\\s+/)[0] : '')); break; } } }
        if (why.size) out.push(name + ': ' + [...why].join(', ')); }
      st.remove(); return out; }""",
    "menu_shot": """() => { const b = document.querySelector('header button[aria-expanded], button[popovertarget]');
        if (b && getComputedStyle(b).display !== 'none') b.click(); }""",
}
