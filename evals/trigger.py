#!/usr/bin/env python3
"""Trigger test for any trigger set: does each skill start for its own requests, and stay quiet for others?

    python3 evals/trigger.py <out> --set evals/<plugin>/triggers.json [--plugin NAME ...] [--skill NAME ...]
                             [--runs-per-variant 5] [--parallel 2] [--model claude-sonnet-5-5] [--effort medium]
                             [--budget 0.5]

Two set forms:
    {"<skill>": {"start": [query, ...], "skip": [query, ...]}, ...}
    {"plugin": ..., "skills": [...], "queries": [{"q": query, "expect": "<skill>" or "none"}, ...]}
The second form can also be the key "triggers" of an evals.json (evals/dev-build/evals.json). The key "work" of the
second form names a fixture folder, relative to the set file. Each run starts in a copy of it. A query of the second
form can have "split": "validation"; the other queries are in the train set. Change a description only for a miss
in the train set, and keep the change only when the validation set does not get worse. --split runs one set only.

The plugins of a set: the "plugin" of the set, the plugin of each skill that the set names (the plugin whose
SKILL.md is not a stub of an old name), the competing plugins of EXTRA, and the plugins that these depend on.
--plugin gives the list instead. Each query runs --runs-per-variant times, isolated through the shared harness
(evals/harness.py, evals/skillrun.py): only these plugins (--plugin-dir), no user plugin, no MCP server, no
CLAUDE.md of the home folder, at most 3 turns, and no tool that writes. A query starts skill X when the run
calls the Skill tool with X. "start" passes when X starts, "skip" when X does not start, "none" when no
skill of the loaded plugins starts. A run that reaches the turn limit has the outcome model_error in meta.json;
only its Skill calls count. The record of each query is in <out>/runs/<id>-r<n>/. Result:
<out>/triggers-result.json, and a table on the standard output.
"""
import argparse
import concurrent.futures
import json
import pathlib
import re
import shutil
import sys
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import skillrun  # noqa: E402

# Plugins that compete with the skills of a set, by the folder of the set (the results of the earlier checks).
EXTRA = {"dev-team": ["dev-stack"], "frontend-stack": ["dev-stack"],
         "stack-split": ["dev-stack", "frontend-stack", "test-stack"]}
BLOCK = ("Write", "Edit", "NotebookEdit", "Bash", "WebFetch", "WebSearch")


def load_set(path):
    """The queries of a set as (id, query, skill, kind), and the plugin and the skills that the set names."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if isinstance(data.get("triggers"), dict):
        data = data["triggers"]
    if "queries" in data:
        queries = [(f"q{i:02d}", q["q"], q["expect"], "expect") for i, q in enumerate(data["queries"], 1)]
        names = list(data.get("skills") or []) + ([data["skill"]] if data.get("skill") else [])
        names += [e for _, _, e, _ in queries if e != "none"]
        return queries, data.get("plugin"), list(dict.fromkeys(names))
    queries = [(f"{skill}-{kind}-{i}", q, skill, kind) for skill, kinds in data.items() if isinstance(kinds, dict)
               for kind in ("start", "skip") for i, q in enumerate(kinds.get(kind) or [], 1)]
    return queries, None, [k for k, v in data.items() if isinstance(v, dict)]


def set_splits(path):
    """The set (train or validation) of each query id of the second form. A query without "split" is in train."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if isinstance(data.get("triggers"), dict):
        data = data["triggers"]
    splits = {f"q{i:02d}": q.get("split", "train") for i, q in enumerate(data.get("queries") or [], 1)}
    bad = sorted({s for s in splits.values() if s not in ("train", "validation")})
    if bad:
        raise SystemExit(f"unknown split {bad}: use train or validation")
    return splits


def set_work(path):
    """The fixture folder of a set (its key "work", relative to the set file), or None. The runs start in a copy of it,
    so a query about "this repository" or "our docs folder" finds files. Without it, the work folder is empty."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if isinstance(data.get("triggers"), dict):
        data = data["triggers"]
    if not data.get("work"):
        return None
    folder = (pathlib.Path(path).resolve().parent / data["work"]).resolve()
    if not folder.is_dir():
        raise SystemExit(f"the work folder of the set is not a folder: {folder}")
    return folder


def skill_plugin(name, root=ROOT):
    """The plugin that holds the skill name. A stub of an old name counts only when no other plugin has it.
    A name with a plugin part (ux-design:ux-setup) gives that plugin when it is in this repository."""
    if ":" in name:
        plugin = name.split(":")[0]
        return plugin if (pathlib.Path(root) / "plugins" / plugin).is_dir() else None
    hits = []
    for f in sorted(pathlib.Path(root, "plugins").glob(f"*/skills/{name}/SKILL.md")):
        text = f.read_text(encoding="utf-8")
        stub = "This skill has a new name" in text or bool(re.search(r"(?m)^description:\s*Old name of", text))
        hits.append((stub, f.parents[2].name))
    return sorted(hits)[0][1] if hits else None


def set_plugins(path, plugin, skills, root=ROOT):
    names = [plugin] if plugin else []
    for skill in skills:
        found = skill_plugin(skill, root)
        if found:
            names.append(found)
        else:
            skillrun.log(f"note: no plugin has the skill {skill}")
    folder = pathlib.Path(path).resolve().parent.name
    names += EXTRA.get(folder, [])
    return skillrun.with_dependencies(list(dict.fromkeys(names)), root)


def loaded_skills(dirs):
    return {f.parent.name for d in dirs for f in pathlib.Path(d).glob("skills/*/SKILL.md")}


def passed(kind, skill, called, known):
    names = [c.split(":")[-1] for c in called]
    skill = skill.split(":")[-1]
    if kind == "skip":
        return skill not in names
    if kind == "expect" and skill == "none":
        return not any(n in known for n in names)
    return skill in names


def run_query(job, args, dirs, known):
    qid, query, skill, kind, n = job
    record = args.runs / "runs" / f"{qid}-r{n}"
    if (record / "meta.json").is_file() and (record / "final.md").is_file():
        meta = json.loads((record / "meta.json").read_text(encoding="utf-8"))
    else:
        work = args.runs / "work"
        work.mkdir(parents=True, exist_ok=True)
        cmd = skillrun.agent_cmd(args, dirs, disallowed=BLOCK, extra=["--max-turns", "3"])
        meta = skillrun.call(cmd, work, record, query, args, dirs=dirs)
        meta.update(query=query, skill=skill, kind=kind, called=skillrun.skill_calls(record / "stream.jsonl"))
        harness.write_run(record, meta)
    called = meta.get("called") or []
    return {"id": qid, "run": n, "skill": skill, "kind": kind, "query": query, "called": called,
            "ok": passed(kind, skill, called, known), "outcome": meta["outcome"], "cost_usd": meta["cost_usd"]}


def table(results):
    groups = defaultdict(lambda: [0, 0])
    for r in results:
        key = (r["skill"], r["kind"], r.get("split", "train"))
        groups[key][0] += r["ok"]
        groups[key][1] += 1
    lines = ["| Skill | Kind | Set | Pass |", "|---|---|---|---|"]
    lines += [f"| {s} | {k} | {x} | {p}/{t} |" for (s, k, x), (p, t) in sorted(groups.items())]
    totals = defaultdict(lambda: [0, 0])
    for (_, _, x), (p, t) in groups.items():
        totals[x][0] += p
        totals[x][1] += t
    lines += [f"| all | all | {x} | {p}/{t} |" for x, (p, t) in sorted(totals.items())]
    lines += [f'MISS {r["id"]} run {r["run"]}: "{r["query"]}" called {r["called"]}' for r in results if not r["ok"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    skillrun.add_args(parser, variants=None, budget=0.5, max_minutes=5.0, stall_minutes=3.0, grader=False)
    parser.add_argument("--set", required=True, type=pathlib.Path, help="trigger set (JSON)")
    parser.add_argument("--plugin", nargs="*", help="load these plugins instead of the plugins of the set")
    parser.add_argument("--skill", nargs="*", help="test only the queries of these skills")
    parser.add_argument("--id", nargs="*", help="test only these queries (ids as in triggers-result.json)")
    parser.add_argument("--split", choices=("train", "validation"), help="test only the queries of this set")
    args = skillrun.check_args(parser.parse_args(argv))
    queries, plugin, skills = load_set(args.set)
    names = skillrun.with_dependencies(args.plugin) if args.plugin else set_plugins(args.set, plugin, skills)
    dirs = skillrun.plugin_dirs(names)
    skillrun.log(f"plugins: {', '.join(names)}")
    if args.skill:
        queries = [q for q in queries if q[2] in args.skill]
    if args.id:
        queries = [q for q in queries if q[0] in args.id]
    splits = set_splits(args.set)
    if args.split:
        queries = [q for q in queries if splits.get(q[0], "train") == args.split]
    fixture = set_work(args.set)
    if fixture:
        shutil.copytree(fixture, args.runs / "work", dirs_exist_ok=True)
        skillrun.log(f"work folder: a copy of {fixture}")
    jobs = [(*q, n) for q in queries for n in range(1, args.runs_per_variant + 1)]
    known = loaded_skills(dirs)
    with concurrent.futures.ThreadPoolExecutor(max(1, args.parallel)) as pool:
        results = list(pool.map(lambda job: run_query(job, args, dirs, known), jobs))
    for r in results:
        r["split"] = splits.get(r["id"], "train")
    out = {"set": str(args.set), "plugins": names, "model": harness.resolve_model(args.model), "effort": args.effort,
           "runs_per_query": args.runs_per_variant, "results": results}
    (args.runs / "triggers-result.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    skillrun.log(table(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
