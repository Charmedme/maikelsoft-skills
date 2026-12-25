"""The four layouts of diagram.py: flow, lanes, board, and git.

Each layout draws on an Svg from diagram_draw.py below the title, and returns
the y below the drawing, where the legend starts. The wide layout puts the
order from left to right. The narrow layout (screens under 600 px) puts the
order from top to bottom, one row for each step and each box the full width,
so that the text keeps 14 px and takes few rows.
"""
from __future__ import annotations

from diagram_draw import LINE, PAD, LayoutError, Svg, width_of, wrap

GAP = 28
MIN_BOX = 96


def _stacked(step: dict, w: float) -> bool:
    """True when the actor does not fit next to the number: the actor goes under the number."""
    if not step.get("label"):
        return False
    if not step.get("actor"):
        return True
    return any(width_of(x, bold=True) > w - 60 for x in step["actor"].split())


def _box_rows(step: dict, w: float) -> tuple[list[str], list[str], float]:
    """The actor rows (next to or under the number), the text rows, and the box height."""
    inner = w - 24
    beside = inner - 36 if step.get("label") and not _stacked(step, w) else inner
    if _stacked(step, w):
        actor = wrap(step["actor"], inner, bold=True) if step.get("actor") else []
        text = wrap(step.get("text", ""), inner) if step.get("text") else []
        return actor, text, 12 + 28 + 6 + (len(actor) + len(text)) * LINE + 6
    if step.get("actor"):
        actor = wrap(step["actor"], beside, bold=True)
        text = wrap(step.get("text", ""), inner) if step.get("text") else []
    else:
        actor, text = [], wrap(step.get("text", ""), beside)
    top = max(28 if step.get("label") else 0, len(actor or text[:1]) * LINE)
    rest = len(text) * LINE if actor else max(0, len(text) - 1) * LINE
    return actor, text, 12 + top + rest + 12


def _box(svg: Svg, x: float, y: float, w: float, h: float, step: dict) -> None:
    accent = bool(step.get("accent"))
    sign = "accent" if accent else ("optional" if step.get("optional") else None)
    svg.rect(x, y, w, h, stroke="accent" if accent else "muted", sw=2.5 if accent else 1.5,
             dash=bool(step.get("optional")) and not accent, sign=sign)  # DG-SPEC refuses the pair
    tx = x + 12
    if step.get("label"):
        svg.circle(x + 26, y + 26, 14, stroke="accent", sw=1.5, sign="number")  # the outline shows on each box fill (DG-COLOR: accent on surface)
        svg.text(x + 26, y + 31, str(step["label"]), True, anchor="middle")
        tx = x + 48
    actor, text, _ = _box_rows(step, w)
    if _stacked(step, w):
        end = svg.lines(x + 12, y + 62, actor, bold=True)
        svg.lines(x + 12, end, text)
    elif actor:
        end = svg.lines(tx, y + 31, actor, bold=True)
        svg.lines(x + 12, max(end, y + 54) + 2, text)
    else:
        svg.text(tx, y + 31, text[0])
        svg.lines(x + 12, y + 31 + LINE, text[1:])


def _place(spec: dict) -> tuple[dict, dict, list[int]]:
    """Rank (column of the wide layout) and row of each step, and the number of rows of each lane.

    A flow puts a step that finds its rank taken in the next slot. A lanes spec
    puts it in a second row of its own lane band, so that a branch in one lane
    does not take a new rank (demo 4, D18).
    """
    steps = spec["steps"]
    lanes = [ln["id"] for ln in spec.get("lanes", [])]
    preds: dict[str, list[str]] = {s["id"]: [] for s in steps}
    for i, s in enumerate(steps):
        for n in s.get("next", [steps[i + 1]["id"]] if i + 1 < len(steps) else []):
            preds[n].append(s["id"])
    rank: dict[str, int] = {}
    cell: dict[str, tuple[int, int]] = {}  # (lane or slot, row in the lane)
    used: set[tuple[int, int, int]] = set()
    for s in steps:
        r = max((rank[p] + 1 for p in preds[s["id"]]), default=0)
        group, sub = (lanes.index(s["lane"]), 0) if lanes else (int(s.get("slot", 0)), 0)
        while (r, group, sub) in used:
            if lanes:
                sub += 1
            else:
                group += 1
        rank[s["id"]], cell[s["id"]] = r, (group, sub)
        used.add((r, group, sub))
    groups = len(lanes) if lanes else max(g for g, _ in cell.values()) + 1
    rows = [max([k + 1 for g, k in cell.values() if g == i] or [1]) for i in range(groups)]
    first = [sum(rows[:i]) for i in range(groups)]
    slot = {sid: first[g] + k for sid, (g, k) in cell.items()}
    return rank, slot, rows


def draw_steps(svg: Svg, spec: dict, narrow: bool, top: float) -> float:
    """A flow (numbered steps, branches, loops back) or lanes (one band for each role)."""
    rank, slot, rows = _place(spec)
    order = [s["id"] for s in spec["steps"]]
    cells = {(rank[s], slot[s]) for s in order}
    for i, sid in enumerate(order):  # in both variants, so that the two variants pass or fail together
        for n in spec["steps"][i].get("next", order[i + 1:i + 2]):
            if slot[n] == slot[sid] and any((r, slot[n]) in cells for r in range(rank[sid] + 1, rank[n])):
                raise LayoutError("DG-SPEC", f"the arrow from {sid!r} to {n!r} runs through a step: mark the step between them optional")
    if narrow:
        return _narrow_steps(svg, spec, top)
    return _wide_steps(svg, spec, top, rank, slot, rows)


def _wide_steps(svg: Svg, spec: dict, top: float, rank: dict, slot: dict, rows: list[int]) -> float:
    """The order from left to right. A lane is a band; a branch in one lane is a second row in the band."""
    steps = {s["id"]: s for s in spec["steps"]}
    ranks = max(rank.values()) + 1
    lanes = spec.get("lanes", [])
    head = max(width_of(w, bold=True) for ln in lanes for w in ln["label"].split()) + 20 if lanes else 0.0
    room = svg.w - 2 * PAD - head - (GAP / 2 if spec.get("back") else 0)  # a step back can need the gap right of the last box
    bw = min(220.0, (room - (ranks - 1) * GAP) / ranks)
    if bw < MIN_BOX:
        fit = int((room + GAP) // (MIN_BOX + GAP))
        raise LayoutError("DG-WIDTH", f"a box gets {bw:.0f} px in the wide layout, {MIN_BOX} px is the minimum: "
                          f"the order has {ranks} steps in a row, {fit} fit. Use fewer steps, or join 2 steps in one box")
    h = max(_box_rows(s, bw)[2] for s in steps.values())
    ys: list[float] = []
    bands: list[tuple[float, float]] = []
    y = top
    for n in rows:
        if lanes:
            bands.append((y, n * (h + 24) - 24 + 40))
            ys += [y + 20 + k * (h + 24) for k in range(n)]
            y += bands[-1][1]
        else:
            ys += [y + k * (h + 24) for k in range(n)]
            y += n * (h + 24)
    for ln, (by, bh) in zip(lanes, bands):
        label = wrap(ln["label"], head - 12, bold=True)
        svg.path(f"M{PAD} {by:g} H{svg.w - PAD}", stroke="border-strong", sign="lane")
        svg.lines(PAD, by + bh / 2 - (len(label) - 1) * LINE / 2 + 5, label, bold=True)
    if bands:
        svg.path(f"M{PAD} {bands[-1][0] + bands[-1][1]:g} H{svg.w - PAD}", stroke="border-strong", sign="lane")

    def pos(sid: str) -> tuple[float, float]:
        return PAD + head + rank[sid] * (bw + GAP), ys[slot[sid]]

    for sid, s in steps.items():
        _box(svg, *pos(sid), bw, h, s)
    order = list(steps)
    cells = {(rank[s], slot[s]) for s in order}
    for i, sid in enumerate(order):
        nexts = steps[sid].get("next", order[i + 1:i + 2])
        x, y = pos(sid)
        for n in nexts:
            nx, ny = pos(n)
            sx, sy, ex, ey = x + bw, y + h / 2, nx - 2, ny + h / 2
            lo, hi = sorted((slot[sid], slot[n]))
            free = not any((rank[n], r) in cells for r in range(lo, hi + 1) if r != slot[n])
            if slot[n] != slot[sid] and len(nexts) == 1 and free:  # along the row, then down or up into the box
                d = f"M{sx:g} {sy:g} H{nx + bw / 2:g} V{ny - 2 if ny > y else ny + h + 2:g}"
            elif sy != ey:  # in the gap after the step: a branch splits there, and no box is in the way
                d = f"M{sx:g} {sy:g} H{sx + GAP / 2:g} V{ey:g} H{ex:g}"
                if len(nexts) > 1:
                    svg.circle(sx + GAP / 2, sy, 3, "muted")
            else:
                d = f"M{sx:g} {sy:g} H{ex:g}"
            svg.path(d, arrow=True, sign="branch" if len(nexts) > 1 else "arrow")
    far = max(pos(s)[1] + h for s in steps)

    def below(sid: str) -> bool:
        return any((rank[sid], r) in cells for r in range(slot[sid] + 1, sum(rows)))

    for i, b in enumerate(spec.get("back", [])):
        (ax, ay), (bx, by) = pos(b["from"]), pos(b["to"])
        t = far + 14 + 18 * i
        # Down from the box to the track under all boxes, and up into the box. A box below takes the gap next to it.
        start = f"M{ax + bw:g} {ay + h / 2:g} H{ax + bw + GAP / 2:g}" if below(b["from"]) else f"M{ax + bw / 2:g} {ay + h:g}"
        end = f"H{bx - GAP / 2:g} V{by + h / 2:g} H{bx - 2:g}" if below(b["to"]) else f"H{bx + bw / 2:g} V{by + h + 2:g}"
        svg.path(f"{start} V{t:g} {end}", arrow=True, sign="back")
        svg.bottom = max(svg.bottom, t)
    return svg.bottom + 12


def _narrow_steps(svg: Svg, spec: dict, top: float) -> float:
    """The order from top to bottom, one row for each step, each box the full width (review C, P5).

    An arrow to the next row goes straight down. An arrow that skips a row goes
    along a rail on the left and comes into the box from the left. A step back
    goes along a track on the right. In lanes, each box shows its role in bold.
    """
    steps = spec["steps"]
    row = {s["id"]: i for i, s in enumerate(steps)}
    nexts = {s["id"]: s.get("next", [steps[i + 1]["id"]] if i + 1 < len(steps) else []) for i, s in enumerate(steps)}
    rails = [sid for sid in row if any(row[n] != row[sid] + 1 for n in nexts[sid])]
    back = spec.get("back", [])
    gutter = 12 + 8 * len(rails) if rails else 0
    track = 18 * len(back) + (10 if back else 0)
    x0 = PAD + gutter
    bw = svg.w - 2 * PAD - gutter - track
    if bw < MIN_BOX:
        raise LayoutError("DG-WIDTH", f"a box gets {bw:.0f} px in the narrow layout, {MIN_BOX} px is the minimum: use fewer branches or steps back")
    roles = {ln["id"]: ln["label"] for ln in spec.get("lanes", [])}
    shown = [dict(s, actor=s.get("actor") or roles[s["lane"]]) if roles else s for s in steps]
    hs = [_box_rows(s, bw)[2] for s in shown]
    ys = [top + sum(hs[:i]) + i * GAP for i in range(len(steps))]
    for s, y, h in zip(shown, ys, hs):
        _box(svg, x0, y, bw, h, s)
    cx = x0 + bw / 2
    for sid, targets in nexts.items():
        i = row[sid]
        sy = ys[i] + hs[i]
        split = sy + GAP / 2
        rail = PAD + 4 + 8 * rails.index(sid) if sid in rails else 0
        for n in targets:
            j = row[n]
            if j == i + 1:
                d = f"M{cx:g} {sy:g} V{ys[j] - 2:g}"
            else:
                d = f"M{cx:g} {sy:g} V{split:g} H{rail:g} V{ys[j] + hs[j] / 2:g} H{x0 - 2:g}"
            svg.path(d, arrow=True, sign="branch" if len(targets) > 1 else "arrow")
        if len(targets) > 1:
            svg.circle(cx, split, 3, "muted")
    for k, b in enumerate(back):
        a, t = row[b["from"]], row[b["to"]]
        x = x0 + bw + 14 + 18 * k
        svg.path(f"M{x0 + bw:g} {ys[a] + hs[a] / 2:g} H{x:g} V{ys[t] + hs[t] / 2:g} H{x0 + bw + 2:g}", arrow=True, sign="back")
    return svg.bottom + 12


def _anatomy(svg: Svg, parts: list[dict], y: float, lang: str) -> float:
    """One card with a label for each part: the legend of a card (lesson 5)."""
    from diagram_draw import HEADINGS
    cap = wrap(HEADINGS.get(lang, HEADINGS["en"])[1], svg.w - 2 * PAD)
    y = svg.lines(PAD, y + 20, cap) + 2
    cw = min(260.0, (svg.w - 2 * PAD) * 0.55)
    lx = PAD + cw + 28
    rows = [(wrap(p["example"], cw - 24), wrap(p["part"], svg.w - PAD - lx, bold=True)) for p in parts]
    ch = 12 + sum(max(len(a), len(b)) * LINE + 6 for a, b in rows) + 6
    svg.rect(PAD, y, cw, ch, fill="bg", stroke="border-strong", rx=6, sign="card")
    ry = y + 12
    for ex, lab in rows:
        svg.lines(PAD + 12, ry + 14, ex)
        svg.path(f"M{PAD + cw - 8:g} {ry + 9:g} H{lx - 6:g}", stroke="muted", sw=1)
        svg.lines(lx, ry + 14, lab, bold=True)
        ry += max(len(ex), len(lab)) * LINE + 6
    return y + ch + 8


def draw_board(svg: Svg, spec: dict, narrow: bool, top: float) -> float:
    """One board: the columns with their names, a bracket for each group, cards, and the card legend."""
    cols = spec["columns"]
    groups = {g["id"]: g["label"] for g in spec["groups"]}
    n = len(cols)
    accent = spec.get("accent") or {}
    if narrow:
        x0, cw = PAD + 18, svg.w - 2 * PAD - 18
        y = top
        spans: dict[str, list[float]] = {}
        for ci, col in enumerate(cols):
            g = col["group"]
            if g not in spans:
                y = svg.lines(PAD, y + 14, wrap(groups[g], svg.w - 2 * PAD, bold=True), bold=True) - 6
                spans[g] = [y]
            name = wrap(col["label"], cw - 20, bold=True)
            cards = [wrap(c, cw - 40) for c in col.get("cards", [])]
            bh = 12 + len(name) * LINE + sum(len(c) * LINE + 18 for c in cards) + 8
            svg.rect(x0, y, cw, bh, stroke="border", sw=1)
            cy = svg.lines(x0 + 10, y + 26, name, bold=True)
            for ki, c in enumerate(cards):
                hot = accent.get("column") == ci and accent.get("card") == ki
                svg.rect(x0 + 10, cy - 6, cw - 20, len(c) * LINE + 12, fill="bg", stroke="accent" if hot else "border-strong",
                         rx=6, sw=2.5 if hot else 1.5, sign="accent" if hot else "card")
                cy = svg.lines(x0 + 20, cy + 14, c) + 10
            y += bh + 8
            spans[g].append(y - 8)
        for g, (a, *rest) in spans.items():
            svg.path(f"M{PAD + 10} {a:g} H{PAD + 2} V{rest[-1]:g} H{PAD + 10}", sign="bracket")
        return _anatomy(svg, spec["card"], y, spec.get("lang", "en"))
    cw = (svg.w - 2 * PAD - (n - 1) * 12) / n
    if cw < MIN_BOX:
        raise LayoutError("DG-WIDTH", f"a column gets {cw:.0f} px, {MIN_BOX} px is the minimum")
    gl = max(len(wrap(lbl, svg.w, bold=True)) for lbl in groups.values())
    by = top + gl * LINE + 4
    names = [wrap(c["label"], cw - 20, bold=True) for c in cols]
    cards = [[wrap(k, cw - 36) for k in c.get("cards", [])] for c in cols]
    nh = max(len(x) for x in names) * LINE
    bh = 16 + nh + max(sum(len(k) * LINE + 18 for k in cs) for cs in cards) + 8
    start = 0
    while start < n:
        g = cols[start]["group"]
        end = start
        while end + 1 < n and cols[end + 1]["group"] == g:
            end += 1
        x1, x2 = PAD + start * (cw + 12), PAD + end * (cw + 12) + cw
        svg.path(f"M{x1:g} {by + 12:g} V{by:g} H{x2:g} V{by + 12:g}", sign="bracket")
        rows = wrap(groups[g], x2 - x1, bold=True)
        svg.lines((x1 + x2) / 2 - width_of(rows[0], bold=True) / 2, top + 14, rows, bold=True)
        start = end + 1
    y = by + 20
    for ci, col in enumerate(cols):
        x = PAD + ci * (cw + 12)
        svg.rect(x, y, cw, bh, stroke="border", sw=1)
        svg.lines(x + 10, y + 24, names[ci], bold=True)
        cy = y + 16 + nh + 8
        for ki, k in enumerate(cards[ci]):
            hot = accent.get("column") == ci and accent.get("card") == ki
            svg.rect(x + 8, cy, cw - 16, len(k) * LINE + 12, fill="bg", stroke="accent" if hot else "border-strong",
                     rx=6, sw=2.5 if hot else 1.5, sign="accent" if hot else "card")
            svg.lines(x + 16, cy + 20, k)
            cy += len(k) * LINE + 18
    return _anatomy(svg, spec["card"], y + bh + 8, spec.get("lang", "en"))


def draw_git(svg: Svg, spec: dict, narrow: bool, top: float) -> float:
    """A git graph: one lane for each branch, the commits in time order, forks, merges, and tags."""
    lanes = {b["id"]: i for i, b in enumerate(spec["branches"])}
    names = {b["id"]: b["label"] for b in spec["branches"]}
    commits = spec["commits"]
    tags = {t["commit"]: t["label"] for t in spec.get("tags", [])}
    hot = spec.get("accent")
    first: dict[str, int] = {}
    for i, c in enumerate(commits):
        first.setdefault(c["branch"], i)
    if narrow:
        tx = PAD + len(lanes) * 28 + 12
        ys, y = [], top + 6
        texts = []
        for i, c in enumerate(commits):
            rows = [(r, True) for r in wrap(names[c["branch"]], svg.w - PAD - tx, bold=True)] if first[c["branch"]] == i else []
            rows += [(r, False) for r in wrap(c.get("label", ""), svg.w - PAD - tx)] if c.get("label") else []
            if c["id"] in tags:
                rows.append(("\t" + tags[c["id"]], False))
            texts.append(rows)
            ys.append(y + 12)
            y += max(36, len(rows) * LINE + 12)
        pos = [(PAD + 10 + lanes[c["branch"]] * 28, ys[i]) for i, c in enumerate(commits)]
    else:
        head = max(width_of(n, bold=True) for n in names.values()) + 24
        labels = [c.get("label", "") for c in commits]
        step = max(56.0, max(width_of(lbl) for lbl in labels) + 16)
        if PAD + head + (len(commits) - 1) * step + step / 2 > svg.w - PAD:
            raise LayoutError("DG-WIDTH", f"{len(commits)} commits need {PAD + head + len(commits) * step:.0f} px in the wide layout: use shorter labels or fewer commits")
        top += 26 if tags else 0
        pos = [(PAD + head + i * step + step / 2, top + 16 + lanes[c["branch"]] * 80) for i, c in enumerate(commits)]
        for b, n in names.items():
            svg.lines(PAD, top + 21 + lanes[b] * 80, wrap(n, head - 12, bold=True), bold=True)

    def last_before(branch: str, i: int) -> int:
        return max(j for j in range(i) if commits[j]["branch"] == branch)

    for b in lanes:
        idx = [i for i, c in enumerate(commits) if c["branch"] == b]
        if len(idx) > 1:
            (x1, y1), (x2, y2) = pos[idx[0]], pos[idx[-1]]
            svg.path(f"M{x1:g} {y1:g} L{x2:g} {y2:g}", sw=2, lane=b)
    def bend(a: tuple, b: tuple, at_start: bool, sign: str, lanes_of: str) -> None:
        """A curve between two lanes over one short step, and a straight part on the lane of the other end."""
        (x1, y1), (x2, y2) = a, b
        if narrow:
            d = min(36.0, abs(y2 - y1))
            k = y1 + d if at_start else y2 - d
            curve = (f"M{x1:g} {y1:g} C{x1:g} {y1 + d / 2:g} {x2:g} {y1 + d / 2:g} {x2:g} {k:g} V{y2:g}" if at_start
                     else f"M{x1:g} {y1:g} V{k:g} C{x1:g} {k + d / 2:g} {x2:g} {k + d / 2:g} {x2:g} {y2:g}")
        else:
            d = min(64.0, abs(x2 - x1))
            k = x1 + d if at_start else x2 - d
            curve = (f"M{x1:g} {y1:g} C{x1 + d / 2:g} {y1:g} {x1 + d / 2:g} {y2:g} {k:g} {y2:g} H{x2:g}" if at_start
                     else f"M{x1:g} {y1:g} H{k:g} C{k + d / 2:g} {y1:g} {k + d / 2:g} {y2:g} {x2:g} {y2:g}")
        svg.path(curve, sw=2, sign=sign, lane=lanes_of)

    for b, src in ((b["id"], b.get("from")) for b in spec["branches"]):
        if src:
            bend(pos[last_before(src, first[b])], pos[first[b]], True, "fork", f"{src} {b}")
    for i, c in enumerate(commits):
        if c.get("merge"):
            bend(pos[last_before(c["merge"], i)], pos[i], False, "merge", f'{c["merge"]} {c["branch"]}')
    for i, c in enumerate(commits):
        x, y = pos[i]
        if c["id"] == hot:
            svg.circle(x, y, 8, "accent", "accent", sign="accent")
        else:
            svg.circle(x, y, 7, "bg", "muted", sign="commit")
        if narrow:
            ry = y + 5 - (len(texts[i]) - 1) * LINE / 2
            for k, (row, bold) in enumerate(texts[i]):
                if row.startswith("\t"):
                    svg.path(f"M{tx} {ry + k * LINE - 13:g} h22 l8 8 l-8 8 h-22 z", fill="accent-soft", sign="tag")
                    svg.text(tx + 36, ry + k * LINE, row[1:])
                else:
                    svg.text(tx, ry + k * LINE, row, bold)
        else:
            if c.get("label"):
                svg.text(x, y + 30, c["label"], anchor="middle")
            if c["id"] in tags:
                w = width_of(tags[c["id"]]) + 18
                svg.path(f"M{x - w / 2:g} {y - 42:g} h{w - 8:g} l8 11 l-8 11 h{-(w - 8):g} z", fill="accent-soft", sign="tag")
                svg.text(x - 4, y - 26, tags[c["id"]], anchor="middle")
    return svg.bottom + 4
