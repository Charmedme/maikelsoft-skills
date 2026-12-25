"""site_markdown: the Markdown reader of build_site.py (doc-site, static profile).

It turns one page of doc-manual into HTML: the front matter, headings with anchors, paragraphs,
lists, steps, tables (a labelled box, cards on a phone), code blocks with a title bar and the code
theme of the tokens, the callouts and the summary box (:::note[In het kort]), blockquotes, raw HTML
blocks, and figures. A blockquote whose first line is a callout of foreignset.py ("> **Let op**",
"> **In het kort**", a GitHub alert "> [!NOTE]") renders as that callout; another blockquote stays a quote.
A screen image (the screen hook, else is_screen) gets ds-figure--screen. One SVG wider than SCROLL_OVER
without its -narrow/-wide pair goes into a scroll box at its natural width, so its text keeps its size. A diagram of diagram.py (name-wide-light.svg and the other variants) becomes a
picture pair: the file of the site theme, and the wide file from 1152 px. HTML comments do not reach
the output. Python standard library only.
"""
from __future__ import annotations

import html
import pathlib
import re
import struct

import foreignset

CALLOUTS = {"note", "tip", "caution", "danger"}
SUMMARY = {"in het kort", "in short"}
INLINE_TAGS = ("kbd", "br", "sup", "sub", "abbr", "mark", "small", "span", "b", "i", "em", "strong", "code", "wbr")
BLOCK_TAGS = re.compile(r"^</?(figure|svg|details|summary|div|picture|table|aside|section|p|dl|iframe|video|audio|"
                        r"ul|ol|blockquote|pre|hr|img)\b", re.IGNORECASE)
LIST = re.compile(r"^( *)([-*+]|\d{1,9}[.)])( +|$)(.*)$")
FENCE = re.compile(r"^( *)(\x60{3,}|~{3,})\s*([^\s\x60]*)\s*(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
IMAGE_LINE = re.compile(r'^!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+"([^"]*)")?\s*\)$')
VARIANT = re.compile(r"-(wide|narrow)(?:-(light|dark))?\.svg$")
SCREEN_NAME = re.compile(r"(?:[-@]2x\.(?:png|jpe?g|webp|avif)$)|(?:^|/)screenshots/", re.IGNORECASE)
SCROLL_OVER = 720  # px: the widest SVG for the text column (site-rules.md, section 7); a wider one scrolls
KEYWORDS = set("""abstract as async await break case catch class const continue def default del delete do elif else
enum export extends false finally for from function get if import in interface is lambda let new none not null of or
pass private public raise return self set static super switch this throw true try type typeof undefined using var
void while with yield echo fi then esac done local readonly namespace foreach select where and""".split())
LANG_NAMES = {"sh": "Shell", "bash": "Shell", "shell": "Shell", "zsh": "Shell", "powershell": "PowerShell",
              "json": "JSON", "js": "JavaScript", "javascript": "JavaScript", "ts": "TypeScript",
              "typescript": "TypeScript", "csv": "CSV", "yaml": "YAML", "yml": "YAML", "html": "HTML", "css": "CSS",
              "python": "Python", "py": "Python", "csharp": "C#", "cs": "C#", "http": "HTTP", "xml": "XML",
              "sql": "SQL", "md": "Markdown", "toml": "TOML", "go": "Go", "java": "Java", "diff": "Diff"}
TOKEN = re.compile(r"(?P<c>#[^\n]*|//[^\n]*|--\s[^\n]*|/\*.*?\*/)|(?P<s>\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|"
                   r"\x60(?:\\.|[^\x60\\])*\x60)|(?P<n>\b\d+(?:\.\d+)?\b)|(?P<w>[A-Za-z_][\w-]*)(?P<p>\s*\()?", re.DOTALL)
HASH_COMMENT = {"sh", "bash", "shell", "zsh", "python", "py", "yaml", "yml", "toml", "powershell", "r"}


def front_matter(text: str) -> tuple[dict[str, str], str]:
    """Split the front matter (key: value lines) from the body."""
    m = re.match(r"^\ufeff?---\r?\n(.*?)\r?\n---\r?\n?", text, re.DOTALL)
    if not m:
        return {}, text
    data = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t", "#")):
            data[key.strip()] = value.strip().strip('"').strip("'")
    return data, text[m.end():]


def slug(text: str) -> str:
    """The anchor of a heading, as Starlight makes it (github-slugger): lower case, no punctuation."""
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE).replace(" ", "-")


def is_screen(url: str) -> bool:
    """A screen image by its name: -2x or @2x (the crops of crops.py), or a file in a screenshots/ folder."""
    return bool(SCREEN_NAME.search(url.split("?")[0].split("#")[0]))


def image_size(path: pathlib.Path) -> tuple[int, int] | None:
    """Width and height of an SVG, PNG, GIF, JPEG, or WebP file, else None."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if path.suffix.lower() == ".svg":
        head = data[:4000].decode("utf-8", "replace")
        tag = re.search(r"<svg\b[^>]*>", head, re.DOTALL)
        attrs = tag.group(0) if tag else ""
        w, h = (re.search(rf'\b{k}="([\d.]+)(?:px)?"', attrs) for k in ("width", "height"))
        if w and h:
            return round(float(w.group(1))), round(float(h.group(1)))
        box = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', attrs)
        return (round(float(box.group(1))), round(float(box.group(2)))) if box else None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", data[6:10])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if kind == b"VP8L":
            b = int.from_bytes(data[21:25], "little")
            return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
        return struct.unpack("<HH", data[26:30])[0] & 0x3FFF, struct.unpack("<HH", data[26:30])[1] & 0x3FFF
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + size
    return None


def highlight(code: str, lang: str) -> str:
    """Escape the code and mark keywords, strings, numbers, functions, and comments (the code theme)."""
    if lang in ("", "text", "txt", "plaintext", "csv", "md", "markdown"):
        return html.escape(code)
    out, pos = [], 0
    for m in TOKEN.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        pos = m.end()
        kind = m.lastgroup if m.lastgroup != "p" else "w"
        text = m.group(kind)
        if kind == "c" and text.startswith("#") and lang not in HASH_COMMENT:
            out.append(html.escape(text[0]))
            pos = m.start() + 1
            continue
        if kind == "c" and text.startswith("--") and lang != "sql":
            out.append(html.escape(text[:2]))
            pos = m.start() + 2
            continue
        if kind == "w":
            cls = "f" if m.group("p") else ("k" if text.lower() in KEYWORDS else "")
            out.append(f'<span class="tk-{cls}">{html.escape(text)}</span>' if cls else html.escape(text))
            out.append(html.escape(m.group("p") or ""))
            continue
        out.append(f'<span class="tk-{kind}">{html.escape(text)}</span>')
    out.append(html.escape(code[pos:]))
    return "".join(out)


class Renderer:
    """Render the body of one page. links(href) rewrites a link, asset(src) copies an image."""

    def __init__(self, strings: dict, link=None, asset=None, screen=None):
        self.s = strings
        self.screen = screen or is_screen
        self.link = link or (lambda href: href)
        self.asset = asset or (lambda src: (src, None, []))
        self.headings: list[tuple[int, str, str]] = []
        self.images = 0
        self.ids: set[str] = set()

    # ---- inline ----
    def inline(self, text: str) -> str:
        keep: list[str] = []

        def hold(s: str) -> str:
            keep.append(s)
            return f"\x00{len(keep) - 1}\x00"

        text = re.sub(r"(\x60+)(.+?)\1", lambda m: hold(f"<code>{html.escape(m.group(2).strip())}</code>"), text)
        text = re.sub(r"\\([\\\x60*_{}\[\]()#+\-.!|<>])", lambda m: hold(html.escape(m.group(1))), text)
        text = re.sub(r"<(https?://[^>\s]+)>", lambda m: hold(self._a(m.group(1), html.escape(m.group(1)))), text)
        tags = "|".join(INLINE_TAGS)
        text = re.sub(rf"</?(?:{tags})\b[^>]*>", lambda m: hold(m.group(0)), text, flags=re.IGNORECASE)
        text = re.sub(r'!\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+"([^"]*)")?\s*\)',
                      lambda m: hold(self._img(m.group(1), m.group(2), inline=True)), text)
        text = re.sub(r'\[([^\]]+)\]\(\s*<?([^)\s>]+)>?(?:\s+"([^"]*)")?\s*\)',
                      lambda m: hold(self._a(m.group(2), self.inline(m.group(1)), m.group(3))), text)
        text = html.escape(text, quote=False)
        text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|__(?=\S)(.+?)(?<=\S)__",
                      lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])|(?<![\w_])_(?=\S)(.+?)(?<=\S)_(?![\w_])",
                      lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)
        text = re.sub(r" {2,}\n|\\\n", "<br>\n", text)
        for _ in range(3):  # a held part can hold another part
            text = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], text)
        return text

    def _a(self, href: str, label: str, title: str | None = None) -> str:
        target = self.link(href)
        attr = f' title="{html.escape(title)}"' if title else ""
        ext = ' rel="noopener"' if re.match(r"https?://", target) else ""
        return f'<a href="{html.escape(target)}"{attr}{ext}>{label}</a>'

    def _img(self, alt: str, src: str, caption: str = "", inline: bool = False) -> str:
        url, size, variants = self.asset(src)
        loading = "eager" if self.images == 0 else "lazy"
        self.images += 1
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        if inline:
            return f'<img src="{html.escape(url)}" alt="{html.escape(alt)}"{dims} loading="{loading}" decoding="async">'
        cap = f"<figcaption>{self.inline(caption)}</figcaption>" if caption else ""
        if variants:  # a diagram of diagram.py: the light and the dark picture, each narrow and wide
            pics = []  # the image shrinks to 86 % of its natural width at most, then its frame scrolls (B3)
            for theme in ("light", "dark"):
                v = variants.get(theme) or variants["light"]
                wide = v.get("wide")
                narrow = v.get("narrow") or wide
                source = (f'<source media="(min-width: 72rem)" srcset="{html.escape(wide[0])}" width="{wide[1][0]}" '
                          f'height="{wide[1][1]}">') if wide and wide is not narrow else ""
                pics.append(f'<picture class="ds-figure__{theme}">{source}<img src="{html.escape(narrow[0])}" '
                            f'alt="{html.escape(alt)}" width="{narrow[1][0]}" height="{narrow[1][1]}" style="--ds-natural: {narrow[1][0]}px" '
                            f'loading="{loading if theme == "light" else "lazy"}" decoding="async"></picture>')
            return f'<figure class="ds-figure ds-figure--pair ds-figure--diagram" data-scroll-figure>{"".join(pics)}{cap}</figure>'
        screen = " ds-figure--screen" if not url.endswith(".svg") and self.screen(url) else ""
        img = f'<img src="{html.escape(url)}" alt="{html.escape(alt)}"{dims} loading="{loading}" decoding="async">'
        if url.endswith(".svg") and size and size[0] > SCROLL_OVER:  # one wide SVG: scroll, do not shrink the text
            label = html.escape(alt or "Diagram")
            return (f'<figure class="ds-figure ds-figure--scroll"><div class="ds-scroll" role="region" tabindex="0" '
                    f'aria-label="{label}">{img}</div>{cap}</figure>')
        return f'<figure class="ds-figure{screen}">{img}{cap}</figure>'

    # ---- blocks ----
    def render(self, md: str) -> str:
        md = re.sub(r"<!--.*?-->", "", md.replace("\r\n", "\n").replace("\t", "    "), flags=re.DOTALL)
        return self.blocks(md.split("\n"), top=True)

    def blocks(self, lines: list[str], top: bool = False) -> str:
        out, para, i = [], [], 0

        def flush():
            if para:
                out.append(f"<p>{self.inline(chr(10).join(para).strip())}</p>")
                para.clear()

        while i < len(lines):
            line = lines[i]
            s = line.strip()
            if not s:
                flush()
                i += 1
                continue
            if m := FENCE.match(line):
                flush()
                i = self._code(lines, i, m, out)
                continue
            if m := HEADING.match(s):
                flush()
                level, words = len(m.group(1)), m.group(2)
                custom = re.search(r"\s*\{#([\w-]+)\}$", words)
                words = words[:custom.start()] if custom else words
                anchor = custom.group(1) if custom else slug(words)
                base, n = anchor, 1
                while anchor in self.ids:
                    anchor, n = f"{base}-{n}", n + 1
                self.ids.add(anchor)
                self.headings.append((level, words, anchor))
                head = f'<h{level} id="{anchor}">{self.inline(words)}</h{level}>'
                if level in (2, 3):  # a link to the heading with a name for a screen reader, after it (A45)
                    name = html.escape(re.sub(r"[*\x60]", "", words), quote=True)
                    head = (f'<div class="ds-heading ds-heading--h{level}">{head}<a class="ds-anchor" href="#{anchor}">'
                            f'<span aria-hidden="true">#</span><span class="ds-sr">{self.s.get("anchor", "Link")}: {name}</span></a></div>')
                out.append(head)
                i += 1
                continue
            if m := re.match(r"^:::\s*(\w+)(?:\[(.*)\])?\s*$", s):
                flush()
                j, depth = i + 1, 1
                while j < len(lines):
                    t = lines[j].strip()
                    depth += 1 if re.match(r"^:::\s*\w", t) else (-1 if t == ":::" else 0)
                    if depth == 0:
                        break
                    j += 1
                out.append(self._callout(m.group(1).lower(), m.group(2), lines[i + 1:j]))
                i = j + 1
                continue
            if re.match(r"^(\*\s*){3,}$|^(-\s*){3,}$|^(_\s*){3,}$", s) and not para:
                out.append("<hr>")
                i += 1
                continue
            if BLOCK_TAGS.match(s) and not para:
                j = i
                while j < len(lines) and lines[j].strip():
                    j += 1
                out.append("\n".join(lines[i:j]))
                i = j
                continue
            if (m := IMAGE_LINE.match(s)) and not para:
                out.append(self._img(m.group(1), m.group(2), m.group(3) or ""))
                i += 1
                continue
            if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]) and not para:
                j = i
                while j < len(lines) and lines[j].strip().startswith("|"):
                    j += 1
                out.append(self._table(lines[i:j]))
                i = j
                continue
            if s.startswith(">"):
                flush()
                j, buf = i, []
                while j < len(lines) and lines[j].strip().startswith(">"):
                    buf.append(re.sub(r"^\s*>\s?", "", lines[j]))
                    j += 1
                if found := foreignset.callout(line):  # "> **Let op**": the callout of ":::caution[Let op]"
                    kind, title, rest = found
                    out.append(self._callout(kind, title or None, ([rest] if rest else []) + buf[1:]))
                else:
                    out.append(f"<blockquote>{self.blocks(buf)}</blockquote>")
                i = j
                continue
            if (m := LIST.match(line)) and (not para or m.group(2)[0] in "-*+" or m.group(2).startswith("1")):
                flush()
                i = self._list(lines, i, out, top)
                continue
            para.append(line)
            i += 1
        flush()
        return "\n".join(out)

    def _code(self, lines, i, m, out) -> int:
        indent, fence, lang, info = len(m.group(1)), m.group(2), m.group(3).lower(), m.group(4)
        j = i + 1
        while j < len(lines) and not lines[j].strip().startswith(fence):
            j += 1
        code = "\n".join(ln[indent:] if ln[:indent].isspace() else ln.lstrip() for ln in lines[i + 1:j])
        title = re.search(r'title="([^"]*)"', info)
        name = title.group(1) if title else LANG_NAMES.get(lang, lang.upper() if lang else self.s["code"])
        out.append(f'<figure class="ds-code"><figcaption class="ds-code__bar"><span class="title">{html.escape(name)}'
                   f'</span><button type="button" class="ds-copy" data-copied="{self.s["copied"]}">{self.s["copy"]}'
                   f'</button></figcaption><pre tabindex="0" data-language="{html.escape(lang)}"><code>'
                   f"{highlight(code, lang)}</code></pre></figure>")
        return j + 1

    def _callout(self, kind: str, title: str | None, body: list[str]) -> str:
        if kind == "note" and title and title.strip().lower() in SUMMARY:  # one line for each label
            body = [ln + "  " if ln.strip() and k + 1 < len(body) and body[k + 1].strip() else ln
                    for k, ln in enumerate(body)]
        inner = self.blocks(body)
        if kind == "note" and title and title.strip().lower() in SUMMARY:
            return (f'<aside class="ds-summary" aria-label="{html.escape(title)}"><p class="ds-summary__label">'
                    f"{html.escape(title)}</p>{inner}</aside>")
        kind = kind if kind in CALLOUTS else "note"
        label = html.escape(title) if title else self.s["callout"][kind]
        return (f'<aside class="ds-callout ds-callout--{kind}" aria-label="{label}"><p class="ds-callout__label">'
                f'<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24">{ICONS[kind]}</svg>{label}</p>'
                f"{inner}</aside>")

    def _table(self, rows: list[str]) -> str:
        def cells(row: str) -> list[str]:
            row = row.strip()
            row = row[1:] if row.startswith("|") else row
            row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
            return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row)]
        head, body = cells(rows[0]), [cells(r) for r in rows[2:]]
        labels = [re.sub(r"<[^>]+>", "", self.inline(h)) for h in head]
        stack = " ds-table--stack" if len(head) >= 3 else ""
        out = [f'<div class="ds-table{stack}" role="region" tabindex="0" aria-label="{html.escape(self.s["table"])}: '
               f'{html.escape(", ".join(labels))}"><table><thead><tr>']
        out += [f'<th scope="col">{self.inline(h)}</th>' for h in head]
        out.append("</tr></thead><tbody>")
        for r in body:
            r += [""] * (len(head) - len(r))
            out.append("<tr>" + "".join(f'<td data-label="{html.escape(labels[k])}">{self.inline(c)}</td>'
                                        for k, c in enumerate(r[:len(head)])) + "</tr>")
        out.append("</tbody></table></div>")
        return "".join(out)

    def _list(self, lines, i, out, top) -> int:
        first = LIST.match(lines[i])
        ordered = first.group(2)[0].isdigit()
        base = len(first.group(1))
        items, cur = [], None
        while i < len(lines):
            line = lines[i]
            m = LIST.match(line)
            if m and len(m.group(1)) == base and m.group(2)[0].isdigit() == ordered:
                cur = [m.group(4)]
                items.append((cur, len(m.group(1)) + len(m.group(2)) + max(1, len(m.group(3)))))
                i += 1
                continue
            if not line.strip():
                k = i + 1
                while k < len(lines) and not lines[k].strip():
                    k += 1
                nxt = lines[k] if k < len(lines) else ""
                n = LIST.match(nxt)
                indent = len(nxt) - len(nxt.lstrip())
                if k < len(lines) and (indent > base or (n and indent == base and n.group(2)[0].isdigit() == ordered)):
                    cur.append("")
                    i += 1
                    continue
                break
            indent = len(line) - len(line.lstrip())
            if indent > base or (cur and cur[-1] != "" and not LIST.match(line) and not line.lstrip().startswith(("|", "#", ">"))):
                width = items[-1][1]
                cur.append(line[min(width, indent):] if indent >= base else line.strip())
                i += 1
                continue
            break
        tag = "ol" if ordered else "ul"
        start = int(first.group(2)[:-1]) if ordered else 1
        attrs = (' class="ds-steps"' if ordered and top else "") + (f' start="{start}"' if start != 1 else "")
        html_items = []
        for body, _ in items:
            loose = "" in body[:-1] if body else False
            inner = self.blocks(body)
            if not loose and inner.startswith("<p>") and inner.count("<p>") == 1:
                inner = inner[3:].replace("</p>", "", 1)
            html_items.append(f"<li>{inner}</li>")
        out.append(f"<{tag}{attrs}>{''.join(html_items)}</{tag}>")
        return i


ICONS = {  # Lucide shapes (ISC licence), stroke icons of 24 px
    "note": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    "tip": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 '
           '1.5 2.5M9 18h6M10 22h4"/>',
    "caution": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/>',
    "danger": '<path d="M8.7 2h6.6a2 2 0 0 1 1.4.6l4.7 4.7a2 2 0 0 1 .6 1.4v6.6a2 2 0 0 1-.6 1.4l-4.7 4.7a2 2 0 0 1-1.4.6H8.7'
              'a2 2 0 0 1-1.4-.6l-4.7-4.7a2 2 0 0 1-.6-1.4V8.7a2 2 0 0 1 .6-1.4l4.7-4.7A2 2 0 0 1 8.7 2zM12 8v4M12 16h.01"/>',
}
