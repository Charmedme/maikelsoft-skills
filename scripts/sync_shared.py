#!/usr/bin/env python3
"""Copy the shared files into each skill of each plugin.

    python3 scripts/sync_shared.py          # write the copies
    python3 scripts/sync_shared.py --check  # exit 1 if a copy is missing or different

Each skill gets:
    references/language.md  <- shared/language.md
    scripts/doccheck.py     <- shared/doccheck.py
    scripts/convert.py      <- shared/convert.py

Each skill of the dev-build plugin also gets:
    references/grill.md     <- shared/grill.md

Each skill of a plugin that has a plugins/<plugin>/shared/ folder also gets
the files of that folder that its SKILL.md names: a .py file in scripts/, any
other file in references/.

Each skill whose SKILL.md names one of these files also gets it (a .py file in scripts/, else in references/):
    shared/po-questions.md       shared/context.md         shared/runheader.py
    shared/example-mapping.md    shared/cycle.md           shared/specsync.py
    shared/examplecheck.py       shared/review-rules.md    shared/docscheck.py
    shared/riskcheck.py          shared/review-template.md shared/speclock.py
    shared/refine.md             shared/behaviour-spec.md  shared/mutate.py
    shared/heldback.py           shared/stackcheck.py      shared/stack-rules.md
    shared/checks.py (with the modules checks_*.py, which it imports)
    shared/land.py (with checks.py, its modules, and riskcheck.py)
    shared/trunk-mode.md
A SKILL.md names a file when the file name is in the text, with no letter, digit, "_", or "-"
just before it. So "backlog-context.md" does not name "context.md".

Each skill whose SKILL.md names "proto-shell" also gets the files of shared/proto-shell/:
    scripts/<name>.py             <- shared/proto-shell/<name>.py
    references/proto-shell/<name> <- shared/proto-shell/<name> (each other file)

A forwarder (an old skill name with "user-invocable: false" and the line "This skill has a new
name:") gets no copies.

A SKILL.md that has these two marker lines also gets shared/workflow.md between them:
    <!-- BEGIN shared/workflow.md -->
    <!-- END shared/workflow.md -->
"""
import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHARED = ROOT / "shared"
COPIES = {
    SHARED / "language.md": pathlib.Path("references") / "language.md",
    SHARED / "doccheck.py": pathlib.Path("scripts") / "doccheck.py",
    SHARED / "convert.py": pathlib.Path("scripts") / "convert.py",
}
# Shared files for the skills of one plugin only.
PLUGIN_COPIES = {
    "dev-build": {SHARED / "grill.md": pathlib.Path("references") / "grill.md"},
}
# Shared files for each skill that names the file in its SKILL.md.
NAMED_COPIES = [SHARED / name for name in (
    "po-questions.md", "example-mapping.md", "examplecheck.py", "riskcheck.py",
    "context.md", "cycle.md", "review-rules.md", "review-template.md",
    "runheader.py", "specsync.py", "docscheck.py", "speclock.py", "mutate.py",
    "refine.md", "behaviour-spec.md", "heldback.py", "stackcheck.py", "stack-rules.md",
    "checks.py", "land.py", "trunk-mode.md")]
# A shared script that another shared script imports: it goes where that script goes.
CHECKS = ["checks_affected.py", "checks_base.py", "checks_dotnet.py", "checks_run.py"]
COMPANIONS = {"checks.py": CHECKS, "land.py": ["checks.py", *CHECKS, "riskcheck.py"]}
# Shared folders for each skill that names the folder in its SKILL.md.
NAMED_FOLDERS = [SHARED / "proto-shell"]
BLOCK = re.compile(r"(<!-- BEGIN shared/workflow\.md -->\n).*?(<!-- END shared/workflow\.md -->)", re.DOTALL)


def skill_dirs():
    return sorted(p.parent for p in ROOT.glob("plugins/*/skills/*/SKILL.md"))


BEGIN = "<!-- BEGIN shared/workflow.md -->"
END = "<!-- END shared/workflow.md -->"


def names(text: str, name: str) -> bool:
    """Return True when the text names the file: no letter, digit, "_", or "-" just before the name."""
    return re.search(r"(?<![\w-])" + re.escape(name), text) is not None


def is_forwarder(text: str) -> bool:
    """A forwarder only sends its request to the skill with the new name. It gets no copies."""
    return "user-invocable: false" in text.split("\n---", 1)[0] and "This skill has a new name:" in text


def expected_files(skill: pathlib.Path) -> dict:
    if is_forwarder((skill / "SKILL.md").read_text(encoding="utf-8")):
        return {}
    copies = dict(COPIES)
    copies.update(PLUGIN_COPIES.get(skill.parents[1].name, {}))
    files = {skill / rel: src.read_text(encoding="utf-8") for src, rel in copies.items()}
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    for src in NAMED_COPIES:
        if names(text, src.name):
            folder = "scripts" if src.suffix == ".py" else "references"
            files[skill / folder / src.name] = src.read_text(encoding="utf-8")
            for name in COMPANIONS.get(src.name, []):
                files[skill / folder / name] = (SHARED / name).read_text(encoding="utf-8")
    for folder_src in NAMED_FOLDERS:
        if folder_src.name in text:
            for src in sorted(folder_src.iterdir()):
                if not src.is_file() or src.name.startswith("."):
                    continue
                target = (skill / "scripts" / src.name if src.suffix == ".py"
                          else skill / "references" / folder_src.name / src.name)
                files[target] = src.read_text(encoding="utf-8")
    plugin_shared = skill.parents[1] / "shared"
    if plugin_shared.is_dir():
        for src in sorted(plugin_shared.iterdir()):
            if src.is_file() and src.name in text:
                folder = "scripts" if src.suffix == ".py" else "references"
                files[skill / folder / src.name] = src.read_text(encoding="utf-8")
    skill_md = skill / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    begin = [line.strip() for line in text.splitlines()].count(BEGIN)
    end = [line.strip() for line in text.splitlines()].count(END)
    if (begin, end) not in ((0, 0), (1, 1)) or (begin and not BLOCK.search(text)):
        raise SystemExit(f"{skill_md.relative_to(ROOT)}: the workflow markers must be one BEGIN line and "
                         f"one END line, each alone on its line.")
    if BLOCK.search(text):
        workflow = (SHARED / "workflow.md").read_text(encoding="utf-8")
        files[skill_md] = BLOCK.sub(lambda m: m.group(1) + workflow + m.group(2), text)
    return files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="report drift, write nothing")
    args = parser.parse_args()

    drift = []
    skills = skill_dirs()
    for skill in skills:
        for target, content in expected_files(skill).items():
            if target.exists() and target.read_text(encoding="utf-8") == content:
                continue
            drift.append(target.relative_to(ROOT))
            if not args.check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

    if args.check and drift:
        print("Out of date. Run: python3 scripts/sync_shared.py")
        for path in drift:
            print(f"  {path}")
        return 1
    print(f"{len(skills)} skills checked, {len(drift)} {'stale' if args.check else 'updated'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
