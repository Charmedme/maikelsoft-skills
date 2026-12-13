"""Text rules of a plugin release: versions, changelog parts, and the README plugin table.

release.py imports this module. It uses only the Python standard library.
"""
import re

# A plain version: MAJOR.MINOR.PATCH.
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
# A version heading in Keep a Changelog form: "## [1.2.0] - 2026-10-13".
VERSION_HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\](?: - (\d{4}-\d{2}-\d{2}))?", re.M)
# The [Unreleased] part of a changelog, up to the next version heading or the link definitions.
UNRELEASED = re.compile(r"^## \[Unreleased\][^\n]*\n(.*?)(?=^## \[|^\[[^\]]+\]: |\Z)", re.M | re.S)
# A link definition at the end of a changelog: "[1.2.0]: https://...".
LINK = re.compile(r"^\[([^\]]+)\]: (\S+)$", re.M)
# Sections of Keep a Changelog that make a major, minor, or patch change.
MAJOR_SECTIONS = {"Removed"}
# Words in an entry that mark a breaking change.
MAJOR_WORDS = re.compile(r"\b(BREAKING|Action required)\b", re.I)
MINOR_SECTIONS = {"Added", "Changed", "Deprecated"}
PATCH_SECTIONS = {"Fixed", "Security"}


def parse_version(text: str):
    m = SEMVER.match(text or "")
    if not m:
        raise SystemExit(f"'{text}' is not a version in the form MAJOR.MINOR.PATCH.")
    return tuple(int(x) for x in m.groups())


def unreleased_sections(changelog: str) -> dict:
    """Return {section name: [entries]} of the [Unreleased] part."""
    m = UNRELEASED.search(changelog)
    if not m:
        return {}
    sections, current = {}, None
    for line in m.group(1).splitlines():
        head = re.match(r"^### (\w[\w ]*)", line)
        if head:
            current = head.group(1).strip()
            sections.setdefault(current, [])
        elif current and line.startswith("- "):
            sections[current].append(line[2:].strip())
    return {k: v for k, v in sections.items() if v}


def propose_bump(version, sections: dict):
    """Return (bump, reason). bump is major, minor, patch, or None."""
    if not sections:
        return None, "[Unreleased] has no entries."
    names = set(sections)
    text = " ".join(e for v in sections.values() for e in v)
    if names & MAJOR_SECTIONS or MAJOR_WORDS.search(text):
        if version[0] == 0:  # SemVer: in 0.y.z a breaking change raises the minor number
            return "minor", "a breaking change in a 0.y.z version"
        return "major", "a removal or a breaking change"
    if names & MINOR_SECTIONS:
        return "minor", "new or changed behavior: " + ", ".join(sorted(names & MINOR_SECTIONS))
    if names <= PATCH_SECTIONS:
        return "patch", "only fixes"
    return "minor", "sections that are not standard: " + ", ".join(sorted(names - PATCH_SECTIONS))


def bumped(version, bump):
    major, minor, patch = version
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def cell_names(cell: str, name: str) -> bool:
    """True when a table cell is the plugin name: plain, a link text, in backticks, or in bold."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    return text.strip().strip("*\x60 ") == name


def readme_rows(lines, name):
    """(line index, version column) of each table row whose first cell names the plugin.

    Only tables with a "Version" column count, so a version in a description cell is never read."""
    col = None
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            col = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col is None:
            low = [c.lower() for c in cells]
            col = low.index("version") if "version" in low else -1
            continue
        if col < 0 or set(line.strip()) <= set("|-: ") or col >= len(cells):
            continue
        if cell_names(cells[0], name):
            yield i, col


def newest_section(changelog: str, version: str) -> str:
    m = re.search(r"^## \[" + re.escape(version) + r"\][^\n]*\n(.*?)(?=^## \[|^\[[^\]]+\]: |\Z)", changelog, re.M | re.S)
    return m.group(1).strip() if m else "(no changelog section for this version)"
