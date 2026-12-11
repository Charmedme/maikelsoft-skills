#!/usr/bin/env python3
"""The eval set installed of dev-stack: the stack plugins installed, against no plugin.

    python3 evals/dev-stack/installed.py <root>/dev-stack [--out <file>]

The variant plugin installs copies of the stack plugins with --plugin-dir and gives no hint to use a skill.
The variant bare has no plugin. Both variants have the Skill tool, so the built-in skills of Claude Code are
in both. docs/work/measure/installed-plugin.md tells the design.

run.py uses this module for the plugin copies, the blocked tools, the prompt sentence, and the isolation
check after each run. The command reads the run folders <root>/dev-stack/<combination>/<case>/<variant>/<n>
and writes installed.json (default: in the folder that it reads): one row for each run, and the totals.

Standard library only. Python 3.12 or later.
"""
import argparse
import collections
import hashlib
import json
import os
import pathlib
import random
import shutil
import statistics
import sys
import uuid

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import measure_report  # noqa: E402
import skillrun  # noqa: E402

VARIANTS = ("bare", "plugin")
PLUGINS = ("dev-stack", "test-stack")
# Tools that start more agents or later work: they make the cost go up, and a run of main has none of them.
BLOCKED = ("Workflow", "CronCreate", "CronDelete", "ScheduleWakeup", "RemoteTrigger")
OLD_SENTENCE = "Read only the files in the repository and in the skill folder below."
NEW_SENTENCE = "Do not read other repositories on this machine."
EDIT_TOOLS = ("Edit", "Write", "NotebookEdit")


def prompt(text):
    """The prompt of both variants: the sentence about the skill folder replaced with a neutral one."""
    if OLD_SENTENCE not in text:
        raise ValueError("runner.md changed: the sentence about the skill folder is not in the common part")
    return text.replace(OLD_SENTENCE, NEW_SENTENCE)


def source_hash(source, folder=None):
    """A hash of the names and contents of the files of source, read in folder (default: source). A file that
    a run adds to a copy (a cache of a skill script) does not change the hash of the copy."""
    folder = pathlib.Path(folder or source)
    h = hashlib.sha256()
    for f in sorted(p for p in pathlib.Path(source).rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        copy = folder / f.relative_to(source)
        h.update(str(f.relative_to(source)).encode() + b"\0" + (copy.read_bytes() if copy.is_file() else b"missing") + b"\0")
    return h.hexdigest()[:16]


def copy_plugins(dest, root=ROOT):
    """Copy the stack plugins to dest once, and return the copies. Runners of the same measure run start at
    the same time: each one copies to a folder of its own and renames it, and the first rename wins.
    A copy of other plugin files (a skill changed after an earlier batch) stops the run."""
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for name in skillrun.with_dependencies(list(PLUGINS), root):
        target = dest / name
        if (target / ".claude-plugin" / "plugin.json").is_file():
            source = pathlib.Path(root) / "plugins" / name
            if source_hash(source, target) != source_hash(source):
                raise SystemExit(f"{target} differs from plugins/{name}: remove {dest} or use a new root")
        else:
            tmp = dest / f".{name}-{uuid.uuid4().hex}"
            shutil.copytree(pathlib.Path(root) / "plugins" / name, tmp)
            try:
                os.rename(tmp, target)
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True)
        out.append(target)
    return out


def is_stub(skill_md):
    text = pathlib.Path(skill_md).read_text(encoding="utf-8")
    return "This skill has a new name" in text or "description: Old name of" in text


def stack_skills(dirs):
    """{(plugin, skill name): True for a stub of an old name} of the skill folders of the plugin copies. A
    stub has the same name as the real skill in another plugin (dev-stack:dotnet-testing is a stub of
    test-stack:dotnet-testing), so the key holds the plugin."""
    return {(pathlib.Path(d).name, f.parent.name): is_stub(f)
            for d in dirs for f in sorted(pathlib.Path(d).glob("skills/*/SKILL.md"))}


def is_stack_skill(full, skills):
    """True for a call of a real stack skill: with a plugin part, that skill of that plugin; without one, a
    real skill of that name in any of the plugins."""
    base = full.split(":")[-1]
    if ":" in full:
        return skills.get((full.split(":")[0], base)) is False
    return any(not stub for (_, name), stub in skills.items() if name == base)


def personal_skills(home=None):
    """The names of the personal skills of the machine (~/.claude/skills)."""
    folder = pathlib.Path(home or pathlib.Path.home()) / ".claude" / "skills"
    return {p.name for p in folder.iterdir() if p.is_dir()} if folder.is_dir() else set()


def isolation(init, variant, dirs, personal=()):
    """The problems of the init event of one run: a plugin that is not a copy of the variant, a skill of a
    plugin that the variant does not have, or a skill without a plugin part that has the name of a stack
    skill or of a personal skill. An empty list means the run is isolated."""
    dirs = list(dirs) if variant == "plugin" else []
    problems = skillrun.foreign_plugins(init, dirs)
    allowed = {pathlib.Path(d).name for d in dirs}
    allowed |= {p.get("name") for p in (init or {}).get("plugins") or [] if isinstance(p, dict) and p.get("path") == "builtin"}
    stack_names = {name for _, name in stack_skills([ROOT / "plugins" / p for p in PLUGINS])}
    for skill in (init or {}).get("skills") or []:
        skill = str(skill)
        if ":" in skill and skill.split(":")[0] not in allowed:
            problems.append(f"skill {skill}")
        elif ":" not in skill and skill in stack_names | set(personal):
            problems.append(f"skill {skill} without a plugin part")
    return problems


def tool_uses(stream):
    return [(b.get("name"), b.get("input") or {}) for b in skillrun.blocks(stream) if b.get("type") == "tool_use"]


def skill_use(stream, expected, skills, review):
    """The skill measures of one run. skills is the map of stack_skills."""
    called, stack, first_stack, first_edit, read_md = [], [], None, None, False
    for i, (name, inp) in enumerate(tool_uses(stream)):
        if name == "Skill":
            full = str(inp.get("skill", ""))
            called.append(full)
            if is_stack_skill(full, skills):
                stack.append(full.split(":")[-1])
                first_stack = i if first_stack is None else first_stack
        elif name in EDIT_TOOLS and first_edit is None:
            first_edit = i
        elif name == "Read":
            path = str(inp.get("file_path", ""))
            read_md = read_md or (path.endswith("/SKILL.md") and "/_plugins/" in path)
    before = None if review or first_edit is None else first_stack is not None and first_stack < first_edit
    return {"called": called, "stack": stack, "any_stack": bool(stack), "expected": expected in stack,
            "before_edit": before, "read_skill_md": read_md}


def kind_of(ev):
    if ev.get("kind") == "review":
        return "review"
    return "trap" if ev["name"].endswith("-trap") else "feature"


def rows(root, evals, skills):
    """One row for each run folder <root>/<combination>/<case>/<variant>/<n> with a final.md."""
    out = []
    s = {"adapter": "checks", "judges": True}
    for combo_dir in sorted(p for p in pathlib.Path(root).iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
        for final in sorted(combo_dir.glob("*/*/*/final.md")):
            run = final.parent
            case, variant, n = run.parts[-3], run.parts[-2], run.parts[-1]
            if case not in evals or variant not in VARIANTS:
                continue
            ev = evals[case]
            result = measure_report.run_result(s, combo_dir, case, variant, int(n), {}) or {}
            meta = result.get("meta") or {}
            row = {"combo": combo_dir.name, "case": case, "kind": kind_of(ev), "skill": ev["skill"],
                   "variant": variant, "run": int(n), "outcome": meta.get("outcome"),
                   "isolation": meta.get("isolation") or [], "rate": result.get("rate"),
                   "ungraded": result.get("ungraded"), "cost": meta.get("cost_usd"), "minutes": result.get("minutes")}
            row.update(skill_use(run / "stream.jsonl", ev["skill"], skills, row["kind"] == "review"))
            out.append(row)
    return out


def usable(rows_):
    """The runs that ended ok and were isolated: the source of the skill measures."""
    return [r for r in rows_ if r["outcome"] == "ok" and not r["isolation"]]


def counted(rows_):
    """The usable runs with checks and a grade: the source of the pass rates. A run without a grade would
    compare checks alone with checks and judges."""
    return [r for r in usable(rows_) if r["rate"] is not None and not r.get("ungraded")]


def mean(values):
    values = [v for v in values if v is not None]
    return statistics.mean(values) if values else None


def share(values):
    values = [v for v in values if v is not None]
    return {"count": sum(1 for v in values if v), "of": len(values), "share": mean([1.0 if v else 0.0 for v in values])}


def paired(rows_, seed=7, rounds=2000):
    """The difference plugin minus bare for each case and combination, with wins, ties, losses, and a
    bootstrap interval of 95 % of the mean difference."""
    by = collections.defaultdict(dict)
    for r in rows_:
        by[(r["combo"], r["case"])].setdefault(r["variant"], []).append(r["rate"])
    diffs = [mean(v["plugin"]) - mean(v["bare"]) for v in by.values() if v.get("plugin") and v.get("bare")]
    out = {"pairs": len(diffs), "mean": mean(diffs), "wins": sum(1 for d in diffs if d > 1e-9),
           "ties": sum(1 for d in diffs if abs(d) <= 1e-9), "losses": sum(1 for d in diffs if d < -1e-9), "low": None, "high": None}
    if len(diffs) > 1:
        rng = random.Random(seed)
        means = sorted(statistics.mean(rng.choice(diffs) for _ in diffs) for _ in range(rounds))
        out["low"], out["high"] = means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]
    return out


def group(rows_):
    return {"bare": mean(r["rate"] for r in rows_ if r["variant"] == "bare"),
            "plugin": mean(r["rate"] for r in rows_ if r["variant"] == "plugin"), "paired": paired(rows_)}


def summary(all_rows):
    ok = counted(all_rows)
    plugin = [r for r in usable(all_rows) if r["variant"] == "plugin"]
    return {
        "runs": len(all_rows), "counted": len(ok),
        "left_out": [{k: r[k] for k in ("combo", "case", "variant", "outcome", "isolation")} for r in all_rows if r not in ok],
        "total": group(ok),
        "by_kind": {k: group([r for r in ok if r["kind"] == k]) for k in ("feature", "trap", "review")},
        "by_combo": {c: group([r for r in ok if r["combo"] == c]) for c in sorted({r["combo"] for r in ok})},
        "use": {"any_stack": share(r["any_stack"] for r in plugin), "expected": share(r["expected"] for r in plugin),
                "before_edit": share(r["before_edit"] for r in plugin), "read_skill_md": share(r["read_skill_md"] for r in plugin),
                "bare_called": sorted({c for r in usable(all_rows) if r["variant"] == "bare" for c in r["called"]})},
        "cost": {v: {"mean": mean(r["cost"] for r in ok if r["variant"] == v),
                     "total": sum(r["cost"] or 0 for r in all_rows if r["variant"] == v)} for v in VARIANTS},
        "minutes": {v: mean(r["minutes"] for r in ok if r["variant"] == v) for v in VARIANTS},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", type=pathlib.Path, help="<root>/dev-stack of the measure run")
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args(argv)
    import cases  # noqa: E402  (the case list reads files of this folder)
    evals = {e["name"]: e for e in cases.load_list()}
    copies = [args.root / "_plugins" / p for p in PLUGINS]
    skills = stack_skills([c for c in copies if c.is_dir()] or [ROOT / "plugins" / p for p in PLUGINS])
    all_rows = rows(args.root, evals, skills)
    data = {"summary": summary(all_rows), "rows": all_rows}
    out = args.out or args.root / "installed.json"
    out.write_text(json.dumps(data, indent=1), encoding="utf-8")
    t = data["summary"]["total"]
    print(f"{out}: {data['summary']['counted']} of {data['summary']['runs']} runs counted; "
          f"bare {t['bare']}, plugin {t['plugin']}, paired {t['paired']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
