"""The content rules of pagecheck.py: the start of a tutorial, release notes, reference pages, tutorial tracks,
version labels, writer's notes, terms and the glossary, and counts in the text.

pagecheck_voice.py imports this module. The rules come from two inputs of 2026-12-24. A study of eight public doc
sites gave the reader gaps that 3 or more of them share: a tutorial without its results, release notes in the
wrong order, a long reference page without an index, a page with no way on, and no progress cue on a track.
The reviewer runs on a manual of 44 pages gave the faults that a script finds cheaply: notes of the writer in
reader text, a term before its definition, a glossary out of order or with two rows that point to each other,
and a count that the list contradicts. docs/work/dev-docs/edit-log.md has the record. A finding is a tuple
(file, line, severity, rule, message), as in pagecheck_rules.py. Python standard library only.
"""
from __future__ import annotations

import datetime as dt
import posixpath
import re
import unicodedata

import pagecheck_rules as rules

# PC-OUTCOMES: the results of a tutorial, as a list under the first H2 (the strings are a one-way door).
OUTCOMES = {"nl": ("Wat je leert", "Wat u leert"), "en": ("What you will learn",)}
OUTCOMES_MIN, OUTCOMES_MAX = 3, 6  # fewer is no list; more is a second lesson
PREP = {"nl": "Voorbereiding", "en": "Before you start"}
LIST_ITEM = re.compile(r"^([-*]|\d+[.)])\s+")
# PC-CL-ORDER and PC-CL-BREAK: release notes, newest first, each version dated, a breaking change first.
CL_TYPES = {"whats-new", "changelog"}
UNRELEASED = re.compile(r"^\[?(unreleased|nog niet uitgebracht|niet uitgebracht)\]?$", re.I)
MONTHS = {m: i + 1 for i, m in enumerate("januari februari maart april mei juni juli augustus september oktober "
                                         "november december".split())}
MONTHS |= {m: i + 1 for i, m in enumerate("january february march april may june july august september october "
                                          "november december".split())}
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
WORD_DATE = re.compile(r"\b(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})\b")
VERSION = re.compile(r"(?<![\d.])v?(\d+)\.(\d+)(?:\.(\d+))?(?![\d.]*\d)")
BREAK_MARK = re.compile(r"\*\*\s*(breaking(?: change)?|brekende wijziging|brekend)\s*:?\s*\*\*", re.I)
BREAK_WORD = re.compile(r"\bbreaking\b|\bbrekende? wijziging|\bniet (?:meer )?compatibel\b", re.I)
BREAK_HEADS = {"Action required", "Breaking changes", "Actie nodig", "Brekende wijzigingen", "Wat je moet doen",
               "Wat u moet doen"}
SECURITY_HEADS = {"Security", "Beveiliging"}  # a security fix may come before the breaking change
# PC-REF-INDEX and PC-END: a reference page of 8 entries or more starts with an index; each one ends with a way on.
REF_INDEX_MIN = 8
END_HEADS = {"Zie ook", "Related", "Meer lezen", "Read more"}
# PC-PLAN-TRACK and PC-TRACK-NEXT: a track is a lesson of more pages; the site numbers them (doc-contract.md).
TRACK_TYPES = {"tutorial", "quickstart", "how-to"}
TRACK_OFF = {"no", "nee"}
TRACK_SUGGEST = 3  # this number of tutorials in a row in one section is a track, unless the owner says no
# PC-SINCE: with 2 or more live versions, a label names its version; "new" alone is old after the next release.
NEW_LABEL = re.compile(r"\*\*(nieuw|new)\*\*|\((nieuw|new)\)|^\s*(?:[-*]\s+)?(nieuw|new)\s*:|\b(nieuw|new) in (deze|this) "
                       r"(versie|version)\b", re.I)
SINCE = re.compile(r"\b(sinds|vanaf|since|from) (versie|version) v?\d+(\.\d+)*", re.I)
NO_VERSION_TYPES = {"start", "api-reference", "whats-new", "changelog"}
# PC-WRITER-NOTE: a note of the writer to the team, in reader text (reviewer runs of 2026-12-24).
# "Open vraag" alone is no note: a product can have open questions as a step of its own work.
WRITER_NOTE = re.compile(r"\b(wij vonden|we vonden|we hebben gevonden|is nog een open vraag|open vraag (?:in|van) het "
                         r"ontwerp|nog niet vastgelegd in het ontwerp|nog uitzoeken|nog navragen|volgens het ontwerp|"
                         r"noot van de schrijver|notitie voor het team|we found|is still an open question|open question "
                         r"(?:in|of) the design|not yet decided in the design|note to self|still to check|to be decided|"
                         r"to be confirmed|according to the design|writer'?s note|note for the writer)\b", re.I)
# PC-COUNT: a number word before a list or a table gives the count of its items.
NUMBERS = {"nl": dict(zip("twee drie vier vijf zes zeven acht negen tien elf twaalf".split(), range(2, 13))),
           "en": dict(zip("two three four five six seven eight nine ten eleven twelve".split(), range(2, 13)))}
RANGE = re.compile(r"\b\d+\s*(?:tot|t/m|to|through|-|–)\s*\d+\b", re.I)
# PC-GLOSS-LOOP: a glossary row that says "do not use" points to the term to use.
NOT_USE = re.compile(r"\b(niet gebruiken|gebruik dit woord niet|gebruik het woord niet|do not use|don't use|avoid "
                     r"this word)\b", re.I)
GLOSSARY_NAMES = ("glossary", "woordenlijst", "begrippen")


def _plain(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"^\s*(\d+[.)]|[-*>])\s+|[*_]", "", text).strip()


def _child(p):
    return p.fm.get("reader", "").strip().lower() == "child"


def _sections(p, heads=None):
    """(line, text, end) for each H2 of the page, or for the given headings."""
    heads = p.h2 if heads is None else heads
    stops = sorted(n for n, _ in p.h2) + [len(p.lines) + 1]
    return [(n, t, next(s for s in stops if s > n)) for n, t in heads]


def _items(p, start, end):
    """The lines of the first list or table in the part: (kind, [lines])."""
    lines = [(n, t) for n, t in p.prose if start < n < end and t.strip()]
    for i, (n, t) in enumerate(lines):
        if LIST_ITEM.match(t):
            return "list", [x for x in lines[i:] if LIST_ITEM.match(x[1])][:99]
        if t.lstrip().startswith("|"):
            rows = [x for x in lines[i:] if x[1].lstrip().startswith("|")]
            return "table", [x for x in rows[2:] if not set(x[1].replace("|", "").strip()) <= set("-: ")]
    return None, []


def _links(p):
    """The page stems that the page links to, relative to its own folder."""
    base, out = posixpath.dirname(p.rel), set()
    for _, t in p.prose:
        for a, b in rules.LINK.findall(t):
            link = re.sub(r"^/(nl|en)/", "/", (a or b).split("#")[0].split("?")[0])
            if link and not re.match(r"[a-z]+:", link):
                out.add(rules.stem(posixpath.normpath(posixpath.join(base, link)) if not link.startswith("/") else link))
    return out


def outcomes(p, meta):
    """PC-OUTCOMES: a tutorial starts with what the reader will be able to do: 3 to 6 results that start with a verb
    (an infinitive at the end in Dutch), under the first H2, before "Voorbereiding". The reader then knows if the
    lesson fits, and when it is done."""
    if p.type != "tutorial" or _child(p):
        return []
    names = OUTCOMES.get(p.lang, OUTCOMES["en"])
    at = next(((i, n) for i, (n, t) in enumerate(p.h2) if t in names), None)
    if at is None:
        return [rules.finding(p, p.h1_line, "error", "PC-OUTCOMES", f"A tutorial needs '## {names[0]}' as its first H2: "
                              f"{OUTCOMES_MIN} to {OUTCOMES_MAX} results that start with a verb (page-types.md)")]
    i, n = at
    if i:
        return [rules.finding(p, n, "error", "PC-OUTCOMES", f"'## {names[0]}' is the first H2 of a tutorial, before "
                              f"'## {PREP.get(p.lang, PREP['en'])}'")]
    end = next((m for m, _ in p.h2 if m > n), len(p.lines) + 1)
    kind, items = _items(p, n, end)
    out = []
    if kind != "list" or not OUTCOMES_MIN <= len(items) <= OUTCOMES_MAX:
        out.append(rules.finding(p, n, "warning", "PC-OUTCOMES", f"Give {OUTCOMES_MIN} to {OUTCOMES_MAX} results as a list, "
                                 f"not {len(items) if kind == 'list' else 'no list'}"))
    verbs = set(meta.listv("title_verbs")) or rules.TITLE_VERBS
    for m, t in items if kind == "list" else []:
        words = [w.lower() for w in rules.WORD.findall(_plain(t))]
        if words and not (words[-1].endswith("en") if p.lang == "nl" else words[0] in verbs):
            out.append(rules.finding(p, m, "warning", "PC-OUTCOMES", f"'{_plain(t)[:40]}' is not a result that the reader "
                                     "can do: start with the verb" + (" (Dutch: the infinitive last)" if p.lang == "nl" else "")))
            break
    return out


def _date(text):
    m = ISO_DATE.search(text)
    if m:
        return rules.date(m.group())
    m = WORD_DATE.search(text)
    if m and m.group(2).lower() in MONTHS:
        try:
            return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
        except ValueError:
            return None
    return None


def _version(text):
    m = VERSION.search(text)
    return tuple(int(x or 0) for x in m.groups()) if m else None


def release_order(p, meta):
    """PC-CL-ORDER: each version of release notes has its date in the heading or on the line under it, and the
    newest version comes first. A reader who updates reads from the top."""
    if p.type not in CL_TYPES:
        return []
    out, entries = [], []
    for n, t, end in _sections(p):
        if UNRELEASED.match(t.strip()):
            continue
        first = next((x for m, x in p.prose if n < m < end and x.strip() and not x.lstrip().startswith("#")), "")
        when = _date(t) or (_date(first) if len(rules.WORD.findall(first)) <= 8 else None)
        version = _version(t)
        if when is None and version is None:
            continue  # not a version heading ("Zie ook")
        if when is None:
            out.append(rules.finding(p, n, "warning", "PC-CL-ORDER", f"'{t}' has no date: write the date in the heading "
                                     "or on the line under it"))
        entries.append((n, t, when, version))
    for (_, t1, d1, v1), (n2, t2, d2, v2) in zip(entries, entries[1:]):
        if (d1 and d2 and d2 > d1) or (v1 and v2 and v2 > v1):
            out.append(rules.finding(p, n2, "error", "PC-CL-ORDER", f"'{t2}' is newer than '{t1}' above it: give the "
                                     "newest version first"))
    return out


def release_breaking(p, meta):
    """PC-CL-BREAK: a breaking change has a word label and comes first in its version, under 'Action required'
    ('Actie nodig') or as the first item. Only a security part may come before it."""
    if p.type not in CL_TYPES:
        return []
    out = []
    for n, t, end in _sections(p):
        part, head, before = [(m, x) for m, x in p.prose if n < m < end and x.strip()], "", False
        for m, x in part:
            if x.startswith("### "):
                head = x[4:].strip()
                if head in BREAK_HEADS and before:
                    out.append(rules.finding(p, m, "warning", "PC-CL-BREAK", f"'### {head}' comes after other changes of "
                                             f"'{t}': put it first"))
                    break
                continue
            if head in BREAK_HEADS or head in SECURITY_HEADS:
                continue
            if BREAK_MARK.search(x):
                if before:
                    out.append(rules.finding(p, m, "warning", "PC-CL-BREAK", f"The breaking change comes after other "
                                             f"changes of '{t}': put it first, under '### Action required' or as the first item"))
                break
            if BREAK_WORD.search(x):
                out.append(rules.finding(p, m, "warning", "PC-CL-BREAK", "Mark the breaking change with '**Breaking:**' "
                                         "('**Brekende wijziging:**'), and put it first in its version"))
                break
            before = before or bool(LIST_ITEM.match(x) or not x.lstrip().startswith(("|", "<", "!")))
    return out


def reference(p, meta):
    """PC-REF-INDEX: a reference page of 8 entries or more starts with a table of the entries, each with one line.
    PC-END: a reference page ends with 'Zie ook' ('Related') or a link, so that it is no dead end."""
    if p.type != "reference" or _child(p):
        return []
    out, entries = [], [(n, t) for n, t in p.h2 if t not in END_HEADS]
    if len(entries) >= REF_INDEX_MIN and not any(t.lstrip().startswith("|") for n, t in p.prose if n < entries[0][0]):
        out.append(rules.finding(p, entries[0][0], "warning", "PC-REF-INDEX", f"The page has {len(entries)} entries: "
                                 "start with a table of the entries, each with a name and one line"))
    tail = [t for _, t in p.prose if t.strip()][-3:]
    linked = any((a or b) and not (a or b).startswith("#") for t in tail for a, b in rules.LINK.findall(t))
    if not any(t in END_HEADS for _, t in p.h2) and not linked:
        out.append(rules.finding(p, len(p.lines), "warning", "PC-END", "End the page with '## Zie ook' ('## Related') "
                                 "or a link to the page that the reader needs next"))
    return out


def _track(row):
    value = (row or {}).get("track", "").strip()
    return "" if value.lower() in TRACK_OFF else value


def track_next(p, meta):
    """PC-TRACK-NEXT: each page of a track links to the next page of the track."""
    name = _track(p.plan_row)
    if not name:
        return []
    members = [rules.stem(r["path"]) for r in meta.t("plan.md", "Pages") if _track(r) == name]
    here = rules.stem(p.rel)
    if here not in members or here == members[-1]:
        return []
    nxt = members[members.index(here) + 1]
    links = _links(p)
    if nxt in links or nxt + "/index" in links:
        return []
    return [rules.finding(p, p.h1_line, "error", "PC-TRACK-NEXT", f"The page is step {members.index(here) + 1} of "
                          f"{len(members)} of the track '{name}': link to the next page '{nxt}.md'")]


def plan_tracks(meta):
    """PC-PLAN-TRACK: the pages of one track follow each other in one section. 3 tutorials or more in a row in one
    section are a track, unless the owner says no (write 'no' in the column track)."""
    f, pages, out = meta.file("plan.md"), meta.t("plan.md", "Pages"), []
    groups = {}
    for i, r in enumerate(pages):
        if _track(r):
            groups.setdefault(_track(r), []).append((i, r))
    for name, rows in groups.items():
        idx = [i for i, _ in rows]
        if len(rows) < 2:
            out.append(rules.finding(f, rows[0][1]["_line"], "warning", "PC-PLAN-TRACK", f"The track '{name}' has 1 page: "
                                     "a track has 2 pages or more"))
        if len({r["section"] for _, r in rows}) > 1:
            out.append(rules.finding(f, rows[0][1]["_line"], "error", "PC-PLAN-TRACK", f"The track '{name}' is in more "
                                     "than one section: put its pages in one section"))
        if idx != list(range(idx[0], idx[0] + len(idx))):
            gap = next(pages[k] for k in range(idx[0], idx[-1]) if k not in idx)
            out.append(rules.finding(f, gap["_line"], "error", "PC-PLAN-TRACK", f"'{gap['path']}' is between the pages "
                                     f"of the track '{name}': the pages of a track follow each other"))
        for _, r in rows:
            if r["type"] not in TRACK_TYPES:
                out.append(rules.finding(f, r["_line"], "error", "PC-PLAN-TRACK", f"A {r['type']} page is not a step of a "
                                         "track: give the track to tutorial, quickstart, or how-to pages"))
    run = []
    for r in pages + [{"type": "", "section": None, "track": "x"}]:
        if r["type"] == "tutorial" and not r.get("track", "").strip() and (not run or run[-1]["section"] == r["section"]):
            run.append(r)
            continue
        if len(run) >= TRACK_SUGGEST:
            out.append(rules.finding(f, run[0]["_line"], "warning", "PC-PLAN-TRACK", f"{len(run)} tutorials follow each "
                                     "other in one section: give them one track, or write 'no' when the owner said no"))
        run = [r] if r["type"] == "tutorial" and not r.get("track", "").strip() else []
    return out


def live_versions(meta):
    value = meta.value("live_versions")
    return int(value) if value.isdigit() else 1


def since_ok(meta, text):
    """A version label of the form 'Sinds versie 4.2' in a set with 2 or more live versions (PC-HISTORY skips it)."""
    return live_versions(meta) >= 2 and bool(SINCE.search(text))


def versions(p, meta):
    """PC-SINCE: with 2 or more live versions, each page says which versions it describes (applies_to), and a label
    of a new item names the version: 'Sinds versie 4.2', not 'Nieuw'. The label is text, never a colour."""
    count = live_versions(meta)
    if count < 2 or p.type in NO_VERSION_TYPES:
        return []
    out = [] if p.fm.get("applies_to") else [rules.finding(p, 1, "error", "PC-SINCE", f"The set has {count} live versions: "
                                                           "give 'applies_to' with the versions of this page")]
    for n, t in p.prose:
        if (m := NEW_LABEL.search(t)) and not SINCE.search(t):
            out.append(rules.finding(p, n, "error", "PC-SINCE", f"'{m.group().strip(' *():')}' does not say since which "
                                     "version: write 'Sinds versie <x>' ('Since version <x>')"))
    return out


def writer_notes(p, meta):
    """PC-WRITER-NOTE: no note of the writer in reader text ('Wij vonden ...', 'open vraag in het ontwerp'). Such a
    note goes to the report or to an OPEN-n row of style.md."""
    return [rules.finding(p, n, "error", "PC-WRITER-NOTE", f"'{m.group()}' is a note of the writer: put it in the report "
                          "or in an OPEN-n row, and give the reader the fact") for n, t in p.prose
            if not t.lstrip().startswith(("import ", "#")) and (m := WRITER_NOTE.search(rules.QUOTED.sub(" ", _plain(t))))]


def count_claims(p, meta):
    """PC-COUNT: a number word in the sentence before a list or a table gives the number of its items ('vijf delen:'
    and then 6 items is a fault that a reader sees at once)."""
    words, out = NUMBERS.get(p.lang, NUMBERS["en"]), []
    stops = sorted(n for n, _ in p.h2 + p.h3) + [len(p.lines) + 1]
    for n, t in p.prose:
        text = _plain(t)
        if not text.endswith(":") or t.lstrip().startswith(("#", "|", "-", "*")) or LIST_ITEM.match(t):
            continue
        last = re.split(r"(?<=[.!?])\s+", text)[-1].lower()
        found = [words[w] for w in rules.WORD.findall(last) if w in words]
        if len(found) != 1:
            continue
        end = next(s for s in stops if s > n)
        nxt = next(((m, x) for m, x in p.prose if m > n and x.strip()), (0, ""))
        if not (LIST_ITEM.match(nxt[1]) or nxt[1].lstrip().startswith("|")):
            continue
        kind, items = _items(p, n, end)
        if kind == "list":
            indent = len(nxt[1]) - len(nxt[1].lstrip())
            items = [x for x in items if len(x[1]) - len(x[1].lstrip()) == indent]
        if any(RANGE.search(x) for _, x in items):
            continue  # "Kolom 1 tot 3": an item groups more of the counted things
        if kind and len(items) != found[0]:
            out.append(rules.finding(p, n, "warning", "PC-COUNT", f"The text says {found[0]} and the {kind} has "
                                     f"{len(items)} items: make the number and the {kind} the same"))
    return out


def _key(term):
    text = unicodedata.normalize("NFKD", term)
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def _slug(term):
    return re.sub(r"[^\w-]", "", _key(term).replace(" ", "-"))


def _tables(p):
    """The tables of a glossary page: [[(line, term, text of the row, cell of the 'do not use' column)]]."""
    out, rows = [], []
    for n, t in p.prose + [(len(p.lines) + 1, "")]:
        if t.lstrip().startswith("|"):
            rows.append((n, [c.strip() for c in t.strip().strip("|").split("|")]))
            continue
        if len(rows) > 2:
            col = next((i for i, c in enumerate(rows[0][1]) if NOT_USE.search(c) or c.lower() in ("banned", "verboden")), None)
            out.append([(m, _plain(c[0]), " | ".join(c), c[col] if col is not None and col < len(c) else "")
                        for m, c in rows[2:] if c and _plain(c[0])])
        rows = []
    return out


def _entries(p):
    """The groups of entries of a glossary page: [[(line, term, end)]]. A page with H3 headings has its entries there,
    one group for each H2 (a letter, or a group such as "Woorden van de tracker"). Else each H2 is an entry."""
    if _tables(p):
        return [[(n, t, n + 1) for n, t, _, _ in table] for table in _tables(p)]
    if not p.h3:
        return [_sections(p, [(n, t) for n, t in p.h2 if t not in END_HEADS])]
    starts = [n for n, _ in p.h2 + p.h3] + [len(p.lines) + 1]
    groups, bounds = [], [n for n, _ in p.h2] + [len(p.lines) + 1]
    for a, b in zip([0] + bounds[:-1], bounds):
        groups.append([(n, t, next(s for s in sorted(starts) if s > n)) for n, t in p.h3 if a < n < b])
    return [g for g in groups if g]


def glossary(p, meta):
    """PC-GLOSS-ORDER: the terms of a glossary are in alphabetical order. PC-GLOSS-LOOP: two rows that say 'niet
    gebruiken' and point to each other leave the reader with no term to use."""
    if p.type != "glossary":
        return []
    out, groups = [], _entries(p)
    for group in groups:
        bad = next(((t1, n2, t2) for (_, t1, _), (n2, t2, _) in zip(group, group[1:]) if _key(t2) < _key(t1)), None)
        if bad:
            out.append(rules.finding(p, bad[1], "warning", "PC-GLOSS-ORDER", f"'{bad[2]}' comes after '{bad[0]}': give "
                                     "the terms in alphabetical order"))
    entries = [e for group in groups for e in group]
    by_name = {_key(t): i for i, (_, t, _) in enumerate(entries)} | {_slug(t): i for i, (_, t, _) in enumerate(entries)}
    avoid, rows = {}, [r for table in _tables(p) for r in table]
    for i, (n, t, end) in enumerate(entries):
        if rows:  # the table form: the row bans the words of its 'do not use' column
            cell = next((c for m, _, _, c in rows if m == n), "")
            avoid[i] = {k for k, (_, other, _) in enumerate(entries) if k != i and re.search(
                r"(?<![\w-])" + re.escape(_key(other)) + r"(?![\w-])", _key(_plain(cell)))}  # "het bord", "label (in git)"
            continue
        text = " ".join(x for m, x in p.prose if n < m < end)
        if NOT_USE.search(text):
            names = re.findall(r"\]\(#([^)]+)\)", text) + re.findall(r"\*\*([^*]+)\*\*", text)
            avoid[i] = {by_name[_key(x).strip()] for x in names if _key(x).strip() in by_name} - {i}
    for i, targets in avoid.items():
        for j in targets:
            if j > i and i in avoid.get(j, ()):
                out.append(rules.finding(p, entries[i][0], "error", "PC-GLOSS-LOOP", f"'{entries[i][1]}' and "
                                         f"'{entries[j][1]}' point to each other as the word not to use: choose one term, "
                                         "and let only the other row point to it"))
    return out


def _glossary_terms(p, meta):
    """The entries of the glossary page of the language of the page, from the content folder (cached)."""
    cache = meta.__dict__.setdefault("_glossary_terms", {})
    if p.lang not in cache:
        found, folder = set(), getattr(meta, "content", None)
        for r in meta.t("plan.md", "Pages") if folder else []:
            if r["type"] == "glossary":
                path = folder / (p.lang if p.translated else "") / r["path"].strip()
                text = path.read_text(encoding="utf-8") if path.is_file() else ""
                found |= {m.strip() for m in re.findall(r"^##\s+(.+?)\s*$", text, re.M) if m.strip() not in END_HEADS}
        cache[p.lang] = {t for t in found if len(t) > 2}
    return cache[p.lang]


def term_use(p, meta):
    """PC-TERM-ORDER: a term is not used before its definition on the same page. PC-TERM-FIRST: a term of the
    glossary page without a row in the Terms table links to the glossary, or is explained, at its first use.
    PC-TERMS of pagecheck_rules.py does this for each term with explain = yes."""
    if p.type == "glossary":
        return []
    rows = meta.t("style.md", "Terms")
    known = {r[f"term_{p.lang}"].strip(): r["explain"].strip().lower() for r in rows if (r.get(f"term_{p.lang}") or "").strip()}
    labels = {(r.get(k) or "").lower() for r in meta.t("labels.md", "Labels") for k in ("label_nl", "label_en", "proposal")}
    all_terms = {r.get(k, "").strip().lower() for r in rows for k in ("term_nl", "term_en")}
    extra = {t: "glossary" for t in _glossary_terms(p, meta) if t.lower() not in all_terms and t.lower() not in labels}
    out = []
    for term, kind in list({t: e for t, e in known.items() if e != "yes"}.items()) + list(extra.items()):
        pat = re.compile(r"(?<![\w-])" + re.escape(term) + r"(?:s|en|'s)?(?![\w-])", re.I)
        first = defined = linked = None
        for n, t in p.prose:
            if t.lstrip().startswith(("#", "import ", "<")):
                continue
            spans = [(x.start(), x.end(), x.group(2)) for x in re.finditer(r"!?\[([^\]]*)\]\(([^)]*)\)", t)]
            to_gloss = [(a, b) for a, b, g in spans if t[a] != "!" and any(x in g for x in GLOSSARY_NAMES)]
            skip = [(a, b) for a, b, _ in spans if (a, b) not in to_gloss]
            hits = [x for x in pat.finditer(t) if not any(a <= x.start() < b for a, b in skip)]
            bold = [(x.start(), x.end()) for x in re.finditer(r"\*\*[^*]+\*\*", t)]
            for x in hits:
                is_def = any(a <= x.start() < b and pat.fullmatch(t[a + 2:b - 2].strip()) and re.search(r"[:(]", t[b - 3:b + 3])
                             for a, b in bold)  # "**Kolom**: ..." defines Kolom; "**Kolom 1 tot 3**:" does not
                if first is None:
                    first, linked = n, any(a <= x.start() < b for a, b in to_gloss)
                if is_def and defined is None:
                    defined = n
        if first is None:
            continue
        if defined and first < defined:
            out.append(rules.finding(p, first, "warning", "PC-TERM-ORDER", f"'{term}' is used here and defined only on "
                                     f"line {defined}: define it at its first use"))
        elif kind == "glossary" and not linked and defined != first:
            out.append(rules.finding(p, first, "warning", "PC-TERM-FIRST", f"First use of '{term}', a term of the glossary: "
                                     "link it to its row (begrippen.md#term), explain it in bold with ':', or give it a "
                                     "row with explain = no in the Terms table"))
    return out


PAGE_RULES = (outcomes, release_order, release_breaking, reference, track_next, versions, writer_notes, count_claims,
              glossary, term_use)


def plan_rules(meta):
    return plan_tracks(meta)
