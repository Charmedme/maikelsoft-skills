#!/usr/bin/env python3
"""mdxstrip: blank the MDX-only lines of an .mdx page, so that doccheck.py can read the text.

Usage (with no PAGE, the script reads stdin):
    python3 mdxstrip.py [--labels labels.md] [--no-tables] PAGE.mdx | python3 doccheck.py --level standard
It blanks the import and export statements, the JSX tags (a tag name with a capital
letter, also over more lines), a line with only a {...} expression, and the comments
{/* ... */} and <!-- ... -->. It keeps the front matter, the code blocks, the text
between the tags, and the line count, so a doccheck line number is the page line.
--labels masks each label of the product in labels.md in bold text as **Label**: the words of the product are no
text of the writer, so doccheck does not judge them. A row with the status confirmed or en counts, and an OPEN-n
row with a proposal (the open question is the proposal). A proposal itself is text of the writer and stays. --no-tables blanks
the table rows: the cells of a meta file are data that pagecheck.py checks (set-workflow.md).
Python standard library only. Exit code: 0, or 2 when the file cannot be read.
"""
import pathlib
import re
import sys

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
IMPORT_END = re.compile(r"""(from\s*['"][^'"]+['"]|^import\s*['"][^'"]+['"])\s*;?\s*$""")
JSX_START = re.compile(r"^\s*</?([A-Z][\w.]*|>)")
IMPORT = re.compile(r"""^import\s*(\{|\*|["']|[\w$]+\s*(,|from\b))""")  # not a prose line "import the data"
EXPORT = re.compile(r"^export\s+(const|let|var|function|async|class|default|\{|\*)")
COMMENT = re.compile(r"\{/\*.*?\*/\}|<!--.*?-->", re.DOTALL)
CODE_BLOCK = re.compile(r"(^[ \t]*(`{3,}|~{3,}).*?^[ \t]*\2[ \t]*$)", re.MULTILINE | re.DOTALL)


def _balance(line: str) -> int:
    """Return the number of open brackets minus the number of closed brackets."""
    return sum(line.count(c) for c in "{[(") - sum(line.count(c) for c in "}])")


def _tag_closed(text: str) -> bool:
    """Return True when the text has a ">" outside quotes and braces: the tag ends."""
    quote, depth = "", 0
    for ch in text:
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "\"'`":
            quote = ch
        elif ch in "{}":
            depth += 1 if ch == "{" else -1
        elif ch == ">" and depth <= 0:
            return True
    return False


def strip(text: str) -> str:
    """Return the text with the MDX-only parts blanked and the same number of lines."""
    parts = CODE_BLOCK.split(text)  # text, code block, fence, text, ...: comments outside code only
    text = "".join(COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), p) if i % 3 == 0
                   else (p if i % 3 == 1 else "") for i, p in enumerate(parts))
    lines, out = text.split("\n"), []
    fence, mode, depth = "", "", 0
    front = bool(lines) and lines[0].strip() == "---"
    for i, line in enumerate(lines):
        stripped = line.strip()
        if front or fence:
            out.append(line)
            if front:
                front = not (i > 0 and stripped == "---")
            elif stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
            continue
        if mode:
            out.append("")
            depth += _balance(line) if mode == "export" else 0
            done = {"import": bool(IMPORT_END.search(line)), "export": depth <= 0, "tag": _tag_closed(line)}
            mode = "" if done[mode] else mode
            continue
        if m := FENCE.match(line):
            fence = m.group(1)
            out.append(line)
        elif IMPORT.match(line):
            out.append("")
            mode = "" if IMPORT_END.search(line) else "import"
        elif EXPORT.match(line):
            out.append("")
            depth = _balance(line)
            mode = "export" if depth > 0 else ""
        elif JSX_START.match(line):
            out.append("")
            mode = "" if _tag_closed(stripped[1:]) else "tag"
        else:
            out.append("" if stripped.startswith("{") and stripped.endswith("}") else line)
    return "\n".join(out)


def read_labels(text: str) -> list[str]:
    """Return the labels of the product (label_nl and label_en) of the Labels table of labels.md."""
    lines, out, cols = text.splitlines(), [], []
    inside = False
    for line in lines:
        if line.startswith("## "):
            inside, cols = line[3:].strip() == "Labels", []
            continue
        if not inside or not line.lstrip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if not cols:
            cols = [c.lower() for c in cells]
            continue
        row = dict(zip(cols, cells))
        status = row.get("status", "").lower()
        if set("".join(cells)) <= set("-: ") or not (re.fullmatch(r"(confirmed|bevestigd|en)?", status) or row.get("proposal")):
            continue  # an OPEN-n row with a proposal is open for the proposal: its label is the text of the product
        out += [v for v in (row.get("label_nl", ""), row.get("label_en", "")) if v]
    return out


def mask(text: str, labels: list[str], tables: bool = True) -> str:
    """Return the text with each confirmed label in bold masked, and without table rows when tables is False."""
    pats = [re.compile(re.sub(r"\\\{\w+\\\}", ".+", re.escape(x)) + "$") for x in labels]
    is_label = lambda s: bool(s.strip()) and any(p.match(s.strip()) for p in pats)
    bold = lambda m: "**Label**" if all(is_label(x) for x in re.split(r"\s+>\s+", m.group(1))) else m.group(0)
    out, fence = [], ""
    for line in text.split("\n"):
        if m := FENCE.match(line):
            fence = "" if fence and m.group(1)[0] == fence[0] else (fence or m.group(1))
        elif not fence and not tables and line.lstrip().startswith("|"):
            line = ""
        elif not fence and pats:
            line = re.sub(r"\*\*([^*]+)\*\*", bold, line)
        out.append(line)
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    labels, tables = [], "--no-tables" not in args
    args = [a for a in args if a != "--no-tables"]
    try:
        if "--labels" in args:
            i = args.index("--labels")
            labels = read_labels(pathlib.Path(args[i + 1]).read_text(encoding="utf-8"))
            del args[i:i + 2]
        text = pathlib.Path(args[0]).read_text(encoding="utf-8") if args else sys.stdin.read()
    except (OSError, IndexError) as e:
        print(f"mdxstrip: cannot read the file: {e}", file=sys.stderr)
        return 2
    text = strip(text)
    sys.stdout.write(mask(text, labels, tables) if labels or not tables else text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
