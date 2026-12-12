"""The shared core of the eval runners: one isolated, checked, and recorded headless claude run.

Each runner of evals/<plugin>/ builds its prompt and its run folder, then calls `run_claude`. The core:

- isolates the run: only the settings of the run repository (`--setting-sources project,local`), no MCP
  servers, no session files, and a run folder outside the home folder, so that no `~/CLAUDE.md`, user
  plugin, hook, or synced skill reaches either variant;
- checks the isolation: the init event of each run must show no MCP server and no plugin of the user
  settings, unless the runner gives that plugin with --plugin-dir. A run that fails the check stops;
- tells an infrastructure failure (no init event, an API error, a stall before the first answer) from a
  result of the model, and starts the run again, at most `retries` times. A model result (a wrong answer,
  a time-out after real work, a budget stop) is never started again;
- writes `meta.json` with the full model ID, the claude version, the repository commit, the attempts,
  the cost, and the outcome, so that a measure run can be repeated and compared.

Standard library only. Python 3.12 or later.
"""
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import runwatch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Short names to the pinned full model IDs. A measure run records the ID that the init event reports.
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}

# The default root of the run folders. It is outside the home folder: claude reads each CLAUDE.md in the
# parent folders of the working folder, and the home folder of the person who runs the evals has one.
RUN_ROOT = pathlib.Path(os.environ.get("EVAL_RUN_ROOT", "/var/tmp/maikelsoft-evals"))

# Variables of a parent Claude Code session. A child run that inherits them shares the session id of
# the parent and sends foreground agents to the background.
PARENT_VARS = ["CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_AUTO_BACKGROUND_TASKS",
               "CLAUDE_CODE_BG_TASKS_REPORT_RUNNING", "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN",
               "CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_POST_TURN_MEMORY",
               "CLAUDE_CODE_POST_TURN_MEMORY_CONFIG", "CLAUDE_CODE_TEE_SDK_STDOUT", "CLAUDE_CODE_INCLUDE_PARTIAL_MESSAGES",
               "CLAUDE_AFTER_LAST_COMPACT", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA",
               "DELIVERY_ROLE"]

# Tools that no eval run gets: Agent and Skill would reach skills outside the variant, and Monitor or a
# background task starts a new turn after the report (E35 of the dev-stack edit log).
ALWAYS_DISALLOWED = ("Agent", "Skill", "Monitor")

# An API error text in a result or in stderr. Such a run did not get a fair chance: start it again.
INFRA_PATTERN = re.compile(r"overloaded|\b5\d\d\b|rate.?limit|\b429\b|ECONNRESET|ETIMEDOUT|socket hang up|"
                           r"fetch failed|network error|Connection error|internal server error", re.I)
# The usage limit of the account. Each next run fails the same way until the limit resets, so the runner
# stops at once with LIMIT_EXIT, and measure.py stops the measure run when a command ends with it.
LIMIT_PATTERN = re.compile(r"hit your (?:\w+ )?limit|usage limit|limit\b.{0,40}\bresets", re.I)
LIMIT_EXIT = 75
# A safeguard stop is a result, not a failure of the harness. It is reported and not started again.
REFUSAL_PATTERN = re.compile(r"safeguards flagged|usage polic", re.I)


def resolve_model(name):
    """The full model ID for a short name ('sonnet'), or the name itself when it is already an ID."""
    return MODELS.get(name, name)


def check_run_dir(path):
    """Refuse a run folder inside the home folder: the CLAUDE.md files above it would reach the run."""
    path = pathlib.Path(path).resolve()
    home = pathlib.Path.home().resolve()
    if path == home or home in path.parents:
        raise SystemExit(f"run folder {path} is inside {home}: a CLAUDE.md there reaches each run. "
                         f"Use a folder under {RUN_ROOT} (or set EVAL_RUN_ROOT).")
    return path


def child_env(extra=None):
    """The environment of a run: without the parent session variables, with a fixed git identity."""
    env = {k: v for k, v in os.environ.items() if k not in PARENT_VARS}
    env.update(CLAUDE_CODE_DISABLE_BACKGROUND_TASKS="1",
               GIT_AUTHOR_NAME="Eval", GIT_AUTHOR_EMAIL="eval@example.com",
               GIT_COMMITTER_NAME="Eval", GIT_COMMITTER_EMAIL="eval@example.com")
    # ~/.dotnet first: the SDK there must win over an older system dotnet.
    dotnet = str(pathlib.Path.home() / ".dotnet")
    rest = [p for p in env.get("PATH", "").split(os.pathsep) if p and p != dotnet]
    env["PATH"] = os.pathsep.join([dotnet] + rest)
    env.update(extra or {})
    return env


def command(model, budget, disallowed=(), plugin_dirs=(), output="stream-json", resume=None, effort=None,
            allow_tools=(), keep_session=False):
    """The claude command line of one isolated run. `allow_tools` takes a tool out of the standard block.
    `keep_session` keeps the session file of a first turn that a later turn resumes."""
    blocked = [t for t in dict.fromkeys(ALWAYS_DISALLOWED + tuple(disallowed)) if t not in allow_tools]
    cmd = ["claude", "-p", "--model", resolve_model(model), "--setting-sources", "project,local",
           "--strict-mcp-config", "--permission-mode", "bypassPermissions",
           "--output-format", output, "--verbose", "--max-budget-usd", str(budget)]
    # A run that a later turn resumes (a multi-turn eval) needs its session file.
    if not resume and not keep_session:
        cmd.append("--no-session-persistence")
    if blocked:
        cmd += ["--disallowedTools", *blocked]
    for folder in plugin_dirs:
        cmd += ["--plugin-dir", str(folder)]
    if effort:
        cmd += ["--effort", effort]
    if resume:
        cmd += ["--resume", resume]
    return cmd


def parse_stream(path):
    """The facts of a stream-json file: init event, answer, cost, turns, and error texts."""
    facts = {"init": None, "final": "", "results": 0, "cost_usd": 0.0, "turns": 0, "duration_ms": 0,
             "assistant_events": 0, "is_error": False, "error_text": "", "api_error_status": None,
             "session_id": None}
    path = pathlib.Path(path)
    if not path.exists():
        return facts
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.startswith("{"):
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        kind = d.get("type")
        if kind == "system" and d.get("subtype") == "init":
            facts["init"] = d
            facts["session_id"] = d.get("session_id")
        elif kind == "assistant":
            facts["assistant_events"] += 1
        elif kind == "result":
            facts["results"] += 1
            text = d.get("result") or ""
            # The longest result text is the answer: a turn after a task notification ends with a short note.
            if len(text) >= len(facts["final"]):
                facts["final"] = text
            facts["cost_usd"] += d.get("total_cost_usd") or 0.0
            facts["turns"] += d.get("num_turns") or 0
            facts["duration_ms"] += d.get("duration_ms") or 0
            if d.get("is_error"):
                facts["is_error"] = True
                facts["error_text"] = (text or d.get("subtype") or "")[:500]
                facts["api_error_status"] = d.get("api_error_status")
    return facts


def user_plugins():
    """The names of the plugins that the user settings turn on, without the marketplace part."""
    try:
        data = json.loads((pathlib.Path.home() / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {k.split("@")[0] for k, on in (data.get("enabledPlugins") or {}).items() if on}


def isolation_problems(init, plugin_dirs=(), expected_model=None):
    """What the init event shows that must not reach an eval run. An empty list means the run is isolated."""
    if not init:
        return ["no init event"]
    problems = []
    if init.get("mcp_servers"):
        problems.append("MCP servers: " + ", ".join(s.get("name", "?") if isinstance(s, dict) else str(s)
                                                     for s in init["mcp_servers"]))
    given = {pathlib.Path(p).name for p in plugin_dirs}
    names = {p.get("name") if isinstance(p, dict) else p for p in init.get("plugins") or []}
    leaked = sorted((names & user_plugins()) - given)
    if leaked:
        problems.append("user plugins: " + ", ".join(leaked))
    if expected_model and init.get("model") and init["model"] != resolve_model(expected_model):
        problems.append(f"model {init['model']}, expected {resolve_model(expected_model)}")
    return problems


def load_problems(init, plugin_dirs=()):
    """The plugins of the variant that did not load, with the plugin errors of the init event. A variant
    without its plugin (for example after a missing dependency) would run as a baseline."""
    if not init or not plugin_dirs:
        return []
    names = {p.get("name") if isinstance(p, dict) else p for p in init.get("plugins") or []}
    missing = sorted({pathlib.Path(p).name for p in plugin_dirs} - names)
    if not missing:
        return []
    errors = [f"{e.get('plugin')}: {e.get('message')}" for e in init.get("plugin_errors") or [] if isinstance(e, dict)]
    return ["not loaded: " + ", ".join(missing)] + errors


def classify(code, facts, run_dir):
    """The outcome of one attempt: 'ok', 'stopped', 'budget', 'refused', 'model_error', 'limit', or 'infra'."""
    stderr = ""
    try:
        stderr = (pathlib.Path(run_dir) / "stderr.log").read_text(encoding="utf-8", errors="ignore")[-4000:]
    except OSError:
        pass
    text = facts["error_text"] + "\n" + stderr
    if REFUSAL_PATTERN.search(text):
        return "refused"
    if LIMIT_PATTERN.search(text):
        return "limit"
    if facts["init"] is None:
        return "infra"
    if isinstance(code, str) and code.startswith("stopped"):
        # A stall before the first answer of the model is the API, not the model.
        return "infra" if facts["assistant_events"] == 0 else "stopped"
    if facts["is_error"]:
        if "budget" in text.lower():
            return "budget"
        if facts["api_error_status"] or INFRA_PATTERN.search(text):
            return "infra"
        return "model_error"
    if facts["results"] == 0:
        return "infra" if facts["assistant_events"] == 0 or INFRA_PATTERN.search(stderr) else "model_error"
    return "ok"


_PROVENANCE = None


def provenance():
    """Versions that a measure run must record: claude, the repository commit, and Python."""
    global _PROVENANCE
    if _PROVENANCE is None:
        def out(cmd):
            try:
                return subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=ROOT).stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                return ""
        _PROVENANCE = {"claude_version": out(["claude", "--version"]).split(" ")[0],
                       "commit": out(["git", "rev-parse", "HEAD"]),
                       "dirty": bool(out(["git", "status", "--porcelain", "--untracked-files=no"])),
                       "python": sys.version.split()[0]}
    return dict(_PROVENANCE)


def _set_aside(run_dir, attempt):
    """Move the files of a failed attempt to attempt-<n>/, so that the next attempt starts clean."""
    keep = pathlib.Path(run_dir) / f"attempt-{attempt}"
    keep.mkdir(exist_ok=True)
    for name in ("stream.jsonl", "stderr.log", "stop.json"):
        f = pathlib.Path(run_dir) / name
        if f.exists():
            shutil.move(str(f), str(keep / name))


def run_claude(cmd, cwd, run_dir, prompt, limits=None, retries=2, plugin_dirs=(), env=None, model=None,
               backoff=(30, 120, 300), log=print, reset=None, stream_name="stream.jsonl", effort=None):
    """Run one eval run with the isolation check and the infra retry. Return the meta dict.

    `reset` is a function without arguments that puts the working folder back to its start state before
    a retry (for example a new copy of the fixture). Without it, a retry starts in the folder as it is.
    """
    run_dir = pathlib.Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    attempts = []
    for attempt in range(1, retries + 2):
        started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        code = runwatch.run_watched(cmd, cwd, env or child_env(), run_dir, limits, log=log, stdin_text=prompt)
        facts = parse_stream(run_dir / "stream.jsonl")
        problems = isolation_problems(facts["init"], plugin_dirs, model) if facts["init"] else []
        outcome = "not_isolated" if problems else classify(code, facts, run_dir)
        attempts.append({"attempt": attempt, "started": started, "exit": code, "outcome": outcome,
                         "problems": problems, "error": facts["error_text"][:200]})
        if outcome == "not_isolated":
            raise SystemExit(f"{run_dir}: the run is not isolated: {'; '.join(problems)}")
        unloaded = load_problems(facts["init"], plugin_dirs)
        if unloaded:
            # meta.json without final.md: the result does not count, and the next batch starts the run again.
            (run_dir / "meta.json").write_text(json.dumps({"outcome": "plugin_not_loaded", "plugin_problems": unloaded,
                                                           "attempts": attempts, **provenance()}, indent=2), encoding="utf-8")
            raise SystemExit(f"{run_dir}: a plugin of the variant did not load: {'; '.join(unloaded)}")
        if outcome == "limit":
            # meta.json without final.md: the run starts again after the limit resets.
            (run_dir / "meta.json").write_text(json.dumps({"outcome": "limit", "attempts": attempts, **provenance()},
                                                          indent=2), encoding="utf-8")
            log(f"STOP {run_dir}: usage limit of the account ({facts['error_text'][:120]})")
            runwatch.stop_all(LIMIT_EXIT)
        if outcome != "infra" or attempt > retries:
            break
        log(f"RETRY {run_dir}: infrastructure failure ({facts['error_text'][:80] or code}), attempt {attempt + 1}")
        _set_aside(run_dir, attempt)
        time.sleep(backoff[min(attempt - 1, len(backoff) - 1)])
        if reset:
            reset()
    if stream_name != "stream.jsonl":
        shutil.move(str(run_dir / "stream.jsonl"), str(run_dir / stream_name))
    init = facts["init"] or {}
    # The init event does not show the effort, so the record keeps the requested one (None: model default).
    if effort is None and "--effort" in cmd:
        effort = cmd[cmd.index("--effort") + 1]
    meta = {"model_requested": resolve_model(model) if model else None, "model": init.get("model"), "effort": effort,
            "outcome": outcome, "attempts": attempts, "cost_usd": round(facts["cost_usd"], 4),
            "turns": facts["turns"], "duration_ms": facts["duration_ms"], "session_id": facts["session_id"],
            "final": facts["final"], **provenance()}
    return meta


# A run with one of these outcomes did not get a fair chance. It gets meta.json and no final.md, so it does not
# count and the next start of the runner starts it again.
NOT_FINISHED = ("infra", "limit")


def write_run(run_dir, meta, final=None):
    """Write final.md and meta.json of a finished run. A runner with more turns gives the joined answer.
    A run with an outcome of NOT_FINISHED gets only meta.json."""
    run_dir = pathlib.Path(run_dir)
    text = meta.get("final", "") if final is None else final
    if meta.get("outcome") not in NOT_FINISHED:
        (run_dir / "final.md").write_text(text, encoding="utf-8")
    (run_dir / "meta.json").write_text(json.dumps({k: v for k, v in meta.items() if k != "final"}, indent=2),
                                       encoding="utf-8")


def docker_cleanup(keep_images=()):
    """Remove stopped containers, unused volumes, and build cache. Call once after a batch, never during it:
    a prune during parallel runs can remove a volume or a build layer that another run still needs."""
    for cmd in (["docker", "container", "prune", "-f"], ["docker", "volume", "prune", "-f"],
                ["docker", "builder", "prune", "-af"]):
        subprocess.run(cmd, capture_output=True)
    if keep_images:
        out = subprocess.run(["docker", "images", "--format", "{{.Repository}}:{{.Tag}}"],
                             capture_output=True, text=True).stdout
        for image in out.split():
            if image.split(":")[0] not in keep_images and image != "<none>:<none>":
                subprocess.run(["docker", "rmi", image], capture_output=True)
