"""The voice rules of pagecheck.py: the step of a child, repeated sentences, the end of a page, and image text.

pagecheck_readers.py imports this module. The rules come from run 1 of the optimization loop of 2026-12-22: the
owner liked the texts of demo 3 more than those of demo 4. A demo 4 step for a child held a condition, a hint,
and two actions; a filler sentence stood on 24 pages; the same help sentence and the same image came back. The
sources are in docs/work/dev-docs/manual-and-sites/research-run1.md. A finding is a tuple (file, line, severity,
rule, message), as in pagecheck_rules.py. Python standard library only.
"""
from __future__ import annotations

import re
from collections import defaultdict

import pagecheck_rules as rules

try:  # the translation rules; a copy of pagecheck without them still runs
    import pagecheck_i18n as i18n
except ImportError:  # pragma: no cover
    i18n = None
try:  # the state rules of run 3 (PC-PROMISE, PC-UNDO, PC-CAUSE, PC-COVER-BLOCK)
    import pagecheck_states as states
except ImportError:  # pragma: no cover
    states = None
try:  # the content rules of 2.4.0 (PC-OUTCOMES, PC-CL-ORDER, PC-PLAN-TRACK, PC-GLOSS-ORDER, ...)
    import pagecheck_content as page_content
except ImportError:  # pragma: no cover
    page_content = None

CHILD_STEP_WORDS = 12  # a reader of group 8 reads 12 words in a sentence; a longer step loses the child
REPEAT_MIN_WORDS = 5  # a shorter sentence ("Lukt het niet?") may repeat: it is a fixed line of the template
REPEAT_MAX_PAGES = 3  # the same sentence on more pages is filler (demo 4: "Dit geldt voor: ..." on 24 pages)
HELP_MAX_PAGES = 2  # the same sentence that a child says to the parent, on more pages, reads as a template
STILL_MAX_ITEMS = 4  # the list after "Lukt het nog niet?": more items make the reader search again
STILL = {"Lukt het nog niet?", "If you still have a problem", "Still stuck?"}
# Google and Microsoft: one action in each step; Microsoft lets an adult step combine two short actions on one
# screen. A child gets one action (review A, run 1: "Zet het vinkje ... en kies Account maken").
TWO_ACTIONS = re.compile(r"\b(en|and)\s+(kies|tik|typ|druk|zet|select|tap|type|press)\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+")
STEP_HINT = re.compile(r"^(dat is|dit is|zie je|ga dan|that is|this is|do you see|then go)\b", re.I)
HELP_LINE = re.compile(r"^(lukt het niet\?|still stuck\?|does it not work\?|if you still have a problem)", re.I)
HELP_QUOTE = re.compile(r"[\"“„]([^\"“”„]{4,})[\"”]")
IMAGE_LINE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)")
ALT_MARK = re.compile(r"^(ontwerp|screenshot|schermafbeelding|afbeelding|plaatje|image|picture|design)( van| of)?\b", re.I)


def _words(text):
    return rules.WORD.findall(text)


def _plain(line):
    """The words that a reader sees in a line: no image, no link target, no markup, no list number."""
    line = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", " ", line)
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
    line = re.sub(r"^\s*(\d+[.)]|[-*])\s+", "", line)
    return re.sub(r"[*_]", "", line).strip()


def _is_child(p):
    return p.fm.get("reader", "").strip().lower() == "child"


def child_step(p, meta):
    """PC-CHILD-STEP: a step for a child is one short sentence with one action. A condition, a hint, or a second
    action goes into its own step, or onto a line under the steps (NN/g: children skip long instructions)."""
    if not _is_child(p):
        return []
    out, nums = [], [n for n, t in p.prose if rules.NUMBERED.match(t)]
    ends = nums[1:] + [len(p.lines) + 1]
    for start, end in zip(nums, ends):
        stop = min([n for n, _ in p.h2 + p.h3 if n > start] + [end])
        text = [_plain(t) for n, t in p.prose if start <= n < stop and (n == start or t[:1].isspace())
                and not IMAGE_LINE.search(t) and not t.lstrip().startswith((":::", "#", "|"))]  # the step: its indented lines
        parts = [s for t in text for s in SENTENCE.split(t) if _words(s)]
        if len(parts) > 1:
            out.append(rules.finding(p, start, "error", "PC-CHILD-STEP", f"The step has {len(parts)} sentences: "
                                     "give one action in one sentence, and put a condition or a hint in its own step"))
        elif parts and (parts[0].endswith("?") or STEP_HINT.match(parts[0])):
            out.append(rules.finding(p, start, "error", "PC-CHILD-STEP", "The step is a question or a hint: "
                                     "give the action, and put the condition in its own step"))
        elif parts and TWO_ACTIONS.search(parts[0]):
            out.append(rules.finding(p, start, "error", "PC-CHILD-STEP", "The step has two actions ('en kies'): give each "
                                     "action its own step"))
        if parts and len(_words(" ".join(parts))) > CHILD_STEP_WORDS:
            out.append(rules.finding(p, start, "error", "PC-CHILD-STEP",
                                     f"The step has {len(_words(' '.join(parts)))} words, {CHILD_STEP_WORDS} at most"))
    return out


def child_end(p, meta):
    """PC-CHILD-END: a task page for a child ends with the help line and the sentence that the child can say."""
    if not _is_child(p) or p.type not in ("how-to", "tutorial"):
        return []
    tail = [_plain(t) for n, t in p.prose if _plain(t)][-3:]
    if any(HELP_LINE.match(t) and HELP_QUOTE.search(t) for t in tail):
        return []
    return [rules.finding(p, len(p.lines), "warning", "PC-CHILD-END", "End with the help line and the sentence that "
                          "the child says, in quotes: Lukt het niet? Vraag je ouder: \"...\"")]


def images(p, meta):
    """PC-ALT: the alt text says what the image shows, not that it is a design or a screenshot (the caption says
    that). PC-IMG-SAME: a page shows each image once; one image under two steps adds nothing new."""
    out, seen = [], {}
    for n, t in p.prose:
        for alt, src in IMAGE_LINE.findall(t):
            if ALT_MARK.match(alt.strip()):
                out.append(rules.finding(p, n, "warning", "PC-ALT", f"The alt text starts with '{alt.split()[0]}': "
                                         "say what the image shows, the caption says that it is a design"))
            if src in seen:
                out.append(rules.finding(p, n, "warning", "PC-IMG-SAME",
                                         f"'{src}' is also on line {seen[src]}: give each step its own image or none"))
            seen.setdefault(src, n)
    return out


def still_stuck(p, meta):
    """PC-STILL: the list after "Lukt het nog niet?" has 4 items or fewer (a long list makes the reader search)."""
    start = next((n for n, t in p.h2 if t in STILL), None)
    if start is None:
        return []
    stop = min([n for n, _ in p.h2 if n > start] + [len(p.lines) + 1])
    items = [n for n, t in p.prose if start < n < stop and re.match(r"^\s*([-*]|\d+[.)])\s", t)]
    if len(items) <= STILL_MAX_ITEMS:
        return []
    return [rules.finding(p, start, "warning", "PC-STILL", f"{len(items)} items: give {STILL_MAX_ITEMS} at most, "
                          "the most likely first, and put the rest on a problem page of its own")]


ORDER_TYPES = {"reference": "error", "explanation": "warning", "process": "warning"}  # overview before detail
ORDER_MAX_WORDS = 3  # a heading or a first cell of this length or shorter names one part (a role, a status)
SMALL_WORDS = set("de het een en of in op aan van te met voor als dan ja nee niet the a an and or in on of to with for if "
                  "then yes no not".split())  # a part named 'of' (a decision word) is also a small word of each sentence
DEFINED = re.compile(r"^\s*(?:[-*]\s+)?\*\*([^*]{2,40})\*\*\s*[:–-]")  # "**Ouder**: ..." explains the part Ouder


def _sections(p):
    """The H2 sections of a page: (heading line, end line), in order. The lead before the first H2 is the overview."""
    starts = [n for n, _ in p.h2]
    return list(zip(starts, starts[1:] + [len(p.lines) + 1]))


def _explains(p, start, end, most=ORDER_MAX_WORDS):
    """The parts that a section explains: a short H2 or H3 heading, a bold term with a colon, the first cell of a table.
    With most=0, a first cell of any length counts (a table that repeats for each process names the part there too)."""
    most = most or 99
    names = {t for n, t in p.h2 + p.h3 if start <= n < end and 0 < len(_words(t)) <= most}
    rows = [t for n, t in p.prose if start < n < end and t.lstrip().startswith("|")]
    for t in p.prose:
        if start < t[0] < end and (m := DEFINED.match(t[1])):
            names.add(m.group(1).strip())
    for row in rows[2:] if len(rows) > 2 and set(rows[1].replace("|", "").strip()) <= set("-: ") else []:
        cell = _plain(row.strip().strip("|").split("|")[0])
        if 0 < len(_words(cell)) <= most and not cell[:1].isdigit():
            names.add(cell)
    return names


def order(p, meta):
    """PC-ORDER: overview before detail. A section or a table uses no part that only a later section explains. So a
    reference page explains each role with its goal first, and then the matrix of roles per process (owner, run 1)."""
    if p.type not in ORDER_TYPES:
        return []
    out, sections = [], _sections(p)
    for i, (start, end) in enumerate(sections):
        before = {x.lower() for s, e in sections[:i + 1] for x in _explains(p, s, e, 0)}  # also a longer first cell
        later = {name: s for s, e in sections[i + 1:] for name in _explains(p, s, e) - _explains(p, start, end)
                 if name.lower() not in SMALL_WORDS and not any(x.startswith(name.lower()) for x in before)}
        for n, t in p.prose:
            if not start < n < end or t.lstrip().startswith("#"):
                continue
            text = _plain(t)
            for name, where in later.items():
                if re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text):
                    out.append(rules.finding(p, n, ORDER_TYPES[p.type], "PC-ORDER", f"'{name}' is explained only on line "
                                             f"{where}, after this use: explain each part first, then what combines them"))
                    later = {k: v for k, v in later.items() if k != name}  # one finding for each part and section
    return out


AI_LINE = re.compile(r"\b(gemaakt|gegenereerd|getekend) (met|door) (ai|een ai|kunstmatige intelligentie)\b|"
                     r"\b(made|generated|drawn) (with|by) (ai|an ai)\b|\bai-generated\b", re.I)
LEGEND = re.compile(r"\s=\s|\bstaat voor\b|\bbetekent\b|\bstands for\b|\bmeans\b", re.I)
CAPTIONED = re.compile(r"!\[[^\]]*\]\(\s*<?[^)\s>]+>?\s+[\"']([^\"']*)[\"']\s*\)|(?:title|caption)=[\"']([^\"']*)")
HISTORY = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b(versie|version|release) \d+(\.\d+)*\b|\b(sinds|vanaf|since|as of) "
                     r"(\d{1,2} \w+ )?\d{4}\b|\bontwerp van \d|\b(in|per) (januari|februari|maart|april|mei|juni|juli|"
                     r"augustus|september|oktober|november|december) \d{4}\b", re.I)
HISTORY_TYPES = {"whats-new", "about", "changelog"}  # the pages whose job is the history
SOURCE_LINE = re.compile(r"^(bron|bronnen|source|sources|gelezen op|read on)\b", re.I)  # a source has its date
VAGUE = {"wat is dit?", "wat is dit", "overzicht", "inleiding", "introductie", "algemeen", "info", "informatie", "over",
         "meer", "diversen", "overig", "what is this?", "overview", "introduction", "general", "about", "misc", "more"}


def captions(p, meta):
    """PC-CAPTION: the signs of an illustration go into the alt text, not the visible caption, and no line says that
    an image was made with AI (owner, run 1: a legend and an AI line under each image are noise for the reader)."""
    out = []
    for n, t in p.prose:
        for src in re.findall(r"!\[[^\]]*\]\(\s*<?([^)\s>]+\.svg)>?\s+[\"'](Voorbeeld|Example|Ontwerp|Design)", t):
            out.append(rules.finding(p, n, "warning", "PC-CAPTION", f"'{src}' is a diagram: the caption 'Voorbeeld' is "
                                     "for a design screen; give the diagram a title, or no caption"))
        for a, b in CAPTIONED.findall(t):
            if LEGEND.search(a or b):
                out.append(rules.finding(p, n, "warning", "PC-CAPTION", f"The caption '{(a or b)[:40]}' explains signs: "
                                         "put the signs in the alt text, and give the caption one short line"))
        if AI_LINE.search(_plain(t)):
            out.append(rules.finding(p, n, "error", "PC-CAPTION", "Remove the line that the image is made with AI: "
                                     "the reader does not need it"))
    return out


def history(p, meta):
    """PC-HISTORY: reader text gives what the reader needs now, not a design date or the history of a version."""
    if p.audience != "end-user" or p.type in HISTORY_TYPES:
        return []
    return [rules.finding(p, n, "warning", "PC-HISTORY", f"'{m.group()}' is a date or a version: say only what the "
                          "reader needs, for example 'an item marked (gepland) does not exist yet'")
            for n, t in p.prose if not t.lstrip().startswith(("#", "!", "<", "import ")) and not SOURCE_LINE.match(_plain(t))
            and (m := HISTORY.search(_plain(t))) and not (page_content and page_content.since_ok(meta, _plain(t)))]


def vague_titles(p, meta):
    """PC-TITLE-VAGUE: a title or a heading says the topic in the words of the reader ("Voor wie is deze handleiding?"),
    not a word that fits every page ("Wat is dit?", "Overzicht")."""
    heads = [(1, p.title)] + p.h2 + p.h3
    return [rules.finding(p, n, "warning", "PC-TITLE-VAGUE", f"'{t}' does not name the topic: give a friendly, specific "
                          "title, for example 'Voor wie is deze handleiding?'") for n, t in heads if t.strip().lower() in VAGUE]


def start_topics(p, meta):
    """PC-START-TOPIC: after "Waar begin je?", the start page has one H2 for each main topic, with a summary of 2 or 3
    sentences and a "read on" link (owner, run 1)."""
    if p.type != "start" or p.audience != "end-user":
        return []
    first = next((i for i, (_, t) in enumerate(p.h2) if START.match(t)), None)
    if first is None:
        return []
    topics = [(n, t) for n, t in p.h2[first + 1:] if not HELP.match(t)]
    if not topics:
        return [rules.finding(p, p.h2[first][0], "warning", "PC-START-TOPIC", "Give one heading for each main topic "
                              "after this part, with 2 or 3 sentences and a link 'Lees verder over <topic>'")]
    out, ends = [], [n for n, _ in p.h2] + [len(p.lines) + 1]
    if len(topics) > START_MAX_TOPICS:
        out.append(rules.finding(p, topics[START_MAX_TOPICS][0], "warning", "PC-START-TOPIC", f"{len(topics)} topics: give "
                                 f"{START_MAX_TOPICS} at most; a topic of an audience card or of the menu needs no heading"))
    for n, t in topics:
        stop = min(e for e in ends if e > n)
        text = [x for m, x in p.prose if n < m < stop and _plain(x) and not x.lstrip().startswith(("#", "!", "<"))]
        count = len([s for x in text for s in SENTENCE.split(_plain(x)) if len(_words(s)) > 2])
        if not 2 <= count <= 4 or not any(rules.LINK.search(x) for x in text):
            out.append(rules.finding(p, n, "warning", "PC-START-TOPIC", f"'{t}' has {count} sentences: give a summary "
                                     "of 2 or 3 sentences and a 'Lees verder' link to the topic"))
    return out


START_MAX_TOPICS = 6  # 7 topics and the list of all topics: 4351 px at 390 px, demo 3b 2390 px (review C, run 1)
START = re.compile(r"^(wat wil je doen|wat wilt u doen|what do you want to do|waar begin je|waar begint u|where do you start)",
                   re.I)
HELP = re.compile(r"^(hulp|help|contact|lukt (iets|het) niet|meer hulp|need help|get help)\b", re.I)
CURLY = re.compile(r"\{[a-z_]+\}")  # an i18n placeholder such as {name}: the reader sees a filled value


def placeholders(p, meta):
    """PC-CURLY: no {name} placeholder of a UI label in the text: give the label with an example value ("Sam goedkeuren")."""
    return [rules.finding(p, n, "error", "PC-CURLY", f"'{m.group()}' is a placeholder: write the label with an example "
                          "value, as the reader sees it") for n, t in p.prose
            if not t.lstrip().startswith(("import ", "<")) and (m := CURLY.search(_plain(t)))]


def _step_blocks(p):
    """Each numbered step: (line of the step, its raw lines up to the next step or heading)."""
    nums = [n for n, t in p.prose if rules.NUMBERED.match(t)]
    out = []
    for start, end in zip(nums, nums[1:] + [len(p.lines) + 1]):
        stop = min([n for n, _ in p.h2 + p.h3 if n > start] + [end])
        out.append((start, [t for n, t in p.prose if start <= n < stop and (n == start or t[:1].isspace())]))
    return out


BOLD = re.compile(r"\*\*([^*]{2,40})\*\*")


def shot_label(p, meta):
    """PC-SHOT-LABEL: the screen under a step shows the button or field that the step names, and the alt text says so.
    Review A of run 1: "Kies Klaar melden" had a screen with other buttons, and its alt text claimed the button."""
    out = []
    for start, block in _step_blocks(p):
        labels = [b.split(">")[-1].strip() for b in BOLD.findall(block[0])]
        alts = [alt for t in block for alt, _ in IMAGE_LINE.findall(t)]
        named = lambda lab, alt: re.search(r"(?<!\w)" + re.escape(lab.lower()) + r"(?!\w)", alt.lower())  # the whole label
        if labels and alts and not any(named(lab, alt) for lab in labels for alt in alts):
            out.append(rules.finding(p, start, "warning", "PC-SHOT-LABEL", f"The screen of the step does not name "
                                     f"'{labels[0]}': use a screen that shows it and say it in the alt text"))
    return out


GLOSSARY_LINK = re.compile(r"\]\(\s*<?([^)#\s>]*(?:begrippen|woordenlijst|glossary)(?:\.mdx?|/)?)\s*>?\)", re.I)


def term_links(p, meta):
    """PC-TERM-LINK: a link to the glossary goes to the term (begrippen.md#nakijken), not to the top of the list."""
    if p.type == "glossary":
        return []
    menu = lambda t: len(_words(re.sub(r"\[[^\]]*\]\([^)]*\)", " ", _plain_keep_links(t)))) <= 3  # a list of links, a 'Lees verder' line
    return [rules.finding(p, n, "warning", "PC-TERM-LINK", f"'{m.group(1)}' has no anchor: link to the term, for "
                          "example begrippen.md#nakijken") for n, t in p.prose if not menu(t) for m in GLOSSARY_LINK.finditer(t)]


def _plain_keep_links(line):
    return re.sub(r"^\s*(\d+[.)]|[-*])\s+|[*_]", "", line)


NEGATION = re.compile(r"\b(niet|geen|nooit|not|no|never)\b|n't\b", re.I)
# A symptom question ("Komt je beloning niet?") is clear for a child. A negated must ("Moet je ouder je klus niet
# nakijken?") or two negations make the child think twice: only these fire (demo 3 had 4 hits, 1 of this kind).
MUST_NOT = re.compile(r"^(moet|hoeft|mag|hoef|must|need|do you have to)\b", re.I)


def child_positive(p, meta):
    """PC-CHILD-NEG: a question to a child has no negated must and one negation at most. "Moet je ouder je klus niet
    nakijken?" made a child think twice (review B, run 1); "Kijkt je ouder je klus na?" is clear."""
    if not _is_child(p):
        return []
    return [rules.finding(p, n, "warning", "PC-CHILD-NEG", f"'{s.strip()[:50]}' asks with a negation: ask it "
                          "positive, or say what happens") for n, t in p.prose if not t.lstrip().startswith(("#", "!", "<", "|"))
            for s in SENTENCE.split(_plain(t)) if s.strip().endswith("?") and NEGATION.search(s)
            and (MUST_NOT.match(s.strip()) or len(NEGATION.findall(s)) > 1)]


def lead_repeat(p, meta):
    """PC-LEAD-DUP: the first sentence of the body adds to the description; it does not say it again (review A, run 2).
    The site shows the description as the lead under the title, so the same sentence then stands twice."""
    desc = " ".join(w.lower() for w in _words(p.fm.get("description", "")))
    first = next((_plain(t) for n, t in p.prose if _plain(t) and not t.lstrip().startswith(("#", ":::", "!", "<", "|",
                                                                                              "import ", "**"))), "")
    words = " ".join(w.lower() for w in _words(SENTENCE.split(first)[0])) if first else ""
    if desc and words and len(words.split()) >= 5 and (words in desc or desc in words):
        return [rules.finding(p, 1, "warning", "PC-LEAD-DUP", "The first sentence repeats the description: start with "
                              "the next fact, the description is already the lead of the page")]
    return []


PAGE_RULES = (lead_repeat, child_step, child_end, images, still_stuck, order, captions, history, vague_titles, start_topics,
              placeholders, shot_label, term_links, child_positive) + (states.PAGE_RULES if states else ()) + (
    page_content.PAGE_RULES if page_content else ())


def plan_rules(meta):
    """The plan rules of the state module (PC-COVER-BLOCK) and of the content module (PC-PLAN-TRACK)."""
    return (states.cover(meta) if states else []) + (page_content.plan_rules(meta) if page_content else [])


TEMPLATE_TYPES = {"reference", "process", "explanation"}  # a how-to or a child page has no fixed lines (filler of demo 4)


def repeats(pages, meta):
    """PC-REPEAT: the same sentence of 5 words or more on more than 3 pages is filler: say it once, on the page
    where it helps (for example "Dit geldt voor: ..." on the about page). PC-HELP-SAME: the sentence that a child
    says to the parent fits the task of the page, so it is not the same on more than 2 pages."""
    where, helps = defaultdict(list), defaultdict(list)
    for p in pages:
        done, box = set(), False
        still = [n for n, t in p.h2 if t in STILL]  # the help route under "Lukt het nog niet?" is a fixed line
        stops = sorted(n for n, _ in p.h2)
        place, count = None, 0
        for n, t in p.prose:
            head = next((h for s, h in reversed(p.h2) if s < n), "")
            if head != place:
                place, count = head, 0
            if still and n > still[0] and not any(still[0] < s < n for s in stops):
                continue
            if t.lstrip().startswith(":::"):
                box = t.strip() != ":::" if not box else False  # a box has fixed fields: no filler of the text
                continue
            if box or t.lstrip().startswith(("#", "|", "!", "<", "import ")):
                continue
            for s in SENTENCE.split(_plain(t)):
                key = " ".join(w.lower() for w in _words(s))
                count += 1
                if len(key.split()) >= REPEAT_MIN_WORDS and key not in done:
                    done.add(key)
                    where[key].append((p, n, s, (p.type, place, count)))
            if _is_child(p) and HELP_LINE.match(_plain(t)) and (q := HELP_QUOTE.search(t)):
                helps[q.group(1).strip().lower()].append((p, n))
    out = []
    for key, hits in where.items():
        spots = {h[3] for h in hits}
        if len(spots) == 1 and next(iter(spots))[0] in TEMPLATE_TYPES and next(iter(spots))[1]:
            continue  # a fixed line of a template: the same type, the same section, the same place (role pages)
        if len(hits) > REPEAT_MAX_PAGES:
            p, n, s, _ = hits[0]
            out.append(rules.finding(p, n, "warning", "PC-REPEAT", f"'{rules.short(s, 90)}' is on {len(hits)} pages: "
                                     "say it once, where it helps, or give each page its own sentence"))
    for quote, hits in helps.items():
        if len(hits) > HELP_MAX_PAGES:
            p, n = hits[0]
            out.append(rules.finding(p, n, "warning", "PC-HELP-SAME", f"'{quote}' is on {len(hits)} child pages: "
                                     "give the sentence that fits the task of each page"))
    return out + (i18n.translations(pages, meta) if i18n else []) + (states.set_rules(pages, meta) if states else [])
