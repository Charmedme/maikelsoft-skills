"""The translation rules of pagecheck.py: a translation that is older than its source, and a missing translation.

pagecheck_voice.py calls translations() once for the whole set. A set with one language in `languages` of style.md
gets no finding, so a site with one language has no extra step. The source language is `source_language`. A
translated page has the path of its source under its language folder (en/taken/x.md) and `source_commit`: the
commit of the source page that it translates (DR-33). Lunaria, the translation tracker of Starlight, uses the same
idea: a source commit after the translation makes the translation outdated, unless the commit message has a
keyword for a small change ("typo"). A chosen language is complete: each source page has its translation, unless
the owner named a smaller scope at G-plan in the column `translate` of plan.md (run 3 translated 17 of 50 pages,
and the English site sent the reader to Dutch pages). Python standard library only.
"""
from __future__ import annotations

import posixpath
import re
import subprocess

import pagecheck_rules as rules

SMALL = ("typo", "lunaria-ignore", "no-translate")  # a commit with one of these words keeps a translation current
MISSING_SHOWN = 3  # the paths that a finding for a missing translation names
LINK = re.compile(r"\]\((?!https?:|mailto:|#)([^)\s#]+)")  # a link of a page to a page of the same site


def _left_out(meta, lang):
    """The source pages that the owner left out of the scope of lang at G-plan: the column translate of plan.md
    has no, or names other languages. Empty or yes is each language of style.md."""
    out = set()
    for r in meta.t("plan.md", "Pages"):
        words = [w for w in re.split(r"[ ,]+", (r.get("translate") or "").strip().lower()) if w]
        if words and not {"yes", "ja", lang} & set(words):
            out.add(rules.stem(r["path"]))
    return out


def _bad_scope(meta):
    """PC-TRANS-SCOPE: a value of the column translate that is not yes, ja, no, nee, or a language of style.md. A typo
    must not leave a page out of a language without a word."""
    ok = {"yes", "ja", "no", "nee", *meta.listv("languages")}
    return [("plan.md", r.get("_line", 1), "error", "PC-TRANS-SCOPE", f"translate '{r['translate']}' of {r['path']}: "
             "give yes, no, or language codes of style.md") for r in meta.t("plan.md", "Pages")
            if set(re.split(r"[ ,]+", (r.get("translate") or "").strip().lower())) - ok - {""}]


def _target(p, link):
    """The path of a link target in the language folder of the page (without .md), or None for a file that is no page."""
    if link.startswith("/"):
        route = link.strip("/").split("/")
        return "/".join(route[1:] if route and route[0] == p.lang else route) or "index"
    if not re.search(r"(\.mdx?|/)$", link):
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(p.rel), link))
    while path.startswith("../"):  # a link out of the language folder goes to the source page
        path = path[3:]
    return rules.stem(path)


def _changes(path, commit):
    """The subjects of the commits that changed the file after the commit, or None when git cannot tell."""
    try:
        res = subprocess.run(["git", "-C", str(path.parent), "log", "--format=%s", f"{commit}..HEAD", "--", path.name],
                             capture_output=True, text=True)
    except OSError:
        return None
    return res.stdout.splitlines() if res.returncode == 0 else None


def translations(pages, meta):
    """PC-TRANS-STALE: the source page changed after the commit in source_commit (a warning, an error in the release
    runs). PC-TRANS-SOURCE: a translated page has no source page, or git does not know its source_commit.
    PC-TRANS-MISSING (an error): a source page in the scope of a language has no translation. One finding for each
    language, when the language has pages, and in the release runs for each language of style.md.
    PC-TRANS-LINK (an error): a translated page links to a page that has no translation in its language."""
    source = meta.value("source_language")
    langs = [x for x in meta.listv("languages") if x != source]
    if not langs:
        return []
    have = {(p.lang, rules.stem(p.rel)): p for p in pages}
    out, stale = [], "error" if meta.run in ("pre", "release") else "warning"
    for p in pages:
        if not p.translated:
            continue
        for n, line in enumerate(p.lines, 1):
            for link in LINK.findall(line) if not p.code[n - 1] else ():
                t = next((x for x in (_target(p, link), (_target(p, link) or "") + "/index") if (source, x) in have), None)
                if t and (p.lang, t) not in have:
                    out.append(rules.finding(p, n, "error", "PC-TRANS-LINK", f"The link to '{link}' opens a page in "
                                             f"'{source}': translate that page, or link to a translated page"))
        src, commit = have.get((source, rules.stem(p.rel))), p.fm.get("source_commit", "").strip()
        if src is None:
            out.append(rules.finding(p, 1, "warning", "PC-TRANS-SOURCE", f"No source page in '{source}' for this "
                                     "translation: give it the path of its source page"))
            continue
        if not commit or meta.git_date is None:
            continue  # PC-FM asks for source_commit; outside git no commit can be compared
        changes = _changes(src.path, commit)
        if changes is None:
            out.append(rules.finding(p, 1, "warning", "PC-TRANS-SOURCE", f"git does not know source_commit {commit}"))
        elif [c for c in changes if not any(w in c.lower() for w in SMALL)]:
            out.append(rules.finding(p, 1, stale, "PC-TRANS-STALE", f"The source page changed after {commit} "
                                     f"({len(changes)} commits): translate the change, then set source_commit"))
    out += _bad_scope(meta)
    for lang in [x for x in langs if meta.run in ("pre", "release") or any(p.lang == x for p in pages)]:
        out_of_scope = _left_out(meta, lang)
        missing = [p for p in pages if not p.translated and rules.stem(p.rel).split("/")[-1] != "404"
                   and rules.stem(p.rel) not in out_of_scope and (lang, rules.stem(p.rel)) not in have]
        if missing:  # the site makes the 404 page of each language
            names = ", ".join(p.rel for p in missing[:MISSING_SHOWN]) + (" ..." if len(missing) > MISSING_SHOWN else "")
            out.append(rules.finding(missing[0], 1, "error", "PC-TRANS-MISSING", f"{len(missing)} pages have no "
                                     f"'{lang}' translation ({names}): translate each page of the source, unless the "
                                     "owner names a smaller scope at G-plan (column translate of plan.md)"))
    return out
