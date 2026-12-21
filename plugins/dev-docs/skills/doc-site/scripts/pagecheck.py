#!/usr/bin/env python3
"""pagecheck: the page, set, plan, and release checks of a doc set (dev-docs).

Usage:
    python3 pagecheck.py --profile end-user|developer [--meta DIR] [--content DIR]
                         [--plan | --release [--pre] | --list-absolutes]
                         [--today YYYY-MM-DD] [--format text|json] [PATH ...]

Runs:
    (no run option)   The page run (step 7): the page, word, and set rules.
    --plan            The plan rules on plan.md (step 4).
    --release --pre   Before the G-release question: the plan and page rules, PC-DRIFT,
                      the G-plan part of PC-APPROVE, and the fact quotes of verify.md.
    --release         After the yes: also the G-release part of PC-APPROVE and PC-STATUS.
    --list-absolutes  Each line with always, never, altijd, or nooit, for the rule cases
                      reviewer. This run reports nothing as an error.

--meta is the meta folder of the set. The default is docs/_meta/manual for the
profile end-user and docs/_meta/developer for the profile developer. --content is
the content folder: docs-site/src/content/docs when it exists, else docs/manual or
docs/developer. PATH is a page or a folder of pages. With no PATH, the script
checks each .md and .mdx page in the content folder.

The script reads the tables of the meta files (style-template.md) and the front
matter of each page (page-types.md). The rules are in pagecheck_rules.py, which
must be in the same folder. The script only reports. It uses the Python standard
library only. Exit code: 0 pass, 1 errors, 2 bad usage or a missing file.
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

# The columns of each meta table, in order (style-template.md, "Machine format").
TABLES = {
    "style.md": {"Decisions": ["key", "value"],
                 "Terms": ["term_nl", "term_en", "definition", "explain", "banned"],
                 "Domain rules": ["id", "rule"],
                 "Open decisions": ["id", "question", "owner", "date", "status"],
                 "Try-it servers": ["url", "sandbox"], "Design": ["key", "value"]},
    "plan.md": {"Pages": ["path", "type", "title", "section", "audience", "owner", "writer", "process",
                          "status", "old_paths"],
                "Roles": ["id", "title", "page"], "Processes": ["id", "title", "page"],
                "Subtopics": ["id", "title", "section", "used_by", "methods"]},
    "labels.md": {"Labels": ["label_nl", "label_en", "screen"]},
    "facts.md": {"Facts": ["id", "fact", "url", "fetched", "condition"]},
    "images.md": {"Images": ["file", "kind", "signs", "alt", "legend", "source", "rounds", "verdict"]},
    "approvals.md": {"Approvals": ["date", "gate", "scope", "words", "ref"]},
    "verify.md": {"Run": ["key", "value"], "Reviewers": ["reviewer", "verdict", "findings"],
                  "Facts": ["id", "verdict", "quote", "fetched"]},
}
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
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
        cols = spec[m.group(1)]
        if split_row(lines[j]) != cols:
            raise UsageError(f"{name}: the table '{m.group(1)}' needs the columns {' | '.join(cols)}")
        for k in range(j + 2, len(lines)):
            if not lines[k].lstrip().startswith("|"):
                break
            cells = split_row(lines[k]) + [""] * len(cols)
            out[m.group(1)].append(dict(zip(cols, cells), _line=k + 1))
    return out


class Meta:
    """The meta tables of a set, and the settings of the run."""

    def __init__(self, folder, profile, run, today, required):
        self.folder, self.profile, self.run, self.today = folder, profile, run, today
        here = folder.resolve()
        self.root = here.parents[2] if here.parent.name == "_meta" else pathlib.Path.cwd()
        self.tables, self.seen_sections = {}, set()
        for name, spec in TABLES.items():
            path = folder / name
            if not path.is_file():
                if name in required:
                    raise UsageError(f"missing file: {path}")
                self.tables.update({(name, t): [] for t in spec})
                continue
            for t, rows in read_tables(path.read_text(encoding="utf-8"), spec, str(path)).items():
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
        has_lang = len(parts) > 1 and parts[0] in ("nl", "en")
        self.lang = parts[0] if has_lang else source
        self.rel = "/".join(parts[1:]) if has_lang else rel
        self.translated = self.lang != source
        self.type, self.status = self.fm.get("type", ""), self.fm.get("status", "")
        self.audience = (rules.items(self.fm.get("audience", "")) or [meta.profile])[0]
        self.plan_row = next((r for r in meta.t("plan.md", "Pages")
                              if rules.stem(r["path"]) == rules.stem(self.rel)), None)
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


def absolutes(p):
    """The lines for the rule cases reviewer (--list-absolutes)."""
    return [(p.name, n, t.strip()) for n, t in p.prose if rules.ABSOLUTE.search(t)]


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
    ap.add_argument("--pre", action="store_true", help="with --release: the run before the G-release question")
    ap.add_argument("--today", type=rules.date, default=dt.date.today(), help="the date of today (YYYY-MM-DD)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    if args.pre and not args.release:
        raise UsageError("--pre works only with --release")
    if args.today is None:
        raise UsageError("--today needs a YYYY-MM-DD date")
    name = "plan" if args.plan else "pre" if args.pre else "release" if args.release else \
        "absolutes" if args.list_absolutes else "page"
    set_name = "manual" if args.profile == "end-user" else "developer"
    folder = args.meta or pathlib.Path("docs/_meta") / set_name
    site = pathlib.Path("docs-site/src/content/docs")
    content = args.content or (site if site.is_dir() else pathlib.Path("docs") / set_name)
    required = {"style.md", "plan.md"} | ({"labels.md"} if args.profile == "end-user" and name != "plan" else set())
    meta = Meta(folder, args.profile, name, args.today, required if name != "absolutes" else set())
    if name == "plan":
        found = plan_rules(meta)
        return (1 if found else 0), found, name, args.format
    pages = [Page(f, content, meta) for f in page_files(args.paths, content)]
    if name == "absolutes":
        return 0, [(f, n, "info", "ABSOLUTE", t) for p in pages for f, n, t in absolutes(p)], name, args.format
    found = [x for p in pages for x in rules.page_rules(p, meta)]
    if name in ("pre", "release"):
        found = plan_rules(meta) + found + release_rules(pages, meta)
    return (1 if any(f[2] == "error" for f in found) else 0), found, name, args.format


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
        for f, line, sev, rule, msg in found:
            print(f"{f}:{line}: {sev.upper()} {rule} {msg}")
        errors = sum(f[2] == "error" for f in found)
        print(f"pagecheck: {errors} errors, {sum(f[2] == 'warning' for f in found)} warnings | run={name}")
    return code


if __name__ == "__main__":
    sys.exit(main())
