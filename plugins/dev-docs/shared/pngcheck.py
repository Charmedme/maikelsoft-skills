#!/usr/bin/env python3
"""pngcheck: is a screen crop complete? Reads a PNG file with the Python standard library only.

    python3 pngcheck.py FILE.png [FILE.png ...]

A screen image of a step must show the part of the screen that the step names, whole and sharp
(image-rules.md of doc-manual, site-rules.md of doc-site). The module finds three faults:

- PNG-EMPTY: the crop is mostly background. The content (the pixels that differ from the background
  colour of the edge) is less than 1.5% of the pixels, or the empty margin on one side is more than
  half of the width or the height. A crop of one button at the end of a wide empty bar is such a
  fault (review A of demo 2).
- PNG-CUT: content crosses an edge. The outermost line of pixels and the line next to it both have
  mixed colours (text or a picture), not one background or one border colour. A list that the crop
  cuts in the middle is such a fault (review C of demo 2). A smooth gradient of the page background
  is one colour that changes slowly: a pixel counts as mixed only when it differs from the main colour
  of the line and from a smooth curve through the line (defect D4 of demo 3).
- PNG-SCALE (warning): the file name has no -2x or @2x, so the crop is not at device scale 2 and
  looks soft on a phone. crops.py writes the -2x file.

An interlaced PNG or a bit depth under 8 is not read (PNG-SKIP, a warning). sitecheck.py (A32) and
crops.py import analyse() and findings(). Exit code: 0 no error, 1 one or more errors, 2 bad usage.
"""
from __future__ import annotations

import pathlib
import struct
import sys
import zlib

CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
INK = 28  # a pixel is content when one channel differs this much from the background colour
MAX_MARGIN = 0.50  # the empty margin on one side of the content is at most this part of the image
MIN_INK = 0.015  # at least this part of the pixels is content
CUT_MIX = 0.04  # an edge line with this part of mixed pixels holds content


class PngError(Exception):
    """The file is no PNG, or the module cannot read this form."""


def decode(data: bytes) -> tuple[int, int, list[list[tuple[int, int, int]]]]:
    """Return (width, height, rows of RGB pixels) of a non-interlaced 8 or 16 bit PNG."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise PngError("not a PNG file")
    pos, idat, palette, header = 8, [], [], None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            palette = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if header is None:
        raise PngError("no IHDR chunk")
    width, height, depth, colour, _, _, interlace = header
    if interlace or depth < 8 or colour not in CHANNELS:
        raise PngError(f"interlaced, bit depth {depth}, or colour type {colour}: not read")
    size = CHANNELS[colour] * depth // 8
    stride = width * size
    raw = zlib.decompress(b"".join(idat))
    prev = bytearray(stride)
    rows = []
    for y in range(height):
        start = y * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        _unfilter(kind, line, prev, size)
        rows.append(_pixels(line, colour, depth, palette))
        prev = line
    return width, height, rows


def _unfilter(kind: int, line: bytearray, prev: bytearray, size: int) -> None:
    n = len(line)
    if kind == 1:
        for i in range(size, n):
            line[i] = (line[i] + line[i - size]) & 255
    elif kind == 2:
        for i in range(n):
            line[i] = (line[i] + prev[i]) & 255
    elif kind == 3:
        for i in range(n):
            left = line[i - size] if i >= size else 0
            line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
    elif kind == 4:
        for i in range(n):
            a = line[i - size] if i >= size else 0
            b, c = prev[i], (prev[i - size] if i >= size else 0)
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255


def _pixels(line: bytearray, colour: int, depth: int, palette: list) -> list[tuple[int, int, int]]:
    step = depth // 8
    values = line[::step] if step > 1 else line  # 16 bit: keep the high byte
    if colour == 2:
        return list(zip(values[0::3], values[1::3], values[2::3]))
    if colour == 6:  # a transparent pixel shows the page: count it as white
        return [(r, g, b) if a > 127 else (255, 255, 255) for r, g, b, a in zip(values[0::4], values[1::4], values[2::4], values[3::4])]
    if colour == 3:
        return [palette[i] if i < len(palette) else (0, 0, 0) for i in values]
    if colour == 4:
        return [(v, v, v) if a > 127 else (255, 255, 255) for v, a in zip(values[0::2], values[1::2])]
    return [(v, v, v) for v in values]


def _far(a: tuple[int, int, int], b: tuple[int, int, int], limit: int = INK) -> bool:
    return abs(a[0] - b[0]) > limit or abs(a[1] - b[1]) > limit or abs(a[2] - b[2]) > limit


def _main_colour(pixels: list[tuple[int, int, int]]) -> tuple[int, int, int]:
    counts: dict[tuple[int, int, int], int] = {}
    for p in pixels:
        key = (p[0] >> 3, p[1] >> 3, p[2] >> 3)
        counts[key] = counts.get(key, 0) + 1
    key = max(counts, key=counts.get)
    return (key[0] << 3, key[1] << 3, key[2] << 3)


def _curve(line: list[tuple[int, int, int]]) -> list[tuple[float, float, float]]:
    """A least-squares curve a + b*x + c*x*x through each channel of the line: the colours of a smooth gradient."""
    n = len(line)
    xs = [2 * i / max(1, n - 1) - 1 for i in range(n)]
    s = [sum(x ** k for x in xs) for k in range(5)]
    m = [[s[0], s[1], s[2]], [s[1], s[2], s[3]], [s[2], s[3], s[4]]]
    det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
           + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    if abs(det) < 1e-9:
        return [tuple(map(float, p)) for p in line]
    curves = []
    for ch in range(3):
        t = [sum(p[ch] * x ** k for p, x in zip(line, xs)) for k in range(3)]
        coef = []
        for col in range(3):  # Cramer's rule
            mm = [row[:] for row in m]
            for r in range(3):
                mm[r][col] = t[r]
            coef.append((mm[0][0] * (mm[1][1] * mm[2][2] - mm[1][2] * mm[2][1]) - mm[0][1] * (mm[1][0] * mm[2][2] - mm[1][2] * mm[2][0])
                         + mm[0][2] * (mm[1][0] * mm[2][1] - mm[1][1] * mm[2][0])) / det)
        curves.append([coef[0] + coef[1] * x + coef[2] * x * x for x in xs])
    return list(zip(*curves))


def _mixed(line: list[tuple[int, int, int]]) -> float:
    """The part of the pixels of one line that differ from the main colour of that line, and from a smooth curve
    through it. A gradient background differs from its main colour, but not from the curve."""
    main = _main_colour(line)
    far = [p for p in line if _far(p, main, 40)]
    if len(far) / max(1, len(line)) <= CUT_MIX:
        return len(far) / max(1, len(line))
    return sum(1 for p, c in zip(line, _curve(line)) if _far(p, c, 40)) / max(1, len(line))


def analyse(rows: list[list[tuple[int, int, int]]]) -> dict:
    """Measure one decoded image: background, content share, content box share, and the cut edges."""
    height, width = len(rows), len(rows[0]) if rows else 0
    if width < 4 or height < 4:
        return {"ink": 0.0, "margin": 1.0, "cut": [], "width": width, "height": height}
    ring = rows[0] + rows[-1] + [r[0] for r in rows] + [r[-1] for r in rows]
    bg = _main_colour(ring)
    ink, top, left, bottom, right = 0, height, width, -1, -1
    for y in range(0, height, 2):  # every second line and column is enough for the shares
        row = rows[y]
        for x in range(0, width, 2):
            if _far(row[x], bg):
                ink += 1
                top, bottom, left, right = min(top, y), max(bottom, y), min(left, x), max(right, x)
    sampled = ((height + 1) // 2) * ((width + 1) // 2)
    margin = max(top / height, (height - 1 - bottom) / height, left / width, (width - 1 - right) / width) if bottom >= 0 else 1.0
    edges = {"top": (rows[0], rows[1]), "bottom": (rows[-1], rows[-2]),
             "left": ([r[0] for r in rows], [r[1] for r in rows]), "right": ([r[-1] for r in rows], [r[-2] for r in rows])}
    cut = [name for name, (outer, inner) in edges.items() if _mixed(outer) > CUT_MIX and _mixed(inner) > CUT_MIX]
    return {"ink": ink / sampled, "margin": margin, "cut": cut, "width": width, "height": height}


def findings(path: pathlib.Path) -> list[tuple[str, str, str]]:
    """Return (severity, rule, message) for one PNG file."""
    try:
        width, height, rows = decode(path.read_bytes())
    except (PngError, zlib.error, struct.error, IndexError) as exc:
        return [("warning", "PNG-SKIP", f"{path.name}: {exc}")]
    out = []
    m = analyse(rows)
    if m["ink"] < MIN_INK or m["margin"] > MAX_MARGIN:
        out.append(("error", "PNG-EMPTY", f"{path.name}: {m['margin']:.0%} of the image is empty on one side "
                    f"({m['ink']:.1%} of the pixels are content). Crop closer to the part of the step"))
    if m["cut"]:
        out.append(("error", "PNG-CUT", f"{path.name}: content crosses the {', '.join(m['cut'])} edge. "
                    "Crop the whole element with a margin of 12 px (crops.py --padding)"))
    if "-2x" not in path.stem and "@2x" not in path.stem:
        out.append(("warning", "PNG-SCALE", f"{path.name}: not at device scale 2 ({width} x {height} px). "
                    "Make the crop with crops.py, which writes <name>-2x.png"))
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    errors = 0
    for name in args:
        for severity, rule, message in findings(pathlib.Path(name)):
            errors += severity == "error"
            print(f"{severity} {rule} {message}")
    print(f"pngcheck: {errors} errors | files={len(args)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
