"""The page rules of pagecheck.py, one function for each rule group (stdlib only, no word-class tagger).

The rule IDs, runs, severities, and examples are in the grill file of the manual-and-sites concept
("Checker rules"). The type list, front matter, summary box, and headings are in page-types.md.
pagecheck.py has the plan rules and the release rules. A finding is a tuple
(file, line, severity, rule, message), with severity "error" or "warning".
"""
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
SUMMARY_TYPES = {"tutorial", "quickstart", "how-to", "process"}
NO_STEPS_TYPES = {"reference", "explanation"}
TIME_FREE_TYPES = {"whats-new", "changelog"}
# The H2 headings of PC-PARTS, in order. The strings are a one-way door.
HEADINGS = {
    "tutorial": {"nl": ["Voorbereiding", "Volgende stappen"], "en": ["Before you start", "Next steps"]},
    "quickstart": {"nl": ["Authenticatie", "Eerste aanroep", "Antwoord", "Volgende stappen"],
                   "en": ["Authentication", "First request", "Response", "Next steps"]},
    "how-to": {"nl": ["Voorbereiding", "Stappen", "Controleren of het werkt", "Terugdraaien", "Zie ook"],
               "en": ["Before you start", "Steps", "Make sure that it works", "Roll back", "Related"]},
    "process": {"nl": ["Het proces", "Rollen", "Taken"], "en": ["The process", "Roles", "Tasks"]},
    "troubleshooting": {"nl": ["Oorzaak", "Oplossing", "Controleren", "Lukt het nog niet?"],
                        "en": ["Cause", "Fix", "Verify", "Still stuck?"]},
    "about": {"nl": ["Eigenaar en versie", "Een fout melden"], "en": ["Owner and version", "Report an error"]},
}
OPTIONAL_HEADINGS = {"Terugdraaien", "Roll back"}
NOT_FIT = {"nl": "Past dit niet?", "en": "When this does not fit:"}
SUMMARY = {"nl": ("In het kort", ["Doel", "Voor wie", "Wanneer", "Vooraf nodig"]),
           "en": ("In short", ["Goal", "For", "When", "Needs"])}
ROLE_COLUMNS = {"nl": ["rol", "status", "wat de rol inbrengt"], "en": ["role", "status", "what the role brings"]}
ROLE_STATUS = {"nl": {"verplicht": "required", "optioneel": "optional", "niet van toepassing": "n/a"},
               "en": {"required": "required", "optional": "optional", "not applicable": "n/a"}}
# Default title_verbs of style.md (PC-TITLE-FORM). A verb of more than one word counts by its first word.
TITLE_VERBS = set("""
add allow apply approve archive assign attach back block build cancel change check choose clean clear clone
close compare configure connect contact copy create customize debug define delete deploy disable download
edit enable export filter find fix generate get give grant handle hide import install invite join limit
link log make manage mark merge migrate monitor move open pay plan prepare print publish read receive
recover register release
remove rename replace report request reset restore review revoke roll rotate run save schedule search
select send set share show sign sort start stop submit switch sync take test track troubleshoot turn undo
update upgrade upload use verify view write""".split())
CLICK = {"en": ["select", "click", "tap", "choose"], "nl": ["klik op", "tik op", "kies", "selecteer", "klik"]}
TIME_WORDS = re.compile(r"\b(coming soon|currently|at the moment|(?<!as )soon|binnenkort|momenteel|nu nieuw)\b", re.I)
KEYS = re.compile(r"sk_live_|\bghp_[A-Za-z0-9]|\bAKIA[0-9A-Z]{12,}|BEGIN (?:[A-Z]+ )?PRIVATE KEY")
LOCAL_PATH = re.compile(r"(?<![\w.])(/home/[a-z_][\w.-]*/|/Users/[A-Za-z][\w.-]*/|[A-Za-z]:\\Users\\)")
CODE_LOCAL_PATH = re.compile(r"(?<![\w.])(/Users/[A-Za-z][\w.-]*/|[A-Za-z]:\\Users\\)")
PLACEHOLDER = re.compile(r"\bTBD\b|\bFIXME\b|\b[Ll]orem\b|\b[Kk]omt hier(\s+(zodra|nog|later|straks)\b|\s*[.:)]|\s*$)")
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


def finding(page, line, sev, rule, msg):
    return (page.name if hasattr(page, "lines") else str(page), line, sev, rule, msg)


# Page rules (run P) -----------------------------------------------------------

def front_matter(p, meta):
    """PC-FM and PC-AGE."""
    if not p.has_fm:
        return [finding(p, 1, "error", "PC-FM", "The page has no front matter between two '---' lines")]
    out, fm, at = [], p.fm, lambda k: p.fm_lines.get(k, 1)
    out += [finding(p, n, "error", "PC-FM", "Front-matter line is not 'key: value' on one line") for n in p.fm_bad]
    out += [finding(p, 1, "error", "PC-FM", f"Front matter has no '{k}'") for k in REQUIRED_FM if not fm.get(k)]
    if fm.get("type") and fm["type"] not in TYPES:
        out.append(finding(p, at("type"), "error", "PC-FM", f"type '{fm['type']}' is not in the type list"))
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
    if fm.get("type") in APPLIES_TO_TYPES and not fm.get("applies_to"):
        out.append(finding(p, 1, "error", "PC-FM", f"A {fm['type']} page needs 'applies_to'"))
    if p.translated and not fm.get("source_commit"):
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
    out, lang, h2 = [], p.lang, [t for _, t in p.h2]
    req = HEADINGS.get(p.type, {}).get(lang, [])
    pos = -1
    for h in req:
        idx = next((i for i, x in enumerate(h2) if x == h and i > pos), None)
        if idx is not None:
            pos = idx
        elif h not in OPTIONAL_HEADINGS or h in h2:
            out.append(finding(p, p.h1_line, "error", "PC-PARTS",
                               f"A {p.type} page needs '## {h}' after the headings before it ({', '.join(req)})"))
    if p.type == "how-to" and not any(t.lstrip("> *").startswith(NOT_FIT[lang]) for _, t in p.prose):
        out.append(finding(p, p.h1_line, "error", "PC-PARTS", f"A how-to page needs the line '{NOT_FIT[lang]} ...'"))
    if p.type in NO_STEPS_TYPES:
        first = next((n for n, t in p.prose if NUMBERED.match(t)), None)
        if first:
            out.append(finding(p, first, "error", "PC-PARTS", f"A {p.type} page has no numbered steps"))
    if p.type in SUMMARY_TYPES:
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
    if first[1].strip() != f":::note[{label}]":
        return [finding(p, first[0], "error", "PC-SUMMARY", f"The first block under the H1 is not ':::note[{label}]'")]
    box = []
    for n, t in lines:
        if n > first[0]:
            if t.strip() == ":::":
                break
            box.append(t.strip())
    found = [m for m in (re.match(r"\*\*([^*:]+):\*\*\s*(.*)", t) for t in box) if m]
    if [m.group(1) for m in found] != labels:
        return [finding(p, first[0], "error", "PC-SUMMARY", f"The summary box needs the lines {', '.join(labels)}")]
    goal = found[0].group(2)
    if p.title and norm(goal) == norm(p.title):
        return [finding(p, first[0] + 1, "error", "PC-SUMMARY", "The goal line repeats the title")]
    return []


def titles(p, meta):
    """PC-TITLE-CODE, PC-TITLE-FORM, PC-CASE."""
    out, seen = [], set()
    names = set(meta.listv("names"))
    labels = {r[k] for r in meta.t("labels.md", "Labels") for k in ("label_nl", "label_en") if r[k]}
    sections = {r["section"] for r in meta.t("plan.md", "Pages")}
    for n, t in [(p.fm_lines.get("title", 1), p.fm.get("title", "")), (p.h1_line, p.h1)]:
        if not t or t in seen:
            continue
        seen.add(t)
        if CODE_IN_TITLE.search(t):
            out.append(finding(p, n, "error", "PC-TITLE-CODE", f"The title '{t}' has a command or code"))
        if len(t) >= 70:
            out.append(finding(p, n, "error", "PC-TITLE-CODE", f"The title has {len(t)} characters, not fewer than 70"))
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
        if TODO.search(t) and not p.fm.get("blocked_by"):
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
    labels = {r[f"label_{p.lang}"] for r in meta.t("labels.md", "Labels")}
    sep = meta.value("menu_separator") or ">"
    click = re.compile(r"\b(" + "|".join(CLICK[p.lang]) + r")\s+\*\*([^*]+)\*\*", re.I)
    for n, t in p.prose:
        for m in click.finditer(t):
            if verb and m.group(1).lower() != verb:
                out.append(finding(p, n, "warning", "PC-VERB", f"'{m.group(1)}': the UI verb of this set is '{verb}'"))
            if meta.profile == "end-user":
                for part in (x.strip() for x in m.group(2).split(sep)):
                    if part not in labels:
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
    """PC-TERMS: explain a term at its first use."""
    if p.type == "glossary":
        return []
    out = []
    glossary = {"glossary", "woordenlijst", "begrippen"} | {
        stem(r["path"]).split("/")[-1] for r in meta.t("plan.md", "Pages") if r["type"] == "glossary"}
    for row in meta.t("style.md", "Terms"):
        term = row.get(f"term_{p.lang}") or ""
        if row["explain"].lower() != "yes" or not term:
            continue
        pat = re.compile(r"(?<![\w-])" + re.escape(term) + r"(?:s|en|'s)?(?![\w-])", re.I)
        for n, t in p.prose:
            if t.lstrip().startswith("#") or not (m := pat.search(t)):
                continue
            links = [(x.start(), x.end(), x.group(2)) for x in re.finditer(r"\[([^\]]*)\]\(([^)]*)\)", t)]
            linked = any(a <= m.start() < b and any(g in target for g in glossary if g) for a, b, target in links)
            bold = [(x.start(), x.end()) for x in re.finditer(r"\*\*[^*]+\*\*", t)]
            defined = any(a <= m.start() < b and re.search(r"[:(]", t[a:]) for a, b in bold)
            if not (linked or defined):
                out.append(finding(p, n, "error", "PC-TERMS",
                                   f"First use of '{term}': link it to the glossary or explain it in bold with ':'"))
            break
    return out


def roles(p, meta):
    """PC-ROLES: the roles table of a process page."""
    if p.type != "process":
        return []
    cols, status = ROLE_COLUMNS[p.lang], ROLE_STATUS[p.lang]
    table = None
    for n, t in p.prose:
        t = p.lines[n - 1]
        cells = [c.strip(" *").lower() for c in t.strip().strip("|").split("|")] if t.lstrip().startswith("|") else []
        if table is None and cells == cols:
            table = n
        elif table is not None and cells and not set("".join(cells)) <= set("-: "):
            value = cells[1] if len(cells) > 1 else ""
            if value not in status:
                return [finding(p, n, "error", "PC-ROLES", f"Status '{value}' is not one of: {', '.join(status)}")]
            if status[value] == "optional" and (len(cells) < 3 or not cells[2]):
                return [finding(p, n, "error", "PC-ROLES", "An optional role needs what it adds in the third column")]
        elif table is not None and not cells:
            break
    if table is None:
        return [finding(p, p.h1_line, "error", "PC-ROLES", f"The process page has no roles table ({', '.join(cols)})")]
    return []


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


def images(p, meta):
    """PC-IMG."""
    out, rows = [], meta.t("images.md", "Images")
    clean = lambda s: re.sub(r"^(\.{1,2}/|/)+", "", s.strip())
    for n, t in p.prose:
        found = list(IMAGE_MD.findall(t))
        for tag in IMAGE_HTML.findall(t):
            src = re.search(r"src=[\"']([^\"']+)", tag)
            alt = re.search(r"alt=[\"']([^\"']*)", tag)
            found += [(alt.group(1) if alt else "", src.group(1))] if src else []
        for alt, src in found:
            a = clean(src)
            row = next((r for r in rows if r["file"] and (a == clean(r["file"]) or a.endswith("/" + clean(r["file"]))
                                                           or clean(r["file"]).endswith("/" + a))), None)
            if row is None:
                out.append(finding(p, n, "error", "PC-IMG", f"Image '{src}' has no row in images.md"))
                continue
            signs = row["signs"].strip().lower()
            if row["kind"] != "decorative" and signs not in ("", "none") and row["legend"].lower() not in ("yes", "ja"):
                out.append(finding(p, n, "error", "PC-IMG", f"Image '{src}' has signs and no legend"))
            if row["rounds"].isdigit() and int(row["rounds"]) > 2:
                out.append(finding(p, n, "error", "PC-IMG", f"Image '{src}' had {row['rounds']} review rounds, 2 at most"))
            if len(alt) > 155:
                out.append(finding(p, n, "error", "PC-IMG", f"Alt text has {len(alt)} characters, 155 at most"))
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


def developer(p, meta):
    """PC-CODE and PC-QS."""
    out = []
    if p.audience == "developer" and p.blocks:
        ends = {e for _, e in p.blocks}
        for s, _ in p.blocks:
            prev = next((k for k in range(s - 1, 0, -1)
                         if p.lines[k - 1].strip() and not p.lines[k - 1].lstrip().startswith("<")), 0)
            text = re.sub(r"^\s*(\d+[.)]|[-*])\s+", "", p.lines[prev - 1]).strip(" *_") if prev else ""
            if prev not in ends and (text.startswith(("#", "|", ":::")) or not text.endswith(":")):
                out.append(finding(p, s, "error", "PC-CODE", "A code block needs an intro sentence that ends with ':'"))
        if not p.fm.get("samples_tested"):
            out.append(finding(p, 1, "error", "PC-CODE", "A page with code needs 'samples_tested' (the CI job or 'no')"))
    if p.type == "quickstart":
        h = {t: n for n, t in reversed(p.h2)}
        auth, req = h.get(HEADINGS["quickstart"][p.lang][0]), h.get(HEADINGS["quickstart"][p.lang][1])
        if req and (not auth or req < auth):
            out.append(finding(p, req, "error", "PC-QS", "The first request comes before the authentication"))
        if req:
            nxt = min([n for n, _ in p.h2 if n > req] or [len(p.lines) + 1])
            first = next((s for s, _ in p.blocks if req < s < nxt), None)
            if first is None:
                out.append(finding(p, req, "error", "PC-QS", "The first request section has no request block"))
            elif not any(s > first for s, _ in p.blocks):
                out.append(finding(p, req, "error", "PC-QS", "No response block follows the request block"))
    return out


PAGE_RULES = (front_matter, structure, titles, words_rules, terms, roles, set_rules, images, facts_and_open, developer)


def page_rules(p, meta):
    out = []
    for rule in PAGE_RULES:
        out += rule(p, meta)
    if meta.run == "release" and p.status == "draft":
        out.append(finding(p, p.fm_lines.get("status", 1), "error", "PC-STATUS", "The page has 'status: draft'"))
    return out
