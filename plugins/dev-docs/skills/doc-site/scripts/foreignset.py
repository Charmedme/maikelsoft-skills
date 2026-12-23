"""foreignset: read a doc set that doc-manual did not make (a foreign set) in the terms of the contract.

pagecheck.py and build_site.py import this module. It maps the keys and the type values of a foreign front
matter to the keys of page-types.md, finds the start page under another name, reads the H1 as a title, and
finds a blockquote callout ("> **Let op**"). set-workflow.md, part "Foreign set", gives the rules. A mapping
in style.md (the Decisions keys fm_map and type_map, as "old=new, old=new") comes before the defaults here.
Python standard library only.
"""
from __future__ import annotations

import pathlib
import re

# Foreign front-matter keys -> the keys of page-types.md. A key that is not here stays as it is.
FM_KEYS = {
    "titel": "title", "naam": "title", "beschrijving": "description", "omschrijving": "description",
    "samenvatting": "description", "summary": "description", "eigenaar": "owner", "auteur": "owner",
    "author": "owner", "gecontroleerd": "last_validated", "gecontroleerd_op": "last_validated",
    "laatst_gecontroleerd": "last_validated", "reviewed": "last_validated", "last_reviewed": "last_validated",
    "doelgroep": "audience", "zoektermen": "search_terms", "trefwoorden": "search_terms", "keywords": "search_terms",
    "tags": "search_terms", "soort": "type", "kind": "type",
}
# Foreign type values (Dutch and English names of the Diataxis kinds and others) -> the types of page-types.md.
TYPE_VALUES = {
    "uitleg": "explanation", "concept": "explanation", "concepten": "explanation", "achtergrond": "explanation",
    "overview": "explanation", "overzicht": "explanation", "naslag": "reference", "referentie": "reference",
    "handleiding": "how-to", "howto": "how-to", "how-to-guide": "how-to", "guide": "how-to", "taak": "how-to",
    "task": "how-to", "les": "tutorial", "lesson": "tutorial", "proces": "process", "werkproces": "process",
    "begrippen": "glossary", "woordenlijst": "glossary", "problemen": "troubleshooting", "probleem": "troubleshooting",
    "problem": "troubleshooting", "vragen": "faq", "veelgestelde-vragen": "faq", "nieuw": "whats-new",
    "wijzigingen": "changelog", "verantwoording": "about", "over": "about", "start": "start", "home": "start",
    "landing": "start", "startpagina": "start",
}
# The names of a start page, in order. A file "00-start.md" or "README.md" is the start page of a foreign set.
START_NAMES = ("index.md", "index.mdx", "00-start.md", "start.md", "00-index.md", "home.md", "README.md", "readme.md")
# The bold first word of a blockquote callout -> the callout kind of the site (site_markdown.py).
CALLOUTS = {
    "let op": "caution", "waarschuwing": "caution", "belangrijk": "caution", "pas op": "danger", "gevaar": "danger",
    "tip": "tip", "in het kort": "note", "opmerking": "note", "notitie": "note", "goed om te weten": "note",
    "note": "note", "warning": "caution", "caution": "caution", "important": "caution", "danger": "danger",
    "in short": "note",
}
CALLOUT_HEAD = re.compile(r"^\s*>\s*\*\*([^*]+?)[.:]?\*\*[.:]?\s*(.*)$")
ALERT_HEAD = re.compile(r"^\s*>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", re.I)
ALERTS = {"note": "note", "tip": "tip", "important": "caution", "warning": "caution", "caution": "danger"}
H1 = re.compile(r"^#\s+(.+?)\s*#*\s*$")


def pairs(value):
    """Read 'old=new, old=new' (a Decisions value of style.md) as a dict with lower-case keys."""
    return {a.strip().lower(): b.strip() for a, b in (x.split("=", 1) for x in value.split(",") if "=" in x)}


def map_front_matter(fm, lines, key_map="", type_map="", types=()):
    """Return (fm, lines, renamed, type note). fm and lines get the contract keys; renamed lists (old, new).
    The type note is (raw, mapped): mapped is "" when no map gives a type of the list types."""
    keys = {**FM_KEYS, **pairs(key_map)}
    out, at, renamed = dict(fm), dict(lines), []
    for old, value in fm.items():
        new = keys.get(old.lower())
        if new and new != old and not fm.get(new):
            out[new], at[new] = value, lines.get(old, 1)
            renamed.append((old, new))
    raw = out.get("type", "")
    if not raw or raw in types:
        return out, at, renamed, (raw, raw)
    values = {**TYPE_VALUES, **pairs(type_map)}
    mapped = values.get(raw.strip().lower(), "")
    return out, at, renamed, (raw, mapped if mapped in types else "")


def h1_title(lines, start=0):
    """Return (line number, text) of the first H1 after the front matter and outside a code block, or (0, '')."""
    fence = ""
    for i in range(start, len(lines)):
        s = lines[i].strip()
        if s.startswith(("```", "~~~")):
            fence = "" if fence and s.startswith(fence) else (fence or s[:3])
            continue
        if not fence and (m := H1.match(lines[i])):
            return i + 1, re.sub(r"\s*\{#[^}]*\}$", "", m.group(1)).strip()
    return 0, ""


def find_start(folder, given=None):
    """Return (path, note) of the start page of a folder of pages. note is "" for index.md, else a warning text."""
    folder = pathlib.Path(folder)
    if given:
        path = pathlib.Path(given)
        path = path if path.is_absolute() or path.is_file() else folder / path
        return (path, "") if path.is_file() else (None, f"the start page {given} does not exist")
    for name in START_NAMES:
        if (folder / name).is_file():
            note = "" if name.startswith("index.") else f"no index.md: {name} is the start page (give --start to choose)"
            return folder / name, note
    return None, ""


def callout(line):
    """Return (kind, title, rest) when the line opens a blockquote callout, else None. A '> **Let op**' line and a
    GitHub alert '> [!NOTE]' open a callout. A bold text that is no callout word is a quote with a bold start."""
    if m := ALERT_HEAD.match(line):
        word = m.group(1).lower()
        return ALERTS[word], "", ""
    if (m := CALLOUT_HEAD.match(line)) and m.group(1).strip().lower() in CALLOUTS:
        return CALLOUTS[m.group(1).strip().lower()], m.group(1).strip(), m.group(2).strip()
    return None
