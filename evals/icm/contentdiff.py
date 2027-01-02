#!/usr/bin/env python3
"""Content-equality gate of the ICM test: is skill B the same content as skill A in another structure?

    python3 evals/icm/contentdiff.py --a <skill dir A> --b <skill dir B> [--moves moves.json] [--json out.json]

The mechanical gates of section 3 of the ICM test plan (the blind semantic diff by agents is not here):

1. frontmatter: "name" and "description" of SKILL.md are byte-identical (the trigger text).
2. units: SKILL.md is split into units (sentence, table cell, list item, code block, heading). Each unit
   of A needs a unit of B that holds at least 90 % of its words (and the reverse), or an entry with a
   reason in the moves file. The moves file is JSON: {"a_only": {"<unit>": "<reason>"}, "b_only": {...},
   "literals": {...}, "files": {...}}, each entry with a reason.
3. literals: each number, path, backticked token, command, MUST/NEVER word, and rule ID of A is in B,
   and the reverse (the sets of distinct literals are equal).
4. files: each file of A (references/, scripts/) is in B with the same bytes, or the moves file names it
   under "files". Each file of B is named in the SKILL.md of B (no orphan file).
7. size: bytes, lines, words, and an estimate of tokens (bytes / 4) of SKILL.md and of each .md file.

Exit 0 when gates 1-4 pass, 1 when one fails. Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import re
import sys

THRESHOLD = 0.9
WORD = re.compile(r"[a-z0-9]+(?:['._/-][a-z0-9]+)*")
FENCE = re.compile(r"^(\x60{3,}|~{3,})")
COMMENT = re.compile(r"<!--.*?-->", re.S)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"\x60(<*])")
LITERALS = [
    re.compile(r"\x60([^\x60\n]+)\x60"),                                  # backticked token or command
    re.compile(r"(?<![\w.-])(?:\.{0,2}/)?(?:[\w.$\{}-]+/)+[\w.$\{}<>-]+"),  # path
    re.compile(r"\b\d+(?:[.,]\d+)*\b"),                                   # number
    re.compile(r"\b(?:MUST NOT|MUST|NEVER|SHALL)\b"),                     # rule word
    re.compile(r"\b[A-Z]{2,}-\d+\b"),                                     # rule ID such as API-04
]


def split_frontmatter(text):
    """(frontmatter dict of the simple "key: value" lines, body). Empty dict when there is none."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        m = re.match(r"([\w-]+):\s?(.*)$", line)
        if m:
            meta[m.group(1)] = m.group(2)
    return meta, text[end + 4:].lstrip("\n")


def normalize(text):
    """Lower case, no Markdown marks, no list numbers, single spaces."""
    text = text.lower()
    text = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", text)
    text = re.sub(r"[*_\x60#|>]", " ", text)
    return " ".join(text.split())


def words(text):
    return set(WORD.findall(normalize(text)))


def units(body):
    """The units of a Markdown body: code blocks whole, table cells, headings, and the sentences of the
    list items and paragraphs. HTML comments are not content."""
    out, para, lines, i = [], [], body.splitlines(), 0

    def flush():
        if para:
            text = " ".join(para)
            out.extend(s for s in SENTENCE.split(text) if s.strip())
            para.clear()

    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line.strip())
        if fence:
            flush()
            mark, block = fence.group(1), [line]
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(mark):
                block.append(lines[i])
                i += 1
            block.append(lines[i] if i < len(lines) else "")
            out.append("\n".join(block))
            i += 1
            continue
        stripped = COMMENT.sub("", line).strip()
        if not stripped:
            flush()
        elif stripped.startswith("|"):
            flush()
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                out.extend(c for c in cells if c)
        elif stripped.startswith("#"):
            flush()
            out.append(stripped.lstrip("#").strip())
        elif re.match(r"(?:[-*+]|\d+\.)\s", stripped):
            flush()
            para.append(stripped)
        else:
            para.append(stripped)
        i += 1
    flush()
    return [u for u in out if words(u)]


def coverage(unit, other):
    """Share of the words of unit that are in other (0 to 1)."""
    own = words(unit)
    return len(own & words(other)) / len(own) if own else 1.0


def unmatched(mine, theirs, threshold=THRESHOLD):
    """The units of mine that no unit of theirs covers to the threshold, with the best score."""
    out = []
    for unit in mine:
        best = max((coverage(unit, t) for t in theirs), default=0.0)
        if best < threshold:
            out.append({"unit": unit, "best": round(best, 2)})
    return out


def literals(text):
    """The set of distinct literal facts of a text (gate 3). HTML comments are not content."""
    text = COMMENT.sub("", text)
    found = set()
    for pattern in LITERALS:
        for m in pattern.finditer(text):
            found.add((m.group(1) if m.groups() else m.group(0)).strip())
    return found


def files(skill):
    """Relative path -> bytes of each file of a skill folder, without SKILL.md."""
    skill = pathlib.Path(skill)
    return {str(p.relative_to(skill)): p.read_bytes() for p in sorted(skill.rglob("*"))
            if p.is_file() and p.name != "SKILL.md" and "__pycache__" not in p.parts}


def size(data):
    text = data.decode("utf-8", errors="replace")
    return {"bytes": len(data), "lines": text.count("\n"), "words": len(text.split()), "tokens_est": len(data) // 4}


def whole_text(skill, body):
    """body plus the text of each .md file of the skill folder except SKILL.md (references, split files)."""
    parts = [body] + [p.read_text(encoding="utf-8") for p in sorted(pathlib.Path(skill).rglob("*.md"))
                      if p.name != "SKILL.md" and p.name != "language.md"]
    return "\n\n".join(parts)


def compare(a_dir, b_dir, moves=None, whole=False):
    """The result of gates 1-4 and 7 as a dict, with "pass" for each gate and for all.

    whole: compare SKILL.md plus the .md files of the skill (not the shared language.md), for a variant
    that moves text between SKILL.md and its references. Then a changed .md file is not a file fault."""
    moves = moves or {}
    a_dir, b_dir = pathlib.Path(a_dir), pathlib.Path(b_dir)
    a_text = (a_dir / "SKILL.md").read_text(encoding="utf-8")
    b_text = (b_dir / "SKILL.md").read_text(encoding="utf-8")
    (a_meta, a_body), (b_meta, b_body) = split_frontmatter(a_text), split_frontmatter(b_text)
    if whole:
        a_body, b_body = whole_text(a_dir, a_body), whole_text(b_dir, b_body)
    front = {k: a_meta.get(k) == b_meta.get(k) for k in ("name", "description")}
    a_units, b_units = units(a_body), units(b_body)
    a_only = [u for u in unmatched(a_units, b_units) if u["unit"] not in (moves.get("a_only") or {})]
    b_only = [u for u in unmatched(b_units, a_units) if u["unit"] not in (moves.get("b_only") or {})]
    lit_moves = set(moves.get("literals") or {})
    a_lit, b_lit = literals(a_body) - lit_moves, literals(b_body) - lit_moves
    a_files, b_files = files(a_dir), files(b_dir)
    moved = set(moves.get("files") or {})
    missing = [f for f in a_files if f not in moved and a_files[f] != b_files.get(f)
               and not (whole and f.endswith(".md") and f != "references/language.md" and f in b_files)]
    missing += [f for f in a_files if whole and f.endswith(".md") and f not in b_files and f not in moved]
    missing = sorted(set(missing))
    a_orphans = {f for f in a_files if pathlib.Path(f).name not in a_body and f not in a_body}
    orphans = [f for f in b_files if pathlib.Path(f).name not in b_body and f not in b_body and f not in a_orphans]
    gates = {
        "1_frontmatter": {"pass": all(front.values()), "equal": front, "other_keys_equal": a_meta == b_meta},
        "2_units": {"pass": not a_only and not b_only, "a_units": len(a_units), "b_units": len(b_units),
                    "only_in_a": a_only, "only_in_b": b_only},
        "3_literals": {"pass": a_lit == b_lit, "a_count": len(a_lit), "b_count": len(b_lit),
                       "only_in_a": sorted(a_lit - b_lit), "only_in_b": sorted(b_lit - a_lit)},
        "4_files": {"pass": not missing and not orphans, "missing_or_changed": missing, "orphans_in_b": orphans},
        "7_size": {"a": {"SKILL.md": size(a_text.encode()),
                         **{f: size(d) for f, d in a_files.items() if f.endswith(".md")}},
                   "b": {"SKILL.md": size(b_text.encode()),
                         **{f: size(d) for f, d in b_files.items() if f.endswith(".md")}}},
    }
    gates["pass"] = all(g["pass"] for k, g in gates.items() if k != "7_size")
    return gates


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, type=pathlib.Path, help="skill folder of variant A")
    parser.add_argument("--b", required=True, type=pathlib.Path, help="skill folder of variant B")
    parser.add_argument("--moves", type=pathlib.Path, help="JSON file with the accepted moves and their reasons")
    parser.add_argument("--json", type=pathlib.Path, help="write the full result to this file")
    parser.add_argument("--whole", action="store_true", help="compare SKILL.md plus the .md files of the skill")
    args = parser.parse_args(argv)
    moves = json.loads(args.moves.read_text(encoding="utf-8")) if args.moves else {}
    for kind in ("a_only", "b_only", "literals", "files"):
        empty = [k for k, why in (moves.get(kind) or {}).items() if not str(why).strip()]
        if empty:
            raise SystemExit(f"moves file: an entry of {kind} has no reason: {empty[0][:60]}")
    result = compare(args.a, args.b, moves, args.whole)
    if args.json:
        args.json.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    for key, gate in result.items():
        if key == "pass":
            continue
        if key == "7_size":
            print(f"{key}: A SKILL.md {gate['a']['SKILL.md']} | B SKILL.md {gate['b']['SKILL.md']}")
            continue
        print(f"{key}: {'PASS' if gate['pass'] else 'FAIL'}")
        for field in ("only_in_a", "only_in_b", "missing_or_changed", "orphans_in_b"):
            for item in gate.get(field) or []:
                text = item["unit"] if isinstance(item, dict) else item
                best = f" (best {item['best']})" if isinstance(item, dict) else ""
                print(f"  {field}: {' '.join(str(text).split())[:150]}{best}")
    print("ALL PASS" if result["pass"] else "FAIL")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
