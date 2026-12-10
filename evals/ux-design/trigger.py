#!/usr/bin/env python3
"""Trigger test: does each skill start for its own requests, and stay quiet for close requests?

    python3 evals/ux-design/trigger.py <out folder> --plugin <plugin folder> [<plugin folder> ...]
                                       [--triggers <file>] [--model sonnet] [--parallel 4]

--triggers defaults to triggers.json in this folder. Other sets: evals/dev-docs/triggers.json
(plugin dev-docs) and evals/dev-team/triggers.json (plugins dev-flow, dev-team, and dev-stack).
Each query runs headless one time, isolated through the shared harness (see run.py): only these
plugins load (--plugin-dir), no user plugin (so no installed copy of the same plugin), no MCP server,
and no CLAUDE.md of the home folder. <out folder> must be outside the home folder. A query counts as a
start of skill X when the run calls the Skill tool with X in its first turns. The record of each query
goes to <out folder>/runs/<skill>-<kind>-<n>/. Result: triggers-result.json in <out folder>, and a
table per skill.
"""
import argparse
import concurrent.futures as cf
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import claude_cmd, harness, start  # noqa: E402


def skill_calls(stream):
    """The skill names of the Skill tool calls in a stream-json file, in order."""
    called = []
    for line in Path(stream).read_text(encoding="utf-8", errors="replace").splitlines() if Path(stream).exists() else []:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        for block in (ev.get("message") or {}).get("content", []) if isinstance(ev.get("message"), dict) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "Skill":
                called.append(str(block.get("input", {}).get("skill", "")))
    return called


def run_query(skill, kind, query, args, out, n=1):
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    plugins = [Path(p).resolve() for p in args.plugin]
    cmd = claude_cmd(args.model, args.budget, mode="default", allowed=("Skill", "Read", "Glob", "Grep"),
                     disallowed=("Write", "Edit", "Bash", "WebFetch", "WebSearch"), plugin_dirs=plugins,
                     allow_tools=("Skill",), extra=["--max-turns", "3"])
    run_dir = out / "runs" / f"{skill}-{kind}-{n}"
    meta = start(cmd, work, run_dir, query, args.model, 10, plugin_dirs=plugins, stream_name="stream.jsonl")
    called = skill_calls(run_dir / "stream.jsonl")
    harness.write_run(run_dir, dict(meta, skill=skill, kind=kind, query=query, called=called))
    hit = any(c.split(":")[-1] == skill for c in called)
    ok = hit if kind == "start" else not hit
    return {"skill": skill, "kind": kind, "query": query, "called": called, "ok": ok,
            "outcome": meta["outcome"], "cost_usd": meta["cost_usd"]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--plugin", required=True, nargs="+")
    p.add_argument("--triggers", type=Path, default=HERE / "triggers.json")
    p.add_argument("--model", default="sonnet")
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--skill", nargs="*", help="test only these skills")
    p.add_argument("--budget", type=float, default=1, help="budget in USD of one query")
    args = p.parse_args()
    out = harness.check_run_dir(args.out)
    out.mkdir(parents=True, exist_ok=True)
    spec = json.loads(args.triggers.read_text(encoding="utf-8"))
    if args.skill:
        spec = {k: v for k, v in spec.items() if k in args.skill}
    jobs = [(s, k, q, i) for s, kinds in spec.items() for k, qs in kinds.items() for i, q in enumerate(qs, 1)]
    with cf.ThreadPoolExecutor(max_workers=args.parallel) as ex:
        results = list(ex.map(lambda j: run_query(*j[:3], args, out, j[3]), jobs))
    (out / "triggers-result.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("| skill | starts (of 5) | quiet (of 5) |\n|---|---|---|")
    for s in spec:
        st = sum(1 for r in results if r["skill"] == s and r["kind"] == "start" and r["ok"])
        sk = sum(1 for r in results if r["skill"] == s and r["kind"] == "skip" and r["ok"])
        print(f"| {s} | {st} | {sk} |")
    for r in results:
        if not r["ok"]:
            print(f'MISS {r["skill"]} {r["kind"]}: "{r["query"]}" called {r["called"]}')


if __name__ == "__main__":
    main()
