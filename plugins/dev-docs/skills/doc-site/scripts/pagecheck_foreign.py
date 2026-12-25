"""The foreign-set part of pagecheck.py: a set that doc-manual did not make, the default meta, the summary, and the
image rules (PC-IMG, PC-PROCESS-IMG).

pagecheck.py imports this module next to pagecheck_rules.py. A foreign set has other front-matter keys, other type
values, another start page, and no meta folder (feedback of the trial on a 44-page Dutch manual, 2026-12-23). The
mapping is in foreignset.py; set-workflow.md, part "Foreign set", gives the rules. --no-meta reads the set with a
default meta in memory and writes no file; --write-meta writes the same meta as a first draft. A finding is a tuple
(file, line, severity, rule, message), as in pagecheck_rules.py. Python standard library only.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from urllib.parse import unquote

import pagecheck_rules as rules
try:
    import foreignset
except ImportError:  # a copy without the mapping reads the front matter as it is
    foreignset = None

TYPE_RULES = "PC-PARTS, PC-SUMMARY, PC-ROLES, PC-SHOT, PC-UNDO, PC-ORDER"  # the rules that need the type of the page
SMALL = {"nl": set("de het een en van je niet op met voor dat die naar bij als ook maar dan wat wordt".split()),
         "en": set("the a an and of you not on with for that to at if also but then what your".split())}
SRC_ALL = re.compile(r"""!\[([^\]]*)\]\(\s*<?([^)\s>]+)|<img\b[^>]*?src=["']([^"']+)["']""", re.I)
NOT_FILE = re.compile(r"^([a-z][a-z0-9+.-]*:|/|#|\{|data:)", re.I)
OWNER_ROUNDS = re.compile(r"\+\s*\d+\s*(owner|eigenaar)", re.I)
SIGNS_HEADING = re.compile(r"^(tekens|symbolen|signs|symbols)\b", re.I)  # legend 'page': the page explains the signs


def read_page(p, meta):
    """Map the front matter of a foreign page, and give the page its type: a type of the list, else the type of
    plan.md, else the type that type_map (or the default map) gives, else 'start' for the start page."""
    p.type_raw, p.renamed, mapped = p.fm.get("type", ""), [], ""
    if foreignset:
        p.fm, p.fm_lines, p.renamed, (_, mapped) = foreignset.map_front_matter(
            p.fm, p.fm_lines, meta.value("fm_map"), meta.value("type_map"), rules.TYPES)
    plan = p.plan_row.get("type", "") if p.plan_row else ""
    start = getattr(meta, "start_file", None) and p.path.resolve() == meta.start_file
    p.type = next((t for t in (p.type_raw, plan, mapped, "start" if start else "") if t in rules.TYPES), "")
    p.start_note = bool(start) and not p.path.name.startswith("index.")  # a start page of another name
    p.plan_type = bool(plan) and not p.type_raw and p.type == plan  # no type in the front matter: plan.md gives it


def page_rules(p, meta):
    """PC-FM for a foreign page (keys to rename, no type), PC-IMG, and PC-PROCESS-IMG."""
    out = []
    if p.renamed:
        out.append(rules.finding(p, p.fm_lines.get(p.renamed[0][1], 1), "error", "PC-FM", "Rename the keys of another "
                                 "set: " + ", ".join(f"'{a}' to '{b}'" for a, b in p.renamed) + " (set-workflow.md, Foreign set)"))
    if p.start_note:
        out.append(rules.finding(p, 1, "warning", "PC-FM", f"No index.md: the run reads {p.path.name} as the start page. "
                                                           "Rename it to index.md, or give --start"))
    if p.plan_type:
        out.append(rules.finding(p, p.fm_lines.get("type", 1), "warning", "PC-FM", f"The type rules use the type '{p.type}' "
                                                                                    "of plan.md"))
    if not p.type and not p.type_raw:
        out.append(rules.finding(p, 1, "error", "PC-FM", f"No type in the front matter or plan.md: {TYPE_RULES} did not run"))
    return out + roles(p, meta) + images(p, meta) + page_images(p, meta) + files(p, meta) + procedure(p, meta) \
        + glossary_terms(p, meta) + glossary_form(p, meta) + tutorial_tools(p, meta) + fact_marks(p, meta)


def roles(p, meta):
    """PC-ROLES: the roles table of a process page."""
    if p.type != "process":
        return []
    cols, status = rules.ROLE_COLUMNS[p.lang], rules.ROLE_STATUS[p.lang]
    table, seen, out = None, [], []
    for n, t in p.prose:
        t = p.lines[n - 1]
        cells = [c.strip(" *").lower() for c in t.strip().strip("|").split("|")] if t.lstrip().startswith("|") else []
        if table is None and cells[:1] == cols[:1] and len(cells) == 3:
            seen.append(" | ".join(cells))
            alias = cells[1] in rules.ROLE_STATUS_ALIASES and cells[2].startswith(cols[2][:10])  # "Nodig", "Wat de rol doet in X"
            if cells[1:] == cols[1:] or cells[2:] == ["what the role brings"] or alias:  # the old en name
                table = n
                if alias and cells[1:] != cols[1:] and cells[2:] != ["what the role brings"]:
                    out.append(rules.finding(p, n, "warning", "PC-ROLES", f"The roles table has the header '{seen[-1]}': "
                                             f"use '{' | '.join(cols)}'"))
        elif table is not None and cells and not set("".join(cells)) <= set("-: "):
            value = cells[1] if len(cells) > 1 else ""
            if value not in status:
                return [rules.finding(p, n, "error", "PC-ROLES", f"Status '{value}' is not one of: {', '.join(status)} "
                                       "(also under another header, such as 'Nodig')")]
            if status[value] == "optional" and (len(cells) < 3 or not cells[2]):
                return [rules.finding(p, n, "error", "PC-ROLES", "An optional role needs what it adds in the third column")]
        elif table is not None and not cells:
            break
    if table is None:
        found = f"; found '{seen[0]}'" if seen else ""
        return [rules.finding(p, p.h1_line, "error", "PC-ROLES", f"The process page has no roles table ({', '.join(cols)}){found}")]
    return out


CHOICE = re.compile(r"\b(een van|één van|one of|either|kies uit|choose from|of|or)\b[^:]*:\s*$", re.I)  # options follow
TWO_ACTIONS = re.compile(r",\s*(en|and)\s+(kies|tik|typ|druk|klik|zet|select|tap|type|press|click)\b", re.I)
SUB_ACTION = re.compile(r"^\s+[-*]\s+(kies|tik|typ|druk|klik|zet|vul|open|select|tap|type|press|click|enter|fill in)\b", re.I)


def procedure(p, meta):
    """PC-STEP-ONE: one action in each step of an adult page (the child rule is PC-CHILD-STEP), and the actions of a
    step as sub-steps a, b, c, not as bullets (language.md). The demo of run 3 had both faults on 8 Dutch pages. Two
    short actions on one screen stay one step ("Kies X en kies Y", Microsoft); a second clause after a comma
    ("Open de klus, en kies ...") is a second step. Bullets under a step that ends with a choice ("Kies een van
    deze:", "Do one of these:") are options, not actions: the reader does one of them (fresh review, finding 7)."""
    if p.fm.get("reader", "").strip().lower() == "child":
        return []
    out, step = [], 0
    for n, t in p.prose:
        if rules.NUMBERED.match(t):
            step = 0 if CHOICE.search(t) else n
            if TWO_ACTIONS.search(re.sub(r"\*\*[^*]+\*\*", "X", t)):
                out.append(rules.finding(p, n, "warning", "PC-STEP-ONE", "The step has two actions: give each action its "
                                                                         "own step (language.md, procedures)"))
        elif step and SUB_ACTION.match(t):
            out.append(rules.finding(p, n, "warning", "PC-STEP-ONE", "An action under a step is a bullet: write the "
                                                                     "actions as sub-steps a, b, c (language.md)"))
            step = 0  # one finding for each step
        elif t.strip() and not t[:1].isspace():
            step = 0
    return out


def glossary_terms(p, meta):
    """PC-TERMS: each term of the glossary page has a row in the Terms table of style.md, so that the other rules
    know it (the demo of run 3 had 'dagenreeks' on the glossary page and not in Terms)."""
    terms = {r.get(k, "").strip().lower() for r in meta.t("style.md", "Terms") for k in ("term_nl", "term_en")} - {""}
    terms |= {r.get(k, "").strip().lower() for r in meta.t("labels.md", "Labels") for k in ("label_nl", "label_en", "proposal")}
    if p.type != "glossary" or not terms:
        return []
    out = []
    for n, t in p.h2 + p.h3:
        if 0 < len(t.split()) <= 4 and t.strip().lower() not in terms:
            out.append(rules.finding(p, n, "warning", "PC-TERMS", f"'{t}' is on the glossary page and not in the Terms "
                                                                  "table of style.md: add the row"))
    return out


def files(p, meta):
    """PC-IMG: each image path of the page exists, relative to the page (the site and the reviewer need the file)."""
    out = []
    for n, t in p.prose:
        for _, a, b in SRC_ALL.findall(p.lines[n - 1]):
            src = unquote((a or b).split("#")[0].split("?")[0])
            site = getattr(meta, "content", p.path.parent)  # a start source names its images as the site page does
            bases = [p.path.parent] + ([site, site / p.lang] if p.rel == "index.md" else [])
            if src and not NOT_FILE.match(src) and not any((b / src).exists() for b in bases):
                out.append(rules.finding(p, n, "error", "PC-IMG-FILE", f"'{src}' does not exist: the path is relative to the page"))
    return out


def _clean(s):
    return re.sub(r"^(\.{1,2}/|/)+", "", s.strip())


def image_row(rows, src, p, meta):
    """Return (row, note) for an image path of a page. An exact path wins, then the path from the content folder,
    then a row whose path ends with the same part. Two rows that match only by the end are not a match: the note
    names them (fresh review, finding 9: 'img/a.png' of one section took the row of another section)."""
    a = _clean(src)
    files = [(r, _clean(r["file"])) for r in rows if r.get("file", "").strip()]
    try:
        root = getattr(meta, "content", None)
        full = (p.path.parent / src.strip()).resolve().relative_to(root.resolve()).as_posix() if root else ""
    except (ValueError, OSError):
        full = ""
    for key in (a, full):
        exact = [r for r, f in files if key and f == key]
        if exact:
            return exact[0], ""
    loose = [r for r, f in files if a.endswith("/" + f) or f.endswith("/" + a) or (full and full.endswith("/" + f))]
    if len({_clean(r["file"]) for r in loose}) > 1:
        return None, " (" + ", ".join(sorted({r["file"].strip() for r in loose})) + " match only by the end: give the full path)"
    return (loose[0], "") if loose else (None, "")


def images(p, meta):
    """PC-IMG: a row in images.md, a legend for signs (on the image, or in the alt text of an illustration), the
    review rounds, and the alt length."""
    out, rows = [], meta.t("images.md", "Images")
    for n, t in p.prose:
        found = list(rules.IMAGE_MD.findall(t))
        for tag in rules.IMAGE_HTML.findall(t):
            src = re.search(r"src=[\"']([^\"']+)", tag)
            alt = re.search(r"alt=[\"']([^\"']*)", tag)
            found += [(alt.group(1) if alt else "", src.group(1))] if src else []
        for alt, src in found:
            row, note = image_row(rows, src, p, meta)
            if row is None:
                out.append(rules.finding(p, n, "error", "PC-IMG", f"Image '{src}' has no row in images.md{note}"))
                continue
            signs, legend = row["signs"].strip().lower(), row["legend"].strip().lower()
            in_alt = row["kind"] == "illustration" and ((legend == "alt" and alt.strip()) or (legend == "page" and any(
                SIGNS_HEADING.match(h) for _, h in p.h2 + p.h3)))  # owner lesson 12; the reviewer runs of 2026-12-24
            if row["kind"] != "decorative" and signs not in ("", "none") and legend not in ("yes", "ja") and not in_alt:
                out.append(rules.finding(p, n, "error", "PC-IMG", f"Image '{src}' has signs and no legend: a legend on the "
                                         "image, or legend 'alt' (the alt text) or 'page' (a heading 'Tekens in de beelden') for an illustration"))
            rounds = re.match(r"\s*(\d+)", row["rounds"])
            if rounds and int(rounds.group(1)) > 2:
                extra = " (a round that the owner asks for counts apart: write '2+1 owner')" \
                    if not OWNER_ROUNDS.search(row["rounds"]) else ""
                out.append(rules.finding(p, n, "error", "PC-IMG", f"Image '{src}' had {rounds.group(1)} review rounds, "
                                         f"2 at most{extra}"))
            if len(alt) > 155:
                out.append(rules.finding(p, n, "error", "PC-IMG", f"Alt text has {len(alt)} characters, 155 at most"))
    return out


def page_images(p, meta):
    """PC-IMG: an image is in the language of the page (the row of images.md has lang). PC-PROCESS-IMG: a process
    page of a manual shows the diagram of its process (diagram.py)."""
    table = meta.t("images.md", "Images")
    rows = {r["file"].strip().lstrip("./"): r for r in table}
    src_re = re.compile(r"""!\[[^\]]*\]\(\s*<?([^)\s>]+)|src=\{?["']([^"']+)""")
    out, raw = [], [(n, a or b) for n, t in p.prose for a, b in src_re.findall(t)]
    srcs = [(n, _clean(s)) for n, s in raw]
    for n, s in raw:
        row, src = image_row(table, s, p, meta)[0], _clean(s)
        if row and row.get("lang") and row["lang"].strip().lower().split("-")[0] != p.lang:
            out.append(rules.finding(p, n, "error", "PC-IMG", f"'{src}' is in '{row['lang']}', the page in '{p.lang}': "
                                                             "crop it again with replace (image-rules.md)"))
    if p.type == "process" and p.audience == "end-user" and not p.translated and not any(
            src.endswith(".svg") or rows.get(src.split("/")[-1], {}).get("kind") == "diagram"
            or any(src.endswith("/" + f) and r["kind"] == "diagram" for f, r in rows.items() if f) for _, src in srcs):
        out.append(rules.finding(p, 1, "error", "PC-PROCESS-IMG", "A process page shows the diagram of its process"))
    return out


def label_rules(meta):
    """PC-LABELS on labels.md: each label has a Dutch label or a Dutch proposal (step 3). The release needs the
    Dutch label of the product: a proposal that the product does not show yet blocks it."""
    langs = set(meta.listv("languages")) | {meta.value("source_language")}
    if meta.profile != "end-user" or "nl" not in langs:
        return []
    f, out = meta.file("labels.md"), []
    for r in meta.t("labels.md", "Labels"):
        if r.get("proposal") and r["proposal"] == r["label_en"] and (r.get("status") or "").strip() != "en":
            out.append(rules.finding(f, r["_line"], "warning", "PC-LABELS", f"The proposal of '{r['label_en']}' is the English "
                                     "label: give a Dutch proposal, or status 'en' when the label stays English on purpose"))
        if r["label_nl"] or (r.get("status") or "").strip() == "en":
            continue
        if not r.get("proposal"):
            out.append(rules.finding(f, r["_line"], "error", "PC-LABELS", f"'{r['label_en']}' has no Dutch label: "
                                                                           "write a Dutch proposal in 'proposal'"))
        elif meta.run in ("pre", "release"):
            out.append(rules.finding(f, r["_line"], "error", "PC-LABELS", f"'{r['label_en']}' has only the proposal "
                                     f"'{r['proposal']}': the release needs the Dutch label of the product"))
    return out


# The default meta (--no-meta, --write-meta) ---------------------------------------

def _table(title, cols, rows):
    head = f"## {title}\n\n| {' | '.join(cols)} |\n|{'---|' * len(cols)}\n"
    return head + "".join("| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |\n" for r in rows) + "\n"


def default_meta(files, content, profile, parse, start=None):
    """Return {file name: text} of a default meta for the pages: style.md with the language of the pages, plan.md with
    one row for each page, an empty labels.md, and images.md with one row for each image. Nothing is written."""
    words, plan, images_rows, seen = Counter(), [], [], set()
    audience = "end-user" if profile == "end-user" else "developer"
    for f in files:
        lines = f.read_text(encoding="utf-8-sig").splitlines()
        _, fm, at, _, body = parse(lines)
        if foreignset:
            fm, at, _, (raw, mapped) = foreignset.map_front_matter(fm, at, "", "", rules.TYPES)
        else:
            raw, mapped = fm.get("type", ""), ""
        is_start = start is not None and f.resolve() == start
        kind = next((t for t in (raw, mapped, "start" if is_start else "") if t in rules.TYPES), "")
        title = fm.get("title") or (foreignset.h1_title(lines, body)[1] if foreignset else "")
        try:
            rel = f.resolve().relative_to(content.resolve()).as_posix()
        except ValueError:
            rel = f.name
        section = rel.split("/")[0] if "/" in rel else ""
        plan.append([rel, kind, title, section, audience, fm.get("owner", ""), rules.TYPES.get(kind, ""), "",
                     fm.get("status", ""), ""])
        for t in lines[body:]:
            words.update(w for w in re.findall(r"[a-z]+", t.lower()) if w in SMALL["nl"] | SMALL["en"])
            for alt, a, b in SRC_ALL.findall(t):
                name = re.sub(r"^(\.{1,2}/)+", "", a or b)
                if name in seen or NOT_FILE.match(name):
                    continue
                seen.add(name)
                guess = "diagram" if name.endswith(".svg") else "screenshot" if re.search(r"screen|-2x|@2x", name) else "illustration"
                images_rows.append([name, guess, "", alt, "", "", "", "", "", ""])
    lang = "nl" if sum(words[w] for w in SMALL["nl"]) > sum(words[w] for w in SMALL["en"]) else "en"
    langs = [lang] + sorted(d.name for d in content.iterdir() if d.is_dir() and d.name in ("nl", "en") and d.name != lang)
    return {
        "style.md": "# Style\n\nA default meta of pagecheck.py for a set without meta files.\n\n"
                    + _table("Decisions", ["key", "value"], [["source_language", lang], ["languages", ", ".join(langs)]]),
        "plan.md": "# Plan\n\n" + _table("Pages", ["path", "type", "title", "section", "audience", "owner", "writer",
                                                    "process", "status", "old_paths"], plan),
        "labels.md": "# Labels\n\n" + _table("Labels", ["label_nl", "label_en", "screen", "source", "status", "proposal"], []),
        "images.md": "# Images\n\n" + _table("Images", ["file", "kind", "signs", "alt", "legend", "source", "rounds",
                                                         "verdict", "captured", "lang"], images_rows),
    }


def no_meta(args, name, content, page_files, parse, start_file, error):
    """Return the texts of the default meta for --no-meta and --write-meta, or None for a run with a meta folder."""
    if not (args.no_meta or args.write_meta):
        return None
    if name not in ("page", "absolutes"):
        raise error("--no-meta and --write-meta work with the page run only: the plan and release rules need the meta "
                    "files of the owner")
    if args.no_meta:
        print("pagecheck: no meta folder: the run uses a default meta in memory (--no-meta). Not in scope: the plan, "
              "label, question-set, and release rules", file=sys.stderr)
    return default_meta(page_files(args.paths, content), content, args.profile, parse,
                        start_file.resolve() if start_file else None)


def write_meta(folder, texts):
    """--write-meta: write the default meta as a first draft. An existing file stays as it is."""
    folder.mkdir(parents=True, exist_ok=True)
    done = []
    for name, text in texts.items():
        if (folder / name).exists():
            print(f"pagecheck: kept {folder / name}: the file exists", file=sys.stderr)
        else:
            (folder / name).write_text(text, encoding="utf-8")
            done.append(name)
    return done


def summary(found, examples=3):
    """--summary: one line for each rule and severity with the count and the number of pages, and the first examples."""
    groups = {}
    for f in found:
        groups.setdefault((f[3], f[2]), []).append(f)
    out = []
    for (rule, sev), hits in sorted(groups.items(), key=lambda x: (x[0][1] != "error", -len(x[1]), x[0][0])):
        out.append(f"{rule} {sev}: {len(hits)} on {len({h[0] for h in hits})} file(s)")
        out += [f"  {h[0]}:{h[1]}: {h[4]}" for h in hits[:examples]]
    untyped = {f[0] for f in found if f[3] == "PC-FM" and f[4].startswith("No type in the front matter")}
    if untyped:  # fresh review, finding 4: the total that a writer needs before the type rules can run
        out.append(f"Pages without a type: {len(untyped)} ({TYPE_RULES} did not run on them)")
    return out


# Set-level output: PC-FM per key, --max-per-rule ---------------------------------

MAX_PER_RULE = 0  # pagecheck.py sets it from --max-per-rule; 0 is no cap
FM_MISSING = re.compile(r"^Front matter has no (.+)$")


def group_fm(found, least=4):
    """PC-FM: a key that is missing on 4 pages or more gives one finding with the page count, not one line for each
    page (feedback B-5 of the trial: 44 pages gave 44 lines for the same key). A key of fewer pages stays on its page."""
    pages = {}
    for f in found:
        m = FM_MISSING.match(f[4]) if f[3] == "PC-FM" else None
        for key in re.findall(r"'([^']+)'", m.group(1)) if m else []:
            pages.setdefault(key, []).append(f)
    many = {k for k, v in pages.items() if len(v) >= least}
    if not many:
        return found
    out = []
    for f in found:
        m = FM_MISSING.match(f[4]) if f[3] == "PC-FM" else None
        if not m:
            out.append(f)
            continue
        rest = [k for k in re.findall(r"'([^']+)'", m.group(1)) if k not in many]
        if rest:
            out.append(f[:4] + ("Front matter has no " + ", ".join(f"'{k}'" for k in rest),))
    for key in sorted(many):
        hits = pages[key]
        names = ", ".join(h[0] for h in hits[:3])
        out.append((hits[0][0], hits[0][1], "error", "PC-FM", f"Front matter has no '{key}' on {len(hits)} pages "
                                                              f"({names}, ...): add the key to each page"))
    return out


def output(found, fmt):
    """The text lines of the run: the summary, or one line for each finding with at most MAX_PER_RULE for each rule."""
    if fmt == "summary":
        return summary(found)
    lines, seen = [], Counter()
    for f, n, s, r, m in found:
        seen[r] += 1
        if not MAX_PER_RULE or seen[r] <= MAX_PER_RULE:
            lines.append(f"{f}:{n}: {s.upper()} {r} {m}")
    lines += [f"{r}: {c - MAX_PER_RULE} more finding(s) not shown (--max-per-rule {MAX_PER_RULE})"
              for r, c in seen.items() if MAX_PER_RULE and c > MAX_PER_RULE]
    return lines


# Glossary, tools of a tutorial, and facts without a marker -----------------------

GLOSS_HEAD = re.compile(r"^\|\s*\**(term|term_nl|term_en|begrip|woord|word|naam)\**\s*\|", re.I)
GLOSS_WARN, GLOSS_MAX = 400, 500  # lines: split the glossary before the 500-line cap of a file


def glossary_form(p, meta):
    """PC-GLOSS-FORM: a glossary entry is a heading ('### Term'), never a table row, because the page builder gives an
    id only to a heading, and a link to the term needs that id (owner, trial manual, 2026-12-24). PC-GLOSS-SIZE: a
    glossary near 500 lines is split, by letter (begrippen/a-k.md, begrippen/l-z.md) or by topic page."""
    if p.type != "glossary":
        return []
    out = [rules.finding(p, n, "error", "PC-GLOSS-FORM", "A glossary entry is a heading ('### Term'), not a table row: "
                                                         "the site gives an id only to a heading, so a link to the term needs it")
           for n, t in p.prose if GLOSS_HEAD.match(t.strip())][:1]
    size = len(p.lines)
    if size > GLOSS_WARN:
        out.append(rules.finding(p, 1, "error" if size > GLOSS_MAX else "warning", "PC-GLOSS-SIZE", f"The glossary has "
                                 f"{size} lines: split it by letter (a-k, l-z) or by topic, one page for each part, and "
                                 "keep each link to a term on its new page"))
    return out


SHELL = re.compile(r"^\s*(```|~~~)\s*(sh|bash|shell|console|zsh|powershell|pwsh|ps1?|cmd|bat|terminal)\b", re.I)
BUILTIN = {"cd", "ls", "dir", "mkdir", "cp", "mv", "rm", "echo", "export", "set", "cat", "type", "pwd", "sudo", "exit"}
INSTALL = re.compile(r"\b(install|installeer|installeren|plugin add|add-plugin|brew|winget|choco|apt(-get)?|pip3?|npm i|"
                     r"npx|dotnet tool|go install|cargo install)\b", re.I)
PREP = re.compile(r"^(voorbereiding|wat je nodig hebt|wat u nodig hebt|what you need|before you (begin|start)|"
                  r"prerequisites|vereisten)\b", re.I)
TOOL_WORDS = re.compile(r"\b(plugin|plug-in|extensie|extension|cli|terminal|opdrachtregel|command line)\b", re.I)
NEEDS_TOOL = re.compile(r"\b(plugins?|plug-ins?|extensies?|extensions?|cli|terminal|app|programma|program|tool|"
                        r"geïnstalleerd|installed|software)\b", re.I)  # the preparation names a tool to install
DEFINES = re.compile(r"\b(is een|is a|is an|zijn|are|betekent|means)\b|\*\*[^*]+\*\*\s*:|\]\([^)]*(begrippen|glossary)", re.I)


def tutorial_tools(p, meta):
    """PC-TOOL: a tutorial or quickstart explains each tool that it needs (what the tool is, what a plugin is) before
    its first command, and gives the install command (owner, trial manual, 2026-12-24: all 3 jargon runs found this
    blocking). Warnings: the reviewer of the jargon test decides. A command without its tool explained is a finding
    of the profile end-user only: a developer knows curl or git."""
    if p.type not in ("tutorial", "quickstart"):
        return []
    out, before, fence, said, prep, in_prep, needs = [], [], None, set(), None, False, False
    has_install = False
    for n, t in p.body():
        s = t.strip()
        if fence:
            if s.startswith(fence):
                fence = None
            elif fence_shell and s and not said & {"_cmd"}:
                word = re.sub(r"^[$>]\s*", "", s).split()[:1]
                tool = word[0].lower() if word else ""
                if tool and tool not in BUILTIN and meta.profile == "end-user" and not any(tool in b.lower() for b in before):
                    out.append(rules.finding(p, n, "warning", "PC-TOOL", f"'{tool}' runs here and the page does not "
                                             "say what it is: explain the tool in a sentence before its first command"))
                said.add("_cmd")
            has_install |= bool(fence_shell and INSTALL.search(s))
            continue
        if s.startswith(("```", "~~~")):
            fence, fence_shell = s[:3], bool(SHELL.match(s))
            said.discard("_cmd")
            continue
        if s.startswith("#"):
            in_prep = bool(PREP.match(s.lstrip("#").strip()))
            prep = n if in_prep else prep
        elif in_prep and (NEEDS_TOOL.search(rules.CODE_SPAN.sub(" x ", s)) or "`" in s):
            needs = True
        has_install |= bool(INSTALL.search(s)) and "](" in s  # a link to the install page counts
        before.append(s)
        m = TOOL_WORDS.search(rules.CODE_SPAN.sub(" ", s)) if not s.startswith("#") else None
        if m and m.group(1).lower() not in said:
            said.add(m.group(1).lower())
            if not DEFINES.search(s):
                out.append(rules.finding(p, n, "warning", "PC-TOOL", f"First use of '{m.group(1)}': say what it is in "
                                         "this sentence, or link it to the glossary"))
    if prep and needs and not has_install:
        out.append(rules.finding(p, prep, "warning", "PC-TOOL", "The preparation names what the reader needs and gives no "
                                 "install command: give the command of each tool, or a link to its install page"))
    return out


CLAIM = re.compile(r"\b(v?\d+\.\d+(\.\d+)?|\d+\s?(%|mb|gb|kb|ms|sec|seconds?|seconden|minuten|minutes?|dagen|days?|uur|"
                   r"hours?|euro|users?|gebruikers)|€\s?\d+|\$\s?\d+|gratis|free|ondersteunt|supports?|vereist|requires?|"
                   r"maximaal|at most|limiet|limit)\b", re.I)


def fact_marks(p, meta):
    """PC-FACT (warning): a sentence with the name of another product (names of style.md) and a claim (a version, a
    number with a unit, a price, 'supports', 'requires') in the same sentence or table cell, and no fact marker. The
    own product is the first name of 'names' and the name in applies_to. A list number and a code span are no claim."""
    listed = meta.listv("names")
    own = {w.lower() for w in re.findall(r"[A-Za-z][\w-]+", p.fm.get("applies_to", "") + " " + " ".join(listed[:1]))}
    names = [x for x in listed[1:] if x and not ({w.lower() for w in x.split()} & own)]
    if not names:
        return []
    out = []
    for n, t in p.prose:
        if rules.FACT.search(p.lines[n - 1]) or (n < len(p.lines) and rules.FACT.search(p.lines[n])) \
                or t.lstrip().startswith(("!", "#", "<")):
            continue
        plain = re.sub(r"^\s*(\d+[.)]|[-*])\s+", "", rules.CODE_SPAN.sub(" ", re.sub(r"\]\([^)]*\)", "]", t)))
        parts = [s for cell in plain.split("|") for s in re.split(r"(?<=[.!?])\s+", cell)]
        name = next((x for s in parts for x in names if re.search(rf"\b{re.escape(x)}\b", s) and CLAIM.search(s)), None)
        if name:
            out.append(rules.finding(p, n, "warning", "PC-FACT", f"A claim about '{name}' has no fact marker: add "
                                     "<!-- fact:Fn --> and its row in facts.md, or remove the claim"))
    return out
