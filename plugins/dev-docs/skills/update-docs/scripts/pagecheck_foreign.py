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
        + glossary_terms(p, meta)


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


TWO_ACTIONS = re.compile(r",\s*(en|and)\s+(kies|tik|typ|druk|klik|zet|select|tap|type|press|click)\b", re.I)
SUB_ACTION = re.compile(r"^\s+[-*]\s+(kies|tik|typ|druk|klik|zet|vul|open|select|tap|type|press|click|enter|fill in)\b", re.I)


def procedure(p, meta):
    """PC-STEP-ONE: one action in each step of an adult page (the child rule is PC-CHILD-STEP), and the actions of a
    step as sub-steps a, b, c, not as bullets (language.md). The demo of run 3 had both faults on 8 Dutch pages. Two
    short actions on one screen stay one step ("Kies X en kies Y", Microsoft); a second clause after a comma
    ("Open de klus, en kies ...") is a second step."""
    if p.fm.get("reader", "").strip().lower() == "child":
        return []
    out, step = [], 0
    for n, t in p.prose:
        if rules.NUMBERED.match(t):
            step = n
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


def images(p, meta):
    """PC-IMG: a row in images.md, a legend for signs (on the image, or in the alt text of an illustration), the
    review rounds, and the alt length."""
    out, rows = [], meta.t("images.md", "Images")
    clean = lambda s: re.sub(r"^(\.{1,2}/|/)+", "", s.strip())
    for n, t in p.prose:
        found = list(rules.IMAGE_MD.findall(t))
        for tag in rules.IMAGE_HTML.findall(t):
            src = re.search(r"src=[\"']([^\"']+)", tag)
            alt = re.search(r"alt=[\"']([^\"']*)", tag)
            found += [(alt.group(1) if alt else "", src.group(1))] if src else []
        for alt, src in found:
            a = clean(src)
            row = next((r for r in rows if r["file"] and (a == clean(r["file"]) or a.endswith("/" + clean(r["file"]))
                                                           or clean(r["file"]).endswith("/" + a))), None)
            if row is None:
                out.append(rules.finding(p, n, "error", "PC-IMG", f"Image '{src}' has no row in images.md"))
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
    rows = {r["file"].strip().lstrip("./"): r for r in meta.t("images.md", "Images")}
    src_re = re.compile(r"""!\[[^\]]*\]\(\s*<?([^)\s>]+)|src=\{?["']([^"']+)""")
    out, srcs = [], [(n, re.sub(r"^(\.{1,2}/|/)+", "", a or b)) for n, t in p.prose for a, b in src_re.findall(t)]
    for n, src in srcs:
        row = next((r for f, r in rows.items() if f and (src == f or src.endswith("/" + f))), None)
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
    return out
