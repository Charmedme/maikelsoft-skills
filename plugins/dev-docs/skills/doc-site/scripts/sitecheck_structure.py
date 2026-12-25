"""sitecheck_structure: the checks A38 to A42 of sitecheck.py on the structure of each page (doc-site).

- A38: each nav landmark has an accessible name, and two navs of one page never have the same name. The page has
  one main. Starlight writes the page navigation two times (the column and the bar of a small screen), and the
  layout option outline=inline adds a list under the title: only one of them shows at a width, so they count as one.
- A39: each code block (pre) has one copy button in its frame (a figure of Expressive Code or of site_markdown.py).
- A40: the overview page of a section lists each child page of nav.json that the build has, each with a
  description of one sentence.
- A41: each page of a track (nav.json "tracks", the column track of plan.md) shows "Stap N van M" with the
  numbers of the plan, and each page except the last links to the next page of the track (rel=next).
- A42: an old build (sitecheck.json "version", from live_versions and latest_url of style.md) shows the banner
  on each page, with a link to the newest version.
- A43: a site under a sub-path (the site URL https://owner.example.io/repo/) has no root-absolute URL outside that
  path in its HTML and CSS: /assets/x.css works only at the root of the host.
- A45: each h2 and h3 of the page text (with an id) has a link to itself with a name for a screen reader, so a
  reader can link to a part of a page. Starlight writes it (sl-anchor-link), and site_markdown.py of the static profile.
- A44: no built file holds an absolute path of the computer of the writer (/home/name/, /Users/name/, C:\\Users\\,
  file:///): it shows a user name, and the link does not work on the host.

Python standard library only. sitecheck.py gives the Site and the add function.
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
TOC_IDS = re.compile(r"^starlight__on-this-page")
TOC_CLASSES = {"ds-outline", "ds-toc", "ds-tocbar"}
SENTENCE_END = re.compile(r"[.!?]\s+\S")


class Parts(HTMLParser):
    """The navs, the main elements, the text of each element with an id, and the code frames of one page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[dict] = []
        self.navs: list[dict] = []
        self.mains = 0
        self.ids: dict[str, str] = {}
        self.frames: list[dict] = []  # each figure or pre outside a figure: {"pre": n, "copy": n, "line": n}
        self.found: dict[str, list[dict]] = {}  # elements with one of the data attributes of WATCH

    WATCH = ("data-ds-step", "data-ds-version-banner", "data-ds-count")

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        node = {"tag": tag, "attrs": a, "text": [], "line": self.getpos()[0]}
        classes = set(a.get("class", "").split())
        if tag == "nav":  # a nav in the TOC column or bar of the static profile (aside.ds-toc, details.ds-tocbar)
            node["in_toc"] = any(TOC_CLASSES & set(n["attrs"].get("class", "").split()) for n in self.stack)
            self.navs.append(node)
        elif tag == "main":
            self.mains += 1
        elif tag == "figure":
            node["frame"] = {"pre": 0, "copy": 0, "line": node["line"]}
            self.frames.append(node["frame"])
        frame = next((n["frame"] for n in reversed(self.stack) if "frame" in n), None)
        if tag == "pre":
            if frame is None:
                frame = {"pre": 0, "copy": 0, "line": node["line"]}
                self.frames.append(frame)
            frame["pre"] += 1
        elif tag == "button" and frame is not None and ("data-code" in a or "copy" in " ".join(classes)
                                                         or any("copy" in n["attrs"].get("class", "").split() for n in self.stack)):
            frame["copy"] += 1
        for key in self.WATCH:
            if key in a:
                self.found.setdefault(key, []).append(node)
        if tag == "a" and "href" in a:
            for n in self.stack:
                n.setdefault("links", []).append(a["href"])
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                for node in self.stack[i:]:
                    if "id" in node["attrs"]:
                        self.ids[node["attrs"]["id"]] = " ".join("".join(node["text"]).split())
                del self.stack[i:]
                return

    def handle_data(self, data):
        for node in self.stack:
            node["text"].append(data)


def parts(html: str) -> Parts:
    p = Parts()
    p.feed(html)
    p.close()
    for node in p.stack:  # an element that the page does not close
        if "id" in node["attrs"]:
            p.ids.setdefault(node["attrs"]["id"], " ".join("".join(node["text"]).split()))
    return p


def text_of(node: dict) -> str:
    return " ".join("".join(node["text"]).split())


def nav_name(node: dict, ids: dict[str, str]) -> str:
    a = node["attrs"]
    if a.get("aria-labelledby"):
        return " ".join(ids.get(i, "") for i in a["aria-labelledby"].split()).strip()
    return a.get("aria-label", "").strip()


def landmarks(p: Parts) -> list[tuple[int, str]]:
    """A38: the findings of one page as (line, message)."""
    out = []
    seen: dict[str, int] = {}
    for node in p.navs:
        name = nav_name(node, p.ids)
        if not name:
            out.append((node["line"], "A nav has no accessible name: give it aria-label or aria-labelledby"))
            continue
        a = node["attrs"]
        toc = TOC_IDS.match(a.get("aria-labelledby", "")) or TOC_CLASSES & set(a.get("class", "").split()) or node.get("in_toc")
        key = "toc" if toc else name.lower()
        if key in seen and key != "toc":
            out.append((node["line"], f"Two navs have the name '{name}': give each nav its own name"))
        seen.setdefault(key, node["line"])
    if p.mains != 1:
        out.append((0, f"The page has {p.mains} main elements: give it exactly one"))
    return out


def copy_buttons(p: Parts) -> list[tuple[int, str]]:
    """A39: each code block has one copy button in its frame."""
    out = []
    for f in p.frames:
        if f["pre"] and f["copy"] != 1:
            out.append((f["line"], f"A code block has {f['copy']} copy buttons: give each code block one"))
    return out


def _rel(site, route: str) -> str | None:
    """The file of a route of nav.json ('/klussen/x/'), or None."""
    rel = route.strip("/") + "/index.html" if route.strip("/") else "index.html"
    return rel if rel in site.pages else None


def overviews(site, nav: dict, add) -> None:
    """A40: the overview of a section lists each child page that the build has, each with one sentence."""
    for lang in [""] + list(site.folders):
        prefix = f"/{lang}" if lang else ""
        for s in nav.get("groups", []):
            rel = _rel(site, prefix + s.get("href", ""))
            if s.get("small") or rel is None or site.pages[rel].meta.get("doc-type") != "overview" or site.excluded("A40", rel):
                continue
            html = (site.root / rel).read_text(encoding="utf-8", errors="replace")
            preview = "data-ds-draft-bar" in html
            cards = {}
            start = html.find('class="ds-overview')
            block = html[start:html.find("</main>", start)] if start >= 0 else ""
            for m in re.finditer(r'<li>\s*<a href="([^"]+)"(.*?)</a>', block, re.DOTALL):
                cards[m.group(1).rstrip("/") + "/"] = m.group(2)
            for link in s.get("links", []):
                route = prefix + link["link"]
                child = _rel(site, route)
                if child is None or (not preview and site.pages[child].meta.get("doc-status") == "draft"):
                    continue
                card = next((v for k, v in cards.items() if k.endswith(route)), None)
                if card is None:
                    add(rel, 0, "error", "A40", f"The overview has no card for the page {route}")
                    continue
                m = re.search(r'class="ds-overview__text">([^<]*)<', card)
                if not m or not m.group(1).strip():
                    add(rel, 0, "error", "A40", f"The card of {route} has no description: give the page a description")
                elif SENTENCE_END.search(m.group(1).strip()):
                    add(rel, 0, "error", "A40", f"The card of {route} has more than one sentence")


def tracks(site, nav: dict, add) -> None:
    """A41: each page of a track has its step label, and a link to the next page of the track."""
    for lang in [""] + list(site.folders):
        prefix = f"/{lang}" if lang else ""
        for link, step in nav.get("tracks", {}).items():
            rel = _rel(site, prefix + link)
            if rel is None or site.excluded("A41", rel):
                continue
            p = parts((site.root / rel).read_text(encoding="utf-8", errors="replace"))
            labels = [n for n in p.found.get("data-ds-step", []) if "/" in n["attrs"]["data-ds-step"]]  # not the sidebar number
            want = f"{step['n']}/{step['m']}"
            if not labels or labels[0]["attrs"]["data-ds-step"] != want:
                add(rel, 0, "error", "A41", f"The page is step {step['n']} of {step['m']} of a track: it has no label "
                                            f"'{want}' above the h1")
            elif not re.search(rf"\b{step['n']}\b.*\b{step['m']}\b", text_of(labels[0])):
                add(rel, 0, "error", "A41", f"The step label '{text_of(labels[0])}' does not name {step['n']} and {step['m']}")
            nxt = step.get("next")
            if nxt and _rel(site, prefix + nxt):
                html = (site.root / rel).read_text(encoding="utf-8", errors="replace")
                hrefs = re.findall(r'<a\b[^>]*\bhref="([^"]+)"[^>]*\brel="next"|<a\b[^>]*\brel="next"[^>]*\bhref="([^"]+)"', html)
                if not any((h or g).rstrip("/").endswith((prefix + nxt).rstrip("/")) for h, g in hrefs):
                    add(rel, 0, "error", "A41", f"The page has no next link to {prefix + nxt}, the next page of its track")


def version_banner(site, add) -> None:
    """A42: an old build shows the banner on each page, with a link to the newest version."""
    latest = (site.config.get("version") or {}).get("latest_url", "")
    if not latest:
        return
    for rel, page in site.pages.items():
        if page.redirect or site.excluded("A42", rel):
            continue
        p = parts((site.root / rel).read_text(encoding="utf-8", errors="replace"))
        banners = p.found.get("data-ds-version-banner", [])
        if not banners:
            add(rel, 0, "error", "A42", "The build is an old version: the page has no banner with a link to the newest version")
        elif latest.rstrip("/") not in [h.rstrip("/") for h in banners[0].get("links", [])]:
            add(rel, 0, "error", "A42", f"The banner of the old version has no link to {latest}")


def base_of(canonical: str) -> str:
    """The base path of a site from the canonical link of its start page: '/' or '/repo/'."""
    path = urlsplit(canonical or "").path.strip("/")
    return f"/{path}/" if path else "/"


ROOT_ABS = re.compile(r"""(?:\b(?:href|src|action|poster)=["']|\burl\(\s*["']?)(/(?!/)[^"')\s]*)""")
SRCSET = re.compile(r"""\bsrcset=["']([^"']*)""")
LOCAL = re.compile(r"(?<![\w/.-])(/home/[\w.-]+/|/Users/[\w.-]+/|[A-Za-z]:\\{1,2}Users\\{1,2}|file:///)")
TEXT_FILES = {".html", ".css", ".js", ".mjs", ".json", ".xml", ".txt", ".svg", ".webmanifest"}


def paths(site, add) -> None:
    """A43 (a root-absolute URL outside the base path) and A44 (an absolute local path) on the built files."""
    for f in sorted(site.root.rglob("*")):
        if f.suffix not in TEXT_FILES or not f.is_file():
            continue
        rel = f.relative_to(site.root).as_posix()
        text = f.read_text(encoding="utf-8", errors="replace")
        if m := LOCAL.search(text):
            add(rel, text.count("\n", 0, m.start()) + 1, "error", "A44",
                f"An absolute local path '{m.group(1)}' in a built file: use a path relative to the site")
        if site.base == "/" or f.suffix not in (".html", ".css") or site.excluded("A43", rel):
            continue
        urls = [(m.start(), m.group(1)) for m in ROOT_ABS.finditer(text)]
        urls += [(m.start(), u.strip().split(" ")[0]) for m in SRCSET.finditer(text) for u in m.group(1).split(",")]
        bad = [(at, u) for at, u in urls if u.startswith("/") and not u.startswith("//") and not u.startswith(site.base)]
        if bad:
            add(rel, text.count("\n", 0, bad[0][0]) + 1, "error", "A43",
                f"{len(bad)} root-absolute URLs outside the base path {site.base}, first {bad[0][1][:60]}: the site "
                f"works only at the root of the host. Give the base path to the build (astro.config.mjs base)")


HEADING = re.compile(r'<h([23])\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</h\1>', re.S)
CONTENT = re.compile(r'class="(?:sl-markdown-content|ds-body)')


def anchors(html: str) -> list[tuple[int, str]]:
    """A45: (line, message) for each h2 or h3 of the page text without a named link to its id."""
    start = CONTENT.search(html)
    if not start:
        return []
    out = []
    for m in HEADING.finditer(html, start.start()):
        hid = m.group(2)
        if hid.startswith("starlight__") or hid == "_top":
            continue
        after = html[m.end():m.end() + 1500]
        link = re.search(rf'<a\b[^>]*href="#{re.escape(hid)}"[^>]*>(.*?)</a>', after, re.S)
        name = re.sub(r"<[^>]*aria-hidden=\"true\"[^>]*>.*?</[a-z]+>", "", link.group(1), flags=re.S) if link else ""
        if not link or not re.sub(r"<[^>]+>", "", name).strip() and 'aria-label="' not in link.group(0):
            text = re.sub(r"<[^>]+>", "", m.group(3)).strip()
            out.append((html.count("\n", 0, m.start()) + 1, f"The heading '{text[:50]}' has no link to #{hid} with a name"))
    return out


def check_site(site, add) -> None:
    """A38 to A45 on each page of the site."""
    for rel, page in site.pages.items():
        if page.redirect:
            continue
        p = parts((site.root / rel).read_text(encoding="utf-8", errors="replace"))
        html = (site.root / rel).read_text(encoding="utf-8", errors="replace")
        for rule, found in (("A38", landmarks(p)), ("A39", copy_buttons(p)), ("A45", anchors(html))):
            if not site.excluded(rule, rel) or rule == "A38":  # A38 is an accessibility rule: no exclusion
                for line, msg in found:
                    add(rel, line, "error", rule, msg)
    nav_file = site.root.parent / "src" / "nav.json"
    if not nav_file.is_file():  # the static profile: nav.json of build_site.py is in the site folder
        nav_file = site.root.parent / "nav.json"
    if nav_file.is_file():
        nav = json.loads(nav_file.read_text(encoding="utf-8"))
        overviews(site, nav, add)
        tracks(site, nav, add)
    version_banner(site, add)
    paths(site, add)
