"""The state rules of pagecheck.py: blocking states, promises, undo routes, meta leads, and cause blocks.

pagecheck_voice.py imports this module. The rules come from run 3 of the optimization loop of 2026-12-23. In
three runs the user test failed on "my trial ended, what now?": the plan gave the subscription an OPEN-n row and
no page, and the about page promised a contact address "later". Review C found the same headings under
"Oorzaak" and under "Oplossing" of a problem page. The sources are in
docs/work/dev-docs/manual-and-sites/research-run3.md. A finding is a tuple (file, line, severity, rule, message),
as in pagecheck_rules.py. Python standard library only.
"""
from __future__ import annotations

import re

import pagecheck_rules as rules

# A feature where the work of the reader stops: an open question of the owner cannot remove its page, because
# the reader who meets the state needs a route (task test P7 of runs 1, 2 and the demo of run 2).
BLOCKING = re.compile(r"abonnement|proefperiode|subscription|trial|betal|payment|billing|factuur|invoice|verlopen|"
                      r"expired|opgezegd|cancel+ed|geblokkeerd|blocked|suspended|opgeschort|niet actief|inactive|"
                      r"\bplan\b|licen[ct]ie|license|account (?:dicht|gesloten|closed)|geen toegang|no access", re.I)
# A promise of later content on a reader page: the reader sees a gap with a date that nobody keeps (review B, run 2:
# "komt later" is worse than nothing). Write the route that exists now, or leave the sentence out.
PROMISE = re.compile(r"\b(komt later|volgt later|volgt nog|later beschikbaar|wordt later (?:toegevoegd|aangevuld)|"
                     r"schermbeeld volgt|afbeelding volgt|komt binnenkort|coming later|will follow|to follow|"
                     r"available later|will be added|added later|screenshot follows)\b", re.I)
# A first sentence about the page, not about the task (public style guides: start with what the reader can do).
META_LEAD = re.compile(r"^(deze pagina|op deze pagina|in deze pagina|dit artikel|in dit artikel|deze handleiding|in deze les|"
                       r"hier lees je|hier leest u|this page|on this page|this article|in this article|this guide|"
                       r"in this lesson|here you (?:can )?read)\b", re.I)
UNDO_HEADINGS = {"Terugdraaien", "Ongedaan maken", "Roll back", "Undo", "Change or cancel", "Wijzigen of annuleren"}
UNDO_LINE = re.compile(r"^(per ongeluk|ongedaan maken|terugdraaien|spijt|did (?:it|this) by mistake|undo|"
                       r"to undo|made a mistake|changed your mind)\b", re.I)
STILL = {"Lukt het nog niet?", "If you still have a problem", "Still stuck?"}
TITLE_MAX = 65  # R3-19: a longer title is cut in the search results and in the tab (Google, Microsoft Learn)
# R3-26: the small words of a language. A line of a translated page with more small words of another language is
# text of the source that the translation missed. The sets have no word in common.
SMALL_WORDS = {"nl": set("de het een en van je niet op met voor dat die naar bij als ook maar dan wat wordt kies".split()),
               "en": set("the a an and of you not on with for that to at if also but then what select your".split())}
FOREIGN_MIN = 8  # words: a shorter line (a label, a name) is no evidence
CHECK = {"Controleren", "Verify"}
OLD_FORM = {"Oorzaak", "Oplossing", "Cause", "Fix"}


def _plain(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"^\s*(\d+[.)]|[-*>])\s+|[*_]", "", text).strip()


def _child(p):
    return p.fm.get("reader", "").strip().lower() == "child"


def promises(p, meta):
    """PC-PROMISE: no promise of later content ("komt later", "Schermbeeld volgt") on a reader page."""
    return [rules.finding(p, n, "error", "PC-PROMISE", f"'{m.group()}' promises content that is not there: give the "
                          "route that works now (doc-contract.md, 'Contact data'), or leave the sentence out")
            for n, t in p.prose if not t.lstrip().startswith(("import ", "#")) and (m := PROMISE.search(_plain(t)))]


def meta_lead(p, meta):
    """PC-META: the first sentence says what the reader can do, not what the page does."""
    first = next(((n, _plain(t)) for n, t in p.prose if _plain(t) and not t.lstrip().startswith(("#", "import ", ":::", "|", "<"))), None)
    if first and META_LEAD.match(first[1]):
        return [rules.finding(p, first[0], "warning", "PC-META", "The first sentence talks about the page: start with the "
                              "task or the answer of the reader")]
    return []


def undo_route(p, meta):
    """PC-UNDO: a how-to page tells how to undo or change the result, or says in front matter 'undo: none'."""
    if p.type != "how-to" or _child(p) or meta.profile != "end-user" or p.fm.get("undo", "").strip():
        return []
    if any(t in UNDO_HEADINGS for _, t in p.h2 + p.h3) or any(UNDO_LINE.match(_plain(t)) for _, t in p.prose):
        return []
    return [rules.finding(p, p.h1_line, "warning", "PC-UNDO", "Say how the reader undoes or changes the result (a line "
                          "'Per ongeluk? ...' or '## Terugdraaien'), or write 'undo: none' in the front matter")]


def cause_blocks(p, meta):
    """PC-CAUSE: a problem page in the cause-block form gives each cause its own H2 with its fix under it. In the old
    form, the same H3 under the cause and under the fix is a double table of contents: use cause blocks."""
    if p.type != "troubleshooting":
        return []
    heads = [t for _, t in p.h2]
    if OLD_FORM & set(heads):
        h3 = [t for _, t in p.h3]
        if len(h3) != len(set(h3)):
            return [rules.finding(p, p.h1_line, "warning", "PC-CAUSE", "The same heading is under the cause and under the "
                                  "fix: give each cause one H2 with its fix under it (manual-pages.md, 'Problem pages')")]
        return []
    blocks = [(n, t) for n, t in p.h2 if t not in STILL | CHECK]
    out = [] if blocks or _child(p) else [rules.finding(p, p.h1_line, "error", "PC-CAUSE", "A problem page needs one H2 "
                                                         "for each cause, or the headings 'Oorzaak' and 'Oplossing'")]
    stops = sorted(n for n, _ in p.h2) + [len(p.lines) + 1]
    for n, t in blocks:  # a warning: a part of a page about a state ("Wat nog werkt") has text, not steps
        end = next(s for s in stops if s > n)
        if not any(rules.NUMBERED.match(x) or x.lstrip().startswith(("- ", "* ")) or "](" in x for m, x in p.prose if n < m < end):
            out.append(rules.finding(p, n, "warning", "PC-CAUSE", f"'{t}' has no steps and no link: give the fix under the cause"))
    return out


ITEM_WORDS = re.compile(r"\b(items?|kaart(en)?|cards?|tickets?|issues?|taak|taken|tasks?|stor(y|ies)|bugs?|status|kolom|"
                        r"column|branch|pull request|sprint|release|project|backlog)\b", re.I)
ITEM_STATES = re.compile(r"\b(blocked|geblokkeerd|plan|inactive|niet actief|cancel+ed|opgezegd|suspended|opgeschort)\b", re.I)


def _blocks(r, labels):
    """True when the row is a state that stops the work of the reader. 'Blocked' on an item, a card, or a column is a
    state of the work, not of the reader (feedback B-14: a board column 'Geblokkeerd'); a word that is a label of the
    product is a word of the screen. The column 'blocks' with 'no' or 'nee' is the answer of the writer."""
    text = f"{r.get('feature', '')} {r.get('source', '')}"
    if r.get("blocks", "").strip().lower() in ("no", "nee") or not BLOCKING.search(text):
        return False
    rest = ITEM_STATES.sub(" ", text) if ITEM_WORDS.search(text) else text
    rest = " ".join(w for w in rest.split() if w.lower().strip("*`'\"") not in labels)
    return bool(BLOCKING.search(rest))


def cover(meta):
    """PC-COVER-BLOCK: a feature where the work of the reader stops has a page, also with an open question."""
    f = meta.file("task-test.md")
    paths = {rules.stem(r["path"]) for r in meta.t("plan.md", "Pages")}
    labels = {r.get(k, "").strip().lower() for r in meta.t("labels.md", "Labels") for k in ("label_nl", "label_en")} - {""}
    return [rules.finding(f, r["_line"], "error", "PC-COVER-BLOCK", f"'{r['feature']}' stops the work of the reader: give "
                          "it a short page (what the reader sees, what still works, what to do, the help route), "
                          "also while its OPEN-n question is open")
            for r in meta.t("task-test.md", "Coverage")
            if _blocks(r, labels)
            and rules.stem(r.get("page", "").split("#")[0]) not in paths]  # a section of a page (page.md#anchor) is a page too


def title_length(p, meta):
    """PC-TITLE-LEN: the title has 65 characters or fewer."""
    title = p.fm.get("title", "").strip().strip('"')
    return [rules.finding(p, 1, "warning", "PC-TITLE-LEN", f"The title has {len(title)} characters, more than {TITLE_MAX}: "
                          "search results and tabs cut it")] if len(title) > TITLE_MAX else []


def foreign_text(p, meta):
    """PC-TRANS-FOREIGN: a line of a translated page in the language of its source (review A of run 2)."""
    if not p.translated or p.lang not in SMALL_WORDS:
        return []
    out = []
    for n, t in p.prose:
        words = [w.lower() for w in rules.WORD.findall(_plain(t))]
        if len(words) < FOREIGN_MIN or t.lstrip().startswith(("import ", "<", "|")):
            continue
        own = sum(w in SMALL_WORDS[p.lang] for w in words)
        other = max(((sum(w in s for w in words), code) for code, s in SMALL_WORDS.items() if code != p.lang))
        if other[0] > own and other[0] >= 2:
            out.append(rules.finding(p, n, "warning", "PC-TRANS-FOREIGN", f"This line reads as '{other[1]}', not as "
                                     f"'{p.lang}': translate it, or mark a quote with lang"))
    return out


PAGE_RULES = (promises, meta_lead, undo_route, cause_blocks, title_length, foreign_text)
DESC_SAME_END = 3  # words: the same end of the description on more than REPEAT pages is a template ("Zo zie je ...")
DESC_MAX_PAGES = 3


def set_rules(pages, meta):
    """PC-DESC-SAME: the last sentences of the descriptions of more than 3 pages do not start with the same 3 words (review A, run 3:
    54 of 69 descriptions ended with "Zo zie je ..."). Each description says what is special about its page."""
    ends, out = {}, []
    for p in pages:
        words = [w.lower() for w in rules.WORD.findall(p.fm.get("description", ""))]
        if len(words) > 2 * DESC_SAME_END:
            sentences = [s for s in re.split(r"(?<=[.!?])\s+", p.fm.get("description", "")) if s.strip()]
            last = [w.lower() for w in rules.WORD.findall(sentences[-1])][:DESC_SAME_END] if sentences else []
            if len(sentences) > 1 and last:  # a closing sentence of a template ("Zo zie je wie wat doet.")
                ends.setdefault((p.lang, ("sentence", " ".join(last))), []).append(p)
    for (lang, (where, text)), hits in sorted(ends.items(), key=lambda x: x[0][1]):
        if len(hits) > DESC_MAX_PAGES:
            out.append(rules.finding(hits[0], 1, "warning", "PC-DESC-SAME", f"{len(hits)} descriptions ({lang}) have a "
                                     f"{'start' if where == 'start' else 'last sentence'} with '{text} ...': say what is "
                                     "special about each page"))
    return out
