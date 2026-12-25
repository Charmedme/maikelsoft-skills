"""site_html: the HTML of the pages of build_site.py (doc-site, static profile).

The page shell (header, sidebar, main, search dialog), the doc page (breadcrumb, h1, lead, meta row,
TOC rail and bar, previous and next), and the start page (hero, audience cards, all topics, help
line, what is new) of site-rules.md sections 6 and 8. The sidebar is the list "top-level" with a
label "large" for each group, so that check A29 of sitecheck.py reads it. The UI strings are in
Dutch and English. Python standard library only.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re

import scaffold_plan as plan
import site_theme as theme

STRINGS = {
    "nl": {"skip": "Ga naar de inhoud", "menu": "Menu", "search": "Zoeken", "search_in": "Zoek in de handleiding",
           "theme": "Thema", "auto": "Automatisch", "light": "Licht", "dark": "Donker", "nav": "Hoofdmenu",
           "toc": "Op deze pagina", "crumbs": "Kruimelpad", "home": "Start", "prev": "Vorige", "next": "Volgende",
           "pager": "Vorige en volgende pagina", "checked": "Gecontroleerd op", "version": "Versie",
           "report": "Klopt er iets niet?", "copy": "Kopieer", "copied": "Gekopieerd", "code": "Code", "table": "Tabel",
           "close": "Sluiten", "anchor": "Link naar dit kopje", "hint": "Typ een woord, bijvoorbeeld een taak of de naam van een knop.",
           "one": "1 pagina gevonden", "many": "[COUNT] pagina's gevonden",
           "none": "Geen pagina gevonden voor \u2018[SEARCH_TERM]\u2019. Probeer een ander woord.",
           "choose": "Wat wil je doen?", "topics": "Alle onderwerpen", "page1": "1 pagina", "pages": "{} pagina's",
           "help": "Hulp nodig?", "news": "Wat is er nieuw", "nf_title": "Pagina niet gevonden",
           "nf_text": "Deze pagina bestaat niet, of de pagina heeft een nieuw adres. Zoek de pagina, of ga naar de",
           "nf_home": "startpagina", "nf_desc": "Deze pagina bestaat niet of heeft een nieuw adres. Zoek in de "
           "handleiding, of begin op de startpagina met de taken die het meest gebruikt worden.",
           "nf_tasks": "Veel gebruikte taken",
           "step": "Stap {n} van {m}", "versions": "Versies",
           "old_version": "Dit is versie {version} van deze documentatie. Er is een nieuwere versie.",
           "old_build": "Dit is een oude versie van deze documentatie. Er is een nieuwere versie.",
           "latest": "Naar de nieuwste versie",
           "callout": {"note": "Opmerking", "tip": "Tip", "caution": "Let op", "danger": "Gevaar"},
           "months": "januari februari maart april mei juni juli augustus september oktober november december"},
    "en": {"skip": "Skip to content", "menu": "Menu", "search": "Search", "search_in": "Search the manual",
           "theme": "Theme", "auto": "Auto", "light": "Light", "dark": "Dark", "nav": "Main menu",
           "toc": "On this page", "crumbs": "Breadcrumb", "home": "Start", "prev": "Previous", "next": "Next",
           "pager": "Previous and next page", "checked": "Checked on", "version": "Version",
           "report": "Report an error", "copy": "Copy", "copied": "Copied", "code": "Code", "table": "Table",
           "close": "Close", "anchor": "Link to this section", "hint": "Type a word, for example a task or the name of a button.",
           "one": "1 page found", "many": "[COUNT] pages found",
           "none": "No page found for \u2018[SEARCH_TERM]\u2019. Try another word.",
           "choose": "What do you want to do?", "topics": "All topics", "page1": "1 page", "pages": "{} pages",
           "help": "Need help?", "news": "What is new", "nf_title": "Page not found",
           "nf_text": "This page does not exist, or it has a new address. Search for the page, or go to the",
           "nf_home": "start page", "nf_desc": "This page does not exist or has a new address. Search the manual, "
           "or start on the start page with the tasks that people use the most.",
           "nf_tasks": "Common tasks",
           "step": "Step {n} of {m}", "versions": "Versions",
           "old_version": "This is version {version} of these docs. There is a newer version.",
           "old_build": "This is an old version of these docs. There is a newer version.",
           "latest": "Go to the newest version",
           "callout": {"note": "Note", "tip": "Tip", "caution": "Caution", "danger": "Danger"},
           "months": "January February March April May June July August September October November December"},
}
ICON = {  # Lucide icons (ISC licence)
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>', "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>', "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
    '<circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "list-checks": '<path d="m3 17 2 2 4-4M3 7l2 2 4-4M13 6h8M13 12h8M13 18h8"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-2.12 6.36-6.36 2.12 2.12-6.36z"/>',
    "book-open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2zM22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "sparkles": '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3'
    'L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>', "shield-check": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/>'
    '<path d="m9 12 2 2 4-4"/>', "life-buoy": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/>'
    '<path d="m4.93 4.93 4.24 4.24M14.83 9.17l4.24-4.24M14.83 14.83l4.24 4.24M9.17 14.83l-4.24 4.24"/>',
}
ART = ('<svg viewBox="0 0 256 200" width="256" height="200" aria-hidden="true" focusable="false">'
       '<rect x="24" y="16" width="150" height="176" rx="12" fill="var(--ds-bg)" stroke="var(--ds-border)"/>'
       '<rect x="44" y="40" width="80" height="10" rx="5" fill="var(--ds-text)" opacity=".75"/>'
       '<rect x="44" y="62" width="108" height="6" rx="3" fill="var(--ds-border)"/>'
       '<path d="M58 96v64" stroke="var(--ds-accent-soft)" stroke-width="3"/>'
       + "".join(f'<circle cx="58" cy="{y}" r="9" fill="{c}"/><rect x="76" y="{y - 3}" width="{w}" height="6" rx="3" '
                 f'fill="{f}"/>' for y, c, w, f in ((96, "var(--ds-accent-soft)", 70, "var(--ds-border-strong)"),
                                                    (128, "var(--ds-accent-soft)", 58, "var(--ds-border-strong)"),
                                                    (160, "var(--ds-accent)", 80, "var(--ds-accent)")))
       + '<rect x="150" y="92" width="92" height="64" rx="12" fill="var(--ds-accent-soft)"/>'
       '<circle cx="182" cy="120" r="13" fill="none" stroke="var(--ds-accent)" stroke-width="4"/>'
       '<path d="m192 130 12 12" stroke="var(--ds-accent)" stroke-width="4" stroke-linecap="round"/>'
       '<rect x="208" y="108" width="24" height="5" rx="2.5" fill="var(--ds-accent)" opacity=".6"/></svg>')
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="{a}"/>'
           '<path d="M9 22 15 16M17 14l6-6" stroke="#fff" stroke-width="3" stroke-linecap="round"/></svg>\n')
MARK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 17 11 12M13 10l5-5"/></svg>'
NO_MD = re.compile(r"[*\x60]")


def icon(name: str, cls: str = "ds-icon") -> str:
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICON[name]}</svg>'


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def human_date(day: str, s: dict) -> str:
    try:
        d = dt.date.fromisoformat(day)
    except ValueError:
        return day
    return f"{d.day} {s['months'].split()[d.month - 1]} {d.year}"


def tabs(groups: list[dict], current: str, label: str) -> str:
    """The section tabs of the layout option header=tabs: one link to the first page of each group. The row is one
    Tab stop (the current tab, else the first): site.js moves the focus with the arrow keys, Home, and End (B5)."""
    live = [g for g in groups if g["items"]]
    at = next((k for k, g in enumerate(live) if any(i["link"] == current for i in g["items"])), -1)
    links = "".join(f'<a href="{esc(g["items"][0]["link"])}"{" aria-current=true" if k == at else ""}'
                    f'{"" if k == max(at, 0) else " tabindex=-1"}>{esc(g["label"])}</a>' for k, g in enumerate(live))
    return f'<nav class="ds-tabs" aria-label="{esc(label)}">{links}</nav>' if len(live) > 1 else ""


def banner(s: dict, site: dict) -> str:
    """The banner of an old build (A42): the version, and a link to the newest version. Empty for the newest build."""
    old = site.get("old") or {}
    if not old.get("latest_url"):
        return ""
    text = s["old_version"].replace("{version}", old["version"]) if old.get("version") else s["old_build"]
    return (f'<p class="ds-version-banner" role="note" data-ds-version-banner><span>{esc(text)}</span> '
            f'<a href="{esc(old["latest_url"])}">{s["latest"]}</a></p>')


def versions(s: dict, site: dict) -> str:
    """The version picker: a list of links to the builds of the live versions (style.md key version_links)."""
    links = site.get("version_links") or []
    if len(links) < 2:
        return ""
    own = (site.get("url") or "").rstrip("/")
    items = "".join(f'<li><a href="{esc(v["url"])}"{" aria-current=page" if v["url"].rstrip("/") == own else ""}>'
                    f'{esc(v["label"])}</a></li>' for v in links)
    return f'<nav class="ds-versions" aria-label="{s["versions"]}"><span aria-hidden="true">{s["versions"]}:</span><ul>{items}</ul></nav>'


def shell(lang: str, s: dict, site: dict, route: str, body: str, nav: str, title: str, desc: str, meta: dict,
          bar: str = "") -> str:
    """One HTML page: head, header, sidebar, main, search dialog."""
    canonical = site["url"].rstrip("/") + route
    tags = "".join(f'<meta name="{k}" content="{esc(v)}">' for k, v in meta.items() if v)
    strings = json.dumps({k: s[k] for k in ("hint", "one", "many", "none", "menu", "close")}, ensure_ascii=False).replace("</", "<\\/")
    theme_box = (f'<label class="ds-theme"><span class="ds-sr">{s["theme"]}</span><span class="ds-theme__box"><select id="ds-theme" aria-label="{s["theme"]}">'
                 + "".join(f'<option value="{v}">{s[v]}</option>' for v in ("auto", "light", "dark"))
                 + '</select><svg class="ds-icon ds-chev" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
                 '<path d="m6 9 6 6 6-6"/></svg></span></label>')
    reader = ' data-reader="child"' if meta.get("doc-reader") == "child" else ""
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{esc(canonical)}">
<meta property="og:site_name" content="{esc(site["title"])}">
{tags}<script>{theme.HEAD_JS}</script><link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/site.css">
<script src="/assets/site.js" defer></script></head>
<body><a class="ds-skip" href="#inhoud">{s["skip"]}</a>
<header class="ds-header"><button type="button" class="ds-btn ds-menubtn" aria-expanded="false" aria-controls="ds-nav">{icon("menu")}{s["menu"]}</button>
<a class="ds-brand" href="/"><span class="ds-brand__mark">{MARK}</span><span>{esc(site["title"])}</span></a>
<div class="ds-header__end"><button type="button" class="ds-searchbtn" data-search aria-label="{s["search_in"]}" aria-keyshortcuts="Control+K /">{icon("search")}<span class="label">{s["search"]}</span><kbd>Ctrl K</kbd></button>
{theme_box}</div>{bar}</header>
<div class="ds-layout"><nav class="ds-sidebar" id="ds-nav" aria-label="{s["nav"]}">{nav}<div class="ds-sidebar__theme"></div></nav>
<main id="inhoud" tabindex="-1"{reader}>{body}</main></div>
<dialog class="ds-search" aria-label="{s["search_in"]}"><div class="ds-search__bar">{icon("search")}<input type="search" aria-label="{s["search_in"]}" placeholder="{s["search_in"]}" autocomplete="off"><button type="button" class="ds-btn ds-search__close">{s["close"]}</button></div>
<p class="ds-search__status" role="status">{s["hint"]}</p><ul></ul></dialog>
<script type="application/json" id="ds-strings">{strings}</script></body></html>
"""


def sidebar(groups: list[dict], current: str) -> str:
    out = ['<ul class="top-level">']
    for g in groups:
        out.append(f'<li><span class="large">{esc(g["label"])}</span><ul>')
        for i in g["items"]:
            cur = ' aria-current="page"' if i["link"] == current else ""
            step = f' data-ds-step="{esc(i["attrs"]["data-ds-step"])}"' if i.get("attrs", {}).get("data-ds-step") else ""
            out.append(f'<li><a href="{esc(i["link"])}"{cur}{step}>{esc(i["label"])}</a></li>')
        out.append("</ul></li>")
    return "".join(out) + "</ul>"


def footer(s: dict, site: dict) -> str:
    parts = []
    if site.get("version"):
        parts.append(f'<span>{s["version"]} {esc(site["version"])}</span>')
    if site.get("report_url"):
        parts.append(f'<a href="{esc(site["report_url"])}">{s["report"]}</a>')
    parts.append(versions(s, site))
    return f'<footer class="ds-footer">{"".join(parts)}</footer>' if any(parts) else ""


def doc_body(s: dict, site: dict, page, group: str, prev, nxt) -> str:
    """A doc page: breadcrumb, h1, lead, meta row, the TOC, the body, previous and next."""
    heads = [h for h in page.headings if h[0] in (2, 3)]
    toc = "".join(f'<li{" class=sub" if lvl == 3 else ""}><a href="#{a}">{esc(NO_MD.sub("", t))}</a></li>'
                  for lvl, t, a in heads)
    h2 = [(t, a) for lvl, t, a in heads if lvl == 2]  # rail and bar from 3 sections, as route-data.ts of Starlight (B21)
    rail = f'<aside class="ds-toc"><nav aria-label="{s["toc"]}"><h2>{s["toc"]}</h2><ul>{toc}</ul></nav></aside>' if len(h2) >= 3 else ""
    bar = (f'<details class="ds-tocbar"><summary>{s["toc"]}</summary><nav aria-label="{s["toc"]}"><ul>'
           + "".join(f'<li><a href="#{a}">{esc(NO_MD.sub("", t))}</a></li>' for t, a in h2)
           + "</ul></nav></details>") if len(h2) >= 3 else ""
    if site.get("outline") == "inline" and bar:  # the layout option outline=inline (layout.md): a list under the title
        items = "<ol>" + "".join(f'<li><a href="#{a}">{esc(NO_MD.sub("", t))}</a></li>' for t, a in h2) + "</ol>"
        head = (f'<details class="ds-outline__fold"><summary class="ds-outline__label">{s["toc"]} ({len(h2)})</summary>{items}</details>'
                if len(h2) > 6 else f'<p class="ds-outline__label" aria-hidden="true">{s["toc"]}</p>{items}')  # B27: fold a long list
        rail, bar = "", f'<nav class="ds-outline" aria-label="{s["toc"]}">{head}</nav>'
    crumbs = (f'<nav class="ds-crumbs" aria-label="{s["crumbs"]}"><ol><li><a href="/">{s["home"]}</a></li>'
              + (f"<li>{esc(group)}</li>" if group else "") + "</ol></nav>")
    meta = ""
    if page.front.get("status") == "ready" and page.front.get("last_validated"):
        meta = f'<p class="ds-meta">{s["checked"]} {human_date(page.front["last_validated"], s)}</p>'
    pager = ""
    if prev or nxt:
        pager = f'<nav class="ds-pager" aria-label="{s["pager"]}">' + "".join(
            f'<a class="{cls}" rel="{cls}" href="{esc(p.route)}"><small>{s[cls]}</small><span>{esc(label)}</span></a>'
            for cls, (p, label) in (("prev", prev or (None, "")), ("next", nxt or (None, ""))) if p) + "</nav>"
    lead = f'<p class="ds-lead">{esc(page.front["description"])}</p>' if page.front.get("description") else ""
    step = (site.get("tracks") or {}).get(page.route)  # a page of a track: "Stap 2 van 3" above the h1 (A41)
    label = (f'<p class="ds-track-step" data-ds-step="{step["n"]}/{step["m"]}">'
             f'{s["step"].replace("{n}", str(step["n"])).replace("{m}", str(step["m"]))}</p>') if step else ""
    return (f'<div class="ds-page"><div class="ds-content">{banner(s, site)}{crumbs}{label}<h1>{esc(page.title)}</h1>{lead}{meta}{bar}'
            f'<div class="ds-body">{page.html}</div>{pager}{footer(s, site)}</div>{rail}</div>')


def start_body(s: dict, site: dict, page, groups: list[dict], news: list) -> str:
    """The start page from index.md of the set: hero, cards, all topics, help line, what is new."""
    data = plan.start_from_index(page.raw, "/")
    lead = esc(data["lead"] or page.front.get("description", ""))
    if site.get("product"):
        lead = lead.replace(esc(site["product"]), f"<strong>{esc(site['product'])}</strong>", 1)
    art = ART
    if data["hero"] and page.asset:
        src, size, _ = page.asset(data["hero"]["src"])
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        art = f'<img src="{esc(src)}" alt="{esc(data["hero"]["alt"])}"{dims} loading="eager">'
    out = [f'<div class="ds-page ds-page--wide"><div class="ds-content ds-start">{banner(s, site)}<section class="ds-hero"><div>'
           f'<h1>{esc(page.title)}</h1>' + (f'<p class="ds-lead">{lead}</p>' if lead else "") + f'<button type="button" class="ds-searchbtn" data-search>'
           f'{icon("search")}<span class="label">{s["search_in"]}</span><kbd>/</kbd></button></div>'
           f'<div class="ds-hero__art">{art}</div></section>']
    if data["cards"]:
        out.append(f'<h2>{esc(data["choose"] or s["choose"])}</h2><div class="ds-cards">')
        for c in data["cards"]:
            links = "".join(f'<li><a href="{esc(x["href"])}">{esc(x["label"])}{icon("arrow")}</a></li>' for x in c["links"])
            out.append(f'<section class="ds-card"><h3><span class="ds-card__icon">{icon(c["icon"])}</span>'
                       f'{esc(c["title"])}</h3><ul>{links}</ul></section>')
        out.append("</div>")
    tiles = plan.topics(groups, "/")
    if tiles:
        out.append(f'<h2>{s["topics"]}</h2><div class="ds-topics">' + "".join(
            f'<a href="{esc(t["href"])}"><span><b>{esc(t["label"])}</b><small>'
            f'{s["page1"] if t["count"] == 1 else s["pages"].format(t["count"])}</small></span>{icon("arrow")}</a>'
            for t in tiles) + "</div>")
    for h in data["help"]:
        text = esc(h["text"])
        for x in h["links"]:
            text = text.replace(esc(x["label"]), f'<a href="{esc(x["href"])}">{esc(x["label"])}</a>', 1)
        out.append(f'<div class="ds-help">{icon("life-buoy")}<p><strong>{s["help"]}</strong> {text}</p></div>')
    if news:
        out.append(f'<h2>{s["news"]}</h2><ul class="ds-news">' + "".join(
            f'<li><time>{esc(d)}</time><a href="{esc(h)}">{esc(t)}</a></li>' for d, t, h in news) + "</ul>")
    return "".join(out) + footer(s, site) + "</div></div>"


def not_found_body(s: dict, site: dict, tasks: list[dict]) -> str:
    links = "".join(f'<li><a href="{esc(x["href"])}">{esc(x["label"])}{icon("arrow")}</a></li>' for x in tasks[:4])
    return (f'<div class="ds-page"><div class="ds-content ds-body ds-notfound">{banner(s, site)}<h1>{s["nf_title"]}</h1>'
            f'<p class="ds-lead">{s["nf_text"]} <a href="/">{s["nf_home"]}</a>.</p>'
            f'<button type="button" class="ds-searchbtn" data-search>{icon("search")}<span class="label">{s["search_in"]}'
            f'</span><kbd>/</kbd></button>' + (f'<section class="ds-card"><h2>{s["nf_tasks"]}</h2><ul>{links}</ul></section>' if links else "")
            + footer(s, site) + "</div></div>")
