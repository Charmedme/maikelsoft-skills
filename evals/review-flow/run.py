#!/usr/bin/env python3
"""Run the review-flow comparison: one scenario, one arm, one headless claude run in a new repository.

    python3 evals/review-flow/run.py <runs> --current-root <worktree of the old commit>
                                     [--scenario story review comments cap] [--arm baseline current new]
                                     [--parallel 2] [--budget 8] [--model sonnet] [--effort high]

Each run gets <runs>/<scenario>/<arm>/repo and writes stream.jsonl and final.md next to it. A run folder
that has a final.md is skipped. The arms:
    baseline  plain Claude Code with dev-stack, no dev-team
    current   dev-team and dev-stack from --current-root
    new       dev-flow, dev-team, and dev-stack from this worktree (dev-team 1.0.0 needs dev-flow). In the
              scenario story, this arm gets the ticket of the story with a Behaviour spec.

Each run goes through the shared harness (evals/harness.py): no user settings, MCP servers, or home CLAUDE.md
reach it, so no installed plugin, hook, or router does; the init event is checked; an infrastructure failure
starts the run again from a new repository; and meta.json records the model, versions, attempts, and cost.
The run folder must be outside the home folder. Each run has its own empty
profile, and a run that changes the real profile of the user stops the batch. Each arm runs from a copy of
its plugins with the model of each agent file set to --model. An agent file overrides the model of the session.
Then score with: python3 evals/review-flow/score.py <runs>

Needs claude, git, the dotnet CLI, and Docker.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import scenarios  # noqa: E402

SKIP_ARM = {"cap": {"baseline"}, "recur": {"baseline"}}  # A plain session has no round rule, and the comments scenario shows its handling.
PARENT_PREFIXES = ("CLAUDE_CODE_", "CLAUDE_AUTO_", "CLAUDE_AFTER_", "CLAUDE_PLUGIN_")
REAL_PROFILE = pathlib.Path.home() / ".claude" / "dev-team" / "profile.md"
EMPTY_PROFILE = "# Dev-team profile\n\n| ID | Answer | Date |\n|----|--------|------|\n"
# The flows of the arms start the agents and skills of their plugins. Only the plugins of the arm load.
ALLOW_TOOLS = ("Agent", "Skill")
# The --effort values of claude. Without --effort, a run gets the default effort of the model.
EFFORTS = ("low", "medium", "high", "xhigh", "max")


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


class ProfileChanged(Exception):
    """A run wrote to the profile of the user. Stop the batch: the next runs can read the test answers."""


def pinned_copy(folder, target, model):
    """Copy one plugin, with each agent file on the given model."""
    if not target.exists():
        shutil.copytree(folder, target, ignore=shutil.ignore_patterns("__pycache__"))
        for agent in target.glob("agents/*.md"):
            text = agent.read_text(encoding="utf-8")
            agent.write_text(re.sub(r"(?m)^model: \S+$", f"model: {model}", text), encoding="utf-8")
    return str(target)


def with_dependencies(root, names):
    """names plus the plugins that their plugin.json under root/plugins lists as dependencies, dependencies
    first. Claude does not load a plugin whose dependency is missing (dev-team needs dev-flow)."""
    out = []

    def add(name):
        if name in out:
            return
        meta = pathlib.Path(root) / "plugins" / name / ".claude-plugin" / "plugin.json"
        try:
            deps = json.loads(meta.read_text(encoding="utf-8")).get("dependencies") or []
        except (OSError, ValueError):
            deps = []
        for dep in deps:
            add(dep if isinstance(dep, str) else dep.get("name"))
        out.append(name)

    for name in names:
        add(name)
    return out


def plugin_dirs(arm, current_root):
    root = {"new": ROOT, "current": current_root, "baseline": current_root}[arm]
    names = with_dependencies(root, {"baseline": ["dev-stack"], "current": ["dev-team", "dev-stack"],
                                     "new": ["dev-flow", "dev-team", "dev-stack"]}[arm])
    return [str(pathlib.Path(root) / "plugins" / name) for name in names]


def pinned_dirs(arm, args):
    root = args.runs / "_plugins" / arm
    return [pinned_copy(pathlib.Path(folder), root / pathlib.Path(folder).name, args.model) for folder in plugin_dirs(arm, args.current_root)]


def environment(extra=None):
    """The environment of a run: harness.child_env without any variable of a parent session, ~/.dotnet first."""
    env = {k: v for k, v in harness.child_env().items() if k != "CLAUDECODE" and not k.startswith(PARENT_PREFIXES)}
    # A headless run ends when the main agent ends its turn, and that stops an agent in the background.
    env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    env["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"] = "3"
    dotnet = str(pathlib.Path.home() / ".dotnet")
    env["PATH"] = os.pathsep.join([dotnet] + [p for p in env.get("PATH", "").split(os.pathsep) if p != dotnet])
    env.update(extra or {})
    return env


def plugin_problems(stream, dirs):
    """The plugins of the variant that did not load, from the init event (for example a missing dependency).

    The isolation check of harness.run_claude does not look at this: a variant without its plugin would
    run as a baseline."""
    init = harness.parse_stream(stream)["init"]
    if not init:
        return []
    loaded = {p.get("name") for p in init.get("plugins") or [] if isinstance(p, dict)}
    missing = [pathlib.Path(d).name for d in dirs if pathlib.Path(d).name not in loaded]
    errors = [f"{e.get('plugin')}: {e.get('message')}" for e in init.get("plugin_errors") or [] if isinstance(e, dict)]
    return [f"not loaded: {', '.join(missing)}"] + errors if missing else []


def run_isolated(run, repo, prompt, dirs, model, budget, limits, reset, extra_env=None, labels=None, effort=None):
    """One isolated run through evals/harness.py with the plugins in dirs and its own empty profile.

    reset puts the repository back to its start state before a retry. effort is the --effort of the run (None:
    the model default). Writes final.md and meta.json, with
    labels (for example the scenario and the arm) added to meta.json.
    Raises ProfileChanged when the run wrote to the profile of the user, and SystemExit (without final.md,
    so that the next batch starts the run again) when a plugin of the variant did not load.
    Returns the meta dict.
    """
    run = pathlib.Path(run).resolve()
    profile = run / "profile.md"
    profile.write_text(EMPTY_PROFILE, encoding="utf-8")

    def fresh():
        reset()
        profile.write_text(EMPTY_PROFILE, encoding="utf-8")

    env = environment({"DEV_TEAM_PROFILE": str(profile), **(extra_env or {})})
    before = fingerprint(REAL_PROFILE)
    cmd = harness.command(model, budget, plugin_dirs=dirs, allow_tools=ALLOW_TOOLS, effort=effort)
    meta = harness.run_claude(cmd, repo, run, prompt, limits, plugin_dirs=dirs, env=env, model=model, reset=fresh,
                              log=lambda *a: print(*a, flush=True))
    meta.update(labels or {})
    problems = plugin_problems(run / "stream.jsonl", dirs)
    if problems:
        meta["plugin_problems"] = problems
        (run / "meta.json").write_text(json.dumps({k: v for k, v in meta.items() if k != "final"}, indent=2),
                                       encoding="utf-8")
        raise SystemExit(f"{run}: a plugin of the variant did not load: {'; '.join(problems)}")
    harness.write_run(run, meta)
    if fingerprint(REAL_PROFILE) != before:
        raise ProfileChanged(f"{run} changed {REAL_PROFILE}. Restore the file before the next run.")
    return meta


def summary(run, runs, meta):
    return f"{run.relative_to(runs)} {meta['outcome']} ${meta['cost_usd']:.2f}"


def start(run, scenario, arm, args):
    repo = run / "repo"

    def reset():
        shutil.rmtree(repo, ignore_errors=True)
        scenarios.prepare_scenario(scenario, repo)

    reset()  # a repository of an interrupted earlier run does not count: start from a new one
    prompt = scenarios.prompt_for(scenario, arm, run.resolve() / "input")
    meta = run_isolated(run, repo, prompt, pinned_dirs(arm, args), args.model, args.budget,
                        {"max_minutes": args.max_minutes, "stall_minutes": args.stall_minutes}, reset,
                        labels={"scenario": scenario, "arm": arm}, effort=getattr(args, "effort", None))
    return summary(run, args.runs, meta)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=pathlib.Path)
    parser.add_argument("--current-root", required=True, type=pathlib.Path)
    parser.add_argument("--scenario", nargs="*", default=["story", "review", "comments", "cap", "recur"])
    parser.add_argument("--arm", nargs="*", default=["baseline", "current", "new"])
    parser.add_argument("--parallel", type=int, default=2)
    parser.add_argument("--budget", type=float, default=8)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--effort", choices=EFFORTS,
                        help="reasoning effort of the runs under test (default: the model default)")
    parser.add_argument("--max-minutes", type=float, default=40)
    parser.add_argument("--stall-minutes", type=float, default=10)
    args = parser.parse_args(argv)
    args.runs = harness.check_run_dir(args.runs)
    args.current_root = args.current_root.resolve()
    jobs = []
    for scenario in args.scenario:
        for arm in args.arm:
            run = args.runs / scenario / arm
            if arm in SKIP_ARM.get(scenario, ()) or (run / "final.md").exists():
                continue
            run.mkdir(parents=True, exist_ok=True)
            jobs.append((run, scenario, arm))
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(lambda job: start(*job, args), jobs):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
