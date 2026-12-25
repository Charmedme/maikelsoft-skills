"""Layouts of diagram.py: the SVG of a flow, lanes, board, or git spec.

diagram.py validates the spec and calls draw(). Each layout puts each text in
14 px or more and wraps it to its box, with the DG-TEXT width estimate:
characters x 0.55 x font size, with a 10% margin. Each drawn sign gets a
data-sign attribute, and each legend entry a data-legend attribute, so that
check mode can compare them in the SVG file.
"""
from __future__ import annotations

from html import escape

FONT = "Inter, 'Inter Variable', system-ui, sans-serif"
SIZE = 14
LINE = 20
PAD = 16
EM = 0.55 * 1.1
ROLES = ("bg", "surface", "border", "border-strong", "text", "muted", "accent", "accent-soft")
HEADINGS = {"nl": ("Legenda", "Eén kaart, met de naam van elk deel:"),
            "en": ("Legend", "One card, with the name of each part:")}


class LayoutError(ValueError):
    """A spec that does not fit the layout. args[0] is the rule ID, args[1] the message."""


def width_of(s: str, size: int = SIZE, bold: bool = False) -> float:
    return len(s) * EM * size * (1.05 if bold else 1.0)


def wrap(s: str, width: float, size: int = SIZE, bold: bool = False) -> list[str]:
    """Split s into lines that fit width. A single word that is too wide is a DG-TEXT error."""
    lines: list[str] = []
    cur = ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if width_of(trial, size, bold) <= width:
            cur = trial
            continue
        if width_of(word, size, bold) > width:
            raise LayoutError("DG-TEXT", f'"{word}" needs {width_of(word, size, bold):.0f} px at {size} px, the space is {width:.0f} px')
        if cur:
            lines.append(cur)
        cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


class Svg:
    """Collects the elements. The colours are hex values (they render outside a browser too)."""

    def __init__(self, width: int, palette: dict[str, str]):
        self.w = width
        self.pal = palette
        self.items: list[str] = []
        self.signs: set[str] = set()
        self.bottom = 0.0

    def _paint(self, fill, stroke, sw, dash, sign):
        cls = []
        attrs = [f'fill="{self.pal[fill]}"' if fill else 'fill="none"']
        if fill:
            cls.append(f"f-{fill}")
        if stroke:
            attrs.append(f'stroke="{self.pal[stroke]}" stroke-width="{sw:g}"')
            cls.append(f"s-{stroke}")
        if dash:
            attrs.append('stroke-dasharray="6 4"')
        if cls:
            attrs.append(f'class="{" ".join(cls)}"')
        if sign:
            attrs.append(f'data-sign="{sign}"')
            self.signs.add(sign)
        return " ".join(attrs)

    def _low(self, y):
        self.bottom = max(self.bottom, y)

    def rect(self, x, y, w, h, fill="surface", stroke="muted", rx=8, sw=1.5, dash=False, sign=None):
        self._low(y + h)
        self.items.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" {self._paint(fill, stroke, sw, dash, sign)}/>')

    def path(self, d, stroke="muted", sw=1.5, arrow=False, dash=False, sign=None, fill=None, lane=None):
        end = ' marker-end="url(#dg-arrow)"' if arrow else ""
        end += f' data-lane="{escape(lane)}"' if lane else ""  # DG-LINE: a line may lie on the line of its own lane
        self.items.append(f'<path d="{d}" {self._paint(fill, stroke, sw, dash, sign)}{end}/>')

    def circle(self, cx, cy, r, fill="accent-soft", stroke=None, sw=2, sign=None):
        self._low(cy + r)
        self.items.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="{r}" {self._paint(fill, stroke, sw, False, sign)}/>')

    def text(self, x, y, s, bold=False, fill="text", anchor="start", size=SIZE):
        self._low(y + 6)
        extra = (' font-weight="600"' if bold else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "")
        extra += f' font-size="{size}"' if size != SIZE else ""
        self.items.append(f'<text x="{x:g}" y="{y:g}"{extra} {self._paint(fill, None, 0, False, None)}>{escape(s)}</text>')

    def lines(self, x, y, rows, bold=False, fill="text"):
        for i, row in enumerate(rows):
            self.text(x, y + i * LINE, row, bold, fill)
        return y + len(rows) * LINE

    def render(self, title, desc, lang, dark=None):
        h = int(self.bottom + PAD)
        style = ""
        if dark:
            rules = [f".f-{r}{{fill:{dark[r]}}}.s-{r}{{stroke:{dark[r]}}}" for r in ROLES]
            style = f"<style>@media (prefers-color-scheme: dark){{{''.join(rules)}}}</style>\n"
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {h}" width="{self.w}" height="{h}" '
                f'role="img" aria-labelledby="dg-t dg-d" lang="{escape(lang)}" font-family="{FONT}" font-size="{SIZE}">\n'
                f'<title id="dg-t">{escape(title)}</title>\n<desc id="dg-d">{escape(desc)}</desc>\n{style}'
                f'<defs><marker id="dg-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{self.pal["muted"]}" class="f-muted"/></marker></defs>\n'
                f'<rect x="0" y="0" width="{self.w}" height="{h}" fill="{self.pal["bg"]}" class="f-bg" data-role="background"/>\n')
        return head + "\n".join(self.items) + "\n</svg>\n"


def title_block(svg: Svg, title: str) -> float:
    rows = wrap(title, svg.w - 2 * PAD, 16, True)
    for i, row in enumerate(rows):
        svg.text(PAD, PAD + 16 + i * 22, row, True, size=16)
    return PAD + len(rows) * 22 + 16


ICONS = {
    "number": lambda s, x, y: (s.circle(x + 12, y, 11, stroke="accent", sw=1.5), s.text(x + 12, y + 5, "1", True, anchor="middle")),
    "arrow": lambda s, x, y: s.path(f"M{x} {y} H{x + 28}", arrow=True),
    "branch": lambda s, x, y: (s.path(f"M{x} {y} H{x + 10} V{y - 8} H{x + 30}", arrow=True), s.path(f"M{x + 10} {y} V{y + 8} H{x + 30}", arrow=True),
                               s.circle(x + 10, y, 3, "muted")),  # the split dot of the drawing
    "back": lambda s, x, y: s.path(f"M{x + 2} {y - 7} H{x + 20} C{x + 30} {y - 7} {x + 30} {y + 7} {x + 20} {y + 7} H{x + 4}", arrow=True),
    "optional": lambda s, x, y: s.rect(x, y - 9, 30, 18, rx=4, dash=True),
    "lane": lambda s, x, y: (s.path(f"M{x} {y - 9} H{x + 32}", stroke="border-strong"), s.path(f"M{x} {y + 9} H{x + 32}", stroke="border-strong")),
    "card": lambda s, x, y: s.rect(x + 2, y - 9, 26, 18, fill="bg", stroke="border-strong", rx=4),
    "bracket": lambda s, x, y: s.path(f"M{x} {y + 7} V{y - 5} H{x + 30} V{y + 7}"),
    "commit": lambda s, x, y: (s.path(f"M{x} {y} H{x + 30}"), s.circle(x + 15, y, 6, "bg", "muted")),
    "fork": lambda s, x, y: (s.path(f"M{x} {y - 8} H{x + 30}"), s.circle(x + 6, y - 8, 4, "bg", "muted"), s.path(f"M{x + 6} {y - 8} C{x + 18} {y - 8} {x + 12} {y + 8} {x + 30} {y + 8}")),
    "merge": lambda s, x, y: (s.path(f"M{x} {y - 8} H{x + 30}"), s.circle(x + 24, y - 8, 4, "bg", "muted"), s.path(f"M{x} {y + 8} C{x + 18} {y + 8} {x + 12} {y - 8} {x + 24} {y - 8}")),
    "tag": lambda s, x, y: s.path(f"M{x} {y - 8} H{x + 22} L{x + 30} {y} L{x + 22} {y + 8} H{x} Z", fill="accent-soft"),
    "accent": lambda s, x, y: s.rect(x, y - 9, 30, 18, stroke="accent", rx=4, sw=2.5),
}


NARROW_ICONS = {
    "branch": lambda s, x, y: (s.path(f"M{x + 20} {y - 12} V{y + 10}", arrow=True), s.path(f"M{x + 20} {y - 4} H{x + 3} V{y + 8} H{x + 12}", arrow=True),
                               s.circle(x + 20, y - 4, 3, "muted")),  # straight down, and along the rail into a later row
    "back": lambda s, x, y: s.path(f"M{x + 2} {y + 7} H{x + 26} V{y - 7} H{x + 6}", arrow=True),
}
WIDE_ICONS = {"back": lambda s, x, y: s.path(f"M{x + 26} {y - 9} V{y + 7} H{x + 6} V{y - 7}", arrow=True)}


def legend(svg: Svg, y: float, entries: list[tuple[str, str]], lang: str, kind: str = "flow", narrow: bool = False) -> float:
    """Draw the legend below the drawing: one icon and one meaning for each sign that the drawing uses."""
    svg.path(f"M{PAD} {y} H{svg.w - PAD}", stroke="border")
    y += 26
    svg.text(PAD, y, HEADINGS.get(lang, HEADINGS["en"])[0], True)
    y += 10
    for sign, meaning in entries:
        rows = wrap(meaning, svg.w - 2 * PAD - 44)
        mid = y + 14
        svg.items.append(f'<g data-legend="{escape(sign)}">')
        if sign == "accent" and kind == "git":
            svg.circle(PAD + 15, mid, 8, "accent", "accent")
        else:
            (NARROW_ICONS if narrow else WIDE_ICONS).get(sign, ICONS[sign])(svg, PAD, mid)
        svg.lines(PAD + 44, y + 19, rows)
        svg.items.append("</g>")
        y += max(28, len(rows) * LINE + 8)
    return y


