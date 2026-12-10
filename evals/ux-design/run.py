#!/usr/bin/env python3
"""Make the run folders of the ux-design evals and start one headless claude run in each.

    python3 evals/ux-design/run.py <runs> --plugin <plugin folder> [--case <name> ...]
                                   [--variant baseline skill] [--runs-per-variant 3]
                                   [--parallel 3] [--budget 12] [--model opus] [--effort high] [--tag <label>]

Each run gets a fresh copy of the fixture in <runs>/<case>/<variant>/<n>/repo, with the story in
docs/work/<slug>/story.md. The output (stream-json) goes to transcript.jsonl, the final message to
final.md. A run folder that has a final.md is skipped.

Each claude start goes through the shared harness (evals/harness.py): project settings only, no MCP
server, no user plugin, no CLAUDE.md of the home folder, an isolation check on the init event, a new
start after an infrastructure failure, and meta.json with the model, claude version, commit, and cost.
<runs> must be outside the home folder. The skill variant gets the plugin with --plugin-dir and reads
the plugin files by path; the baseline gets no plugin.
The runs have no permission bypass. They can edit only inside the run folder, and use only
Read, Write, Edit, Glob, Grep, python3, and ls. They cannot use the Agent, Skill, or web tools.
The other scripts of this folder (run2-4, grade, grade2, grade4, extract, score2, trigger) use the
helpers claude_cmd, start, and ask of this file.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import harness  # noqa: E402

# Parent-session variables that a child run must not inherit (on top of harness.PARENT_VARS).
DROP_PREFIX = ("CLAUDE_CODE_", "CLAUDE_PROJECT", "CCR_SESSION", "SESSION_INGRESS")
DROP = {"CLAUDECODE", "CLAUDE_PID", "CLAUDE_ADDITIONAL_DIRECTORIES", "TRACEPARENT", "CLAUDE_AFTER_LAST_COMPACT"}
# Variables that the child needs to reach the model through the host proxy.
KEEP = {"CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST", "CLAUDE_CODE_PROXY_RESOLVES_HOSTS", "CLAUDE_CODE_USE_CCR_V2",
        "CLAUDE_CODE_ORGANIZATION_UUID", "CLAUDE_CODE_ACCOUNT_UUID", "CLAUDE_CODE_USER_EMAIL"}
# The tools of a design run, and of a read-only judge (grader, extractor, scorer).
RUN_TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Bash(python3:*)", "Bash(ls:*)")
READ_TOOLS = ("Read", "Glob", "Grep")
JUDGE_BLOCK = ("Write", "Edit", "Bash", "WebFetch", "WebSearch")
# The --effort values of claude. Only the runs under test get one; a judge keeps the model default.
EFFORTS = ("low", "medium", "high", "xhigh", "max")


def child_env():
    """harness.child_env without the session, project, and account variables of the parent session."""
    env = {k: v for k, v in harness.child_env().items()
           if k in KEEP or (not k.startswith(DROP_PREFIX) and k not in DROP)}
    # No background tasks: a task notification after the answer starts a new turn, and its short
    # answer can replace the final result (dev-stack E35).
    env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    return env


def claude_cmd(model, budget, mode="acceptEdits", allowed=RUN_TOOLS, disallowed=("WebFetch", "WebSearch"),
               plugin_dirs=(), add_dirs=(), allow_tools=(), extra=(), effort=None):
    """harness.command with the permission mode and the allowed tools of the ux-design runs.

    The harness gives --permission-mode bypassPermissions. The ux-design runs had no permission bypass,
    so this puts `mode` in its place and adds --allowedTools (a harness need, see the report of the move).
    `effort` is the --effort of a run under test (None: the model default).
    """
    cmd = harness.command(model, budget, disallowed=disallowed, plugin_dirs=plugin_dirs, allow_tools=allow_tools,
                          effort=effort)
    cmd[cmd.index("bypassPermissions")] = mode
    if allowed:
        cmd += ["--allowedTools", *allowed]
    for folder in add_dirs:
        cmd += ["--add-dir", str(folder)]
    return cmd + list(extra)


def plugin_problems(init, plugin_dirs):
    """Plugins in the init event that are not builtin and not a given plugin folder.

    harness.isolation_problems compares only the names. A user copy of the same plugin (same name,
    other path) must not reach a run either, so this compares the paths too.
    """
    given = {str(Path(p).resolve()) for p in plugin_dirs}
    problems = []
    for p in (init or {}).get("plugins") or []:
        path = p.get("path") if isinstance(p, dict) else None
        if path == "builtin":
            continue
        if path is None or str(Path(path).resolve()) not in given:
            problems.append(f"plugin {p.get('name') if isinstance(p, dict) else p} from {path}")
    return problems


def start(cmd, cwd, run_dir, prompt, model, minutes, plugin_dirs=(), reset=None, stream_name="transcript.jsonl"):
    """One claude start through harness.run_claude, with the plugin path check. Return the meta dict.

    meta gets "seconds" and "exit" too: the scorers read them.
    """
    t0 = time.time()
    meta = harness.run_claude(cmd, cwd, run_dir, prompt, {"max_minutes": minutes}, plugin_dirs=plugin_dirs,
                              env=child_env(), model=model, reset=reset, stream_name=stream_name,
                              log=lambda *a: print(*a, flush=True))
    init = harness.parse_stream(Path(run_dir) / stream_name)["init"]
    problems = plugin_problems(init, plugin_dirs)
    if problems:
        raise SystemExit(f"{run_dir}: the run is not isolated: {'; '.join(problems)}")
    meta.update(seconds=round(time.time() - t0), exit=meta["attempts"][-1]["exit"])
    return meta


def ask(prompt, cwd, run_dir, model, budget, allowed=READ_TOOLS, minutes=20):
    """One read-only judge call (grader, extractor, scorer) through the harness. Return (answer, meta).

    The record of the call (stream.jsonl, stderr.log, answer.md, meta.json) goes to run_dir. Keep run_dir
    outside cwd, so that the judge does not read its own record. The answer goes to answer.md, not
    final.md: the scorers take each folder with a final.md for a run.
    """
    cmd = claude_cmd(model, budget, mode="default", allowed=allowed, disallowed=JUDGE_BLOCK)
    meta = start(cmd, cwd, run_dir, prompt, model, minutes, stream_name="stream.jsonl")
    harness.write_run(run_dir, meta)
    os.replace(Path(run_dir) / "final.md", Path(run_dir) / "answer.md")
    return meta["final"], meta


def json_answer(text):
    """The JSON object in a judge answer. Raise ValueError when there is none."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise ValueError("no JSON object in the answer")
    return json.loads(m.group(0))


def prompt_for(case, variant, repo, plugin):
    text = (HERE / "runner.md").read_text(encoding="utf-8")
    common = re.search(r"## Common part\n\n(.*?)\n## Variant: skill", text, re.S).group(1)
    work = f"docs/work/{case['slug']}"
    out = common.replace("<repo>", str(repo)).replace("<work>", work).replace("<css-line>", EV["css_line"][case.get("fixture", "strong")])
    if variant.startswith("skill"):
        extra = re.search(r"## Variant: skill\n\nAdd this text after the common part:\n\n(.*)", text, re.S).group(1)
        out += "\n" + extra.replace("<plugin>", str(plugin)).replace("<work>", work)
    return out.strip() + "\n"


def prepare(run_dir, case, fixture):
    repo = run_dir / "repo"
    if repo.exists():
        shutil.rmtree(repo)
    shutil.copytree(fixture, repo, ignore=shutil.ignore_patterns("stories"))
    work = repo / "docs" / "work" / case["slug"]
    work.mkdir(parents=True)
    shutil.copy(fixture / case["story"], work / "story.md")
    return repo


def run_one(job, args):
    run_dir, case, variant = job
    if (run_dir / "final.md").exists():
        return run_dir, "skipped", 0.0
    run_dir.mkdir(parents=True, exist_ok=True)
    fixture = HERE / EV["fixtures"][case.get("fixture", "strong")]
    repo = prepare(run_dir, case, fixture)
    plugin = Path(args.plugin_v2 if variant == "skill-v2" else args.plugin).resolve()
    prompt = prompt_for(case, variant, repo, plugin)
    (run_dir / "prompt.md").write_text(prompt, encoding="utf-8")
    # No permission bypass: edits only inside the run folder (acceptEdits), and only the tools
    # that the task needs. python3 runs the checkers and Playwright renders.
    plugins = [plugin] if variant.startswith("skill") else []
    cmd = claude_cmd(args.model, args.budget, plugin_dirs=plugins, add_dirs=plugins, effort=getattr(args, "effort", None))
    meta = start(cmd, repo, run_dir, prompt, args.model, args.timeout / 60, plugin_dirs=plugins,
                 reset=lambda: prepare(run_dir, case, fixture))
    meta.update(case=case["name"], variant=variant, tag=args.tag)
    harness.write_run(run_dir, meta, meta["final"] or f"(no final message, {meta['outcome']})")
    return run_dir, meta["outcome"], meta["cost_usd"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("runs")
    p.add_argument("--plugin", required=True)
    p.add_argument("--plugin-v2", help="plugin folder for the variant skill-v2")
    p.add_argument("--case", nargs="*")
    p.add_argument("--variant", nargs="*", default=["baseline", "skill"])
    p.add_argument("--runs-per-variant", type=int, default=3)
    p.add_argument("--parallel", type=int, default=3)
    p.add_argument("--budget", type=float, default=12)
    p.add_argument("--model", default="opus")
    p.add_argument("--effort", choices=EFFORTS, help="reasoning effort of the runs (default: the model default)")
    p.add_argument("--timeout", type=int, default=3600)
    p.add_argument("--tag", default="")
    args = p.parse_args()
    runs = harness.check_run_dir(args.runs)
    jobs = []
    for case in EV["cases"]:
        if args.case and case["name"] not in args.case:
            continue
        for variant in args.variant:
            for n in range(1, args.runs_per_variant + 1):
                jobs.append((runs / case["name"] / variant / str(n), case, variant))
    total = 0.0
    with cf.ThreadPoolExecutor(max_workers=args.parallel) as ex:
        for run_dir, code, cost in ex.map(lambda j: run_one(j, args), jobs):
            total += cost
            print(f"{run_dir}: {code}, ${cost:.2f}", flush=True)
    print(f"total ${total:.2f}")


EV = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    sys.exit(main())
