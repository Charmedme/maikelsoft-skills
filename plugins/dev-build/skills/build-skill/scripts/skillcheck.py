#!/usr/bin/env python3
"""Check a skill folder against the Agent Skills spec and the build-skill writing rules.

    python3 skillcheck.py <skill-folder> [--json]

Output: path:line: severity RULE message, then one summary line.
Exit code 1 when there is at least one error.
"""
import argparse
import json
import pathlib
import re
import sys

SPEC_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
CC_FIELDS = {
    "when_to_use", "disable-model-invocation", "user-invocable", "argument-hint", "arguments",
    "disallowed-tools", "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
CAPS_RE = re.compile(r"\b(MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT)\b")


ESCAPES = {"0": "\0", "a": "\a", "b": "\b", "t": "\t", "\t": "\t", "n": "\n", "v": "\v", "f": "\f",
           "r": "\r", "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\", "N": "\x85", "_": "\xa0",
           "L": "\u2028", "P": "\u2029"}
HEX_LEN = {"x": 2, "u": 4, "U": 8}


def read_scalar(raw):
    """Read one YAML scalar as it stands after 'key:'. Return (value, problem); problem is None or a message.

    A YAML parser refuses the whole frontmatter when one value is wrong, and then the skill does not load.
    """
    block = re.match(r"^[>|][+-]?(\s+|$)", raw)
    if not raw or block:
        return raw[block.end():] if block else "", None
    q = raw[0]
    if q in "\"'":
        out, i = [], 1
        while i < len(raw):
            c = raw[i]
            if q == '"' and c == "\\":
                nxt = raw[i + 1:i + 2]
                if nxt in HEX_LEN:
                    digits = raw[i + 2:i + 2 + HEX_LEN[nxt]]
                    if len(digits) != HEX_LEN[nxt] or not re.fullmatch(r"[0-9A-Fa-f]+", digits):
                        return "", f"bad escape '\\{nxt}{digits}' in a double-quoted value."
                    out.append(chr(int(digits, 16)))
                    i += 2 + HEX_LEN[nxt]
                    continue
                if nxt not in ESCAPES:
                    return "", f"unknown escape '\\{nxt}' in a double-quoted value. Write a backslash as '\\\\'."
                out.append(ESCAPES[nxt])
                i += 2
                continue
            if c == q:
                if q == "'" and raw[i + 1:i + 2] == "'":
                    out.append("'")
                    i += 2
                    continue
                rest = raw[i + 1:].strip()
                if rest and not rest.startswith("#"):
                    hint = "Escape an inner quote as \\\"." if q == '"' else "Write an inner quote as ''."
                    return "", f"text after the closing quote: '{rest[:30]}'. {hint}"
                return "".join(out), None
            out.append(c)
            i += 1
        return "", "the quoted value has no closing quote."
    if raw[0] in "@`":
        return "", f"a plain value cannot start with '{raw[0]}'. Put the value in double quotes."
    if raw[0] in "[{":
        return raw, None
    if re.search(r":(\s|$)", raw):
        return raw, "a plain value contains ': '. A strict YAML parser refuses it. Put the value in double quotes."
    m = re.search(r"\s#", raw)
    if m:
        return raw[:m.start()].strip(), "' #' starts a comment, so YAML drops the rest of the value. Put the value in double quotes."
    return raw, None


def frontmatter_entries(lines):
    """Return ({key: (line_number, raw_value)}, end_line_index), or (None, 0) when the block is not closed."""
    if not lines or lines[0].strip() != "---":
        return None, 0
    raw, key, nested = {}, None, set()
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return {k: v for k, v in raw.items() if k not in nested}, i
        m = re.match(r"^([A-Za-z_-][\w-]*):\s*(.*)$", line)
        if m:
            key = m.group(1)
            raw[key] = (i + 1, m.group(2).strip())
        elif key and line.startswith((" ", "\t")) and line.strip():
            n, val = raw[key]
            if key in nested or (not val and re.match(r"^\s+(-\s|[\w-]+:(\s|$))", line)):
                nested.add(key)  # a nested map or list; its items are not checked
                continue
            raw[key] = (n, (val + " " + line.strip()).strip())
    return None, 0


def parse_frontmatter(lines):
    """Return (dict, end_line_index) or (None, 0). Flat key: value only; enough for the checks."""
    raw, end = frontmatter_entries(lines)
    if raw is None:
        return None, 0
    data = {k: read_scalar(v)[0] or (v if v[:1] not in "\"'" else "") for k, (_, v) in raw.items()}
    for line in lines[1:end]:  # keys with a nested map or list
        m = re.match(r"^([A-Za-z_-][\w-]*):\s*$", line)
        if m:
            data.setdefault(m.group(1), "")
    return data, end


def check(folder: pathlib.Path):
    out = []

    def add(path, line, sev, rule, msg):
        out.append({"path": str(path), "line": line, "severity": sev, "rule": rule, "message": msg})

    skill_md = folder / "SKILL.md"
    if not skill_md.exists():
        add(folder, 0, "error", "SK-FILE", "SKILL.md is missing.")
        return out
    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    fm, end = parse_frontmatter(lines)
    if fm is None:
        add(skill_md, 1, "error", "SK-FM", "Frontmatter is missing or not closed. Line 1 must be '---'.")
        fm, end = {}, 0
    else:
        for key, (n, raw) in frontmatter_entries(lines)[0].items():
            problem = read_scalar(raw)[1]
            if problem:
                if problem.startswith(("' #'", "a plain value contains")):
                    add(skill_md, n, "warning", "SK-YAML", f"'{key}': {problem}")
                else:
                    add(skill_md, n, "error", "SK-YAML", f"'{key}': {problem} The YAML parse fails, and the skill does not load.")

    name = fm.get("name", "")
    if not name:
        add(skill_md, 1, "error", "SK-NAME", "name is missing.")
    else:
        if len(name) > 64 or not NAME_RE.match(name):
            add(skill_md, 1, "error", "SK-NAME", "name must be 1-64 chars: lowercase, digits, single hyphens.")
        if name != folder.name:
            add(skill_md, 1, "error", "SK-NAME", f"name '{name}' must match the folder name '{folder.name}'.")
        if "claude" in name or "anthropic" in name:
            add(skill_md, 1, "error", "SK-NAME", "name must not contain 'claude' or 'anthropic'.")

    desc = fm.get("description", "")
    if not desc:
        add(skill_md, 1, "error", "SK-DESC", "description is missing.")
    else:
        if len(desc) > 1024:
            add(skill_md, 1, "error", "SK-DESC", f"description has {len(desc)} chars. Maximum is 1024.")
        if len(desc) + len(fm.get("when_to_use", "")) > 1536:
            add(skill_md, 1, "warning", "SK-DESC", "description + when_to_use is over 1536 chars. The listing cuts it.")
        if re.search(r"<[^>]+>", desc):
            add(skill_md, 1, "error", "SK-DESC", "description must not contain angle brackets or tags.")
        if re.match(r"(?i)^(i|you|we|my|your)\b", desc):
            add(skill_md, 1, "warning", "SK-DESC3", "description must be third person, not first or second person.")
        if not re.search(r"(?i)\buse (it )?(when|for|if)\b|\bwhen the user\b|\btrigger", desc):
            add(skill_md, 1, "warning", "SK-TRIG", "description has no 'Use when ...' trigger.")

    for key in fm:
        if key in SPEC_FIELDS:
            continue
        if key in CC_FIELDS:
            add(skill_md, 1, "warning", "SK-PORT", f"'{key}' is a Claude Code field. Other runtimes and claude.ai may reject it.")
        else:
            add(skill_md, 1, "warning", "SK-FIELD", f"'{key}' is not a known frontmatter field.")

    body = lines[end + 1:] if end else lines
    if len(lines) > 500:
        add(skill_md, 501, "error", "SK-LEN", f"SKILL.md has {len(lines)} lines. Maximum is 500. Move detail to references/.")
    elif len(lines) > 300:
        add(skill_md, 301, "warning", "SK-LEN", f"SKILL.md has {len(lines)} lines. Aim for under 300.")

    for n, line in enumerate(lines, 1):
        if "—" in line:
            add(skill_md, n, "error", "HOUSE-DASH", "Em-dash found. Use a comma, colon, or full stop.")
        if CAPS_RE.search(line) and n > end:
            add(skill_md, n, "warning", "SK-CAPS", "ALL-CAPS emphasis. State the reason in plain words instead.")

    all_md = [skill_md] + sorted((folder / "references").glob("**/*.md")) if (folder / "references").is_dir() else [skill_md]
    for md in all_md:
        mt = md.read_text(encoding="utf-8")
        mlines = mt.splitlines()
        if md != skill_md:
            if len(mlines) > 100 and not re.search(r"(?im)^#{1,3}\s*(contents|table of contents)\b", mt):
                add(md, 1, "warning", "SK-TOC", f"{len(mlines)} lines and no 'Contents' heading.")
            for n, line in enumerate(mlines, 1):
                if "—" in line:
                    add(md, n, "error", "HOUSE-DASH", "Em-dash found.")
        for n, line in enumerate(mlines, 1):
            for target in LINK_RE.findall(line):
                if re.match(r"^[a-z]+:", target) or target.startswith("/"):
                    continue
                dest = (md.parent / target)
                if not dest.exists():
                    add(md, n, "error", "SK-LINK", f"Link target '{target}' does not exist.")
                elif md != skill_md and dest.suffix == ".md" and dest.resolve() != md.resolve():
                    add(md, n, "warning", "SK-DEEP", f"Reference links to '{target}'. Link all files from SKILL.md, one level deep.")
        if "\\" in "".join(re.findall(r"\]\(([^)]+)\)", mt)):
            add(md, 1, "warning", "SK-SLASH", "Backslash in a link path. Use forward slashes.")

    for m in re.finditer(r"scripts/([\w.-]+\.(?:py|sh|js))", text):
        if not (folder / "scripts" / m.group(1)).exists():
            line = text[:m.start()].count("\n") + 1
            add(skill_md, line, "error", "SK-SCRIPT", f"scripts/{m.group(1)} is named but does not exist.")
    if not (folder / "references" / "language.md").exists():
        add(folder, 0, "warning", "SK-LANG", "references/language.md is missing. Run scripts/sync_shared.py.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    folder = pathlib.Path(args.folder).resolve()
    res = check(folder)
    errs = sum(r["severity"] == "error" for r in res)
    warns = len(res) - errs
    if args.json:
        print(json.dumps({"errors": errs, "warnings": warns, "findings": res}, indent=2))
    else:
        for r in res:
            print(f"{r['path']}:{r['line']}: {r['severity']} {r['rule']} {r['message']}")
        print(f"{errs} errors, {warns} warnings")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
