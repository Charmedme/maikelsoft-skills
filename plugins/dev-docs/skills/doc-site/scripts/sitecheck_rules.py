"""sitecheck_rules: the HTML reader and the page checks of sitecheck.py (doc-site).

The module reads one built HTML page into a Page and runs the checks that need
only that page: A1-A6, A9-A11, A18-A22, A25, A26, A30, A33, A34, and the page part of A27.
With --release (ctx "release"), A10 and A30 also read the whole HTML outside code, and A33 stops a
draft page.
sitecheck.py runs the checks over the whole site. Each check gives
(line, severity, rule, message). The texts of A9, A10, A11, A25, and A26 come
from outside pre and code. A9 also reads the code, for a local path, a key, or
file://. Python standard library only.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

# The type list of page-types.md (A19). pagecheck_rules.TYPES has the same keys.
TYPES = {"start", "tutorial", "quickstart", "how-to", "process", "explanation", "reference", "glossary",
         "troubleshooting", "whats-new", "changelog", "api-reference", "about", "faq", "overview"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source",
        "track", "wbr"}
NO_TEXT = {"script", "style", "template", "noscript"}
KEYS = r"sk_live_\w+|ghp_\w{20,}|AKIA[0-9A-Z]{16}|BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|xox[abprs]-\w+"
LOCAL = re.compile(r"(?<![\w.])/(?:home|Users)/|\b[A-Za-z]:\\|file://|\blocalhost\b|\.cache/tmp|" + KEYS)
LOCAL_IN_CODE = re.compile(r"(?<![\w.])/(?:home|Users)/\w|\b[A-Za-z]:\\Users\\|file://|" + KEYS)
PLACEHOLDER = re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b|(?i:\blorem\b)|TEST-FIX|(?i:komt hier zodra)|\bXXX\b|\{\{|\bOPEN-\d+\b")
COMMENT_MARK = re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b|\bOPEN-\d+\b|\bfact:", re.IGNORECASE)
EXAMPLE = re.compile(r"(?<![\w-])(?:[\w-]+\.)*example\.(?:com|org|net)\b", re.IGNORECASE)
BROKEN_MD = re.compile(r"\*\*|\]\(|`")
FACT = re.compile(r"<!--|-->|\{/\*|\*/\}|\bfact:\s*F?\d+", re.IGNORECASE)
BAD_LINK_TEXT = {"hier", "klik hier", "lees meer", "here", "click here", "read more"}
EN_PHRASES = re.compile(r"\b(?:on this page|results? for|no results|load more results|clear search|skip to content|"
                        r"last updated|edit page|previous page|next page|table of contents|copy to clipboard|"
                        r"select theme|select language|was this page helpful|terminal window|built with starlight)\b",
                        re.IGNORECASE)
EN_WORDS = {"search", "previous", "next", "close", "cancel", "theme", "dark", "light", "overview", "copy", "copied",
            "copied!"}
UI_ATTRS = ("aria-label", "title", "placeholder", "alt", "data-copied", "data-translations", "data-strings")
NO_FETCH_RELS = {"alternate", "canonical", "author", "license", "help", "next", "prev", "me", "sitemap", "search"}
CSS_URL = re.compile(r"@import\s+(?:url\()?\s*['\"]?([^'\")\s;]+)|url\(\s*['\"]?([^'\")]+)['\"]?\s*\)")
META_DATE = ("last-validated", "last_validated")
META_TYPE = ("doc-type", "doc_type", "type")


class Page:
    """The parts of one built HTML page that the checks read."""

    def __init__(self):
        self.lang = ""
        self.title = ""
        self.meta: dict[str, str] = {}
        self.redirect = False
        self.has_main = False
        self.pagefind_body = False
        self.headings: list[tuple[int, int, str, bool]] = []  # (line, level, text, in main)
        self.ids: set[str] = set()
        self.links: list[dict] = []  # href, text, label, line, main (inside the main element)
        self.imgs: list[tuple[int, dict]] = []
        self.svgs: list[tuple[int, dict, bool]] = []  # (line, attrs, has title)
        self.tables: list[dict] = []  # line, header, empty
        self.pres: list[dict] = []  # line, lang, figure
        self.text: list[tuple[int, str]] = []  # visible text outside pre and code
        self.code: list[tuple[int, str]] = []  # text inside pre and code
        self.ui: list[tuple[int, str]] = []  # UI attribute values and single text nodes
        self.fetches: list[tuple[int, str]] = []  # URLs that the browser loads (A27)
        self.scripts: list[str] = []  # local or remote script src
        self.inline_js = 0
        self.hreflang: dict[str, str] = {}
        self.canonical = ""
        self.comments: list[tuple[int, str]] = []  # HTML comments (A10)
        self.crumbs: list[tuple[int, bool]] = []  # (line, has a link or is the current page) of each breadcrumb item (A34)


class Reader(HTMLParser):
    """Read a page into a Page. The reader keeps a stack of open elements."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.p = Page()
        self.stack: list[str] = []
        self.heading: list | None = None
        self.link: dict | None = None
        self.table: dict | None = None
        self.figure: list[dict] = []
        self.caption_title = False
        self.svg_depth = 0
        self.svg_listed = False
        self.mains: list[int] = []  # the stack depth of each open main element
        self.hidden: list[int] = []  # the stack depth of each open element with aria-hidden=true
        self.in_title = False
        self.crumb_nav = 0  # the stack depth of the open breadcrumb nav (A34)

    def _in(self, *tags: str) -> bool:
        return any(t in self.stack for t in tags)

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        line = self.getpos()[0]
        self._attrs(tag, a, line)
        if tag in VOID:
            return
        self.stack.append(tag)
        if a.get("aria-hidden") == "true":
            self.hidden.append(len(self.stack))
        if tag == "nav" and "ds-breadcrumb" in a.get("class", "").split():
            self.crumb_nav = len(self.stack)
        elif self.crumb_nav and tag == "li":
            self.p.crumbs.append((line, False))
        elif self.crumb_nav and self.p.crumbs and (tag == "a" or a.get("aria-current") == "page"):
            self.p.crumbs[-1] = (self.p.crumbs[-1][0], True)
        if tag == "svg":
            self.svg_depth += 1
            if self.svg_depth == 1:  # an svg inside an aria-hidden element is hidden too
                self.svg_listed = not self.hidden
                if self.svg_listed:
                    self.p.svgs.append((line, a, False))
        elif tag == "title" and self.svg_depth == 1 and self.stack[-2:-1] == ["svg"] and self.svg_listed:
            ln, at, _ = self.p.svgs[-1]
            self.p.svgs[-1] = (ln, at, True)
        elif tag == "title" and not self.svg_depth:
            self.in_title = True
        if tag == "main" or a.get("role") == "main":
            self.mains.append(len(self.stack))
            self.p.has_main = True
        if re.fullmatch(r"h[1-6]", tag):
            self.heading = [line, int(tag[1]), "", bool(self.mains)]
        elif tag == "a" and "href" in a:
            self.link = {"href": a["href"], "text": "", "label": a.get("aria-label", ""), "line": line,
                         "main": bool(self.mains)}
        elif tag == "table":
            self.table = {"line": line, "rows": 0, "header": False, "empty": 0}
            self.p.tables.append(self.table)
        elif tag == "tr" and self.table is not None:
            self.table["rows"] += 1
        elif tag == "th" and self.table is not None:
            self.table["header"] = self.table["header"] or self.table["rows"] <= 1
            self.table["th"] = "" if not a.get("aria-label") else "label"
        elif tag == "figure":
            self.figure.append({"title": ""})
        elif tag == "span" and "title" in a.get("class", "").split() and self._in("figcaption"):
            self.caption_title = True
        elif tag == "pre":
            lang = a.get("data-language", "") or _lang_class(a.get("class", ""))
            title = a.get("data-title", "") or a.get("title", "")
            self.p.pres.append({"line": line, "lang": lang, "title": title,
                                "figure": self.figure[-1] if self.figure else None})
        elif tag == "code" and self.p.pres and self.stack[-2:-1] == ["pre"] and not self.p.pres[-1]["lang"]:
            self.p.pres[-1]["lang"] = _lang_class(a.get("class", ""))

    def _attrs(self, tag, a, line):
        p = self.p
        if tag == "html":
            p.lang = a.get("lang", "")
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                p.meta[key] = a.get("content", "")
            if a.get("http-equiv", "").lower() == "refresh":
                p.redirect = True
        elif tag == "img":
            p.imgs.append((line, a))
        if "id" in a:
            p.ids.add(a["id"])
        if tag == "a" and "name" in a:
            p.ids.add(a["name"])
        if "data-pagefind-body" in a:
            p.pagefind_body = True
        for key in UI_ATTRS:
            if a.get(key):
                p.ui.append((line, a[key]))
        for key in ("href", "src"):
            if a.get(key, "").startswith("file://"):
                p.text.append((line, a[key]))
        rels = set(a.get("rel", "").lower().split())
        if tag == "link" and "alternate" in rels and a.get("hreflang"):
            p.hreflang[a["hreflang"].lower()] = a.get("href", "")
        if tag == "link" and "canonical" in rels:
            p.canonical = a.get("href", "")
        if tag == "link" and a.get("href") and not rels & NO_FETCH_RELS:
            p.fetches.append((line, a["href"]))
        if tag in ("script", "img", "iframe", "video", "audio", "embed", "source", "track", "input") and a.get("src"):
            p.fetches.append((line, a["src"]))
        if tag == "script" and a.get("src"):
            p.scripts.append(a["src"])
        for key in ("srcset", "imagesrcset"):
            for part in a.get(key, "").split(","):
                if part.strip():
                    p.fetches.append((line, part.split()[0]))
        for key in ("poster", "data") if tag in ("video", "object") else ():
            if a.get(key):
                p.fetches.append((line, a[key]))
        for m in CSS_URL.finditer(a.get("style", "")):
            p.fetches.append((line, m.group(1) or m.group(2)))

    def handle_comment(self, data):
        self.p.comments.append((self.getpos()[0], data))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            for marks in (self.mains, self.hidden):
                if marks and marks[-1] == len(self.stack) + 1:
                    marks.pop()
            if self.crumb_nav == len(self.stack) + 1:
                self.crumb_nav = 0
            self._close(top)
            if top == tag:
                break

    def _close(self, tag):
        if tag == "svg":
            self.svg_depth -= 1
        elif tag == "title":
            self.in_title = False
        elif re.fullmatch(r"h[1-6]", tag) and self.heading:
            self.heading[2] = " ".join(self.heading[2].split())
            self.p.headings.append(tuple(self.heading))
            self.heading = None
        elif tag == "a" and self.link:
            self.link["text"] = " ".join(self.link["text"].split())
            self.p.links.append(self.link)
            self.link = None
        elif tag == "table":
            self.table = None
        elif tag == "th" and self.table is not None and self.table.pop("th", "x") == "":
            self.table["empty"] += 1
        elif tag == "figure" and self.figure:
            self.figure.pop()
        elif tag == "span":
            self.caption_title = False

    def handle_data(self, data):
        line = self.getpos()[0]
        if self.in_title:
            self.p.title += data
            return
        if self._in(*NO_TEXT):
            if self._in("script"):
                self.p.inline_js += len(data.encode("utf-8"))
            if self._in("style"):  # an inline style element can load a font or an image too (A27)
                self.p.fetches += [(line, url) for url in css_urls(data)]
            return
        if self.heading is not None:
            self.heading[2] += data
        if self.link is not None:
            self.link["text"] += data
        if self.table is not None and "th" in self.table and data.strip():
            self.table["th"] = "text"
        if self.caption_title and self.figure:
            self.figure[-1]["title"] += data
        if not data.strip():
            return
        if self._in("pre", "code"):
            self.p.code.append((line, data))
        else:
            self.p.text.append((line, data))
            if not self._in("strong", "b", "kbd"):  # a bold UI label of the product may be English (S3)
                self.p.ui.append((line, data))


def _lang_class(cls: str) -> str:
    m = re.search(r"\blang(?:uage)?-([\w+#-]+)", cls)
    return m.group(1) if m else ""


def read(html: str) -> Page:
    """Parse the HTML of one page."""
    r = Reader()
    r.feed(html)
    r.close()
    r.p.title = " ".join(r.p.title.split())
    return r.p


def check_page(p: Page, ctx: dict) -> list[tuple[int, str, str, str]]:
    """Run the page checks. ctx: lang, profile, today, hosts (the site hosts and the sandbox hosts)."""
    out: list[tuple[int, str, str, str]] = []

    def add(line, rule, msg, sev="error"):
        out.append((line, sev, rule, msg))

    h1 = [h for h in p.headings if h[1] == 1]
    if len(h1) != 1:
        add(h1[1][0] if len(h1) > 1 else 0, "A1", f"The page has {len(h1)} h1 headings. It must have exactly one")
    levels = [h for h in p.headings if h[3]] or p.headings
    for prev, cur in zip(levels, levels[1:]):
        if cur[1] > prev[1] + 1:
            add(cur[0], "A2", f"The heading level goes from h{prev[1]} to h{cur[1]}: '{cur[2][:60]}'")
    want = ctx.get("lang", "")
    if not p.lang:
        add(0, "A3", "The html element has no lang attribute")
    elif want and p.lang.split("-")[0].lower() != want.split("-")[0].lower():
        add(0, "A3", f"lang is '{p.lang}', but the folder is for '{want}'")
    site = p.meta.get("og:site_name", "") or ctx.get("site_title", "")  # "<page> | <site>": A4 counts the page part
    own = p.title[:-len(" | " + site)] if site and p.title.endswith(" | " + site) else p.title
    if not own or len(own) > 60:
        add(0, "A4", f"The page title has {len(own)} characters. It must have 1 to 60: '{own[:70]}'")
    desc = p.meta.get("description", "")
    if not 100 <= len(desc) <= 160:
        add(0, "A4", f"The meta description has {len(desc)} characters. It must have 100 to 160")
    for i, (line, a) in enumerate(p.imgs):
        # alt="" marks a decorative image (WCAG technique H67), also without a role. Only a missing alt fails.
        if "alt" not in a:
            add(line, "A5", f"The image {a.get('src', '')[:60]} has no alt attribute")
        if not a.get("width") or not a.get("height"):
            add(line, "A5", f"The image {a.get('src', '')[:60]} has no width or no height")
        if i == 0 and a.get("loading") == "lazy":
            add(line, "A5", "The first image of the page has loading=lazy")
    for line, a, has_title in p.svgs:
        named = has_title or a.get("aria-label") or a.get("aria-labelledby")
        if a.get("aria-hidden") != "true" and not (a.get("role") == "img" and named):
            add(line, "A6", "An inline svg needs role=img and a title (or aria-label), or aria-hidden=true")
    for line, text in p.text:
        for rule, rx in (("A9", LOCAL), ("A10", PLACEHOLDER), ("A11", BROKEN_MD), ("A25", FACT)):
            m = rx.search(text)
            if m:
                add(line, rule, f"{MESSAGES[rule]}: '{_around(text, m)}'")
    for line, text in p.comments:  # a TODO in a comment of the source must not reach the HTML (A10)
        m = COMMENT_MARK.search(text)
        if m:
            add(line, "A10", f"An HTML comment with an internal marker: '{_around(text, m)}'")
    for line, text in p.text if ctx.get("profile") != "developer" else []:
        m = EXAMPLE.search(text)
        if m:
            add(line, "A30", f"An example domain in the text: '{_around(text, m)}'")
    for link in p.links:
        m = EXAMPLE.search(link["href"])
        if m and (link["main"] or link["href"].startswith("mailto:")):
            add(link["line"], "A30", f"A link to an example domain: {link['href'][:80]}")
    for line, text in p.code:
        m = LOCAL_IN_CODE.search(text)
        if m:
            add(line, "A9", f"A local path or a key in a code block: '{_around(text, m)}'")
    _meta_checks(p, ctx, add)
    for link in p.links:
        name = (link["label"] or link["text"]).strip().strip(".:!?…»›→ ").lower()
        if name in BAD_LINK_TEXT:
            add(link["line"], "A20", f"The link text '{name}' says nothing about the target")
    for t in p.tables:
        if not t["header"]:
            add(t["line"], "A21", "The table has no header row (th)")
        if t["empty"]:
            add(t["line"], "A21", f"The table has {t['empty']} empty header cells")
    if ctx.get("profile") == "developer":
        for pre in p.pres:
            title = pre["title"] or (pre["figure"] or {}).get("title", "").strip()
            if pre["lang"] in ("", "plaintext") and not title:
                add(pre["line"], "A22", "The code block has no language and no title")
    if p.lang.lower().startswith("nl"):
        for line, text in p.ui:
            m = EN_PHRASES.search(text)
            if m or text.strip().lower() in EN_WORDS:
                add(line, "A26", f"English theme text on a Dutch page: '{m.group(0) if m else text.strip()}'")
    for line, url in p.fetches:
        if foreign(url, ctx.get("hosts", set())):
            add(line, "A27", f"The page loads a file from another host: {url[:90]}")
    if ctx.get("sections"):  # A34: each breadcrumb item is a link, or the current page
        for line, linked in p.crumbs:
            if not linked:
                add(line, "A34", "A breadcrumb item has no link: the group needs its overview page (src/pages/[...overview].astro)")
    if ctx.get("release") and p.meta.get("doc-status") == "draft" and p.meta.get("doc-type") not in ("start", "overview"):
        add(0, "A33", "A draft page in a release build. Build without DOCS_SHOW_DRAFTS, or finish the page (G-release)")
    return out


def check_release(html: str, found: list[tuple[int, str, str, str]], release: bool) -> list[tuple[int, str, str, str]]:
    """A10 and A30 of a release build on the whole HTML outside pre and code: a canonical link, a meta
    tag, an attribute. A preview build often has the example URL of the scaffold, so only a release
    build checks it. A finding of the text checks is not given again. Also the placeholder of a missing
    screen (A10) and the draft bar of a preview build (A33)."""
    if not release:
        return []
    rest = re.sub(r"<(pre|code|script|style)\b.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    out = []
    m = EXAMPLE.search(rest)
    if m and not any(f[2] == "A30" for f in found):
        out.append((0, "error", "A30",
                    f"An example domain in the HTML (a canonical link, a meta tag, or an attribute): '{_around(rest, m)}'. "
                    "Give scaffold.py --site-url the real URL"))
    m = re.search(r"\bOPEN-\d+\b", rest)
    if m and not any(f[2] == "A10" for f in found):
        out.append((0, "error", "A10", f"An open decision code in the HTML of a release build: '{_around(rest, m)}'"))
    if "data-ds-todo" in rest:  # the placeholder of a missing screen (src/docs-html.mjs)
        out.append((0, "error", "A10", "A screen image is missing: the page shows the placeholder of the comment "
                                       "'TODO: screen'. Add the image (doc-manual) before the release"))
    if "data-ds-draft-bar" in rest:  # the bar of a preview build (PageTitle.astro)
        out.append((0, "error", "A33", "The draft bar of a preview build. Build without DOCS_SHOW_DRAFTS=1"))
    return out


MESSAGES = {"A9": "A local path or machine data in the text", "A10": "A placeholder or an internal marker",
            "A11": "Broken Markdown in the text", "A25": "A fact marker or a source comment in the text"}


def _around(text: str, m: re.Match) -> str:
    return " ".join(text[max(0, m.start() - 30):m.end() + 30].split())


def _meta_checks(p: Page, ctx: dict, add) -> None:
    date = next((p.meta[k] for k in META_DATE if k in p.meta), None)
    if date is None and p.meta.get("doc-status") == "draft":
        pass  # a draft has no check date yet: the G-release answer gives it (page-types.md); A33 stops a draft in a release
    elif date is None:
        add(0, "A18", "The meta tag last-validated is missing")
    else:
        try:
            day = dt.date.fromisoformat(date) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) else None
        except ValueError:
            day = None
        today = ctx.get("today") or dt.date.today()
        if day is None or day > today:
            add(0, "A18", f"last-validated '{date}' is not a valid date (YYYY-MM-DD, not in the future)")
        elif (today - day).days > 365:
            add(0, "A18", f"last-validated {date} is more than 12 months ago", "warning")
    kind = next((p.meta[k] for k in META_TYPE if k in p.meta), None)
    if kind not in TYPES:
        add(0, "A19", f"The meta tag doc-type is {'missing' if kind is None else repr(kind)}. "
                      f"Use a type of page-types.md")


def host_of(url: str) -> str:
    """Return the host of an absolute URL, else an empty string."""
    if url.startswith("//") or re.match(r"https?://", url, re.IGNORECASE):
        return (urlsplit(url if not url.startswith("//") else "https:" + url).hostname or "").lower()
    return ""


def foreign(url: str, hosts: set[str]) -> bool:
    """Return True when the URL loads from a host that is not a site host or a sandbox host."""
    host = host_of(url.strip())
    return bool(host) and host not in hosts


def css_urls(css: str) -> list[str]:
    """Return the URLs of @import and url() in a CSS text."""
    return [m.group(1) or m.group(2) for m in CSS_URL.finditer(css)]


# The Starlight 0.43 defaults (style/props.css): the dark and the light accent, the system font.
DEFAULT_ACCENTS = {"hsl(224,100%,60%)", "hsl(234,90%,60%)", "#3369ff", "#3d50f5"}
DEFAULT_FONT = re.compile(r"^(var\(--sl-font-system\)|-apple-system,blinkmacsystemfont)")


def check_tokens(css: str) -> list[tuple[int, str, str, str]]:
    """A28: the tokens set --sl-color-accent, --sl-font, and a radius token, with no Starlight default."""
    props: dict[str, list[str]] = {}
    for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;}]+)", re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)):
        props.setdefault(m.group(1), []).append(re.sub(r"\s+", "", m.group(2)).lower())
    out = []
    for name in ("--sl-color-accent", "--sl-font"):
        if name not in props:
            out.append((0, "error", "A28", f"The tokens do not set {name}"))
    if not any("radius" in name for name in props):
        out.append((0, "error", "A28", "The tokens set no radius token (a custom property with 'radius' in its name)"))
    for value in props.get("--sl-color-accent", []):
        ref = re.fullmatch(r"var\((--[\w-]+)\)", value)  # one level: --sl-color-accent: var(--ds-accent)
        if value in DEFAULT_ACCENTS or (ref and set(props.get(ref.group(1), [])) & DEFAULT_ACCENTS):
            out.append((0, "error", "A28", f"--sl-color-accent is the Starlight default {value}"))
    for value in props.get("--sl-font", []):
        if DEFAULT_FONT.match(value):
            out.append((0, "error", "A28", "--sl-font is the Starlight system font"))
    return out
