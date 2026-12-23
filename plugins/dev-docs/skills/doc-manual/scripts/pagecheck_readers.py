"""The reader rules of pagecheck.py: children, screen images, release blocks, search, and the task test.

pagecheck.py imports this module next to pagecheck_rules.py. The rules come from the demo of 2026-12-21 and
its three reviews (docs/work/dev-docs/manual-and-sites/build/Q1-report.md). page-types.md gives the front
matter, doc-rules.md the rules DR-13 and DR-45 to DR-64, and task-test.md the question set. A finding is a
tuple (file, line, severity, rule, message), as in pagecheck_rules.py. Python standard library only.
"""
from __future__ import annotations

import posixpath
import re
from collections import Counter

import pagecheck_rules as rules
try:  # the label rules of labels.md and the callouts of a foreign set
    import pagecheck_foreign as foreign
    from foreignset import callout
except ImportError:  # pragma: no cover
    foreign, callout = None, (lambda line: None)
try:  # the voice rules of run 1 (PC-CHILD-STEP, PC-REPEAT, ...): an older copy runs without them
    import pagecheck_voice as voice
except ImportError:
    voice = None

READERS = ("adult", "child")
CHILD_MAX_STEPS = 5  # DR-60: a child (A2 reader) follows 5 steps at most
CHILD_MAX_WORDS = 12  # DR-61: words in one sentence on a child page
CHILD_LONG_WORD = 15  # DR-61: a word with more letters is not a short word
SHOT_MIN_STEPS = 4  # DR-45: a task page with this number of steps or more needs a screen image
SHOT_TYPES = {"how-to", "tutorial"}
SCREEN_KINDS = {"screenshot", "mockup"}
IMAGE_KINDS = SCREEN_KINDS | {"diagram", "decorative", "illustration"}
SEARCH_EXEMPT = {"start", "about", "api-reference"}  # page types that need no search_terms
TASK_KINDS = {"task", "process", "problem", "gap"}
MIN_PROBLEMS = 5  # task-test.md: "why does it not work" questions for each audience
EMPTY_VALUE = re.compile(r"^(tbd|todo|unknown|onbekend|nog niet bekend|not known yet|n\.?v\.?t\.?|n/a|-|\?)$", re.I)
NA_CELL = re.compile(r"^(niet van toepassing|n\.?v\.?t|not applicable|n/a)$", re.I)
NA_ITEM = re.compile(r"^\s*[-*]\s.*:\**\s*(niet van toepassing|n\.?v\.?t|not applicable|n/a)\.?\s*$", re.I)
CODE_NAME = re.compile(r"(?<![\w./#-])([A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+|[a-z]+(?:[A-Z][a-z0-9]+)+"
                       r"|[a-z]+(?:_[a-z0-9]+)+|[A-Z]{2,}(?:_[A-Z0-9]+)+)(?![\w/-])")
COMMENT = re.compile(r"<!--.*?-->|\{/\*.*?\*/\}")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
IMAGE = re.compile(r"!\[|<(img|picture|svg|Image)\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+")
OPEN_ID = re.compile(r"^OPEN-\d+$")
CHILD_OFFICE = {"Oorzaak", "Oplossing", "Controleren", "Lukt het nog niet?", "Cause", "Fix", "Verify", "Still stuck?", "If you still have a problem"}
APPLIES_LINE = re.compile(r"^\s*(dit geldt voor|geldt voor|van toepassing op|applies to|this applies to)\b", re.I)
SCREEN_TODO = re.compile(r"(<!--|\{/\*)\s*TODO:\s*(screen|scherm)", re.I)  # doc-contract.md, "Images": a missing screen
HELPER = re.compile(r"\b(ouder|ouders|papa|mama|parent|ask|vraag)", re.I)
HELP_QUOTE = re.compile(r"[\"“„][^\"“”„]{4,}[\"”]")  # DR-64: the sentence that the child says to the parent
FIX_HEADINGS = {"Oplossing", "Fix"}  # the fix of an adult troubleshooting page; a child page has "Stappen"
MARK = {"nl": "Voorbeeld", "en": "Example"}  # the caption of a mockup: an example, not the app (review C, run 2)
OLD_MARK = {"nl": "Ontwerp", "en": "Design"}  # a word of the makers; a page that still has it passes
CHILD_MARK = {"nl": "Zo ziet het er ongeveer uit", "en": "It looks about like this"}  # the same, in words of a child
EXAMPLE_DOMAIN = re.compile(r"[\w.+-]*\bexample\.(?:com|org|net)\b", re.I)  # A30 of doc-site refuses it in manual text
MD_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)")  # a Markdown link, not an image
PAGE_FILE = re.compile(r"\.mdx?$")
IMAGE_TITLED = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"']([^\"']*)[\"'])?\s*\)")
TAG_SRC = re.compile(r"(?:src|light|picture)=\{?[\"']([^\"']+)|^import\s+\w+\s+from\s+[\"']([^\"']+\.(?:png|jpe?g|webp|avif|svg))")
TAG_MARK = re.compile(r"(?:title|caption)=[\"']([^\"']*)")
GLOSS = re.compile(r"\*\*([^*]+)\*\*\s*\(")  # a label with its explanation: "**My day** (je lijst)"
MIN_BARE = 3  # PC-VALUES: H2 sections of only text on an end-user reference page


def is_child(p):
    return p.fm.get("reader", "").strip().lower() == "child"


def plan_reader(row):
    return (row.get("reader") or "adult").strip().lower()


def steps(p):
    return [n for n, t in p.prose if rules.NUMBERED.match(t)]


def text_of(line):
    """The words that a reader sees: no link target, no image, no markup."""
    line = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", " ", line)
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
    return re.sub(r"[*_#>|]", " ", line)


# Page rules -------------------------------------------------------------------

def front_matter(p, meta):
    """PC-FM: quoted values, real values, reader, and search_terms."""
    out = []
    for key, n in p.fm_lines.items():
        raw = p.lines[n - 1].split(":", 1)[1].strip()
        if raw and raw[0] not in "\"'" and (": " in raw or raw.endswith(":") or " #" in raw or raw[0] in "{}&*!|>%@\x60"):
            out.append(rules.finding(p, n, "error", "PC-FM", f"Quote the value of '{key}': it has ': ', ' #', or a YAML sign"))
        if EMPTY_VALUE.match(p.fm.get(key, "").strip()):
            out.append(rules.finding(p, n, "error", "PC-FM", f"'{key}' has no real value: leave the field out or give the value"))
    reader = p.fm.get("reader", "adult").strip().lower()
    if reader not in READERS:
        out.append(rules.finding(p, p.fm_lines.get("reader", 1), "error", "PC-FM", "reader is not 'adult' or 'child'"))
    elif p.plan_row and plan_reader(p.plan_row) != reader:
        out.append(rules.finding(p, p.fm_lines.get("reader", 1), "error", "PC-READER",
                                 f"reader is '{reader}', and plan.md gives '{plan_reader(p.plan_row)}'"))
    if p.audience == "end-user" and p.type not in SEARCH_EXEMPT and not rules.items(p.fm.get("search_terms", "")):
        out.append(rules.finding(p, 1, "warning", "PC-FM", "No 'search_terms': give the words that the reader searches with"))
    return out


def body(p, meta):
    """PC-H1, the visible TODO of PC-LEAK, and the end-user tutorial parts of PC-PARTS."""
    out = []
    if p.fm.get("title") and p.h1:
        out.append(rules.finding(p, p.h1_line, "error", "PC-H1",
                                 "Remove the H1 from the body: the site shows 'title' as the H1"))
    prose = dict(p.prose)
    for n, raw in p.body():
        if p.code[n - 1] or not rules.TODO.search(raw):
            continue
        if n in prose and rules.TODO.search(prose[n]):
            out.append(rules.finding(p, n, "error", "PC-LEAK", "Visible TODO: put it in an HTML comment (DR-13)"))
        elif not p.fm.get("blocked_by"):
            out.append(rules.finding(p, n, "error", "PC-LEAK", "TODO without 'blocked_by' in the front matter"))
    if p.type == "tutorial" and p.audience == "end-user":
        for n, t in p.h2:
            if re.match(r"\d+[.)]?\s", t) or t.lower() in ("clean up", "opruimen"):
                out.append(rules.finding(p, n, "error", "PC-PARTS",
                                         f"'## {t}': an end-user tutorial has no step number in a heading and no clean-up part"))
    return out


def child(p, meta):
    """PC-CHILD: the page form for a child (DR-60 to DR-63)."""
    if not is_child(p):
        return []
    out, label = [], rules.SUMMARY[p.lang][0]
    if p.type not in rules.SUMMARY_TYPES and any(t.strip() == f":::note[{label}]" for _, t in p.prose):
        out.append(rules.finding(p, 1, "error", "PC-CHILD", "A page for a child has no summary box: remove it"))
    nums = steps(p)
    if len(nums) > CHILD_MAX_STEPS:
        out.append(rules.finding(p, nums[0], "error", "PC-CHILD", f"{len(nums)} steps: a page for a child has 5 at most"))
    ends = nums[1:] + [len(p.lines) + 1]
    for start, end in zip(nums, ends):
        stop = min([n for n, _ in p.h2 + p.h3 if n > start] + [end])
        waits = p.fm.get("blocked_by") and meta.run not in ("pre", "release") and any(
            rules.TODO.search(x) for x in p.lines[start - 1:stop - 1])  # no screen yet: a TODO in a comment (DR-13)
        if not waits and not any(IMAGE.search(t) for n, t in p.prose if start <= n < stop):
            out.append(rules.finding(p, start, "error", "PC-CHILD", "A step for a child needs its own image"))
    for n, t in p.h2 + p.h3:
        if t in CHILD_OFFICE:
            out.append(rules.finding(p, n, "error", "PC-CHILD", f"'## {t}' is a heading for adults: "
                                                                "use the child form of page-types.md"))
    if p.type == "troubleshooting" and not any(HELP_QUOTE.search(t) and HELPER.search(t) for _, t in p.prose):
        out.append(rules.finding(p, 1, "error", "PC-CHILD", "End with the help line and the sentence that the child "
                                                            "says to the parent, in quotes (DR-64)"))
    for n, t in p.prose:
        if APPLIES_LINE.match(text_of(t)):
            out.append(rules.finding(p, n, "error", "PC-CHILD", "A page for a child has no 'applies to' line"))
        if t.lstrip().startswith(("#", "|", ":::")) or IMAGE.search(t):
            continue
        seen = text_of(BOLD.sub(" ", t))
        parts = [s for s in SENTENCE.split(text_of(t).strip()) if rules.WORD.search(s)]
        if any(len(rules.WORD.findall(s)) > CHILD_MAX_WORDS for s in parts):
            out.append(rules.finding(p, n, "warning", "PC-CHILD", f"A sentence has more than {CHILD_MAX_WORDS} words"))
        if long := [w for w in rules.WORD.findall(seen) if len(w) > CHILD_LONG_WORD]:
            out.append(rules.finding(p, n, "warning", "PC-CHILD", f"'{long[0]}' is a long word: use a short word"))
    return out


def links_apart(p, meta):
    """PC-READER: a page for a child links to child pages, the start page, or the glossary."""
    if not is_child(p):
        return []
    plan = {rules.stem(r["path"]): r for r in meta.t("plan.md", "Pages")}
    out, base = [], posixpath.dirname(p.rel)
    for n, t in p.prose:
        for a, b in rules.LINK.findall(t):
            link = re.sub(r"^/(nl|en)/", "/", (a or b).split("#")[0].split("?")[0])
            if not link or re.match(r"[a-z]+:", link):
                continue
            for cand in (posixpath.normpath(posixpath.join(base, link)), posixpath.normpath(link.lstrip("/"))):
                cand = rules.stem(cand)
                row = plan.get(cand) or plan.get(cand + "/index") or plan.get(cand.rsplit("/index", 1)[0])
                if row:
                    if plan_reader(row) != "child" and row["type"] not in ("start", "glossary"):
                        out.append(rules.finding(p, n, "warning", "PC-READER",
                                                 f"A page for a child links to '{row['path']}', a page for adults"))
                    break
    return out


def screen_images(p, meta):
    """PC-SHOT: a screen image on a task page with 4 steps or more, and an image on the start page (DR-45, DR-46).
    PC-IMG: the first mockup on a page has the caption "Voorbeeld" ("Example"), so that a reader does not take it for
    the app. The next mockups of the page have no caption."""
    if p.audience != "end-user" or rules.stem(p.rel).split("/")[-1] == "404":  # the 404 page of the site has no image
        return []
    kinds = {r["file"].strip().lstrip("./"): r["kind"] for r in meta.t("images.md", "Images")}
    design, out, found, marked = meta.value("screens_from_design").lower() in ("yes", "ja"), [], [], 0
    for n, t in p.prose:
        tag = TAG_MARK.search(t)
        srcs = [(s, title) for s, title in IMAGE_TITLED.findall(t)] + [  # an import line: the tag that uses it has the caption
            (a or b, tag.group(1) if tag else MARK[p.lang] if b else "") for a, b in TAG_SRC.findall(t)]
        for src, title in srcs:
            src = re.sub(r"^(\.{1,2}/|/)+", "", src)
            kind = [k for f, k in kinds.items() if f and (src == f or src.endswith("/" + f) or f.endswith("/" + src))]
            found += kind
            mark = (CHILD_MARK if is_child(p) else MARK)[p.lang]
            ok = title.strip().startswith((mark, OLD_MARK[p.lang])) if not is_child(p) else title.strip().startswith(mark)
            if "mockup" in kind and marked:  # DR-67: a page gives the caption once, on its first design image
                out += [rules.finding(p, n, "warning", "PC-IMG", f"'{src}': the page shows the caption once")] if ok else []
                continue
            marked += "mockup" in kind and ok
            if "mockup" in kind and not design and not ok:
                out.append(rules.finding(p, n, "error", "PC-IMG", f"'{src}' is a design image: give it the title "
                                                                  f"\"{mark}\", which the site shows as its caption"))
    if p.type == "start" and not found:
        out.append(rules.finding(p, 1, "error", "PC-SHOT", "The start page needs a hero image or an illustration"))
    waits = p.fm.get("blocked_by") and meta.run not in ("pre", "release") and any(SCREEN_TODO.search(x) for x in p.lines)
    cli = any(re.match(r"^\s*(`{3,}|~{3,})\s*(console|shell|bash|sh|zsh|powershell|pwsh|cmd|terminal)\b", x, re.I) for x in p.lines) \
        or 2 * sum(bool(rules.CODE_SPAN.search(p.lines[n - 1])) for n in steps(p)) >= len(steps(p))  # a terminal task: the commands are the screen
    if p.type in SHOT_TYPES and len(steps(p)) >= SHOT_MIN_STEPS and not SCREEN_KINDS & set(found) and not waits and not cli:
        out.append(rules.finding(p, 1, "error", "PC-SHOT",
                                 f"{len(steps(p))} steps and no screen image: add a crop, or a TODO screen with blocked_by"))
    return out


def dead_end(p, meta):
    """PC-DEADEND: the fix of a problem page has 2 steps or more, or a step and a link to the page with the steps."""
    if p.type != "troubleshooting":
        return []
    start = next((n for n, t in p.h2 if t in (rules.CHILD_HEADINGS if is_child(p) else FIX_HEADINGS)), None)
    if start is None:
        return []  # PC-PARTS reports the missing heading
    stop = min([n for n, _ in p.h2 if n > start] + [len(p.lines) + 1])
    part = [re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t) for n, t in p.prose if start < n < stop]
    nums = [t for t in part if rules.NUMBERED.match(t)]
    linked = any(not (a or b).startswith("#") for t in part for a, b in rules.LINK.findall(t))
    if len(nums) >= 2 or (nums and linked):
        return []
    waits = p.fm.get("blocked_by") and meta.run not in ("pre", "release") and any(
        rules.TODO.search(x) for x in p.lines[start - 1:stop - 1])
    return [rules.finding(p, start, "warning" if waits else "error", "PC-DEADEND",
                          f"The fix has {len(nums)} steps and no link: give 2 steps or more, or a step and a link to "
                          "the page with the steps. A step that the source does not give is a TODO with blocked_by")]


def value_list(p, meta):
    """PC-VALUES: an end-user reference page gives its values in a table, not in H2 sections of text."""
    if p.audience != "end-user" or p.type != "reference":
        return []
    bare = []
    for i, (n, _) in enumerate(p.h2):
        stop = p.h2[i + 1][0] if i + 1 < len(p.h2) else len(p.lines) + 1
        part = [t.lstrip() for m, t in p.prose if n < m < stop and t.strip()]
        if part and not any(t.startswith(("|", "- ", "* ")) or rules.NUMBERED.match(t) for t in part):
            bare.append(n)
    return [rules.finding(p, bare[0], "error", "PC-VALUES", f"{len(bare)} sections of text only: write the values as "
                                                            "one value list (doc-reference)")] if len(bare) >= MIN_BARE else []


def release_words(p, meta):
    """PC-CODE-NAME, PC-NA, and the release part of PC-LABELS (DR-47 to DR-49)."""
    if p.audience != "end-user":
        return []
    out, names = [], rules.known_names(meta)
    rows = meta.t("labels.md", "Labels")
    spans = {w for t in p.lines for c in rules.CODE_SPAN.finditer(t) for w in re.findall(r"[\w-]+", c.group())}  # in code
    labels = {r.get(k, "") for r in rows for k in ("label_nl", "label_en", "proposal")} - {""}
    known = lambda x: x in labels or any(rules.same_label(x, v) for v in labels if "{" in v)  # D9: placeholders
    glossed = Counter()
    blocked = set(rules.items(p.fm.get("blocked_by", "")))
    for n, t in p.prose:
        raw = COMMENT.sub(" ", p.lines[n - 1])
        line = rules.CODE_SPAN.sub(" ", rules.LINK_TARGET.sub(" ", raw))
        line = re.sub(r"https?://\S+|<[^>]*>", " ", line)  # URLs, HTML and MDX tags with their attributes
        for m in [] if line.lstrip().startswith(("import ", "export ")) else CODE_NAME.finditer(line):
            if m.group() not in names and m.group() not in labels and m.group() not in spans:
                out.append(rules.finding(p, n, "warning" if meta.default else "error", "PC-CODE-NAME", f"'{m.group()}' is a code name: use the words "
                                                                         "of the screen, or add a brand name to 'names'"))
                break
        cells = [c.strip(" *.") for c in t.strip().strip("|").split("|")] if t.lstrip().startswith("|") else []
        roles_status = p.type == "process" and len(cells) > 1 and NA_CELL.match(cells[1])  # PC-ROLES reports it
        if (any(NA_CELL.match(c) for c in cells) and not roles_status) or NA_ITEM.match(t):
            out.append(rules.finding(p, n, "error", "PC-NA", "A 'not applicable' row or item for readers: remove it; in a "
                                     "matrix, write '–' and say under the table what it means (DR-49)"))
        for m in GLOSS.finditer(t):
            glossed[m.group(1)] += m.group(1) in labels
            if glossed[m.group(1)] == 2:
                out.append(rules.finding(p, n, "warning", "PC-LABELS", f"'{m.group(1)}' has its explanation again: "
                                                                        "explain a label once on a page"))
        heads = [t.lstrip("# ").strip()] if t.lstrip().startswith("#") else []
        bolds = [b.replace("`", "") for b in BOLD.findall(re.sub(r"^\s*>\s*\*\*[^*]+\*\*", " ", raw) if callout(raw) else raw)]
        for label in [x.strip() for b in bolds for x in b.split(meta.value("menu_separator") or ">")]:
            if rows and label and not label.endswith((":", ".", "?")) and not known(label):  # a run-in heading or question
                out.append(rules.finding(p, n, "warning", "PC-LABEL-NEW", f"'{label}' has no row in labels.md: add the "
                                         "label with its Dutch proposal (doc-ui-text), or remove the bold"))
        for label in heads + [x.strip() for b in BOLD.findall(t) for x in b.split(meta.value("menu_separator") or ">")]:
            for r in rows if label else []:
                status, dutch = (r.get("status") or "").strip(), r["label_nl"] or r.get("proposal", "")
                if status == "en":  # the label stays English on purpose: a column or status of a tool of the reader
                    continue
                if not any(rules.same_label(label, v) for v in (r["label_nl"], r["label_en"], r.get("proposal", "")) if v):
                    continue
                if OPEN_ID.match(status) and status not in blocked and label not in heads:
                    out.append(rules.finding(p, n, "error", "PC-LABELS",
                                             f"'{label}' is not confirmed ({status}): add {status} to 'blocked_by'"))
                elif p.lang == "nl" and rules.same_label(label, r["label_en"]) and not rules.same_label(label, dutch) and (dutch or is_child(p) or label in heads):
                    out.append(rules.finding(p, n, "error", "PC-LABELS", f"'{label}' is the English label: a Dutch page "
                                             + (f"uses '{dutch}'" if dutch else "for a child or a heading needs the "
                                                "Dutch proposal of labels.md")))
    return out


def site_form(p, meta):
    """The page text in the form that the site of doc-site shows as written (image-rules.md, page-types.md).
    PC-LINK-FORM: a link to a page of the set is the relative path of its .md file. The site rewrites it to the
    route; a relative route ("../x/y/") breaks, because the site serves each page one folder deeper.
    PC-EXAMPLE: an end-user page has no example domain outside code (A30 of the manual site).
    PC-IMG: an image shows once on a page."""
    out, seen = [], set()
    for n, t in p.prose:
        bare = rules.CODE_SPAN.sub(" ", t)
        for link in MD_LINK.findall(bare):
            path = link.split("#")[0].split("?")[0]
            if not path or re.match(r"[a-z][\w+.-]*:|/", path) or (re.search(r"\.\w+$", path) and not PAGE_FILE.search(path)):
                continue
            if not PAGE_FILE.search(path):
                out.append(rules.finding(p, n, "error", "PC-LINK-FORM", f"Link '{link}': link to the .md file of the page, "
                                                                        "relative to this file, for example ../klussen/een-klus-maken.md"))
        if p.audience == "end-user" and (m := EXAMPLE_DOMAIN.search(rules.LINK_TARGET.sub(" ", bare) + " " +
                                                                    " ".join(MD_LINK.findall(bare)))):
            out.append(rules.finding(p, n, "error", "PC-EXAMPLE", f"'{m.group()}' on an end-user page: name the field "
                                                                  "in words, or put the example in code (DR-22)"))
        for src, _ in IMAGE_TITLED.findall(t):
            if src in seen:
                out.append(rules.finding(p, n, "error", "PC-IMG", f"'{src}' shows twice on this page: give each step "
                                                                  "the crop of its own part, or no image"))
            seen.add(src)
    return out


PAGE_RULES = (front_matter, body, child, links_apart, screen_images, dead_end, value_list, release_words, site_form)


def page_rules(p, meta):
    return [x for rule in PAGE_RULES + (voice.PAGE_RULES if voice else ()) for x in rule(p, meta)]


# Plan, meta, and set rules ----------------------------------------------------

def plan_rules(meta):
    """PC-PLAN-READER and PC-TASKS (the question set of task-test.md)."""
    out, f = [], meta.file("plan.md")
    pages = meta.t("plan.md", "Pages")
    readers = {}
    for r in pages:
        if plan_reader(r) not in READERS:
            out.append(rules.finding(f, r["_line"], "error", "PC-PLAN-READER", f"reader '{r['reader']}' is not adult or child"))
        elif r["type"] not in ("start", "glossary", "about", "whats-new"):
            readers.setdefault(r["section"], set()).add(plan_reader(r))
    for section, kinds in readers.items():
        if len(kinds) > 1:
            out.append(rules.finding(f, 1, "error", "PC-PLAN-READER",
                                     f"Section '{section}' has pages for adults and for children: give each reader a section"))
    return out + task_rules(meta) + (foreign.label_rules(meta) if foreign else []) + (voice.plan_rules(meta) if voice else [])


def coverage_rules(meta, f, paths):
    """PC-COVER: each feature of the source has a page of plan.md or an OPEN-n row (task-test.md, "Coverage").
    PC-SEARCH: the Synonyms table gives the other words of the readers."""
    rows, out = meta.t("task-test.md", "Coverage"), []
    opened = {r["id"] for r in meta.t("style.md", "Open decisions")} - {""}
    if not rows:
        out.append(rules.finding(f, 1, "error", "PC-COVER", "task-test.md has no Coverage table: give each feature "
                                                            "of the source a page or an OPEN-n row"))
    for r in rows:
        if rules.stem(r["page"]) not in paths and r["open"].strip() not in opened:
            out.append(rules.finding(f, r["_line"], "error", "PC-COVER", f"'{r['feature']}' has no page of plan.md "
                                                                          "and no OPEN-n row of style.md"))
    syn = meta.t("task-test.md", "Synonyms")
    if not syn or any(not rules.items(r["synonyms"]) for r in syn):
        out.append(rules.finding(f, (syn[0]["_line"] if syn else 1), "error", "PC-SEARCH", "Give the Synonyms table: "
                                 "each word of the pages with the other words of the readers"))
    return out


def task_rules(meta):
    f, rows = meta.file("task-test.md"), meta.t("task-test.md", "Questions")
    if meta.bad.get("task-test.md"):
        return [rules.finding(f, 1, "error", "PC-TASKS", meta.bad["task-test.md"])]
    if not rows:
        return [rules.finding(f, 1, "error", "PC-TASKS", "task-test.md has no Questions table with rows")] \
            if meta.profile == "end-user" else []
    out, paths = [], {rules.stem(r["path"]) for r in meta.t("plan.md", "Pages")}
    problems = Counter()
    for r in rows:
        kind = r["kind"].strip().lower()
        if kind not in TASK_KINDS:
            out.append(rules.finding(f, r["_line"], "error", "PC-TASKS", f"kind '{r['kind']}' is not task, process, problem, or gap"))
        problems[r["audience"]] += kind == "problem"
        if kind != "gap" and rules.stem(r["answer_page"]) not in paths:
            out.append(rules.finding(f, r["_line"], "error", "PC-TASKS",
                                     f"{r['id']}: the answer page '{r['answer_page']}' is not a page of plan.md"))
        if kind != "gap" and not rules.items(r["search"]):
            out.append(rules.finding(f, r["_line"], "error", "PC-TASKS", f"{r['id']}: give the search words of the reader"))
        elif kind == "gap" and rules.items(r["search"]):  # B16 of the site needs a page for each search word
            out.append(rules.finding(f, r["_line"], "error", "PC-TASKS", f"{r['id']}: a gap has no search words"))
    for audience, count in problems.items():
        if count < MIN_PROBLEMS:
            out.append(rules.finding(f, 1, "error", "PC-TASKS", f"Audience '{audience}' has {count} problem questions, "
                                                                 f"{MIN_PROBLEMS} at least"))
    return out + (coverage_rules(meta, f, paths) if meta.profile == "end-user" else [])


def meta_rules(meta):
    """PC-LABELS on labels.md and PC-IMG on images.md (kinds, mockups before release, capture dates)."""
    out, rows = [], meta.t("labels.md", "Labels")
    f = meta.file("labels.md")
    if meta.profile == "end-user" and meta.run in ("pre", "release") and rows and "source" not in rows[0]:
        out.append(rules.finding(f, 1, "error", "PC-LABELS", "labels.md needs the columns source and status"))
    for r in rows:
        status = (r.get("status") or "").strip()
        if "source" in r and not r["source"].strip() and not OPEN_ID.match(status):
            out.append(rules.finding(f, r["_line"], "error", "PC-LABELS", "A label without a source needs an OPEN-n status"))
        if status and status not in ("confirmed", "en") and not OPEN_ID.match(status):
            out.append(rules.finding(f, r["_line"], "error", "PC-LABELS", f"status '{status}' is not confirmed, en, or OPEN-n"))
    f, design = meta.file("images.md"), meta.value("screens_from_design").lower() in ("yes", "ja")
    runs_not = meta.value("product_runs").lower() in ("no", "nee")  # no app to capture: a marked design crop can ship
    for r in meta.t("images.md", "Images"):
        kind = r["kind"].strip()
        if kind not in IMAGE_KINDS:
            out.append(rules.finding(f, r["_line"], "error", "PC-IMG", f"kind '{kind}' is not one of: {', '.join(sorted(IMAGE_KINDS))}"))
        if kind == "mockup" and r["source"].strip().lower() in ("", "none"):
            out.append(rules.finding(f, r["_line"], "error", "PC-IMG", f"'{r['file']}' is a mockup: name its design file in source"))
        elif kind == "mockup" and meta.run in ("pre", "release") and not design and not runs_not:
            out.append(rules.finding(f, r["_line"], "error", "PC-IMG", f"'{r['file']}' is a mockup and the product runs: replace "
                                     "it with a screenshot, or record screens_from_design: yes (or product_runs: no)"))
        if kind in SCREEN_KINDS and "captured" in r and not rules.date(r["captured"]):
            out.append(rules.finding(f, r["_line"], "warning", "PC-IMG", f"'{r['file']}' has no captured date"))
    return out


TOKEN = re.compile(r"[^\W_]+")  # like the site search: a hyphen or a sign splits words, digits are words


def index(p):
    words = " ".join([p.title, p.fm.get("description", ""), p.fm.get("search_terms", "")] + [text_of(t) for _, t in p.prose])
    return {w.lower() for w in TOKEN.findall(words)}


def hit(query, words):
    """Like the site search: each word of the query is the start of a word of the page, or a short form of it."""
    want = [w.lower() for w in TOKEN.findall(query)]
    return bool(want) and all(any(i.startswith(w) or (len(i) >= 4 and w.startswith(i) and len(w) - len(i) <= 3)
                                  for i in words) for w in want)


def search_rules(pages, meta, whole):
    """PC-SEARCH: each search of the question set finds its answer page."""
    f, source = meta.file("task-test.md"), meta.value("source_language")
    by_path = {rules.stem(p.rel): p for p in pages if p.lang == source}
    synonyms = {r["word"].strip().lower(): rules.items(r["synonyms"]) for r in meta.t("task-test.md", "Synonyms") if r["word"].strip() and r.get("lang", "").strip() in ("", source)}
    out = []
    for r in meta.t("task-test.md", "Questions"):
        if r["kind"].strip().lower() == "gap":
            continue
        page = by_path.get(rules.stem(r["answer_page"]))
        if page is None:
            if whole:
                out.append(rules.finding(f, r["_line"], "error", "PC-SEARCH", f"{r['id']}: '{r['answer_page']}' has no page file"))
            continue
        words = index(page)
        queries = {q: "" for q in rules.items(r["search"]) + [r["question"]]}  # the reader also types the whole question
        for q in list(queries):
            for w, alt in synonyms.items():
                if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", q, re.I):
                    for s in alt:
                        queries.setdefault(re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", lambda _m, s=s: s, q, flags=re.I), w)
        for query, word in queries.items():
            if not hit(query, words):
                why = f" (the Synonyms row '{word}' makes this search)" if word else ""
                out.append(rules.finding(f, r["_line"], "error", "PC-SEARCH", f"{r['id']}: the search '{query}' does not find "
                                                                            f"{r['answer_page']}{why}: add the words to search_terms"))
    return out


def verify_rules(pages, meta):
    """PC-CHILD in the release runs: the last jargon test for a child passed (gates.md)."""
    if meta.run not in ("pre", "release") or not any(is_child(p) for p in pages):
        return []
    rows = [r for r in meta.t("verify.md", "Reviewers") if re.search(r"jargon", r["reviewer"], re.I)
            and re.search(r"child|kind", r["reviewer"], re.I)]
    if rows and rows[-1]["verdict"].strip().lower() == "pass":  # gates.md: the verdict of the last run counts
        return []
    return [rules.finding(meta.file("verify.md"), rows[-1]["_line"] if rows else 1, "error", "PC-CHILD", "The jargon test "
                          "for a child must pass: fix the findings, and run it again with a new agent")]


def set_rules(pages, meta, whole):
    return meta_rules(meta) + search_rules(pages, meta, whole) + verify_rules(pages, meta) + (voice.repeats(pages, meta) if voice else [])
