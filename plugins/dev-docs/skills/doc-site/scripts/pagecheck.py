#!/usr/bin/env python3
"""pagecheck: the page, set, plan, and release checks of a doc set (dev-docs).

Usage:
    python3 pagecheck.py --profile end-user|developer [--meta DIR | --no-meta] [--content DIR]
                         [--plan | --release [--pre] | --list-absolutes] [--start FILE] [--write-meta DIR]
                         [--today YYYY-MM-DD] [--format text|json] [--summary] [PATH ...]

Runs:
    (no run option)   The page run (step 7): the page, word, and set rules.
    --plan            The plan rules on plan.md (step 4).
    --release --pre   Before the G-release question: the plan and page rules, PC-DRIFT,
                      the G-plan part of PC-APPROVE, and the fact quotes of verify.md.
    --release         After the yes: also the G-release part of PC-APPROVE and PC-STATUS.
    --list-absolutes  Each line with always, never, altijd, or nooit, for the rule cases
                      reviewer. This run reports nothing as an error.

The plan run also checks the question set of task-test.md (PC-TASKS). The page run of the
whole set also runs each search of the question set on its answer page (PC-SEARCH).

--meta is the meta folder (default docs/_meta/manual or docs/_meta/developer). --content is the
content folder: docs-site/src/content/docs when it exists, else docs/manual or docs/developer.
--start is the source of the start page (default docs/<set>/index.md): with the pages in the site,
the run checks it instead of the index.mdx that the site makes. PATH is a page or a folder of pages.
A set that doc-manual did not make: --no-meta, --write-meta, and --summary (pagecheck_foreign.py, set-workflow.md).

The script reads the meta tables (style-template.md) and the front matter (page-types.md). The rules
are in pagecheck_rules.py and pagecheck_readers.py in the same folder. The script only reports. Python
standard library only. Exit code: 0 pass, 1 errors, 2 bad usage or a missing file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
try:
    import pagecheck_rules as rules  # noqa: E402
except ImportError:  # a SKILL.md that names pagecheck.py must also name pagecheck_rules.py
    print("pagecheck: pagecheck_rules.py must be in the folder of pagecheck.py", file=sys.stderr)
    sys.exit(2)
try:
    import pagecheck_readers as readers  # noqa: E402
except ImportError:  # an older copy without the reader rules: the run says so (PC-SETUP)
    readers = None
try:
    import pagecheck_foreign as foreign  # noqa: E402
except ImportError:  # a SKILL.md that names pagecheck.py must also name pagecheck_foreign.py
    print("pagecheck: pagecheck_foreign.py must be in the folder of pagecheck.py", file=sys.stderr)
    sys.exit(2)

# The columns of each meta table, in order (style-template.md, "Machine format"). A column with "?" is
# optional: a table can leave out the optional columns at its end, so that older meta files stay valid.
TABLES = {
    "style.md": {"Decisions": ["key", "value"],
                 "Terms": ["term_nl", "term_en", "definition", "explain", "banned"],
                 "Domain rules": ["id", "rule"],
                 "Open decisions": ["id", "question", "owner", "date", "status"],
                 "Try-it servers": ["url", "sandbox"], "Design": ["key", "value"]},
    "plan.md": {"Pages": ["path", "type", "title", "section", "audience", "owner", "writer", "process",
                          "status", "old_paths", "reader?", "translate?", "track?"],
                "Roles": ["id", "title", "page"], "Processes": ["id", "title", "page"],
                "Subtopics": ["id", "title", "section", "used_by", "methods"]},
    "labels.md": {"Labels": ["label_nl", "label_en", "screen", "source?", "status?", "proposal?"]},
    "facts.md": {"Facts": ["id", "fact", "url", "fetched", "condition"]},
    "images.md": {"Images": ["file", "kind", "signs", "alt", "legend", "source", "rounds", "verdict", "captured?", "lang?"]},
    "task-test.md": {"Questions": ["id", "audience", "kind", "question", "answer_page", "answer_step", "search"],
                     "Coverage": ["feature", "source", "page", "open"], "Synonyms": ["word", "synonyms", "lang?"]},
    "approvals.md": {"Approvals": ["date", "gate", "scope", "words", "ref"]},
    "verify.md": {"Run": ["key", "value"], "Reviewers": ["reviewer", "verdict", "findings"],
                  "Facts": ["id", "verdict", "quote", "fetched"]},
}
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
EMAIL = re.compile(r"(?<![\w.+@-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}(?![\w.-]*\w)")
PHONE = re.compile(r"(?<![\w/.-])(?:\+\d{1,3}[\s.-]?(?:\(0\)\s?)?|00\d{2}[\s.-]?|\(0\d{1,3}\)\s?|0)\d(?:[\s.-]?\d){6,10}(?![\w/:.-]*\d)")
DATE = re.compile(r"\d{1,4}[-./]\d{1,2}[-./]\d{1,4}")  # PC-CONTACT: a date is no phone number
SRC = re.compile(r"""!\[[^\]]*\]\(\s*<?([^)\s>]+)|src=\{?["']([^"']+)""")
INLINE = re.compile(r"(`+)[^`]*?\1|<!--.*?-->|\{/\*.*?\*/\}")


class UsageError(Exception):
    """Bad usage or a missing file. The script exits with code 2."""


def split_row(line):
    """Return the cells of one Markdown table row. An escaped pipe stays in its cell."""
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [c.strip().replace("\\|", "|").strip("`").strip() for c in re.split(r"(?<!\\)\|", line)]


def read_tables(text, spec, name):
    """Return {table name: [row dict]} for each table of spec. A table that is not there is empty."""
    out, lines = {t: [] for t in spec}, text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"##\s+(.+?)\s*$", line)
        if not m or m.group(1) not in spec:
            continue
        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines) or not lines[j].lstrip().startswith("|"):
            continue
        need, extra = [c for c in spec[m.group(1)] if not c.endswith("?")], [c[:-1] for c in spec[m.group(1)] if c.endswith("?")]
        cols = split_row(lines[j])
        base = [c for c in cols if not re.fullmatch(r"(section|banned)_[a-z]{2,3}(-[A-Z]{2})?", c)]  # one for each language
        if base[:len(need)] != need or base[len(need):] != extra[:len(base) - len(need)]:
            raise UsageError(f"{name}: the table '{m.group(1)}' needs the columns {' | '.join(need + extra)}"
                             + (" (the last ones are optional)" if extra else ""))
        for k in range(j + 2, len(lines)):
            if not lines[k].lstrip().startswith("|"):
                break
            cells = split_row(lines[k]) + [""] * len(cols)
            out[m.group(1)].append(dict(zip(cols, cells), _line=k + 1))
    return out


class Meta:
    """The meta tables of a set, and the settings of the run."""

    def __init__(self, folder, profile, run, today, required, texts=None):
        self.folder, self.profile, self.run, self.today = folder, profile, run, today
        here, self.default, self.start_file = folder.resolve(), texts is not None, None
        self.root = here.parents[2] if here.parent.name == "_meta" and len(here.parents) > 2 else pathlib.Path.cwd()
        self.tables, self.seen_sections, self.bad = {}, set(), {}
        if texts is None and required and not folder.is_dir():
            raise UsageError(f"missing meta folder: {folder}: give --meta, or --no-meta for a review of a set without "
                             "meta files (set-workflow.md, Foreign set)")
        for name, spec in TABLES.items():
            path = folder / name
            text = texts.get(name) if texts is not None else path.read_text(encoding="utf-8") if path.is_file() else None
            if text is None:
                if name in required:
                    raise UsageError(f"missing file: {path}" + (" (an empty Labels table is valid)" if name == "labels.md" else ""))
                self.tables.update({(name, t): [] for t in spec})
                continue
            try:
                found = read_tables(text, spec, str(path))
            except UsageError as e:
                if name != "task-test.md":  # an old question set is a finding of PC-TASKS, not a stop
                    raise
                self.bad[name], found = str(e), {t: [] for t in spec}
            for t, rows in found.items():
                self.tables[(name, t)] = rows
        self.decisions = {r["key"]: r["value"] for r in self.t("style.md", "Decisions")}
        self.decisions["source_language"] = self.value("source_language").lower().split("-")[0] or "en"
        if self.value("source_language") not in ("nl", "en"):
            raise UsageError("style.md: source_language must be nl or en")
        self.git_date = git_date if git_ok(folder) else None

    def t(self, name, table):
        return self.tables[(name, table)]

    def file(self, name):
        return str(self.folder / name)

    def value(self, key):
        return self.decisions.get(key, "").strip()

    def listv(self, key):
        return rules.items(self.value(key))

    def langmap(self, key):
        """Read a value of the form 'nl=kies, en=select'."""
        return dict(x.split("=", 1) for x in self.listv(key) if "=" in x)


def parse_front_matter(lines):
    """Read flat front matter: one 'key: value' on each line. Return (present, fm, lines of keys, bad lines, body)."""
    if not lines or lines[0].strip() != "---":
        return False, {}, {}, [], 0
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return False, {}, {}, [], 0
    fm, at, bad = {}, {}, []
    for k in range(1, end):
        line = lines[k]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not m:
            bad.append(k + 1)
            continue
        value = m.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fm[m.group(1)], at[m.group(1)] = value, k + 1
    return True, fm, at, bad, end + 1


class Page:
    """One page: front matter, code blocks, headings, and the prose lines without code."""

    def __init__(self, path, content, meta):
        self.path, self.name = path, str(path)
        self.lines = path.read_text(encoding="utf-8-sig").splitlines()
        self.has_fm, self.fm, self.fm_lines, self.fm_bad, self.start = parse_front_matter(self.lines)
        try:
            rel = path.resolve().relative_to(content.resolve()).as_posix()
        except ValueError:
            raise UsageError(f"{path} is outside the content folder {content}: give --content") from None
        parts, source = rel.split("/"), meta.value("source_language")
        has_lang = len(parts) > 1 and parts[0] in (meta.listv("languages") or ["nl", "en"])
        self.lang = parts[0] if has_lang else source
        self.rel = "/".join(parts[1:]) if has_lang else rel
        self.translated = self.lang != source
        self.plan_row = next((r for r in meta.t("plan.md", "Pages")
                              if rules.stem(r["path"]) == rules.stem(self.rel)), None)
        foreign.read_page(self, meta)  # the keys and the type of a foreign front matter (set-workflow.md)
        self.status = self.fm.get("status", "")
        self.audience = (rules.items(self.fm.get("audience", "")) or [meta.profile])[0]
        self.code, self.blocks, fence, opened = [False] * len(self.lines), [], None, 0
        comment, in_comment = [False] * len(self.lines), False
        for i, line in enumerate(self.lines):
            if i < self.start:
                continue
            if fence is None and (in_comment or ("<!--" in line and "-->" not in line.split("<!--")[-1])):
                comment[i] = True  # a comment of more than one line is not prose
                in_comment = "-->" not in line or line.rfind("<!--") > line.rfind("-->")
                continue
            m = FENCE.match(line)
            if fence is None and m:
                fence, opened = m.group(1), i + 1
            elif fence is not None and m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                    and not line.strip()[len(m.group(1)):].strip():
                self.code[i], fence = True, None
                self.blocks.append((opened, i + 1))
            self.code[i] = self.code[i] or fence is not None
        self.prose = [(n, INLINE.sub(lambda m: " " * len(m.group()), t)) for n, t in self.body()
                      if not self.code[n - 1] and not comment[n - 1]]
        heads = [(n, len(m.group(1)), re.sub(r"\s*(\{#[^}]*\}|#+)\s*$", "", m.group(2)).strip())
                 for n, t in self.prose if (m := re.match(r"(#{1,3})\s+(.+)$", t))]
        h1 = next(((n, t) for n, lvl, t in heads if lvl == 1), (1, ""))
        self.h1_line, self.h1 = h1
        self.h2 = [(n, t) for n, lvl, t in heads if lvl == 2]
        self.h3 = [(n, t) for n, lvl, t in heads if lvl == 3]
        self.title = self.fm.get("title") or self.h1

    def body(self):
        return [(i + 1, self.lines[i]) for i in range(self.start, len(self.lines))]


# Plan rules (run L) and release rules (run R) ---------------------------------

def plan_rules(meta):
    """PC-PLAN-TYPE, PC-PLAN-ORDER, PC-PLAN-SUB."""
    f, out, pages = meta.file("plan.md"), [], meta.t("plan.md", "Pages")
    for r in pages:
        if r["type"] not in rules.TYPES:
            out.append(rules.finding(f, r["_line"], "error", "PC-PLAN-TYPE", f"type '{r['type']}' is not in the type list"))
        elif r["writer"] != rules.TYPES[r["type"]]:
            out.append(rules.finding(f, r["_line"], "error", "PC-PLAN-TYPE",
                               f"The writer of '{r['type']}' is {rules.TYPES[r['type']]}, not '{r['writer']}'"))
    index = {rules.stem(r["path"]): i for i, r in enumerate(pages)}
    firsts = [min([index[rules.stem(r["page"])] for r in meta.t("plan.md", table) if rules.stem(r["page"]) in index], default=None)
              for table in ("Roles", "Processes")]
    if None not in firsts and firsts[0] < firsts[1]:
        out.append(rules.finding(f, pages[firsts[0]]["_line"], "error", "PC-PLAN-ORDER",
                           "A roles page comes before the first process page: put the process first"))
    process_pages = {rules.stem(x["page"]) for x in meta.t("plan.md", "Processes")}
    proc_sections = {r["section"] for r in pages if rules.stem(r["path"]) in process_pages}
    for sub in meta.t("plan.md", "Subtopics"):
        methods = int(sub["methods"]) if sub["methods"].isdigit() else 0
        if len(rules.items(sub["used_by"])) >= 2 and methods >= 2 and (
                not sub["section"] or sub["section"] in proc_sections
                or sub["section"] not in {r["section"] for r in pages}):
            out.append(rules.finding(f, sub["_line"], "error", "PC-PLAN-SUB", f"Subtopic '{sub['id']}' needs a section of its own"))
    banned = {w.lower(): r["term_nl"] or r["term_en"] for r in meta.t("style.md", "Terms") for w in rules.items(r["banned"])}
    for r in pages:  # PC-PLAN-SECTION: a section name is the sidebar group of the site, so it uses the terms
        if hit := next((w for w in banned if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", r["section"], re.I)), None):
            out.append(rules.finding(f, r["_line"], "error", "PC-PLAN-SECTION",
                                     f"Section '{r['section']}' has the banned word '{hit}': use the term '{banned[hit]}'"))
    return out + dropped_features(meta) + (readers.plan_rules(meta) if readers else [])


def dropped_features(meta):
    """PC-COVER: a feature of the committed task-test.md stays in Coverage, so no topic drops out silently."""
    path = meta.folder / "task-test.md"
    if not path.is_file() or not git_ok(meta.folder):
        return []
    old = subprocess.run(["git", "-C", str(meta.folder), "show", f"HEAD:./{path.name}"], capture_output=True, text=True)
    if old.returncode:
        return []
    try:
        before = read_tables(old.stdout, {"Coverage": TABLES["task-test.md"]["Coverage"]}, path.name)["Coverage"]
    except UsageError:
        return []
    now = {rules.norm(r["feature"]) for r in meta.t("task-test.md", "Coverage")}
    return [rules.finding(str(path), 1, "error", "PC-COVER", f"'{r['feature']}' left the Coverage table: keep the row "
                          "with a page or an OPEN-n row") for r in before if rules.norm(r["feature"]) not in now]


def contact(p, meta):
    """PC-CONTACT: an e-mail address or a phone number on a public page needs a G-contact yes (DR-66)."""
    key = lambda s: re.sub(r"[\s().-]", "", s.lower().removeprefix("tel:").removeprefix("mailto:"))
    yes = {key(r["scope"]): rules.is_yes(r["words"]) for r in meta.t("approvals.md", "Approvals") if r["gate"] == "G-contact"}
    out = []
    for n, line in [(n, p.lines[n - 1]) for n, _ in p.prose] + [(1, p.fm.get("description", ""))]:
        line = re.sub(r"<!--.*?-->|\{/\*.*?\*/\}|(`+)[^`]*?\1", " ", line)  # comments and inline code are not shown as text
        for m in [*EMAIL.finditer(line), *(x for x in PHONE.finditer(line) if not DATE.fullmatch(x.group().strip()))]:
            if re.search(r"\bexample\.(com|org|net)$", m.group(), re.I) or yes.get(key(m.group())):
                continue  # PC-EXAMPLE reports an example domain
            out.append(rules.finding(p, n, "error", "PC-CONTACT", f"'{m.group()}' is contact data: it needs a G-contact "
                                                                 "row with a yes in approvals.md (gates.md)"))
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
                out.append(rules.finding(p, s, "error", "PC-CODE", "A code block needs an intro sentence that ends with ':'"))
        if not p.fm.get("samples_tested"):
            out.append(rules.finding(p, 1, "error", "PC-CODE", "A page with code needs 'samples_tested' (the CI job or 'no')"))
    if p.type == "quickstart":
        h = {t: n for n, t in reversed(p.h2)}
        auth, req = h.get(rules.HEADINGS["quickstart"][p.lang][0]), h.get(rules.HEADINGS["quickstart"][p.lang][1])
        if req and (not auth or req < auth):
            out.append(rules.finding(p, req, "error", "PC-QS", "The first request comes before the authentication"))
        if req:
            nxt = min([n for n, _ in p.h2 if n > req] or [len(p.lines) + 1])
            first = next((s for s, _ in p.blocks if req < s < nxt), None)
            if first is None:
                out.append(rules.finding(p, req, "error", "PC-QS", "The first request section has no request block"))
            elif not any(s > first for s, _ in p.blocks):
                out.append(rules.finding(p, req, "error", "PC-QS", "No response block follows the request block"))
    return out


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def release_rules(pages, meta):
    """PC-DRIFT and PC-APPROVE."""
    out, run = [], {r["key"]: r["value"] for r in meta.t("verify.md", "Run")}
    verify = meta.file("verify.md")
    if run.get("style_hash", "").lower() != sha256(meta.folder / "style.md"):
        out.append(rules.finding(verify, 1, "error", "PC-DRIFT", "style.md changed after the verify run (style_hash)"))
    tokens = meta.value("tokens_file")
    if tokens:
        path = meta.root / tokens
        if not path.is_file() or run.get("tokens_hash", "").lower() != sha256(path):
            out.append(rules.finding(verify, 1, "error", "PC-DRIFT", f"{tokens} changed after the verify run (tokens_hash)"))
    rows = meta.t("approvals.md", "Approvals")
    gate = lambda g: next((r for r in reversed(rows) if r["gate"] == g), None)
    approvals, plan = meta.file("approvals.md"), gate("G-plan")
    plan_date = rules.date(plan["date"]) if plan else None
    if not plan or not plan_date or not rules.is_yes(plan["words"]):
        out.append(rules.finding(approvals, plan["_line"] if plan else 1, "error", "PC-APPROVE",
                           "No G-plan row with a yes answer and a date (praise or 'open' is no answer)"))
    elif meta.git_date:
        for p in pages:
            made = meta.git_date(p.path)
            if made and made < plan_date:
                out.append(rules.finding(p, 1, "error", "PC-APPROVE", f"The first commit ({made}) is before G-plan ({plan_date})"))
    if meta.run == "release":
        rel = gate("G-release")
        if not rel or not rules.date(rel["date"]) or not rules.is_yes(rel["words"]) or (plan_date and rules.date(rel["date"]) < plan_date):
            out.append(rules.finding(approvals, rel["_line"] if rel else 1, "error", "PC-APPROVE",
                               "No G-release row with a yes answer and a date on or after G-plan"))
    return out


def git_ok(folder):
    try:
        return subprocess.run(["git", "-C", str(folder), "rev-parse"], capture_output=True).returncode == 0
    except OSError:
        return False


def git_date(path):
    """Return the date of the first commit of a file, or None."""
    out = subprocess.run(["git", "-C", str(path.parent), "log", "--follow", "--diff-filter=A", "--format=%as",
                          "--", path.name], capture_output=True, text=True).stdout.split()
    return rules.date(out[-1]) if out else None


def page_files(paths, content):
    files = []
    for p in paths or [content]:
        if not paths and not p.is_dir():
            raise UsageError(f"missing content folder: {p}")
        if p.is_dir():
            files += sorted(x for x in p.rglob("*") if x.suffix in (".md", ".mdx") and x.is_file())
        elif p.is_file():
            files.append(p)
        else:
            raise UsageError(f"missing file: {p}")
    if not files:
        raise UsageError(f"no .md or .mdx page in {', '.join(map(str, paths or [content]))}")
    return files


def start_source(given, set_name, content):
    """The source of the start page stays in docs/<set>/index.md when the pages are in the site (doc-contract.md)."""
    path = given or pathlib.Path("docs") / set_name / "index.md"
    if given and not path.is_file():
        raise UsageError(f"missing file: {path}")
    return path if path.is_file() and path.resolve().parent != content.resolve() else None


def check(argv=None):
    """Run the checks. Return (exit code, findings, the name of the run, the output format)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*", type=pathlib.Path)
    ap.add_argument("--profile", required=True, choices=["end-user", "developer"])
    ap.add_argument("--meta", type=pathlib.Path)
    ap.add_argument("--content", type=pathlib.Path)
    run = ap.add_mutually_exclusive_group()
    run.add_argument("--plan", action="store_true", help="the plan rules on plan.md")
    run.add_argument("--release", action="store_true", help="the release run (after the G-release yes)")
    run.add_argument("--list-absolutes", action="store_true", help="list each always or never line")
    ap.add_argument("--start", type=pathlib.Path, help="the source of the start page (default docs/<set>/index.md)")
    ap.add_argument("--pre", action="store_true", help="with --release: the run before the G-release question")
    ap.add_argument("--today", type=rules.date, default=dt.date.today(), help="the date of today (YYYY-MM-DD)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--summary", action="store_true", help="one line for each rule: the count and the first examples")
    ap.add_argument("--max-per-rule", type=int, default=0, help="show at most N findings for each rule (0: all)")
    ap.add_argument("--no-meta", action="store_true", help="a set without meta files: a default meta in memory")
    ap.add_argument("--write-meta", type=pathlib.Path, help="write the default meta of the set to this folder")
    args = ap.parse_args(argv)
    fmt, foreign.MAX_PER_RULE = ("summary" if args.summary else args.format), max(0, args.max_per_rule)
    if args.pre and not args.release: raise UsageError("--pre works only with --release")  # noqa: E701
    if args.today is None:
        raise UsageError("--today needs a YYYY-MM-DD date")
    name = "plan" if args.plan else "pre" if args.pre else "release" if args.release else \
        "absolutes" if args.list_absolutes else "page"
    set_name = "manual" if args.profile == "end-user" else "developer"
    folder = args.meta or pathlib.Path("docs/_meta") / set_name
    site = pathlib.Path("docs-site/src/content/docs")
    content = args.content or (site if site.is_dir() else pathlib.Path("docs") / set_name)
    required = {"style.md", "plan.md"} | ({"labels.md"} if args.profile == "end-user" and name != "plan" else set())
    start_file = foreign.foreignset.find_start(content, args.start)[0] if foreign.foreignset and content.is_dir() else None
    texts = foreign.no_meta(args, name, content, page_files, parse_front_matter, start_file, UsageError)
    if args.write_meta:
        return 0, [(str(args.write_meta / n), 1, "info", "PC-META-DRAFT", "written: fill in the rows")
                   for n in foreign.write_meta(args.write_meta, texts)], "meta", "text"
    folder = pathlib.Path("(default meta)") if texts else folder
    meta = Meta(folder, args.profile, name, args.today, required if name != "absolutes" else set(), texts)
    meta.start_file, meta.content = (start_file.resolve() if start_file else None), content
    if name == "plan":
        found = plan_rules(meta) + ([] if readers else [("pagecheck.py", 1, "warning", "PC-SETUP",
                                                         "pagecheck_readers.py is missing: PC-TASKS did not run")])
        return (1 if found else 0), found, name, fmt
    files, start = page_files(args.paths, content), start_source(args.start, set_name, content)
    if start and not args.paths:  # the site writes index.mdx from the source: check the source (doc-contract.md)
        roots = {content.resolve(), (content / "nl").resolve(), (content / "en").resolve()}
        files = [f for f in files if not (f.name == "index.mdx" and f.parent.resolve() in roots)] + [start] + [
            f for x in meta.listv("languages") if (f := start.parent / x / "index.md").is_file()]  # D9: each language
    starts = {start.resolve(), *((start.parent / x / "index.md").resolve() for x in meta.listv("languages"))} if start else set()
    pages = [Page(f, start.parent if f.resolve() in starts else content, meta) for f in files]
    if name == "absolutes":
        return 0, [(p.name, n, "info", "ABSOLUTE", t.strip()) for p in pages for n, t in p.prose if rules.ABSOLUTE.search(t)], name, fmt
    found = [x for p in pages for x in rules.page_rules(p, meta) + developer(p, meta) + contact(p, meta)
             + foreign.page_rules(p, meta) + (readers.page_rules(p, meta) if readers else [])]
    found += readers.set_rules(pages, meta, not args.paths) if readers else [
        ("pagecheck.py", 1, "error" if name in ("pre", "release") else "warning", "PC-SETUP",
         "pagecheck_readers.py is not in the folder of pagecheck.py: the reader rules did not run")]
    if name in ("pre", "release"):
        found = plan_rules(meta) + found + release_rules(pages, meta)
    return (1 if any(f[2] == "error" for f in found) else 0), foreign.group_fm(found), name, fmt


def main(argv=None):
    try:
        code, found, name, fmt = check(argv)
    except UsageError as e:
        print(f"pagecheck: {e}", file=sys.stderr)
        return 2
    except (OSError, UnicodeDecodeError) as e:
        print(f"pagecheck: cannot read a file: {e}", file=sys.stderr)
        return 2
    if fmt == "json":
        print(json.dumps([dict(zip(("file", "line", "severity", "rule", "message"), f)) for f in found],
                         indent=2, ensure_ascii=False))
    else:
        for line in foreign.output(found, fmt):
            print(line)
        errors = sum(f[2] == "error" for f in found)
        print(f"pagecheck: {errors} errors, {sum(f[2] == 'warning' for f in found)} warnings | run={name}")
    return code


if __name__ == "__main__":
    sys.exit(main())
