"""The case lists of the eval sources, for the check of the measure manifest (evals/measure.json).

measure.py check calls check(): each set must list the full case list of its source (field "source"), and
a set with a variant without the plugin must name it in its variants. A trigger set must list in
"not_counted" exactly the queries that expect a skill that is not in this repository.

Source kinds:
    evals      the names of the cases of a JSON file (key "evals", or the key of the source); with "plugin",
               only the scenarios whose skill is in that plugin (the stack-split scenario files)
    devstack   evals/dev-stack/cases.py (evals.json and cases/)
    stories    the folders of path that have a meta.json
    glob       the file names of a glob, without the suffix
    codefix    the challenge sets that evals/security/codefix/prepare.py makes (set size 5)
    triggers   the query ids that evals/trigger.py gives to a trigger set

Standard library only. Python 3.12 or later.
"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def codefix_sets(set_size=5):
    """The set names of prepare.py: the challenges of each skill in ceil(count / set_size) sets."""
    challenges = json.loads((ROOT / "evals" / "security" / "codefix" / "challenges.json").read_text(encoding="utf-8"))
    out = []
    for skill in ("secure-coding", "web-security"):
        count = -(-sum(1 for c in challenges if c["skill"] == skill) // set_size)
        out += [f"{skill}-{i + 1}" for i in range(count)]
    return out


def trigger_queries(path):
    """[(id, query, skill, kind)] of a trigger set, as evals/trigger.py reads it."""
    return _module("trigger_measure", ROOT / "evals" / "trigger.py").load_set(ROOT / path)[0]


def trigger_labels(path):
    """{query id: "<id> <expected skill> <kind>"} of a trigger set, for the report."""
    return {qid: qid if kind in ("start", "skip") else f"{qid} {kind} {skill}"
            for qid, _query, skill, kind in trigger_queries(path)}


def not_counted(path):
    """{query id: reason} for each query of a trigger set that expects a skill outside this repository."""
    trigger = _module("trigger_measure", ROOT / "evals" / "trigger.py")
    out = {}
    for qid, _query, skill, kind in trigger.load_set(ROOT / path)[0]:
        if kind in ("start", "expect") and skill != "none" and trigger.skill_plugin(skill) is None:
            out[qid] = f"the expected skill {skill} is not in this repository"
    return out


def sources(s):
    """The case names of the source of a set, or None for a fixed list."""
    src = s.get("source") or {"kind": "fixed"}
    kind = src["kind"]
    if kind == "evals":
        data = json.loads((ROOT / src["path"]).read_text(encoding="utf-8"))
        if src.get("plugin"):
            return [k for k, v in data.items() if v["skill"].split("/")[0] == src["plugin"]]
        return [e["name"] for e in data[src.get("key", "evals")]]
    if kind == "devstack":
        return [e["name"] for e in _module("devstack_cases_measure", ROOT / "evals" / "dev-stack" / "cases.py").load_list()]
    if kind == "stories":
        return sorted(p.name for p in (ROOT / src["path"]).iterdir() if (p / "meta.json").is_file())
    if kind == "glob":
        return sorted(p.name[: -len(src["suffix"])] for p in ROOT.glob(src["path"]))
    if kind == "codefix":
        return codefix_sets(src.get("set_size", 5))
    if kind == "triggers":
        return [q[0] for q in trigger_queries(src["path"])]
    if kind == "module":
        # A dict of a Python module, for example CASES of evals/review-flow/bugcases.py.
        sys.path[:0] = [str((ROOT / p).resolve()) for p in src.get("paths", [])]
        return list(getattr(_module(f"measure_src_{src['name'].lower()}", ROOT / src["path"]), src["name"]))
    return None


def check(m):
    """Print each problem of the manifest. Return 1 when there is one, else 0."""
    problems = []
    for plugin, cfg in m["plugins"].items():
        for s in cfg.get("sets") or []:
            where = f"{plugin}/{s['name']}"
            if s.get("without") is not None and s["without"] not in s.get("variants", []):
                problems.append(f"{where}: the variant without the plugin ({s['without']}) is not in variants")
            names = sources(s)
            if names is not None and sorted(names) != sorted(s["cases"]):
                problems.append(f"{where}: the cases differ from the source. Missing: "
                                f"{sorted(set(names) - set(s['cases']))}. Not in the source: "
                                f"{sorted(set(s['cases']) - set(names))}")
            if any(step["cmd"] == s.get("runner") and not step.get("ai") for step in s.get("score") or []):
                problems.append(f"{where}: a score step is the runner, so it needs \"ai\": true")
            if set(s.get("sample") or []) - set(s.get("cases") or []):
                problems.append(f"{where}: the sample has cases that the set does not have: "
                                f"{sorted(set(s['sample']) - set(s.get('cases') or []))}")
            if (s.get("source") or {}).get("kind") == "triggers":
                expected = not_counted(s["source"]["path"])
                if expected != (s.get("not_counted") or {}):
                    problems.append(f"{where}: not_counted must be {json.dumps(expected)}")
    for line in problems:
        print(line)
    print(f"{len(problems)} problems")
    return 1 if problems else 0
