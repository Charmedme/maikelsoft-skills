"""scaffold_plan: the sidebar, the start page data, and the screenshot templates from the meta files of a set.

scaffold.py imports this module. It reads plan.md (table Pages) and the start page index.md of
doc-manual. The sidebar follows the rows of plan.md: one group for each section, in the order of
the first row of the section, and the pages in the order of the rows (lesson 3). A section with
reader child is a group of its own, and nav.json tells the route middleware of the site to keep
previous and next inside the pages of one reader. Python standard library only.
"""
from __future__ import annotations

import json
import pathlib
import posixpath
import re

import scaffold_pages as pages

START_HEADINGS = re.compile(r"^(wat wil je doen|wat wilt u doen|what do you want to do|waar begin je|waar begint u|"
                            r"where do you start)\??$", re.IGNORECASE)
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HELP_HEADINGS = re.compile(r"^(hulp|help|contact|lukt (iets|het) niet|meer hulp|need help|get help)\b", re.IGNORECASE)
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
# A group heading with one of these words gets this icon (Lucide names of components/icons.ts).
ICON_WORDS = (("sparkles", r"kind|kinderen|child|kids"), ("shield-check", r"beheer|admin"),
              ("life-buoy", r"lukt|probleem|problem|help|hulp|oploss|troubl"), ("users", r"ouder|parent|team|lid|leden|member"),
              ("list-checks", r"klus|taak|taken|task|chore"), ("star", r"belon|reward|punt|point"),
              ("book-open", r"naslag|referen|begrip|gloss"), ("compass", r"zo werkt|how it works|concept|uitleg"),
              ("rocket", r"aan de slag|get started|begin|start"), ("file-text", r"over |about"))
MAX_TASKS = 12
COLLAPSE_OVER = 12
# A section of plan.md with 2 or more pages is a group of the sidebar. A section of one page is a direct link on the
# top level, in plan order: a closed group around one page costs the reader a click (reviews A, B, C of run 1;
# demo 3b). A section for a child is always a group.
MIN_GROUP = 2
# A section of one page has no overview page: the overview would repeat the title of the page (A4, A14).
# Its topic tile links to the page. "small" in nav.json marks it.
OVERVIEW_MIN = 2
TONES = 6  # the section colours --ds-tone-1 to --ds-tone-6 of tokens.css


def rows(plan_text: str) -> list[dict[str, str]]:
    """The rows of the table Pages of plan.md, in order."""
    return [r for r in pages.table(plan_text, "Pages") if r.get("path")]


def href(path: str, prefix: str = "/") -> str:
    """Turn a page path or a link of index.md (taken/x.md#a, ../taken/x/, /taken/x/) into a site link."""
    if re.match(r"^(https?:|mailto:|tel:)", path):
        return path
    target, _, anchor = path.partition("#")
    target = re.sub(r"^(\.\./|\./)+", "", target.strip())
    url = pages.url(target) if target else ""
    url = (prefix.rstrip("/") + url) if url else ""
    return url + ("#" + anchor if anchor else "")


def sidebar(plan_rows: list[dict[str, str]], langs: list[str] | None = None,
            min_group: int = MIN_GROUP) -> tuple[list[dict], dict]:
    """Return (the Starlight sidebar items, nav data) in the order of plan.md.

    nav data: {"readers": {group label: "child"}, "planned": [each link], "groups": [each section]}.
    The route middleware removes a planned link that has no page yet, so the sidebar of a new site
    has no dead link. Each section in "groups" has its overview route (href), its colour (tone), its
    icon, and its links: the breadcrumb, the overview page, and the start page read them.
    A section of MIN_GROUP pages or more is a group, a smaller one a direct link. min_group 0 makes each
    section a group (the static profile of build_site.py).
    """
    groups: dict[str, dict] = {}
    readers: dict[str, str] = {}
    planned: list[str] = []
    steps = track_steps(plan_rows)
    for row in plan_rows:
        if row.get("type") == "start" or pages.url(row["path"]) == "/":
            continue
        label = row.get("section") or "Pagina's"
        link = pages.url(row["path"])
        group = groups.setdefault(label, _group(label, langs or ["nl"]))
        item = {"label": row.get("title") or link.strip("/").split("/")[-1], "link": link}
        if link in steps:  # a page of a track: its step number in front of the link (one numbered group)
            item["attrs"] = {"data-ds-step": str(steps[link]["n"])}
        group["items"].append(item)
        planned.append(link)
        if (row.get("reader") or "").strip().lower() == "child":
            readers[label] = "child"
    sections = [_section(g, i, readers.get(g["label"]) == "child") for i, g in enumerate(groups.values())]
    used: set[str] = set()
    for s in sections:  # two sections never share an icon (review Q3: "Klusjes" and "Taken")
        if s["icon"] in used:
            s["icon"] = next((i for i in SPARE_ICONS if i not in used), s["icon"])
        used.add(s["icon"])
    result: list[dict] = []
    for group in groups.values():
        if len(group["items"]) >= min_group or readers.get(group["label"]) == "child":
            result.append(group)
        else:  # a small section: its pages are top-level links
            result.extend(group["items"])
    if len(planned) > COLLAPSE_OVER:  # only the group of the current page opens (Starlight opens it)
        for group in result:
            if "items" in group:
                group["collapsed"] = True
    data = {"readers": readers, "planned": planned, "groups": sections}
    if steps:
        data["tracks"] = steps
    return result, data


def track_steps(plan_rows: list[dict[str, str]]) -> dict[str, dict]:
    """The step label of each page of a track (the column track of plan.md; "no" is no track), for nav.json:
    {link: {"n": 2, "m": 3, "next": the link of the next page, or ""}}. PageTitle.astro shows "Stap 2 van 3"
    above the h1, and A41 checks the label and the link to the next page. A track of one page has no label."""
    tracks: dict[str, list[str]] = {}
    for row in plan_rows:
        name = (row.get("track") or "").strip()
        if name and name.lower() != "no":
            tracks.setdefault(name, []).append(pages.url(row["path"]))
    return {link: {"n": i + 1, "m": len(links), "next": links[i + 1] if i + 1 < len(links) else ""}
            for links in tracks.values() if len(links) > 1 for i, link in enumerate(links)}


def version_info(meta: pathlib.Path | None, site_url: str, version: str | None) -> dict:
    """The banner of an old build, from the keys live_versions and latest_url of style.md (Decisions):
    {"version": the version of this build, "latest_url": the build of the newest version}, or {} for no banner.
    A build is old when the set has 2 live versions or more and latest_url is another build than site_url.
    nav.json and sitecheck.json get the value: PageTitle.astro shows the banner, and A42 checks it."""
    style = meta / "style.md" if meta else None
    if style is None or not style.is_file():
        return {}
    keys = {(r.get("key") or "").strip(): (r.get("value") or "").strip()
            for r in pages.table(style.read_text(encoding="utf-8"), "Decisions")}
    live = int(keys["live_versions"]) if keys.get("live_versions", "").isdigit() else 1
    latest = keys.get("latest_url", "")
    if live < 2 or not re.match(r"^https?://", latest) or latest.rstrip("/") == (site_url or "").rstrip("/"):
        return {}
    return {"version": version or "", "latest_url": latest}


def base_path(site_url: str) -> str:
    """The path of the site URL for the base of astro.config.mjs: '/' or '/repo/' (check A43)."""
    path = re.sub(r"^https?://[^/]+", "", site_url or "").split("?")[0].strip("/")
    return f"/{path}/" if path else "/"


def rebase_page(text: str, base: str) -> str:
    """The start page or the 404 page of a site under a sub-path: each root-absolute link goes under base (A43)."""
    if base == "/":
        return text
    return re.sub(r'(\]\(|href="|"href": "|href=\{")/(?!/)', lambda m: m.group(1) + base, text)


def version_links(meta: pathlib.Path | None) -> list[dict]:
    """The version picker: the key version_links of style.md (Decisions), "4.2 https://a/, 4.1 https://a/4.1/", as
    [{"label": "4.2", "url": "https://a/"}, ...]. Only with live_versions 2 or more; else []."""
    style = meta / "style.md" if meta else None
    if style is None or not style.is_file():
        return []
    keys = {(r.get("key") or "").strip(): (r.get("value") or "").strip()
            for r in pages.table(style.read_text(encoding="utf-8"), "Decisions")}
    if not keys.get("live_versions", "").isdigit() or int(keys["live_versions"]) < 2:
        return []
    links = [m.groups() for m in re.finditer(r"([^\s,]+)\s+(https?://[^\s,]+)", keys.get("version_links", ""))]
    return [{"label": label, "url": url} for label, url in links]


def _section(group: dict, index: int, child: bool) -> dict:
    """The nav data of one section: its overview route, colour, icon, and links in plan order.

    The overview route is the common folder of the pages (/kinderen/), else a slug of the label.
    A section of reader child takes tone 2, the colour of the second audience on the start page."""
    links = [item["link"] for item in group["items"]]
    folders = {link.strip("/").split("/")[0] for link in links if link.strip("/")}
    route = f"/{folders.pop()}/" if len(folders) == 1 else f"/{pages.slug(group['label'])}/"
    tone = 2 if child else (index % TONES) + 1
    if not child and tone == 2:
        tone = 3 + index % (TONES - 2)
    return {"label": group["label"], "href": route, "tone": tone, "icon": icon_for(group["label"], index),
            "small": len(links) < OVERVIEW_MIN and not child, "child": child, "translations": group.get("translations", {}),
            "links": [{"label": item["label"], "link": item["link"]} for item in group["items"]]}


def _group(label: str, langs: list[str]) -> dict:
    """A sidebar group. A section name of the profile gets its name in the second language."""
    group: dict = {"label": label, "items": []}
    if len(langs) > 1:
        names = [{"nl": nl, "en": en} for rows in pages.SECTIONS.values() for _, nl, en in rows]
        other = next((n[langs[1]] for n in names if n[langs[0]] == label), None)
        if other:
            group["translations"] = {langs[1]: other}
    return group


def templates(plan_rows: list[dict[str, str]], sections: list[dict] | None = None) -> list[str]:
    """The routes of the screenshot set: start, a how-to, a process or concept page, a reference page,
    a page for a child when the set has one, the overview page of a section, and the 404 page
    (site-rules.md, section 9). The overview is of the first section without a page at its route."""
    def first(kinds, child=False):
        for row in plan_rows:
            is_child = (row.get("reader") or "").strip().lower() == "child"
            if row.get("type") in kinds and is_child == child:
                return pages.url(row["path"])
        return None
    routes = {pages.url(row["path"]) for row in plan_rows}
    # The overview of a section for a child first: its cards show a face for each topic (section 6).
    ordered = sorted(sections or [], key=lambda s: not s.get("child"))
    overview = next((s["href"] for s in ordered if not s["small"] and s["href"] not in routes), None)
    picks = ["/", first({"how-to"}), first({"process"}) or first({"explanation"}), first({"reference", "glossary"}),
             first({"how-to", "tutorial", "troubleshooting"}, child=True), overview, "/404.html"]
    return list(dict.fromkeys(p for p in picks if p))


SPARE_ICONS = ("list-todo", "layout-grid", "kanban", "workflow", "file-text", "settings", "heart", "clock")


def icon_for(title: str, index: int) -> str:
    for icon, words in ICON_WORDS:
        if re.search(words, title, re.IGNORECASE):
            return icon
    return ("users", "list-checks", "compass", "book-open")[index % 4]


def _front(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.DOTALL)
    if not m:
        return {}, text
    data = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            data[key.strip()] = value.strip().strip('"').strip("'")
    return data, text[m.end():]


def start_from_index(text: str, prefix: str = "/") -> dict:
    """Read the start page of doc-manual (manual-pages.md, "Start page") into start data.

    Returns {title, description, lead, hero, choose, cards, topics, help}. The lead is the first paragraph,
    the hero the first image, the cards one for each H3 under the heading "Wat wil je doen?" (or one
    card for a plain list), topics one for each other H2 with its summary and its "read on" link (owner,
    run 1), and help the paragraphs after the cards or under a help heading (HELP_HEADINGS). Without the
    heading "Wat wil je doen?" (a foreign start page), choose is "" and there are no cards. A blockquote,
    a table, a list, or HTML is never the lead, a summary, or the help line: raw Markdown there is broken text.
    """
    front, body = _front(text)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    data: dict = {"title": front.get("title", ""), "description": front.get("description", ""),
                  "owner": front.get("owner", ""), "lead": "",
                  "hero": None, "choose": "", "cards": [], "topics": [], "help": []}
    section, card = "intro", None
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if not block or block.startswith("import "):
            continue
        heading = re.match(r"^(#{1,3})\s+(.+)$", block.splitlines()[0])
        if heading and len(block.splitlines()) == 1:
            level, words = len(heading.group(1)), heading.group(2).strip()
            if level == 2 and START_HEADINGS.match(words):
                section, data["choose"] = "choose", words
            elif level == 3 and section in ("choose", "card"):
                card = {"title": words, "icon": icon_for(words, len(data["cards"])), "links": []}
                data["cards"].append(card)
                section = "card"
            elif level == 2 and HELP_HEADINGS.match(words):
                section = "after"
            elif level == 2:
                data["topics"].append({"title": words, "text": [], "links": []})
                section = "topic"
            continue
        image = IMAGE.search(block)
        if image and data["hero"] is None and section == "intro":
            data["hero"] = {"alt": image.group(1), "src": image.group(2), "caption": image.group(3) or ""}  # "Voorbeeld" stays
            continue
        items = [ln for ln in block.splitlines() if re.match(r"^\s*[-*]\s+", ln)]
        if items and section in ("choose", "card"):
            if card is None:
                card = {"title": data["choose"], "icon": "list-checks", "links": []}
                data["cards"].append(card)
            for line in items:
                m = LINK.search(line)
                if m:
                    card["links"].append({"label": m.group(1).strip(), "href": href(m.group(2), prefix)})
            continue
        if block.startswith(("#", ":::", "<", ">", "|")) or items:  # raw Markdown never goes into a text line
            continue
        if section == "topic":  # the summary of a main topic and its "read on" link
            part = _inline(block, prefix)
            text = part["text"]
            if part["links"] and text.endswith(part["links"][-1]["label"]):  # the "read on" link shows once, as a link
                text = text[: -len(part["links"][-1]["label"])].strip()
            if text:
                data["topics"][-1]["text"].append(text)
            data["topics"][-1]["links"] += part["links"]
            continue
        if section == "intro" and not data["lead"]:
            data["lead"] = " ".join(block.split())
        elif section == "after" or (section in ("card", "choose") and data["cards"]):
            data["help"].append(_inline(block, prefix))
    return data


def _inline(block: str, prefix: str) -> dict:
    """A paragraph as plain text plus its links: {text, links: [{label, href}]}."""
    links = [{"label": m.group(1), "href": href(m.group(2), prefix)} for m in LINK.finditer(block)]
    text = " ".join(LINK.sub(lambda m: m.group(1), block).replace("**", "").split())
    return {"text": text, "links": links}


def start_from_plan(plan_rows: list[dict[str, str]], prefix: str = "/") -> dict:
    """Start data when the set has no index.md: one card for each reader, with the tasks of plan.md."""
    cards: dict[str, dict] = {}
    for row in plan_rows:
        if row.get("type") not in ("how-to", "tutorial", "troubleshooting", "process"):
            continue
        child = (row.get("reader") or "").strip().lower() == "child"
        key = row.get("section") if child else "adult"
        card = cards.setdefault(key, {"title": row.get("section") if child else "", "icon": "sparkles" if child else "users",
                                      "links": []})
        if len(card["links"]) < 6:
            card["links"].append({"label": row.get("title", ""), "href": href(row["path"], prefix)})
    return {"title": "", "description": "", "lead": "", "hero": None, "choose": "", "cards": list(cards.values()),
            "help": []}


def topics(sidebar_groups: list[dict], prefix: str = "/", sections: list[dict] | None = None) -> list[dict]:
    """The block "Alle onderwerpen": each section with its page count and its colour. A section with
    an overview page links to it, a section of one page ("small") to its page.
    Without nav sections (no plan.md), each sidebar group links to its first page."""
    out = []
    if sections:
        for s in sections:
            if s["links"]:
                label = s.get("translations", {}).get(prefix.strip("/"), s["label"])
                target = s["links"][0]["link"] if s["small"] else s["href"]
                out.append({"label": label, "href": prefix.rstrip("/") + target, "count": len(s["links"]),
                            "tone": s["tone"], "icon": s["icon"], "key": pages.slug(s["label"])})
        return out
    for group in sidebar_groups:
        links = [i for i in group.get("items", []) if "link" in i]
        if links:
            label = group.get("translations", {}).get(prefix.strip("/"), group["label"])
            out.append({"label": label, "href": prefix.rstrip("/") + links[0]["link"], "count": len(links)})
    return out


def localize(start: dict, prefix: str) -> dict:
    """The start data of the source language for the start page of a second language (prefix /en/).
    The links get the prefix. The texts stay in the source language until the translation of index.md."""
    def move(link: dict) -> dict:
        h = link.get("href", "")
        return {**link, "href": prefix.rstrip("/") + h} if h.startswith("/") else link
    return {**start, "hero": None, "cards": [{**c, "links": [move(x) for x in c.get("links", [])]} for c in start.get("cards", [])],
            "help": [{**h, "links": [move(x) for x in h.get("links", [])]} for h in start.get("help", [])]}


def task_count(data: dict) -> int:
    return sum(len(c.get("links", [])) for c in data.get("cards", []))


def search_json(default: pathlib.Path, meta: pathlib.Path | None) -> str:
    """src/search.json of the site: the stop words of the asset, and a synonym for each banned word of
    the Terms table of style.md (column banned, comma list), so a search with the word of the reader
    finds the page with the term of the set (src/pagefind-ui.mjs, check B17). The Synonyms table of
    task-test.md adds its reader words too (demo of run 2, R2-3: "taak" did not find "klus")."""
    data = json.loads(default.read_text(encoding="utf-8"))
    style = meta / "style.md" if meta else None
    if style is not None and style.is_file():  # the banned words are words of the source language
        text = style.read_text(encoding="utf-8")
        lang = next((r.get("value", "").strip() for r in pages.table(text, "Decisions")
                     if r.get("key") == "source_language"), "") or "nl"
        for row in pages.table(text, "Terms"):  # D11 of run 2: banned_<lang> gives the banned words of each language
            for code in [k[5:] for k in row if k.startswith("term_")]:
                term = (row.get(f"term_{code}") or "").strip()
                banned = row.get(f"banned_{code}") or (row.get("banned") if code == lang else "") or ""
                for word in banned.split(","):
                    word = word.strip().lower()
                    if term and word and word != term.lower():
                        data["synonyms"].setdefault(code, {})[word] = term.lower()
    tasks = meta / "task-test.md" if meta else None
    if tasks is not None and tasks.is_file():  # the Synonyms table: the word of the reader finds the word of the set
        lang = lang if style is not None and style.is_file() else "nl"
        for row in pages.table(tasks.read_text(encoding="utf-8"), "Synonyms"):  # an optional column lang: en, de
            code, term = (row.get("lang") or "").strip() or lang, (row.get("word") or "").strip().lower()
            for word in (row.get("synonyms") or "").split(","):
                word = word.strip().lower()
                if term and word and word != term and " " not in word:
                    data["synonyms"].setdefault(code, {}).setdefault(word, term)
    return json.dumps(data, indent="\t", ensure_ascii=False) + "\n"


def meta_files(args, content: pathlib.Path, source: str, assets: pathlib.Path):
    """Return (plan.md, index.md) of the set, or of the sample set with --samples. Each is a path or None.

    index.md is the start page of doc-manual: --pages DIR, else the content folder of the site,
    else the folder of the set next to the meta folder (docs/_meta/manual gives docs/manual)."""
    sample = assets / "samples" / args.profile / source / "_meta"
    plan = args.meta / "plan.md" if args.meta and (args.meta / "plan.md").is_file() else None
    if plan is None and args.samples and (sample / "plan.md").is_file():
        plan = sample / "plan.md"
    folders = [args.pages] if args.pages else [content]
    if args.meta and not args.pages:
        folders.append(args.meta.parent.parent / args.meta.name)
    index = next((f / "index.md" for f in folders if f and (f / "index.md").is_file()), None)
    if index is None and args.samples and (sample / "index.md").is_file():
        index = sample / "index.md"
    return plan, index


def start_of(lang: str, prefix: str, start: dict, index_file, read) -> dict:
    """The start data of a second language (D1 of run 2). docs/<set>/<lang>/index.md, when it exists, gives the texts
    and the links, and the alt text and caption of the hero. The hero image stays the image of the source page.
    Without the file: the texts of the source with the links moved to the language (localize)."""
    own = index_file.parent / lang / "index.md" if index_file else None
    if own is None or not own.is_file():
        return localize(start, prefix)
    data = start_from_index(read(own.read_text(encoding="utf-8")), prefix)
    hero, mine = start.get("hero"), data.get("hero")
    if mine and not re.match(r"^(/|https?:)", mine["src"]):  # its own screen: the path from the source folder
        data["hero"] = {**mine, "src": posixpath.normpath(f"{lang}/{mine['src']}")}
    else:
        data["hero"] = {**hero, "alt": (mine or hero)["alt"], "caption": (mine or hero)["caption"]} if hero else mine
    return data


def lang_title(index_file, lang: str):
    """The title of docs/<set>/<lang>/index.md, or None."""
    own = index_file.parent / lang / "index.md" if index_file else None
    return _front(own.read_text(encoding="utf-8"))[0].get("title") or None if own and own.is_file() else None
