"""sitebrowse_search: the search checks B7, B16, and B17 of sitebrowse.py (doc-site).

- B7: Ctrl+K and / open the search dialog. A click on the search box of the start page and the 404
  page opens it at 1440 px, and a tap opens it at 390 px (defect S2 of demo 2: the box did nothing).
  Each known query of sitecheck.json "search" gives the expected page first. Each result row of the Pagefind UI
  shows the path of its page above its snippet (src/pagefind-ui.mjs; static profile: site.js), so two pages with one
  title differ.
- B16: each search term of a page (meta search-terms) and each search word of task-test.md finds a
  page with the Pagefind API.
- B17: the reader types whole questions and other words. Each question of task-test.md, typed in the
  search box of the site, shows its answer page in the first 3 results, else an error (review B of
  demo 4: the right page 4th is a page that a reader does not open). Each synonym of src/search.json
  gives the same first page as its term. Each synonym of the Synonyms table of task-test.md shows the
  first page of its word in the first 3 results. The search box drops the question words and replaces a synonym (src/pagefind-ui.mjs).
  One summary line counts the questions that pass (defect S17: one warning for each question was noise).
Python standard library only; Playwright comes from sitebrowse.py.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urlsplit

import sitebrowse_js
import sitebrowse_page
import sitecheck_nav as nav
import sitecheck_rules as rules

JS = sitebrowse_js.JS
TOP = 3  # B17: the answer page is in the first 3 results
BOX = "ds-search-box button, .ds-search-box"
# B7: the result rows of the Pagefind UI, and the rows with a path line.
PATHS = ("() => { const rows = [...document.querySelectorAll('dialog[open] .pagefind-ui__result, dialog.ds-search[open] li')]; return [rows.length, "
         "rows.filter(r => (r.querySelector('[data-ds-result-path]')?.textContent || '').trim()).length]; }")


PREFIX = [""]  # the sub-path of a site under a base (/repo/), set by each check from the canonical link


def _path(url) -> str:
    """The route of a URL, without index.html and without the sub-path of the site."""
    path = re.sub(r"index\.html$", "", urlsplit(url or "").path)
    return path[len(PREFIX[0]):] if PREFIX[0] and path.startswith(PREFIX[0] + "/") else path


def _prefix(run) -> None:
    root = getattr(run, "root", None)
    PREFIX[0] = sitebrowse_page.base_of(root).rstrip("/") if root else ""


def _ui_search(run, pg, route: str, query: str) -> list[str] | None:
    """Type a query into the search dialog of the site. Return the result links, best first, or None."""
    box = pg.locator("dialog[open] input:visible, [role=dialog] input:visible").first
    for _ in range(2):  # a second try when the page was not ready for the shortcut
        run.goto(pg, route)
        pg.wait_for_timeout(200)
        pg.keyboard.press("Control+k")
        for _ in range(12):  # Pagefind loads its UI after the dialog opens: wait up to 3 s for the input
            box.count() or pg.wait_for_timeout(250)
        if box.count():
            break
    else:
        return None
    box.fill(query)
    links: list[str] = []
    for _ in range(20):  # the UI waits 300 ms after the last key; the result links come one by one
        pg.wait_for_timeout(250)
        message = pg.evaluate("() => (document.querySelector('dialog[open] .pagefind-ui__message, dialog[open] [role=status]')"
                              "?.textContent) || ''")
        searching = message.rstrip().endswith(("...", "…"))  # "Zoeken naar ...": the results still come
        count = int((re.search(r"\d+", message) or [0])[0]) if query.lower() in message.lower() and not searching else -1
        links = pg.evaluate(JS["result_links"])
        if count == 0 or (count > 0 and len(links) >= min(count, 5)):
            break
    return links


def b7_search(run):
    _prefix(run)
    ctx, pg = run.page()
    route = run.routes[0]
    for key in ("Control+k", "/"):
        run.goto(pg, route)
        pg.keyboard.press(key)
        pg.wait_for_timeout(300)
        if not pg.evaluate(JS["dialog"]):
            run.add(route, "error", "B7", f"{key} does not open the search")
    for target in [r for r in (route, "/404.html") if r in run.routes or r == "/404.html"]:
        for width, touch in ((1440, False), (390, True)):
            c2 = run.browser.new_context(viewport={"width": width, "height": 900}, has_touch=touch)
            p2 = c2.new_page()
            run.goto(p2, target)
            box = p2.locator(BOX).first
            if box.count() and box.is_visible():
                box.tap() if touch else box.click()
                p2.wait_for_timeout(400)
                if not p2.evaluate(JS["dialog"]):
                    run.add(target, "error", "B7", f"A {'tap' if touch else 'click'} on the search box at {width} px "
                                                   "does not open the search (the click must not reach the window)")
            c2.close()
    lang = pg.evaluate("() => document.documentElement.lang")
    terms = [t.split(",")[0].strip() for t in list(getattr(run, "terms", {}).values()) if t.strip()][:1]
    for q in [*run.cfg.get("search", []), *({"query": t} for t in terms), {"query": "zzqxjw"}]:  # the last query has no result: its message only
        run.goto(pg, route)
        pg.keyboard.press("Control+k")
        box = pg.locator("dialog[open] input:visible, [role=dialog] input:visible").first
        for _ in range(12):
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
        rows, paths = pg.evaluate(PATHS)
        if rows > paths:
            run.add(route, "error", "B7", f"Search '{q.get('query')}': {rows - paths} of {rows} result rows have no path "
                                          "line (the section of the page above the snippet)")
        if lang.lower().startswith("nl") and (m := rules.EN_PHRASES.search(text)):
            run.add(route, "error", "B7", f"Search '{q.get('query')}': English result text '{m.group(0)}' on a Dutch page")
    ctx.close()


def b16_terms(run):
    """Each search term of a page (meta search-terms) and each search word of task-test.md finds a page."""
    _prefix(run)
    def fallback(route):  # an untranslated page under /en/ has the terms of its source page: the source index has them
        seg, _, rest = route.strip("/").partition("/")
        return bool(rest) and (run.root / seg).is_dir() and len(seg) <= 3 and run.terms.get(f"/{rest}/") == run.terms[route]
    queries = [(q.strip(), route, "error") for route, terms in run.terms.items() if not fallback(route)
               for q in terms.split(",") if q.strip()]
    queries += [q for q in run.task_search if q[2] == "error"]  # the whole questions are B17
    if not queries:
        return
    ctx, pg = run.page()
    home = None
    for query, page, severity in queries:
        # Pagefind loads the index of the language of the open page: search from the start page of that language
        # (demo of run 2, D8: the English terms were searched in the Dutch index).
        seg = (page or "/").strip("/").split("/")[0]
        prefix = f"/{seg}/" if re.fullmatch(r"[a-z]{2,3}(-[a-z]{2})?", seg) and (run.root / seg).is_dir() else "/"
        if prefix != home:
            run.goto(pg, prefix)
            home = prefix
        try:
            res = pg.evaluate(JS["pagefind"], query)
        except Exception as e:  # noqa: BLE001 - a site without Pagefind: one finding, then stop
            run.add("/", "error", "B16", f"The Pagefind API does not load: {str(e).splitlines()[0][:100]}")
            break
        if not res["count"]:
            run.add(page or "/", severity, "B16", f"The search '{query}' finds no page")
        elif page and not any(_path(u) == _path(page) for u in res["top"]):
            run.add(page, "warning", "B16", f"The search '{query}' does not show this page in the first 5 results")
    ctx.close()


def b17_sentences(run):
    """Whole questions and synonyms, typed in the search box of the site as a reader does."""
    _prefix(run)
    questions = [(q, page) for q, page, sev in run.task_search if sev == "warning" and page]
    words = {}
    path = run.root.parent / "src" / "search.json"
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        lang = (run.lang or "nl")[:2]
        words = data.get("synonyms", {}).get(lang, {})
    pairs = nav.task_synonyms(run.root, run.cfg, run.args.task_test)
    if not questions and not words and not pairs:
        return
    ctx, pg = run.page()
    route = run.routes[0]
    passed = 0
    for question, page in questions:
        links = _ui_search(run, pg, route, question)
        if links is None:
            run.add(route, "error", "B17", "The search dialog does not open")
            break
        top = [_path(u) for u in links[:TOP]]
        if not links:
            run.add(page, "error", "B17", f"The question '{question}' finds no page in the search box")
        elif _path(page) not in top:
            run.add(page, "error", "B17", f"The question '{question}' does not show this page in the first {TOP} results")
        else:
            passed += 1
    for word, term in list(words.items())[:20]:
        mine, theirs = _ui_search(run, pg, route, word) or [], _ui_search(run, pg, route, term) or []
        if theirs and (not mine or _path(mine[0]) != _path(theirs[0])):
            run.add(route, "error", "B17", f"The synonym '{word}' does not find the first page of the term '{term}'")
    for synonym, word in pairs[:20]:
        mine, theirs = _ui_search(run, pg, route, synonym) or [], _ui_search(run, pg, route, word) or []
        if theirs and _path(theirs[0]) not in [_path(u) for u in mine[:TOP]]:
            run.add(route, "error", "B17", f"The synonym '{synonym}' of the Synonyms table does not show the first "
                                           f"page of '{word}' in the first {TOP} results")
    if questions:
        run.add("-", "info", "B17", f"{passed} of {len(questions)} questions show their answer page in the first {TOP} results")
    ctx.close()
