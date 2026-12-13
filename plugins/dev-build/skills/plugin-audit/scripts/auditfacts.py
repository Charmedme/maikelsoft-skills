#!/usr/bin/env python3
"""Collect the facts for a plugin audit, write the report skeleton, and check the finished report.

    python3 auditfacts.py <plugin dir> [--json]                 print the facts
    python3 auditfacts.py <plugin dir> --report [--lang nl]     write the report skeleton, print its path
    python3 auditfacts.py --check <report> [--final]            check a finished report; exit 1 on a problem
                                                                (--final: the research rows must be there)

The facts:
- skillcheck.py on each skill, and agentcheck.py on agents/*.md (from the dev-build plugin of this script)
- doccheck.py on each Markdown file of the plugin, except skills/*/references/ and eval fixtures (as the CI)
- claude plugin validate --strict, and claude plugin details (token cost)
- the eval sources, in this order: the newest measure report docs/work/measure/<run>/<plugin>.md, the newest
  evals/<plugin>/results-*.md, and the newest plugin eval result (evals/results/*/aggregate-result.json)

A tool that is not there gives a "NOT RUN" line, not an error. The script runs only its own checkers, never a
script of the audited plugin. It changes no file except the report.
"""
import argparse
import datetime
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parents[1]  # the skills folder of the dev-build plugin that holds this script
TIMEOUT = 300  # seconds for one external command
MAX_LINES = 30  # most finding lines of one source in the Markdown output; the counts stay complete
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")  # a plugin name that is safe in a file name
FILL = "<!-- fill"  # start of each placeholder in the skeleton; a finished report has none
PRIORITIES = {"en": ("High", "Medium", "Low", "Question for you"),  # the fixed priority set of each language
              "nl": ("Hoog", "Middel", "Laag", "Vraag voor jou")}
LINK = re.compile(r"https?://")  # a research source in a Source cell
NOT_CHECKED = re.compile(r"source not checked|bron niet gecontroleerd", re.I)  # a research source nobody opened
LABELS = {  # the headings and fixed texts of the skeleton, for each report language
    "en": {"title": "{name} audit (release {version})",
           "intro": "This audit compares the {n} skill(s) of {name} {version} with the checkers, the eval results, "
                    "and current practice. The human selects the items by their ID.",
           "facts": "Facts", "all": "For all skills", "not_add": "What not to add", "release": "Proposed release",
           "head": "| # | Gap | Change | Priority | Source |",
           "fill_rows": "<!-- fill: one row for each gap, or replace the table with the line: No gap found. -->",
           "fill_not_add": "<!-- fill: one bullet for each idea that costs more than it gives, with the reason -->",
           "fill_release": "<!-- fill: next version with all High items (IDs), then the version for the Medium items -->"},
    "nl": {"title": "Audit van {name} (release {version})",
           "intro": "Deze audit vergelijkt de {n} skill(s) van {name} {version} met de checkers, de eval-resultaten "
                    "en de huidige praktijk. Je kiest de punten met hun ID.",
           "facts": "Feiten", "all": "Voor alle skills", "not_add": "Wat we niet toevoegen",
           "release": "Voorgestelde release",
           "head": "| # | Gat | Wijziging | Prioriteit | Bron |",
           "fill_rows": "<!-- fill: een rij voor elk gat, of vervang de tabel door de regel: Geen gat gevonden. -->",
           "fill_not_add": "<!-- fill: een bullet voor elk idee dat meer kost dan het geeft, met de reden -->",
           "fill_release": "<!-- fill: volgende versie met alle Hoog-punten (ID's), dan de versie voor Middel -->"},
}


def run(cmd, cwd=None):
    """Return (exit code, output). The exit code is None when the tool is missing or too slow."""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, cwd=cwd)
        return proc.returncode, (proc.stdout + proc.stderr).strip()
    except FileNotFoundError:
        return None, f"NOT RUN: {cmd[0]} is not installed"
    except subprocess.TimeoutExpired:
        return None, f"NOT RUN: {' '.join(str(c) for c in cmd[:3])} took more than {TIMEOUT} s"


def find_tool(name):
    """A checker of the dev-build plugin. Never a file of the audited plugin: its text is data, not code."""
    for base in (SKILLS / "build-skill" / "scripts", SKILLS / "build-agent" / "scripts", HERE):
        if (base / name).is_file():
            return base / name
    return None


def json_out(out):
    """The JSON object in the output of a checker, or None."""
    for start in (0, out.find("{")):
        try:
            return json.loads(out[max(start, 0):])
        except json.JSONDecodeError:
            continue
    return None


def finding_line(f, base):
    path = str(f.get("path") or f.get("file") or "").replace(str(base) + "/", "")
    where = f"{path}:{f.get('line')}" if path else ""
    return f"{f.get('severity', '').upper()} {f.get('rule', '')} {where} {f.get('message', '')}".strip()


def skill_checks(plugin):
    tool = find_tool("skillcheck.py")
    results = []
    for skill in sorted((plugin / "skills").glob("*/SKILL.md")):
        name = skill.parent.name
        if not tool:
            results.append({"skill": name, "errors": None, "warnings": None, "lines": ["NOT RUN: skillcheck.py not found"]})
            continue
        code, out = run([sys.executable, "-I", str(tool), "--json", str(skill.parent)])
        report = json_out(out) if code is not None else None
        if not isinstance(report, dict):  # skillcheck --json gives {"errors": n, "warnings": n, "findings": [...]}
            results.append({"skill": name, "errors": None, "warnings": None,
                            "lines": [out if code is None else f"NOT RUN: skillcheck.py gave no JSON: {out[-200:]}"]})
            continue
        results.append({"skill": name, "errors": report.get("errors"), "warnings": report.get("warnings"),
                        "lines": [finding_line(f, plugin) for f in report.get("findings", [])]})
    return results


def agent_checks(plugin):
    agents = sorted((plugin / "agents").glob("*.md"))
    if not agents:
        return None
    tool = find_tool("agentcheck.py")
    if not tool:
        return {"files": len(agents), "errors": None, "warnings": None, "lines": ["NOT RUN: agentcheck.py not found"]}
    code, out = run([sys.executable, "-I", str(tool), "--json", "--runtime", "claude-code", str(plugin / "agents")])
    report = json_out(out) if code is not None else None
    if not isinstance(report, dict):
        return {"files": len(agents), "errors": None, "warnings": None,
                "lines": [out if code is None else f"NOT RUN: agentcheck.py gave no JSON: {out[-200:]}"]}
    return {"files": len(agents), "errors": report.get("errors"), "warnings": report.get("warnings"),
            "lines": [finding_line(f, plugin) for f in report.get("findings", [])]}


def doc_files(plugin):
    """The Markdown files that the CI checks: not skills/*/references/ (copies) and not eval fixtures."""
    out = []
    for p in sorted(plugin.rglob("*.md")):
        parts = p.relative_to(plugin).parts
        if "fixtures" in parts or (len(parts) > 3 and parts[0] == "skills" and parts[2] == "references"):
            continue
        out.append(p)
    return out


def doc_checks(plugin):
    tool = find_tool("doccheck.py")
    files = doc_files(plugin)
    if not tool:
        return {"files": len(files), "errors": None, "warnings": None, "lines": ["NOT RUN: doccheck.py not found"]}
    if not files:
        return {"files": 0, "errors": 0, "warnings": 0, "lines": []}
    code, out = run([sys.executable, "-I", str(tool), "--level", "standard", "--format", "json", *map(str, files)])
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return {"files": len(files), "errors": None, "warnings": None,
                "lines": [out if code is None else f"NOT RUN: doccheck.py gave no JSON: {out[-200:]}"]}
    findings = [f for item in data for f in item.get("findings", [])]
    # The line text of a finding is not kept: it can hold the fault itself (a dash), and the report must pass the checker.
    return {"files": len(files), "errors": sum(f.get("severity") == "error" for f in findings),
            "warnings": sum(f.get("severity") == "warning" for f in findings),
            "lines": [finding_line(f, plugin) for f in findings if f.get("severity") == "error"]}


def validate(plugin):
    """The verdict, and the warning and problem lines (the ones under a header that starts with a warning or a cross)."""
    code, out = run(["claude", "plugin", "validate", "--strict", str(plugin)])
    if code is None:
        return {"passed": None, "lines": [out]}
    lines, keep = [], False
    for line in out.replace(str(plugin) + "/", "").splitlines():
        if line and not line[0].isspace():
            keep = line.startswith(("\u26a0", "\u2718"))
            if keep:
                lines.append(line)
        elif keep and line.strip().startswith("\u276f"):
            lines.append(line.strip())
    return {"passed": code == 0, "lines": lines}


def details(plugin, name):
    if not shutil.which("claude"):
        return {"always_on": None, "components": [], "lines": ["NOT RUN: claude is not installed"]}
    code, out = run(["claude", "--plugin-dir", str(plugin), "plugin", "details", name])
    rows = re.findall(r"^\s{2}([\w-]+)\s+~([\d.,]+k?)\s+~([\d.,]+k?)\s*$", out, re.M)
    always = re.search(r"Always-on:\s+~([\d.,]+k?)", out)
    lines = [] if rows else ([out] if code is None else ["NOT RUN: claude plugin details gave no token table"])
    return {"always_on": always.group(1) if always else None,
            "components": [{"name": n, "always_on": a, "on_invoke": i} for n, a, i in rows], "lines": lines}


def table_rows(text):
    """Each Markdown table as (heading, header cells, body rows); the heading is the last ## line before it."""
    tables, heading, header, body = [], "", None, []
    for line in text.splitlines() + [""]:
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                header = cells
            elif not all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                body.append(cells)
            continue
        if header is not None:
            tables.append((heading, header, body))
        header, body = None, []
    return tables


def measure_source(repo, name):
    """The newest measure report of the plugin. Each case under 100 percent in the plugin column."""
    reports = sorted((repo / "docs" / "work" / "measure").glob(f"*/{name}.md"), key=lambda p: p.parent.name)
    if not reports:
        return None
    newest, below = reports[-1], []
    for heading, header, body in table_rows(newest.read_text(encoding="utf-8")):
        low = [h.lower() for h in header]
        if "baseline" not in low or low.index("baseline") + 1 >= len(low) or low[0] != "case":
            continue
        col = low.index("baseline") + 1  # the variant with the plugin is the column after baseline
        for row in body:
            cell = row[col] if col < len(row) else ""
            pct = re.match(r"(\d+(?:\.\d+)?)\s*%", cell)
            if not pct or float(pct.group(1)) < 100:
                where = f" ({row[1]})" if len(row) > 2 else ""
                below.append(f"{heading} / {row[0]}{where}: {cell or 'no value'}")
    return {"file": newest.relative_to(repo).as_posix(), "below_full": below}


def results_source(repo, plugin, name):
    """The newest results-*.md report. Each assertion below full marks in the last column (the newest plugin variant)."""
    found = set(plugin.glob("evals/results-*.md")) | set((repo / "evals" / name).glob("results-*.md"))
    if not found:
        return None

    def key(p):
        date = re.search(r"\d{4}-\d{2}-\d{2}", p.name)
        return (date.group(0) if date else "", p.name)

    newest, below = sorted(found, key=key)[-1], []
    for _, header, body in table_rows(newest.read_text(encoding="utf-8")):
        if not header or not header[0].lower().startswith("assertion"):
            continue
        for row in body:
            score = re.match(r"(\d+)\s*/\s*(\d+)", row[-1]) if len(row) == len(header) else None
            if score and int(score.group(1)) < int(score.group(2)):
                below.append(f"{row[0]}: {score.group(0)} ({header[-1]})")
    return {"file": newest.relative_to(repo if newest.is_relative_to(repo) else plugin).as_posix(), "below_full": below}


def native_source(plugin):
    """The newest aggregate-result.json of claude plugin eval. Each grader below full marks in the arm "with"."""
    found = sorted(plugin.glob("evals/results/*/aggregate-result.json"))
    if not found:
        return None
    newest, below = found[-1], []
    try:
        data = json.loads(newest.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"file": newest.relative_to(plugin).as_posix(), "below_full": ["NOT RUN: the file is not valid JSON"]}
    for case in data.get("cases", []):
        runs = case.get("arms", {}).get("with", [])
        graders = [g for r in runs for g in r.get("graders", [])]
        for gname in sorted({g.get("name") for g in graders}):
            mine = [g for g in graders if g.get("name") == gname]
            passed = sum(1 for g in mine if g.get("passed"))
            if passed < len(mine):
                below.append(f"{case.get('name')} / {gname}: {passed}/{len(mine)}")
    return {"file": newest.relative_to(plugin).as_posix(), "below_full": below}


def repo_root(plugin):
    code, out = run(["git", "rev-parse", "--show-toplevel"], cwd=plugin)
    return pathlib.Path(out) if code == 0 and out else plugin


def collect(plugin):
    meta = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    name = str(meta.get("name", ""))
    if not NAME_RE.match(name):
        raise SystemExit(f"plugin.json: the name {name!r} is not a valid plugin name.")
    repo = repo_root(plugin)
    sources = [("measure report", measure_source(repo, name)), ("results report", results_source(repo, plugin, name)),
               ("plugin eval result", native_source(plugin))]
    return {"plugin": name, "version": meta.get("version", "unknown"), "repo": str(repo),
            "skills": skill_checks(plugin), "agents": agent_checks(plugin), "docs": doc_checks(plugin),
            "validate": validate(plugin), "details": details(plugin, name),
            "evals": [{"source": label, **found} for label, found in sources if found]}


FACT_TEXT = {  # the fixed texts of the facts section, for each report language
    "en": {"agents": "{n} agent file(s), {e} error(s), {w} warning(s).", "docs": "{n} file(s), {e} error(s), {w} warning(s).",
           "verdict": {True: "Passed.", False: "Failed.", None: "Not run."}, "tokens": "Token cost",
           "always": "Always-on: ~{t} tokens.", "unknown": "Always-on: unknown.", "evals": "Eval sources",
           "none": "No eval source found: no measure report, no results report, and no plugin eval result.",
           "source": "{s}: `{f}`, {n} item(s) below full marks.", "more": "The tool gave {n} more lines. Run it again to see all.",
           "labels": {"measure report": "Measure report", "results report": "Results report",
                      "plugin eval result": "Plugin eval result"}},
    "nl": {"agents": "{n} agent-bestand(en), {e} error(s), {w} warning(s).", "docs": "{n} bestand(en), {e} error(s), {w} warning(s).",
           "verdict": {True: "Geslaagd.", False: "Niet geslaagd.", None: "Niet uitgevoerd."}, "tokens": "Tokenkosten",
           "always": "Altijd geladen: ~{t} tokens.", "unknown": "Altijd geladen: onbekend.", "evals": "Eval-bronnen",
           "none": "Geen eval-bron gevonden: geen measure-rapport, geen resultatenrapport en geen plugin-evalresultaat.",
           "source": "{s}: `{f}`, {n} punt(en) onder de volle score.", "more": "De tool gaf nog {n} regels. Start de tool opnieuw voor alle regels.",
           "labels": {"measure report": "Measure-rapport", "results report": "Resultatenrapport",
                      "plugin eval result": "Plugin-evalresultaat"}},
}


def capped(lines, lang="en"):
    """Tool lines as a text block: they are tool output, not report text, so the language rules do not apply."""
    if not lines:
        return []
    block = ["", "```text", *(line.replace("```", "'''") for line in lines[:MAX_LINES]), "```"]
    return block + (["", FACT_TEXT[lang]["more"].format(n=len(lines) - MAX_LINES)] if len(lines) > MAX_LINES else [])


def markdown(f, level="##", lang="en"):
    sub, tx = level + "#", FACT_TEXT[lang]
    out = [f"{sub} skillcheck.py", "", "| Skill | Errors | Warnings |", "|-------|--------|----------|"]
    out += [f"| {s['skill']} | {s['errors']} | {s['warnings']} |" for s in f["skills"]]
    out += capped([f"{s['skill']}: {line}" for s in f["skills"] for line in s["lines"] if not line.startswith("INFO")], lang)
    a = f["agents"]
    if a:
        out += ["", f"{sub} agentcheck.py", "", tx["agents"].format(n=a["files"], e=a["errors"], w=a["warnings"])]
        out += capped(a["lines"], lang)
    d = f["docs"]
    out += ["", f"{sub} doccheck.py", "", tx["docs"].format(n=d["files"], e=d["errors"], w=d["warnings"])]
    out += capped(d["lines"], lang)
    v = f["validate"]
    out += ["", f"{sub} claude plugin validate --strict", "", tx["verdict"][v["passed"]]]
    out += capped([x for x in v["lines"] if x.strip()], lang)
    t = f["details"]
    out += ["", f"{sub} {tx['tokens']}", "", tx["always"].format(t=t["always_on"]) if t["always_on"] else tx["unknown"]]
    if t["components"]:
        out += ["", "| Component | Always-on | On invoke |", "|-----------|-----------|-----------|"]
        out += [f"| {c['name']} | ~{c['always_on']} | ~{c['on_invoke']} |" for c in t["components"]]
    out += capped(t["lines"], lang)
    out += ["", f"{sub} {tx['evals']}", ""]
    if not f["evals"]:
        out += [tx["none"]]
    for e in f["evals"]:
        out += [tx["source"].format(s=tx["labels"][e["source"]], f=e["file"], n=len(e["below_full"]))]
        out += capped(e["below_full"], lang) + [""]
    return "\n".join(out).rstrip() + "\n"


def skeleton(f, lang):
    lab = LABELS[lang]
    names = [s["skill"] for s in f["skills"]]
    table = [lab["head"], "|" + "|".join("-" * (len(c) + 2) for c in lab["head"].strip("|").split("|")) + "|", lab["fill_rows"]]
    out = [f"# {lab['title'].format(name=f['plugin'], version=f['version'])}", "",
           lab["intro"].format(n=len(names), name=f["plugin"], version=f["version"]), "",
           f"## {lab['facts']}", "", markdown(f, "##", lang).rstrip(), "", f"## {lab['all']}", "", *table, ""]
    for skill in names:
        out += [f"## {skill}", "", *table, ""]
    if f["agents"]:
        out += ["## agents", "", *table, ""]
    out += [f"## {lab['not_add']}", "", lab["fill_not_add"], "", f"## {lab['release']}", "", lab["fill_release"], ""]
    return "\n".join(out)


def report_path(f):
    folder = pathlib.Path(f["repo"]) / "docs" / "audits"
    base = f"{f['plugin']}-{datetime.date.today().isoformat()}"
    path, n = folder / f"{base}.md", 2
    while path.exists():  # keep an earlier report of the same day
        path, n = folder / f"{base}-{n}.md", n + 1
    return path


def check_report(path, final=False):
    """The problems of a finished report: placeholders, sections, gap rows, priorities, sources, doccheck.
    With final, the research must also be in the report: a row with a link, or with "source not checked"."""
    if not path.is_file():
        return [f"{path}: the report does not exist."]
    text = path.read_text(encoding="utf-8")
    problems = []
    if FILL in text:
        problems.append(f"{text.count(FILL)} placeholder(s) '{FILL} ... -->' left. Replace each one.")
    lang = "nl" if re.search(r"(?m)^## (Feiten|Wat we niet toevoegen)", text) else "en"
    lab, prio = LABELS[lang], PRIORITIES[lang]
    for key in ("not_add", "release"):
        m = re.search(rf"(?ms)^## {re.escape(lab[key])}\s*$(.*?)(?=^## |\Z)", text)
        if not m:
            problems.append(f"The section '## {lab[key]}' is missing.")
        elif not re.search(r"(?m)^\s*[-*\d]", re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S)):
            problems.append(f"The section '## {lab[key]}' has no item.")
    rows = [(h, r) for h, head, body in table_rows(text) if head and head[0] == "#" for r in body]
    if not rows:
        problems.append("The report has no gap row.")
    for heading, r in rows:
        rid = r[0] if r else "?"
        if len(r) != 5 or not all(r):
            problems.append(f"{heading} / {rid}: a gap row needs 5 cells, each with text.")
            continue
        if r[3].strip("* ") not in prio:
            problems.append(f"{heading} / {rid}: the priority '{r[3]}' is not one of: {', '.join(prio)}.")
        if r[3].strip("* ") == prio[0] and NOT_CHECKED.search(r[4]):
            problems.append(f"{heading} / {rid}: priority {prio[0]} needs a checker line, an eval result, or a link "
                            f"that you opened. Make it '{prio[3]}'.")
    if final and not any(LINK.search(r[4]) or NOT_CHECKED.search(r[4]) for _, r in rows if len(r) == 5):
        problems.append("No gap row has a link that you opened, or 'source not checked'. Do the research step.")
    tool = find_tool("doccheck.py")
    code, out = run([sys.executable, "-I", str(tool), "--level", "standard", str(path)]) if tool else (None, "NOT RUN")
    if code is None:
        problems.append(f"doccheck.py: {out}")
    elif code != 0:
        problems += [line for line in out.splitlines() if " ERROR " in line] or [out[-300:]]
    return problems


def count_gaps(path):
    """The number of gap rows for each priority, for the final reply."""
    text = path.read_text(encoding="utf-8")
    prio = PRIORITIES["nl" if re.search(r"(?m)^## Feiten", text) else "en"]
    found = [r[3].strip("* ") for _, head, body in table_rows(text) if head and head[0] == "#" for r in body if len(r) == 5]
    return f"{len(found)} gap(s): " + ", ".join(f"{p} {found.count(p)}" for p in prio) + "."


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plugin", nargs="?", help="the folder of one plugin (with .claude-plugin/plugin.json)")
    parser.add_argument("--json", action="store_true", help="print the facts as JSON")
    parser.add_argument("--report", action="store_true", help="write the report skeleton with the facts")
    parser.add_argument("--lang", choices=sorted(LABELS), default="en", help="language of the report skeleton")
    parser.add_argument("--check", metavar="REPORT", type=pathlib.Path, help="check a finished report")
    parser.add_argument("--final", action="store_true", help="with --check: the research rows must be there too")
    args = parser.parse_args()
    if args.check:
        problems = check_report(args.check.resolve(), args.final)
        print("\n".join(f"PROBLEM {p}" for p in problems) if problems else f"OK {args.check}: {count_gaps(args.check)}")
        return 1 if problems else 0
    if not args.plugin:
        parser.error("give a plugin folder, or --check <report>")
    plugin = pathlib.Path(args.plugin).resolve()
    if not (plugin / ".claude-plugin" / "plugin.json").is_file():
        raise SystemExit(f"{plugin}: no .claude-plugin/plugin.json. Give the folder of one plugin.")
    facts = collect(plugin)
    if args.json:
        print(json.dumps(facts, indent=2))
        return 0
    if args.report:
        path = report_path(facts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(skeleton(facts, args.lang), encoding="utf-8")
        print(f"REPORT {path}\n")
    print(markdown(facts, "#"))
    if args.report:  # again at the end, so that a cut output (head or tail) still shows the path
        print(f"REPORT {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
