#!/usr/bin/env python3
"""Run the dev-setup evals: one headless claude session for each run, with the human replies of humans/<eval>.md.

    python3 evals/dev-setup/run.py <runs> [--eval NAME ...] [--variant baseline skill] [--runs-per-variant 3]
                                          [--parallel 2] [--model sonnet] [--effort high] [--budget 3] [--max-turns 4]

Each run gets <runs>/<eval>/<variant>/<n>/ with:
    repo/          a git repository made from the fixture, with the remote of the eval
    data/          the plugin data folder (${CLAUDE_PLUGIN_DATA}) of the skill variant
    home/          the HOME of the run: a run cannot change the home folder of the person who runs
                   the evals. Only the login file of Claude Code is linked into it.
    turn-N.jsonl   the stream of each turn
    logs/turn-N/   stderr.log and meta.json of each turn, and the files of a retried attempt
    transcript.md  the messages of the agent and the replies of the human
    meta.json      model, claude version, commit, attempts, and cost of the run
Each turn goes through the shared harness (evals/harness.py): only the settings of the run repository, no
MCP servers, no home CLAUDE.md (the run folder must be outside the home folder), and a check of the init
event. An infrastructure failure starts the turn again.
A turn ends when the agent ends its message. run.py then sends the next reply with --resume.
After the last reply, the run ends. A run folder that has a final.md is skipped; a run folder without one
starts again from the start. --effort sets the reasoning effort of each turn; meta.json records it. Needs claude and git.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import harness  # noqa: E402
PLUGIN = ROOT / "plugins" / "dev-setup"
SKILL = PLUGIN / "skills" / "setup"
GIT = ["git", "-c", "user.name=Eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false"]
# Variables that a parent plugin session sets. harness.child_env drops the variables of a parent session.
PLUGIN_VARS = ["CLAUDE_PLUGIN_DATA", "CLAUDE_PLUGIN_ROOT", "DELIVERY_ROLE"]
# The --effort values of claude. Without --effort, a run gets the default effort of the model.
EFFORTS = ("low", "medium", "high", "xhigh", "max")


def make_repo(ev: dict, repo: pathlib.Path) -> None:
    shutil.copytree(HERE / "fixtures" / ev["fixture"], repo)
    subprocess.run(GIT + ["init", "-q", "-b", "main"], cwd=repo, check=True)
    subprocess.run(GIT + ["add", "-A"], cwd=repo, check=True)
    subprocess.run(GIT + ["commit", "-q", "-m", "start"], cwd=repo, check=True)
    subprocess.run(GIT + ["remote", "add", "origin", ev["remote"]], cwd=repo, check=True)


def prompt_for(ev: dict, variant: str, repo: pathlib.Path, data: pathlib.Path) -> str:
    text = (HERE / "runner.md").read_text(encoding="utf-8")
    common = text.split("## Common part", 1)[1].split("## Variant: skill", 1)[0].strip()
    out = common.replace("<repo>", str(repo)).replace("<request>", ev["request"])
    if variant == "skill":
        part = text.split("## Variant: skill", 1)[1].strip()
        out += "\n\n" + (part.replace("<skill>", str(SKILL)).replace("<plugin>", str(PLUGIN))
                         .replace("<data>", str(data)))
    return out


def replies(ev: dict) -> list:
    text = (HERE / ev["human"]).read_text(encoding="utf-8")
    return [part.strip() for part in text.split("\n---\n") if part.strip()]


def turn(n: int, session, repo: pathlib.Path, run: pathlib.Path, env: dict, stdin: str, args, reset=None) -> dict:
    """One turn as an isolated, checked, and recorded harness run (evals/harness.py). Return its meta dict.

    The stream goes to <run>/turn-<n>.jsonl; stderr.log, meta.json, and the files of a retried attempt go
    to <run>/logs/turn-<n>/. Each turn keeps its session file, because the next turn resumes it.
    """
    cmd = harness.command(args.model, args.budget, resume=session, effort=getattr(args, "effort", None))
    if "--no-session-persistence" in cmd:
        cmd.remove("--no-session-persistence")  # turn 1: the next turn resumes this session
    logs = run / "logs" / f"turn-{n}"
    minutes = args.timeout / 60
    meta = harness.run_claude(cmd, repo, logs, stdin, {"max_minutes": minutes, "stall_minutes": minutes}, env=env,
                              model=args.model, reset=reset, log=lambda *a: print(*a, flush=True))
    shutil.move(str(logs / "stream.jsonl"), str(run / f"turn-{n}.jsonl"))
    harness.write_run(logs, meta)
    return meta


def record(run: pathlib.Path, ev: dict, variant: str, metas: list) -> None:
    """Write meta.json of the whole run: the facts of each turn and the total cost."""
    last = metas[-1]
    total = {**{k: v for k, v in last.items() if k not in ("attempts", "final")}, "eval": ev["name"], "variant": variant,
             "cost_usd": round(sum(m["cost_usd"] for m in metas), 4), "turns": sum(m["turns"] for m in metas),
             "duration_ms": sum(m["duration_ms"] for m in metas),
             "per_turn": [{k: v for k, v in m.items() if k in ("outcome", "attempts", "cost_usd", "session_id")}
                          for m in metas]}
    harness.write_run(run, total, final=last["final"])


def isolated_env(home: pathlib.Path) -> dict:
    """harness.child_env with HOME in the run, and without the plugin variables of a parent session."""
    env = harness.child_env({"HOME": str(home)})
    for name in PLUGIN_VARS:
        env.pop(name, None)
    return env


def start(run: pathlib.Path, ev: dict, variant: str, args) -> str:
    repo, data, home = run / "repo", run / "data", run / "home"
    if run.exists():
        shutil.rmtree(run)
    run.mkdir(parents=True)

    def make() -> None:
        for folder in (repo, data):
            shutil.rmtree(folder, ignore_errors=True)
        data.mkdir()
        make_repo(ev, repo)

    make()
    (home / ".claude").mkdir(parents=True)
    login = pathlib.Path.home() / ".claude" / ".credentials.json"
    if login.is_file():
        (home / ".claude" / ".credentials.json").symlink_to(login)
    env = isolated_env(home)
    log = [f"# Transcript: {ev['name']} / {variant} / {run.name}\n", f"## Human\n\n{ev['request']}\n"]
    metas = [turn(1, None, repo, run, env, prompt_for(ev, variant, repo, data), args, reset=make)]
    log.append(f"## Agent\n\n{metas[-1]['final']}\n")
    for n, reply in enumerate(replies(ev)[: args.max_turns - 1], start=2):
        session = metas[-1]["session_id"]
        if not session:
            break
        log.append(f"## Human\n\n{reply}\n")
        metas.append(turn(n, session, repo, run, env, reply, args))
        log.append(f"## Agent\n\n{metas[-1]['final']}\n")
    (run / "transcript.md").write_text("\n".join(log), encoding="utf-8")
    record(run, ev, variant, metas)
    return f"{run.relative_to(args.runs)} turns {len(log) // 2} ${sum(m['cost_usd'] for m in metas):.2f}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", type=pathlib.Path)
    ap.add_argument("--eval", nargs="*")
    ap.add_argument("--variant", nargs="*", default=["baseline", "skill"])
    ap.add_argument("--runs-per-variant", type=int, default=3)
    ap.add_argument("--parallel", type=int, default=2)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--effort", choices=EFFORTS, help="reasoning effort of each turn (default: the model default)")
    ap.add_argument("--budget", type=float, default=3.0)
    ap.add_argument("--max-turns", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=900)
    args = ap.parse_args(argv)
    args.runs = harness.check_run_dir(args.runs)

    cases = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))["evals"]
    jobs = [(args.runs / ev["name"] / variant / str(n), ev, variant)
            for ev in cases if not args.eval or ev["name"] in args.eval
            for variant in args.variant for n in range(1, args.runs_per_variant + 1)
            if not (args.runs / ev["name"] / variant / str(n) / "final.md").exists()]
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(lambda job: start(*job, args), jobs):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
