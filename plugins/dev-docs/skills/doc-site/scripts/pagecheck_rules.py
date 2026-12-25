"""The page rules of pagecheck.py, one function for each rule group (stdlib only). The rules are in the grill
file of the manual-and-sites concept and in page-types.md. A finding is (file, line, severity, rule, message)."""
from __future__ import annotations

import datetime as dt
import re

# Type list of page-types.md: type -> writer (PC-FM, PC-PLAN-TYPE).
TYPES = {
    "start": "doc-manual", "tutorial": "doc-tutorial", "quickstart": "doc-tutorial", "how-to": "doc-howto",
    "process": "doc-manual", "explanation": "doc-explanation", "reference": "doc-reference",
    "glossary": "doc-reference", "troubleshooting": "doc-howto", "whats-new": "doc-changelog",
    "changelog": "doc-changelog", "api-reference": "generated", "about": "doc-manual", "faq": "doc-howto",
}
REQUIRED_FM = ("title", "description", "type", "owner", "last_validated", "audience", "status")
APPLIES_TO_TYPES = {"tutorial", "quickstart", "how-to", "reference", "troubleshooting"}
SUMMARY_TYPES = {"quickstart", "process"}  # required; a tutorial or how-to has the box only when it helps
SUMMARY_OPTIONAL = {"tutorial", "how-to"}
NO_STEPS_TYPES = {"reference", "explanation"}
TIME_FREE_TYPES = {"whats-new", "changelog"}
# The H2 headings of PC-PARTS, in order. The strings are a one-way door.
HEADINGS = {
    "tutorial": {"nl": ["Voorbereiding", "Volgende stappen"], "en": ["Before you start", "Next steps"]},
    "quickstart": {"nl": ["Authenticatie", "Eerste aanroep", "Antwoord", "Volgende stappen"],
                   "en": ["Authentication", "First request", "Response", "Next steps"]},
    "how-to": {"nl": ["Voorbereiding", "Stappen", "Controleren of het werkt", "Terugdraaien", "Zie ook"],
               "en": ["Before you start", "Steps", "Make sure that it works", "Undo", "Related"]},
    "process": {"nl": ["Het proces", "Rollen", "Taken"], "en": ["The process", "Roles", "Tasks"]},
    "troubleshooting": {"nl": ["Oorzaak", "Oplossing", "Controleren", "Lukt het nog niet?"],
                        "en": ["Cause", "Fix", "Verify", "If you still have a problem"]},
    "about": {"nl": ["Eigenaar en versie", "Een fout melden"], "en": ["Owner and version", "Report an error"]},
}
# A heading of this set is there only when it has content. When it is there, it is in the order of HEADINGS.
OPTIONAL_HEADINGS = {"Terugdraaien", "Undo", "Voorbereiding", "Before you start", "Eigenaar en versie", "Owner and version"}
OLD_HEADINGS = {"Roll back": "Undo", "Still stuck?": "If you still have a problem"}  # before 2.4.0: STE findings (D11)
HEADING_ALIASES = {"Stap voor stap": "Stappen", "Step by step": "Steps", "Werkwijze": "Stappen", "Procedure": "Steps",
                   "Wat je nodig hebt": "Voorbereiding", "Prerequisites": "Before you start", "Rollen in het proces": "Rollen"}
CHILD_HEADINGS = {"Stappen", "Steps"}  # the only required heading of a page for a child
NOT_FIT = {"nl": "Past dit niet?", "en": ("If this does not apply", "When this does not fit:")}  # D12: the first is STE
SUMMARY = {"nl": ("In het kort", ["Doel", "Voor wie", "Wanneer", "Vooraf nodig"]),
           "en": ("In short", ["Goal", "For", "When", "Needs"])}
ROLE_COLUMNS = {"nl": ["rol", "status", "wat de rol inbrengt"], "en": ["role", "status", "what the role does"]}
# A role that the process does not use has no row: readers do not need a row "not applicable" (DR-42).
ROLE_STATUS_ALIASES = {"status", "nodig", "verplicht", "needed", "required"}
ROLE_STATUS = {"nl": {"verplicht": "required", "optioneel": "optional"}, "en": {"required": "required", "optional": "optional"}}
# Default title_verbs of style.md (PC-TITLE-FORM). A verb of more than one word counts by its first word.
TITLE_VERBS = set("""
add adjust allow answer apply approve archive assign attach back block build cancel change check choose clean clear clone
close compare configure connect contact copy create customize debug define delete deploy disable download
edit enable export filter find fix generate get give grant handle hide import install invite join limit
link log make manage mark merge migrate monitor move open pay plan prepare print publish read receive recover
register release remove rename repeat replace report request reset restore review revoke roll rotate run save schedule search
select send set share show sign sort start stop submit switch sync take test track troubleshoot turn undo
update upgrade upload use verify view write""".split())
CLICK = {"en": ["select", "click", "tap", "choose"], "nl": ["klik op", "tik op", "kies", "selecteer", "klik"]}
TIME_WORDS = re.compile(r"\b(coming soon|currently|at the moment|(?<!as )soon|binnenkort|momenteel|nu nieuw)\b", re.I)
KEYS = re.compile(r"sk_live_|\bghp_[A-Za-z0-9]|\bAKIA[0-9A-Z]{12,}|BEGIN (?:[A-Z]+ )?PRIVATE KEY")
LOCAL_PATH = re.compile(r"(?<![\w.])(/home/[a-z_][\w.-]*/|/Users/[A-Za-z][\w.-]*/|[A-Za-z]:\\Users\\)")
CODE_LOCAL_PATH = re.compile(r"(?<![\w.])(/Users/[A-Za-z][\w.-]*/|[A-Za-z]:\\Users\\)")
PLACEHOLDER = re.compile(r"\bTBD\b|\bFIXME\b|\b[Ll]orem\b|\b[Nn]og niet bekend\b|\b[Nn]ot (?:yet known|known yet)\b|\b[Kk]omt hier(\s+(zodra|nog|later|straks)\b|\s*[.:)]|\s*$)")
TODO = re.compile(r"\bTODO\b")
LOCALHOST = re.compile(r"\blocalhost\b|\b127\.0\.0\.1\b")
URL_HOST = re.compile(r"\bhttps?://([A-Za-z0-9.-]+)")
SAFE_HOSTS = ("example.com", "example.org", "example.net", "github.com", "gitlab.com", "npmjs.com",
              "npmjs.org", "pypi.org", "nuget.org")
SAFE_TLDS = (".example", ".test", ".invalid", ".localhost")
JE = re.compile(r"\b(je|jij|jouw|jou|jezelf)\b", re.I)
U = re.compile(r"(?<![\w.-])(u|uw)(?![\w-])(?!\.\w)", re.I)
NUMBERED = re.compile(r"^\d+[.)]\s")
FACT = re.compile(r"<!--\s*fact:(F\d+)\s*-->|\{/\*\s*fact:(F\d+)\s*\*/\}")
IMAGE_MD = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)")
IMAGE_HTML = re.compile(r"<img\b[^>]*>", re.I)
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)|href=[\"']([^\"']+)")
YES = re.compile(r"^\s*(ja|yes|y|akkoord|goedgekeurd|approved|ok|oké|okay|ik keur het goed|i approve)\b", re.I)
ABSOLUTE = re.compile(r"\b(always|never|altijd|nooit)\b", re.I)
WORD = re.compile(r"[^\W\d_][\w'’-]*")
CODE_IN_TITLE = re.compile(r"`|(?<![\w/])/[A-Za-z][\w-]*")
CODE_SPAN = re.compile(r"(`+)[^`]*?\1")
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")
LINK_TARGET = re.compile(r"\]\([^)]*\)|href=[\"'][^\"']*")
TAG = re.compile(r"</?[A-Za-z][^>]*>")  # an HTML or MDX tag: its attributes (alt, caption) are not the first use of a term


def date(value):
    """Return the date of a YYYY-MM-DD text, or None."""
    try:
        return dt.date.fromisoformat(value.strip()) if re.fullmatch(r"\d{4}-\d\d-\d\d", value.strip()) else None
    except ValueError:
        return None


def items(value):
    """Return the items of a comma list. A YAML list in brackets also works."""
    return [x.strip().strip("\"'") for x in value.strip().strip("[]").split(",") if x.strip()]


def norm(text):
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def stem(path):
    return re.sub(r"\.mdx?$", "", path.strip().strip("/"))


def is_yes(words):
    return bool(YES.match(words or ""))


def same_label(label, value):  # D9: "Sam goedkeuren" fills "{name} goedkeuren"; a bare "{name}" matches only itself
    fixed = re.sub(r"\{\w+\}", "", value or "")
    return label == value or (fixed != value and bool(re.search(r"\w", fixed)) and re.fullmatch(re.sub(r"\\\{\w+\\\}", ".+", re.escape(value)), label) is not None)


def known_names(meta):
    """The names that a page may write with capitals or as one word: 'names' of style.md, the words of its Terms
    table, the titles of the Roles table of plan.md, and the labels (PC-CASE, PC-CODE-NAME)."""
    if getattr(meta, "_names", None) is None:
        found = set(meta.listv("names")) | {r.get(k, "") for r in meta.t("style.md", "Terms") for k in ("term_nl", "term_en")}
        found |= {r["title"] for r in meta.t("plan.md", "Roles")}
        found |= {x for name in list(found) for x in re.split(r"[\s/]+", name) if len(x) > 2}
        meta._names = found - {""}
    return meta._names


def an(word):
    """'A how-to', 'An explanation': the article for a page type at the start of a message."""
    return ("An " if word[:1].lower() in "aeiou" else "A ") + word


def finding(page, line, sev, rule, msg):
    return (page.name if hasattr(page, "lines") else str(page), line, sev, rule, msg)


def short(text, limit):
    """The text up to the limit, cut at a word, with '...' when it cuts (a quote in a message stays readable)."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " ..."


# Page rules (run P) -----------------------------------------------------------

def front_matter(p, meta):
    """PC-FM and PC-AGE."""
    if not p.has_fm:
        return [finding(p, 1, "error", "PC-FM", "The page has no front matter between two '---' lines")]
    out, fm, at = [], p.fm, lambda k: p.fm_lines.get(k, 1)
    out += [finding(p, n, "error", "PC-FM", "Front-matter line is not 'key: value' on one line") for n in p.fm_bad]
    late = fm.get("status") == "draft" and meta.run not in ("pre", "release")  # a draft may wait for the version
    undated = fm.get("status", "draft") in ("draft", "") and meta.run != "release"  # no status: report the status only
    h1_title = not fm.get("title") and p.h1 and meta.run == "page"  # the site shows the H1 as the title (build_site.py)
    missing = [k for k in REQUIRED_FM if not fm.get(k) and not (undated and k == "last_validated") and not (h1_title and k == "title")]
    if missing:
        out.append(finding(p, 1, "error", "PC-FM", "Front matter has no " + ", ".join(f"'{k}'" for k in missing)))
    if h1_title:
        out.append(finding(p, p.h1_line, "warning", "PC-FM", f"No 'title': the H1 '{p.h1}' is the title; move it to 'title'"))
    if fm.get("type") and fm["type"] not in TYPES:
        out.append(finding(p, at("type"), "error", "PC-FM", f"type '{fm['type']}' is not in the type list: " + (
            f"the run reads it as '{p.type}'" if p.type else "the type rules did not run (give type_map in style.md)")))
    if fm.get("status") and fm["status"] not in ("draft", "ready"):
        out.append(finding(p, at("status"), "error", "PC-FM", "status is not 'draft' or 'ready'"))
    if fm.get("description") and not 100 <= len(fm["description"]) <= 160:
        out.append(finding(p, at("description"), "error", "PC-FM",
                           f"description has {len(fm['description'])} characters, not 100 to 160"))
    aud = items(fm.get("audience", ""))
    roles = {r["id"] for r in meta.t("plan.md", "Roles")}
    if aud and (aud[0] not in ("end-user", "developer") or (roles and not set(aud[1:]) <= roles)):
        out.append(finding(p, at("audience"), "error", "PC-FM",
                           "audience is not 'end-user' or 'developer', then role IDs of plan.md"))
    if p.type in APPLIES_TO_TYPES and not fm.get("applies_to") and not late:
        out.append(finding(p, 1, "error", "PC-FM", f"{an(p.type)} page needs 'applies_to'"))
    if p.translated and not fm.get("source_commit") and p.rel.split("/")[-1] not in ("404.mdx", "404.md"):  # the scaffold writes it
        out.append(finding(p, 1, "error", "PC-FM", "A translated page needs 'source_commit'"))
    if "slug" in fm:
        out.append(finding(p, at("slug"), "error", "PC-FM", "Remove 'slug': the file path is the slug"))
    if fm.get("last_validated"):
        last = date(fm["last_validated"])
        if last is None:
            out.append(finding(p, at("last_validated"), "error", "PC-FM", "last_validated is not a YYYY-MM-DD date"))
        else:
            today = meta.today
            try:
                cutoff = today.replace(year=today.year - 1)
            except ValueError:  # 29 February
                cutoff = today.replace(year=today.year - 1, day=28)
            if last < cutoff:
                out.append(finding(p, at("last_validated"), "warning", "PC-AGE",
                                   f"last_validated {last} is more than 12 months before {today}"))
    return out


def structure(p, meta):
    """PC-PARTS, PC-SUMMARY, PC-STEPS, PC-LEN."""
    out, lang, h2, child = [finding(p, n, "warning", "PC-PARTS", f"Old heading: use '## {OLD_HEADINGS[t]}'") for n, t in p.h2 if t in OLD_HEADINGS], p.lang, [OLD_HEADINGS.get(t, t) for _, t in p.h2], p.fm.get("reader", "").strip().lower() == "child"
    req = [h for h in HEADINGS.get(p.type, {}).get(lang, []) if not child or h in CHILD_HEADINGS]
    req = req[-1:] if p.type == "troubleshooting" and req and req[0] not in h2 else req  # cause blocks: PC-CAUSE
    pos = -1
    for h in req:
        idx = next((i for i, x in enumerate(h2) if x == h and i > pos), None)
        alias = next((n for n, t in p.h2 if HEADING_ALIASES.get(t) == h), None)
        if idx is not None:
            pos = idx
        elif alias:  # a foreign set: the same part under another name is a rename, not a missing part
            out.append(finding(p, alias, "warning", "PC-PARTS", f"Found '## {p.lines[alias - 1].lstrip('# ').strip()}': "
                                                                f"the heading of this part is '## {h}'"))
        elif h not in OPTIONAL_HEADINGS or h in h2:
            out.append(finding(p, p.h1_line, "error", "PC-PARTS",
                               f"{an(p.type)} page needs '## {h}' after the headings before it ({', '.join(req)})"))
    if p.type == "how-to" and not child and not any(t.lstrip("> *").startswith(NOT_FIT[lang]) for _, t in p.prose):
        out.append(finding(p, p.h1_line, "error", "PC-PARTS", f"A how-to page needs the line '{NOT_FIT[lang] if isinstance(NOT_FIT[lang], str) else NOT_FIT[lang][0]} ...'"))
    if p.type in NO_STEPS_TYPES:
        first = next((n for n, t in p.prose if NUMBERED.match(t)), None)
        if first:
            out.append(finding(p, first, "error", "PC-PARTS", f"{an(p.type)} page has numbered steps here: move the "
                                                                "steps to a how-to page, or write a list without numbers"))
    if p.type in SUMMARY_TYPES or (p.type in SUMMARY_OPTIONAL and not child and any(
            t.strip() == f":::note[{SUMMARY[lang][0]}]" for _, t in p.prose)):
        out += summary(p)
    run, start = 0, None
    for n, line in p.body() + [(len(p.lines) + 1, "end")]:
        if NUMBERED.match(line) and not p.code[n - 1]:
            run, start = run + 1, start or n
        elif line.strip() and not line[0].isspace() and (n > len(p.lines) or not p.code[n - 1]):
            if run > 12:
                out.append(finding(p, start, "warning", "PC-STEPS", f"The procedure has {run} steps, more than 12"))
            run, start = 0, None
    if p.type == "how-to":
        words = sum(len(WORD.findall(t)) for _, t in p.prose)
        steps = next((n for n, t in p.h2 if t in ("Steps", "Stappen")), None)
        after = [n for n, _ in p.h2 if steps and n > steps]
        variants = [n for n, _ in p.h3 if steps and n > steps and (not after or n < after[0])]
        if words > 600:
            out.append(finding(p, 1, "warning", "PC-LEN", f"The how-to page has {words} words, more than 600"))
        if words > 1200 and len(variants) < 2:
            out.append(finding(p, 1, "warning", "PC-LEN",
                               f"The how-to page has {words} words, more than 1,200, and no variant headings"))
    return out


def summary(p):
    label, labels = SUMMARY[p.lang]
    lines = [(n, t) for n, t in p.body() if n > p.h1_line or not p.h1]
    first = next(((n, t) for n, t in lines if t.strip() and not t.startswith(("import ", "export "))), (p.h1_line, ""))
    quote = re.fullmatch(rf">\s*\*\*{re.escape(label)}\*\*", first[1].strip())  # the blockquote form of a foreign set
    if first[1].strip() != f":::note[{label}]" and not quote:
        pic = IMAGE_MD.match(first[1].strip()) or IMAGE_HTML.match(first[1].strip())
        return [finding(p, first[0], "error", "PC-SUMMARY", f"A picture comes before ':::note[{label}]': put the box first"
                        if pic else f"The first block of the page is not ':::note[{label}]' (page-types.md)")]
    box = []
    for n, t in lines:
        if n > first[0]:
            if (t.strip() == ":::") if not quote else not t.lstrip().startswith(">"):
                break
            box.append(t.strip().lstrip("> ").strip() if quote else t.strip())
    found = [m for m in (re.match(r"\*\*([^*:]+):\*\*\s*(.*)", t) for t in box) if m]
    if [m.group(1) for m in found] != labels:
        return [finding(p, first[0], "error", "PC-SUMMARY", f"The summary box needs the lines {', '.join(labels)}")]
    goal = found[0].group(2)
    if p.type in ("how-to", "tutorial") and re.match(r"(niets|geen|nothing|none|-)\.?$", found[-1].group(2).strip(), re.I):
        return [finding(p, first[0], "warning", "PC-SUMMARY", "The box adds nothing: remove it (page-types.md)")]
    if p.title and norm(goal) == norm(p.title):
        return [finding(p, first[0] + 1, "error", "PC-SUMMARY", "The goal line repeats the title")]
    return []


def titles(p, meta):
    """PC-TITLE-CODE, PC-TITLE-FORM, PC-CASE."""
    out, seen = [], set()
    names = known_names(meta)
    labels = {r.get(k) for r in meta.t("labels.md", "Labels") for k in ("label_nl", "label_en", "proposal")} - {None, ""}
    sections = {r["section"] for r in meta.t("plan.md", "Pages")}
    for n, t in [(p.fm_lines.get("title", 1), p.fm.get("title", "")), (p.h1_line, p.h1)]:
        if not t or t in seen:
            continue
        seen.add(t)
        if CODE_IN_TITLE.search(t):
            out.append(finding(p, n, "error", "PC-TITLE-CODE", f"The title '{t}' has a command or code"))
        if len(t) > 60:  # A4 of doc-site counts the page part of the tab title against the same limit
            out.append(finding(p, n, "error", "PC-TITLE-CODE", f"The title has {len(t)} characters, 60 at most"))
        out += case(p, n, t, names | labels)
        words = WORD.findall(t)
        if p.type == "how-to" and words and t not in names and t not in sections:
            verbs = set(meta.listv("title_verbs")) or TITLE_VERBS
            bad = (not words[-1].lower().endswith("en")) if p.lang == "nl" else words[0].lower() not in verbs
            if bad:
                out.append(finding(p, n, "warning", "PC-TITLE-FORM",
                                   f"The how-to title '{t}' is not a task: verb and object"))
    section = p.plan_row.get("section", "") if p.plan_row else ""
    if section and section not in meta.seen_sections:
        meta.seen_sections.add(section)
        if len(section) > 30 or CODE_IN_TITLE.search(section):
            out.append(finding(p, 1, "error", "PC-TITLE-CODE",
                               f"The navigation label '{section}' has code or more than 30 characters"))
    return out


def case(p, n, title, names):
    head = title.split(":")[0]
    spans = [(m.start(), m.end()) for x in names if x for m in re.finditer(re.escape(x), head)]
    for i, m in enumerate(WORD.finditer(head)):
        w = m.group()
        if i == 0 or any(a <= m.start() < b for a, b in spans) or not w[0].isupper():
            continue
        if w.isupper() or any(c.isupper() for c in w[1:]):
            continue
        return [finding(p, n, "warning", "PC-CASE", f"'{w}' in the title has a capital: use sentence case")]
    return []


def words_rules(p, meta):
    """PC-TIME, PC-LEAK, PC-NL, PC-VERB, PC-LABELS."""
    out = []
    end_user = p.audience == "end-user"
    for n, t in p.prose:
        if p.type not in TIME_FREE_TYPES and (m := TIME_WORDS.search(QUOTED.sub(" ", t))):
            out.append(finding(p, n, "warning", "PC-TIME", f"'{m.group()}' is not timeless: describe what exists"))
        if m := LOCAL_PATH.search(LINK_TARGET.sub(" ", p.lines[n - 1] if end_user else t)):
            out.append(finding(p, n, "error", "PC-LEAK", f"Local path '{m.group()}'"))
        if LOCALHOST.search(p.lines[n - 1] if end_user else t):
            out.append(finding(p, n, "error", "PC-LEAK", "'localhost' on an end-user page" if end_user
                               else "'localhost' outside a code block"))
    prose = dict(p.prose)
    for n, t in p.body():
        if m := KEYS.search(t):
            out.append(finding(p, n, "error", "PC-LEAK", f"Key pattern '{m.group()}'"))
        t = t if p.code[n - 1] else prose[n]
        if m := PLACEHOLDER.search(t):
            out.append(finding(p, n, "error", "PC-LEAK", f"Placeholder '{m.group()}'"))
        if p.code[n - 1] and TODO.search(t) and not p.fm.get("blocked_by"):  # prose TODO: pagecheck_readers.py
            out.append(finding(p, n, "error", "PC-LEAK", "TODO without 'blocked_by' in the front matter"))
        if p.code[n - 1]:
            if m := CODE_LOCAL_PATH.search(t):
                out.append(finding(p, n, "error", "PC-LEAK", f"Local path '{m.group()}'"))
            if end_user and LOCALHOST.search(t):
                out.append(finding(p, n, "error", "PC-LEAK", "'localhost' on an end-user page"))
            for host in URL_HOST.findall(t):
                if not allowed(host.lower().rstrip("."), meta):
                    out.append(finding(p, n, "warning", "PC-LEAK", f"Host '{host}' is not an allowed host"))
    if p.lang == "nl":
        out += pronouns(p, meta)
    verb = meta.langmap("ui_verb").get(p.lang, "").lower()
    rows = meta.t("labels.md", "Labels")  # an open label with no text in this language uses the other text
    labels = {r[f"label_{p.lang}"] or (r["label_en"] if re.match(r"OPEN-\d", r.get("status", "")) else "") for r in rows} | {
        r.get("proposal") for r in rows if p.lang == "nl"}  # a Dutch proposal (step 3) until the product shows the label
    sep = meta.value("menu_separator") or ">"
    click = re.compile(r"\b(" + "|".join(CLICK[p.lang]) + r")\s+\*\*([^*]+)\*\*", re.I)
    for n, t in p.prose:
        for m in click.finditer(t):
            if verb and m.group(1).lower() != verb:
                out.append(finding(p, n, "warning", "PC-VERB", f"'{m.group(1)}': the UI verb of this set is '{verb}'"))
            if meta.profile == "end-user":
                for part in (x.strip() for x in m.group(2).split(sep)):
                    if not any(same_label(part, v) for v in labels if v):
                        out.append(finding(p, n, "error", "PC-LABELS", f"'{part}' is not a label of labels.md"))
    return out


def allowed(host, meta):
    if LOCALHOST.fullmatch(host) or host.endswith(SAFE_TLDS):
        return True
    hosts = set(SAFE_HOSTS) | {h.lower() for h in meta.listv("allowed_domains")}
    for f, t in (("facts.md", "Facts"), ("style.md", "Try-it servers")):
        hosts |= {h.lower() for r in meta.t(f, t) for h in URL_HOST.findall(r["url"])}
    return any(host == h or host.endswith("." + h) for h in hosts if h)


def pronouns(p, meta):
    """PC-NL: one form of address on a Dutch page."""
    hits = {"je": [], "u": []}
    for n, t in p.prose:
        if t.lstrip().startswith(">"):
            continue
        t = QUOTED.sub(" ", t)
        hits["je"] += [(n, m.group()) for m in JE.finditer(t)]
        hits["u"] += [(n, m.group()) for m in U.finditer(t)]
    want = meta.value("pronoun").lower()
    if want not in hits:
        if not (hits["je"] and hits["u"]):
            return []
        want = "je" if len(hits["je"]) >= len(hits["u"]) else "u"
    other = "u" if want == "je" else "je"
    return [finding(p, n, "error", "PC-NL", f"'{w}': this set uses '{want}'") for n, w in hits[other]]


def terms(p, meta):
    """PC-TERMS: explain a term at its first use. Alt text and the text of a link to another page do not count."""
    if p.type == "glossary":
        return []
    out = []
    glossary = {"glossary", "woordenlijst", "begrippen"} | {
        stem(r["path"]).split("/")[-1] for r in meta.t("plan.md", "Pages") if r["type"] == "glossary"}
    to_glossary = lambda target: any(g in target for g in glossary if g)
    for row in meta.t("style.md", "Terms"):
        term = row.get(f"term_{p.lang}") or ""
        if row["explain"].lower() != "yes" or not term:
            continue
        pat = re.compile(r"(?<![\w-])" + re.escape(term) + r"(?:s|en|'s)?(?![\w-])", re.I)
        for i, (n, t) in enumerate(p.prose):
            links = [(x.start(), x.end(), x.group(2)) for x in re.finditer(r"!?\[([^\]]*)\]\(([^)]*)\)", t)]
            skip = [(a, b) for a, b, target in links if t[a] == "!" or not to_glossary(target)] + [x.span() for x in TAG.finditer(t)]
            m = next((x for x in pat.finditer(t) if not any(a <= x.start() < b for a, b in skip)), None)
            if t.lstrip().startswith("#") or not m:
                continue
            linked = any(a <= m.start() < b for a, b, target in links if to_glossary(target))
            bold = [(x.start(), x.end()) for x in re.finditer(r"\*\*[^*]+\*\*", t)]
            defined = any(a <= m.start() < b and re.search(r"[:(]", t[a:]) for a, b in bold)
            if t.lstrip().startswith("|"):  # another row of the same table that links the term to the glossary explains it
                linked = linked or any(pat.search(x) and any(to_glossary(g) for g in re.findall(r"\]\(([^)]*)\)", x))
                                       for x in table_block(p.prose, i))
            if not (linked or defined):
                out.append(finding(p, n, "error", "PC-TERMS",
                                   f"First use of '{term}': link it to the glossary or explain it in bold with ':'"))
            break
    return out


def table_block(prose, i):
    """The lines of the Markdown table that has line i of prose."""
    is_row = lambda k: 0 <= k < len(prose) and prose[k][1].lstrip().startswith("|")
    a, b = i, i
    while is_row(a - 1):
        a -= 1
    while is_row(b + 1):
        b += 1
    return [t for _, t in prose[a:b + 1]]


def set_rules(p, meta):
    """PC-LINKS and PC-METHOD-IMG, from plan.md."""
    out, pages = [], meta.t("plan.md", "Pages")
    rel = stem(p.rel)
    proc = next((r["id"] for r in meta.t("plan.md", "Processes") if stem(r["page"]) == rel), None)
    links = [stem((a or b).split("#")[0].split("?")[0]) for _, t in p.prose for a, b in LINK.findall(t)
             if not re.match(r"[a-z]+:", a or b)]
    has_image = any(IMAGE_MD.search(t) or re.search(r"<(img|svg|Image)\b", t) for _, t in p.prose)
    for sub in meta.t("plan.md", "Subtopics"):
        own = [stem(r["path"]) for r in pages if r["section"] == sub["section"]]
        if proc and proc in items(sub["used_by"]):
            targets = {x for o in own for x in o.split("/") if x != "index"}
            if not any(set(link.split("/")) & targets for link in links):
                out.append(finding(p, p.h1_line, "error", "PC-LINKS",
                                   f"The process '{proc}' uses '{sub['id']}': link to its section '{sub['section']}'"))
        methods = int(sub["methods"]) if sub["methods"].isdigit() else 0
        if methods >= 2 and rel in own and not has_image:
            overview = next((o for o in own if o.split("/")[-1] == "index"), own[0])
            if rel != overview:
                out.append(finding(p, p.h1_line, "error", "PC-METHOD-IMG",
                                   f"A page of '{sub['id']}' ({methods} methods) needs an image"))
    return out


def facts_and_open(p, meta):
    """PC-FACT (both parts) and PC-OPEN."""
    out = []
    facts = {r["id"]: r for r in meta.t("facts.md", "Facts")}
    quotes = {r["id"]: r for r in meta.t("verify.md", "Facts")}
    for n, t in p.body():
        for a, b in [] if p.code[n - 1] else FACT.findall(CODE_SPAN.sub(" ", t)):
            fid, row = a or b, facts.get(a or b)
            if not row or not row["url"].startswith("http") or not date(row["fetched"]):
                out.append(finding(p, n, "error", "PC-FACT", f"Fact {fid} has no row with a URL and a fetch date"))
            elif meta.run in ("pre", "release"):
                q = quotes.get(fid)
                if not q or not q["quote"] or q["verdict"].upper() != "SUPPORTED":
                    out.append(finding(p, n, "error", "PC-FACT",
                                       f"Fact {fid} has no SUPPORTED row with a quote in the Facts table of verify.md"))
    opened = {r["id"]: r for r in meta.t("style.md", "Open decisions")}
    for oid in items(p.fm.get("blocked_by", "")):
        line = p.fm_lines.get("blocked_by", 1)
        if oid not in opened:
            out.append(finding(p, line, "error", "PC-OPEN", f"blocked_by '{oid}' is not a row of Open decisions"))
        elif opened[oid]["status"].lower() == "open" and p.status != "draft":
            out.append(finding(p, line, "error", "PC-OPEN", f"'{oid}' is open, so the page needs 'status: draft'"))
    return out


# PC-CODE and PC-QS (developer pages) are in pagecheck.py, to keep this file under 500 lines.
PAGE_RULES = (front_matter, structure, titles, words_rules, terms, set_rules, facts_and_open)  # PC-ROLES, PC-IMG: pagecheck_foreign.py


def page_rules(p, meta):
    out = []
    for rule in PAGE_RULES:
        out += rule(p, meta)
    if meta.run == "release" and p.status == "draft":
        out.append(finding(p, p.fm_lines.get("status", 1), "error", "PC-STATUS", "The page has 'status: draft'"))
    return out
