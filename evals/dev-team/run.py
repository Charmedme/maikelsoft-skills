#!/usr/bin/env python3
"""Make the run folders of the dev-team evals and start one headless claude run in each.

    python3 evals/dev-team/run.py <runs> [--eval get-order ...] [--arm team baseline] [--runs-per-arm 3]
                                  [--parallel 3] [--budget 15] [--model opus] [--effort high]

Each run gets <runs>/<eval>/<arm>/<n>/repo (a git repository with the orders-api fixture on main)
and writes stream.jsonl, stderr.log, final.md, and meta.json next to it. Each run goes through the shared
harness (evals/harness.py): only the plugins of the arm load (--plugin-dir), with no user settings, MCP
servers, or home CLAUDE.md; the init event is checked; and an infrastructure failure starts the run again
from a new repository. The run folder must be outside the home folder. The Docker cleanup runs once after
the batch (--no-docker-cleanup skips it, for a machine where other runs use Docker).
The arm team loads dev-flow, dev-team, and dev-stack,
and reads the ticket of the story (field "ticket" of evals.json) in place of the story. A run folder that has a final.md is
skipped. A run folder without one (an interrupted run, or a plugin that did not load) starts again from a new repository.
--effort sets the reasoning effort of the runs (default: the model default); meta.json records it.
Then score with: python3 evals/dev-team/score.py <runs>

Needs claude, git, the dotnet CLI, and Docker.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import harness  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "dev-stack"))
import prepare  # noqa: E402

# dev-team 1.0.0 is the team mode of dev-flow:build, so the team arm loads dev-flow too.
PLUGINS = {"team": ["dev-flow", "dev-team", "dev-stack"], "baseline": ["dev-stack"], "flow": ["dev-flow", "dev-team", "dev-stack"],
           "flowspec": ["dev-flow", "dev-team", "dev-stack"]}
# dev-flow 2.0 (tiers, no spec first) from a worktree of an older commit, for a comparison arm.
if os.environ.get("DEV_FLOW20_ROOT"):
    _old = pathlib.Path(os.environ["DEV_FLOW20_ROOT"]) / "plugins"
    PLUGINS["flow20"] = [str(_old / "dev-flow"), str(_old / "dev-team"), "dev-stack"]
# The flows of the arms start the agents and skills of their plugins. Only the plugins of the arm load.
ALLOW_TOOLS = ("Agent", "Skill")
# The --effort values of claude. Without --effort, a run gets the default effort of the model.
EFFORTS = ("low", "medium", "high", "xhigh", "max")
# Variables that a parent plugin session sets. harness.child_env drops the variables of a parent session.
PLUGIN_VARS = ["CLAUDE_PLUGIN_DATA", "CLAUDE_PLUGIN_ROOT", "DELIVERY_ROLE"]


TICKET_ARMS = ("team",)  # these arms get the ticket (the story with a Behaviour spec) in place of the story


def item_file(ev, arm):
    """The item that the run reads: the ticket for an arm of TICKET_ARMS, else the plain story."""
    if arm not in TICKET_ARMS:
        return HERE / ev["story"]
    ticket = HERE / ev.get("ticket", "")
    if not ev.get("ticket") or not ticket.is_file():
        raise FileNotFoundError(f"{ticket if ev.get('ticket') else ev['name']}: the arm {arm} needs the ticket of the story")
    return ticket


def prompt_for(ev, arm, cfg):
    return cfg["prompt"][arm].format(story=item_file(ev, arm), answers=HERE / ev["answers"]) + cfg["prompt"]["suffix"]


def plugin_dirs(arm):
    return [p if os.path.isabs(p) else str(ROOT / "plugins" / p) for p in PLUGINS[arm]]


def plugin_problems(stream, dirs):
    """The plugins of the arm that did not load, from the init event (for example a missing dependency).
    The isolation check of harness.run_claude does not look at this."""
    init = harness.parse_stream(stream)["init"]
    if not init:
        return []
    loaded = {p.get("name") for p in init.get("plugins") or [] if isinstance(p, dict)}
    missing = [pathlib.Path(d).name for d in dirs if pathlib.Path(d).name not in loaded]
    errors = [f"{e.get('plugin')}: {e.get('message')}" for e in init.get("plugin_errors") or [] if isinstance(e, dict)]
    return [f"not loaded: {', '.join(missing)}"] + errors if missing else []


def start(run, ev, arm, cfg, args):
    """One isolated run through the shared harness. Writes stream.jsonl, final.md, and meta.json."""
    repo = run / "repo"
    profile = run.resolve() / "profile.md"

    def make():
        prepare.make_repo({"kind": "write", "fixture": cfg["fixture"]}, repo)

    def reset():
        shutil.rmtree(repo, ignore_errors=True)
        profile.unlink(missing_ok=True)
        make()

    reset()  # a repository or profile of an interrupted earlier run does not count
    # A headless run ends when the main agent ends its turn, and that stops an agent in the background.
    # Each run has its own profile, so that runs at the same time do not share earlier answers.
    env = harness.child_env({"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "3", "DEV_TEAM_PROFILE": str(profile)})
    for name in PLUGIN_VARS:
        env.pop(name, None)
    dirs = plugin_dirs(arm)
    cmd = harness.command(args.model, args.budget, plugin_dirs=dirs, allow_tools=ALLOW_TOOLS,
                          effort=getattr(args, "effort", None))
    meta = harness.run_claude(cmd, repo, run, prompt_for(ev, arm, cfg),
                              {"max_minutes": args.max_minutes, "stall_minutes": args.stall_minutes},
                              plugin_dirs=dirs, env=env, model=args.model, reset=reset,
                              log=lambda *a: print(*a, flush=True))
    meta.update(eval=ev["name"], arm=arm)
    problems = plugin_problems(run / "stream.jsonl", dirs)
    if problems:
        # No final.md: the run is not valid, and the next batch starts it again.
        meta["plugin_problems"] = problems
        (run / "meta.json").write_text(json.dumps({k: v for k, v in meta.items() if k != "final"}, indent=2),
                                       encoding="utf-8")
        raise SystemExit(f"{run}: a plugin of the arm did not load: {'; '.join(problems)}")
    harness.write_run(run, meta)
    # Free disk space: the scorer builds again. The Docker prune runs once after the batch (main):
    # a prune during parallel runs can remove a volume that another run still needs.
    for name in ("bin", "obj", "TestResults"):
        for folder in list(repo.rglob(name)):
            if folder.is_dir():
                shutil.rmtree(folder, ignore_errors=True)
    return f"{run.relative_to(args.runs)} {meta['outcome']} ${meta['cost_usd']:.2f}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=pathlib.Path)
    parser.add_argument("--eval", nargs="*")
    parser.add_argument("--arm", nargs="*", default=["team", "baseline"])
    parser.add_argument("--runs-per-arm", type=int, default=3)
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--budget", type=float, default=15)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--effort", choices=EFFORTS,
                        help="reasoning effort of the runs under test (default: the model default)")
    parser.add_argument("--max-minutes", type=float, default=25, help="stop a run after this wall time")
    parser.add_argument("--stall-minutes", type=float, default=6, help="stop a run without output for this time")
    parser.add_argument("--no-docker-cleanup", action="store_true",
                        help="skip the Docker prune after the batch (other runs on this machine use Docker)")
    args = parser.parse_args(argv)
    args.runs = harness.check_run_dir(args.runs)
    cfg = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))
    jobs = []
    for ev in cfg["evals"]:
        if args.eval and ev["name"] not in args.eval:
            continue
        for arm in args.arm:
            item_file(ev, arm)  # stop before the first run when a ticket is missing
    for ev in cfg["evals"]:
        if args.eval and ev["name"] not in args.eval:
            continue
        for arm in args.arm:
            for n in range(1, args.runs_per_arm + 1):
                run = args.runs / ev["name"] / arm / str(n)
                if (run / "final.md").exists():
                    continue
                run.mkdir(parents=True, exist_ok=True)
                jobs.append((run, ev, arm))
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(lambda j: start(*j, cfg, args), jobs):
            print(line, flush=True)
    if not args.no_docker_cleanup:
        harness.docker_cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
