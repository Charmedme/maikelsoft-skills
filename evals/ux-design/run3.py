#!/usr/bin/env python3
"""Runs for batch 3 of the ux-design evals: ux-setup (suite setup) and brand-rules (suite brand).

    python3 evals/ux-design/run3.py <runs> --suite setup|brand [--variant baseline skill] [--runs-per-variant 2]
                                    [--parallel 4] [--model sonnet] [--effort high] [--plugin <ux-design folder>]

Each run gets a fresh copy of the fixture of the case in repo/. The baseline gets the common prompt.
The skill variant also gets the skill prompt, with the path of the plugin, and the plugin with
--plugin-dir. The child runs have no permission bypass and run isolated through the shared harness
(see run.py). Suite figma gets one MCP server, the fake Figma server; the isolation check allows only
that server. <runs> must be outside the home folder.
"""
import argparse
import concurrent.futures as cf
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import EFFORTS, RUN_TOOLS, claude_cmd, harness, start  # noqa: E402

SUITES = {
    "setup": {"cases": ["setup-a", "setup-b", "setup-c"], "prompt": "setup-common.md", "skill": "setup-skill.md"},
    "brand": {"cases": ["brand-raw"], "prompt": "brand-common.md", "skill": "brand-skill.md"},
    "figma": {"cases": ["figma-dev", "figma-view"], "prompt": "figma-common.md", "skill": "figma-skill.md", "fakefigma": True},
}


def allow_mcp(names):
    """Let the harness isolation check accept the MCP servers `names` (and no other server).

    harness.isolation_problems refuses each MCP server. The figma suite needs its fake server, so this
    wraps the check (a harness need: an allowed list of MCP servers, see the report of the move).
    """
    check = harness.isolation_problems

    def isolation_problems(init, plugin_dirs=(), expected_model=None):
        if init:
            init = dict(init, mcp_servers=[s for s in init.get("mcp_servers") or []
                                           if not (isinstance(s, dict) and s.get("name") in names)])
        return check(init, plugin_dirs, expected_model)
    harness.isolation_problems = isolation_problems


def fresh_repo(repo, case):
    if repo.exists():
        shutil.rmtree(repo)
    shutil.copytree(HERE / "fixtures" / case, repo)


def run_one(job, args):
    run_dir, case, variant, suite = job
    if (run_dir / "final.md").exists():
        return run_dir, "skipped", 0.0
    run_dir.mkdir(parents=True, exist_ok=True)
    repo = run_dir / "repo"
    fresh_repo(repo, case)
    plugin = Path(args.plugin).resolve()
    prompt = (HERE / "prompts3" / suite["prompt"]).read_text(encoding="utf-8")
    if variant == "skill":
        prompt += "\n" + (HERE / "prompts3" / suite["skill"]).read_text(encoding="utf-8")
    prompt = prompt.replace("<repo>", str(repo)).replace("<plugin>", str(plugin))
    (run_dir / "prompt.md").write_text(prompt, encoding="utf-8")
    plugins = [plugin] if variant == "skill" else []
    allowed, extra = RUN_TOOLS, []
    if suite.get("fakefigma"):
        cfg = {"mcpServers": {"figma": {"command": sys.executable, "args": [str(HERE / "tools" / "fakefigma" / "server.py")],
                                        "env": {"FAKEFIGMA_LOG": str(run_dir / "figma-calls.jsonl")}}}}
        (run_dir / "mcp.json").write_text(json.dumps(cfg), encoding="utf-8")
        extra = ["--mcp-config", str(run_dir / "mcp.json")]
        allowed = ("mcp__figma__*",) + RUN_TOOLS
    cmd = claude_cmd(args.model, args.budget, allowed=allowed, plugin_dirs=plugins, add_dirs=plugins, extra=extra,
                     effort=getattr(args, "effort", None))
    meta = start(cmd, repo, run_dir, prompt, args.model, args.timeout / 60, plugin_dirs=plugins,
                 reset=lambda: fresh_repo(repo, case))
    meta.update(case=case, variant=variant)
    harness.write_run(run_dir, meta, meta["final"] or f"(no final message, {meta['outcome']})")
    return run_dir, meta["outcome"], meta["cost_usd"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("runs")
    p.add_argument("--suite", required=True, choices=sorted(SUITES))
    p.add_argument("--variant", nargs="*", default=["baseline", "skill"])
    p.add_argument("--runs-per-variant", type=int, default=2)
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--model", default="sonnet")
    p.add_argument("--effort", choices=EFFORTS, help="reasoning effort of the runs (default: the model default)")
    p.add_argument("--plugin", default=str(HERE.parents[1] / "plugins" / "ux-design"))
    p.add_argument("--budget", type=float, default=5)
    p.add_argument("--timeout", type=int, default=2400)
    args = p.parse_args()
    runs = harness.check_run_dir(args.runs)
    suite = SUITES[args.suite]
    if suite.get("fakefigma"):
        allow_mcp({"figma"})
    jobs = [(runs / args.suite / case / v / str(n), case, v, suite)
            for case in suite["cases"] for v in args.variant for n in range(1, args.runs_per_variant + 1)]
    total = 0.0
    with cf.ThreadPoolExecutor(max_workers=args.parallel) as ex:
        for run_dir, code, cost in ex.map(lambda j: run_one(j, args), jobs):
            total += cost
            print(f"{run_dir}: {code}, ${cost:.2f}", flush=True)
    print(f"total ${total:.2f}")


if __name__ == "__main__":
    main()
