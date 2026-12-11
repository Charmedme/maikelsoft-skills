"""Shared parts of the eval runners for the sets that an agent ran by hand before: dev-docs, dev-build,
dev-flow, the stack-split scenarios, the security codefix choice, and the trigger sets.

Each claude start goes through evals/harness.py: only the settings of the run folder, no MCP server, no
user plugin, no CLAUDE.md of the home folder, a check of the init event, a new start after an infrastructure
failure, and meta.json with the model, the effort, the versions, and the cost. On top of the harness check,
this module refuses each plugin in the init event that is not a builtin cc-plugin-* plugin and not a
plugin folder of the variant (a user copy of the same plugin has the same name and another path).

The variants of the skill sets:
    baseline  no plugin, and no Skill tool
    plugin    the plugin of the set (and the plugins that it depends on) with --plugin-dir, and the Skill tool

A run that has a final.md is skipped, so a stopped batch continues where it stopped. The claude records of
a run (stream.jsonl, stderr.log, the turns) go to <runs>/_records/<eval>/<variant>/<n>/, outside the run
folder that the scorer reads. A conversation with a simulated human (an answer sheet in humans/) uses one
isolated claude start for each reply of the human, with the grader model; the agent resumes its session
with the reply. The judge assertions go to skillgrade.py.

Standard library only. Python 3.12 or later.
"""
import concurrent.futures
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402

EFFORTS = ("low", "medium", "high", "xhigh", "max")
VARIANTS = ("baseline", "plugin")
GRADER_MODEL = "claude-sonnet-5-5"
# A simulated human needs no tool. A judge reads and can run commands, but does not write.
NO_TOOLS = ("Read", "Write", "Edit", "NotebookEdit", "Bash", "Glob", "Grep", "WebFetch", "WebSearch", "TodoWrite")
READ_ONLY = ("Write", "Edit", "NotebookEdit", "Bash", "WebFetch", "WebSearch")
NO_REPLY = "(no reply)"
DONE = "RUN COMPLETE"
AVAILABLE = ("The human reads your reply and can answer. When you need an answer from the human, stop at your "
             "first question and give your questions as your reply.")
ABSENT = "Nobody can answer questions. Decide yourself, and say what you decided."
CONVERSATION = ("The human reads your messages. When you need an answer, a decision, or an approval from the human, "
                "end your turn with your message to the human. The next message that you get is the reply of the "
                "human. Never invent a reply of the human.")


def log(*parts):
    print(*parts, flush=True)


def add_args(parser, *, variants=VARIANTS, parallel=2, budget=3.0, max_minutes=30.0, stall_minutes=8.0, grader=True):
    """The options that each runner takes."""
    parser.add_argument("runs", type=pathlib.Path, help="runs folder, outside the home folder "
                        f"(for example under {harness.RUN_ROOT})")
    parser.add_argument("--model", default="claude-sonnet-5-5", help="model of the runs (full ID, or haiku, sonnet, opus)")
    parser.add_argument("--effort", choices=EFFORTS, help="reasoning effort of the runs (default: the model default)")
    parser.add_argument("--runs-per-variant", type=int, default=5)
    parser.add_argument("--parallel", type=int, default=parallel)
    parser.add_argument("--budget", type=float, default=budget, help="USD for one claude start")
    parser.add_argument("--max-minutes", type=float, default=max_minutes, help="stop a claude start after this wall time")
    parser.add_argument("--stall-minutes", type=float, default=stall_minutes, help="stop a start without output for this time")
    if variants:
        parser.add_argument("--variant", nargs="*", choices=variants, default=list(variants))
    if grader:
        parser.add_argument("--grader-model", default=GRADER_MODEL, help="model of the graders and of the simulated human")
        parser.add_argument("--grader-effort", choices=EFFORTS, default="medium")
        parser.add_argument("--grader-budget", type=float, default=2.0)
        parser.add_argument("--no-grade", action="store_true", help="do not grade the judge assertions")
        parser.add_argument("--grade-only", action="store_true", help="start no run; grade the runs without grade.json")


def check_args(args):
    """Refuse a runs folder in the home folder, and make it."""
    args.runs = harness.check_run_dir(args.runs)
    args.runs.mkdir(parents=True, exist_ok=True)
    return args


def short_model(model):
    """The short name of a model ID (claude-sonnet-5-5 -> sonnet), for the scripts that key on it."""
    full = harness.resolve_model(model)
    for name, mid in harness.MODELS.items():
        if mid == full:
            return name
    raise SystemExit(f"no short name for the model {model}: use one of {', '.join(harness.MODELS.values())}")


def with_dependencies(names, root=ROOT):
    """names plus the plugins that their plugin.json lists as dependencies, dependencies first."""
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


def plugin_dirs(names, root=ROOT):
    return [pathlib.Path(root) / "plugins" / name for name in with_dependencies(names, root)]


def foreign_plugins(init, dirs):
    """The plugins of the init event that are not a builtin cc-plugin-* plugin and not one of dirs."""
    given = {str(pathlib.Path(d).resolve()) for d in dirs}
    problems = []
    for p in (init or {}).get("plugins") or []:
        name = p.get("name") if isinstance(p, dict) else str(p)
        path = p.get("path") if isinstance(p, dict) else None
        if path == "builtin" and str(name).startswith("cc-plugin-"):
            continue
        if path and path != "builtin" and str(pathlib.Path(path).resolve()) in given:
            continue
        problems.append(f"plugin {name} from {path}")
    return problems


def agent_cmd(args, dirs=(), disallowed=(), resume=None, keep_session=False, extra=()):
    """The claude command of an agent run. A variant with plugins gets the Skill tool."""
    return harness.command(args.model, args.budget, disallowed=disallowed, plugin_dirs=dirs, effort=args.effort,
                           resume=resume, keep_session=keep_session,
                           allow_tools=("Skill",) if dirs else ()) + list(extra)


def judge_cmd(args, disallowed=READ_ONLY):
    """The claude command of a grader or a simulated human: the grader model, effort, and budget."""
    return harness.command(args.grader_model, args.grader_budget, disallowed=disallowed, effort=args.grader_effort)


def call(cmd, cwd, record, prompt, args, model=None, dirs=(), env=None, reset=None, minutes=None):
    """One claude start through harness.run_claude, with the plugin path check. Return the meta dict.

    The stream goes to record/stream.jsonl. Keep record outside cwd when the run must not see it."""
    limits = {"max_minutes": minutes or args.max_minutes, "stall_minutes": min(minutes or 1e9, args.stall_minutes)}
    record = pathlib.Path(record)
    meta = harness.run_claude(cmd, cwd, record, prompt, limits, plugin_dirs=[str(d) for d in dirs],
                              env=env or harness.child_env(), model=model or args.model, reset=reset, log=log)
    problems = foreign_plugins(harness.parse_stream(record / "stream.jsonl")["init"], dirs)
    if problems:
        raise SystemExit(f"{record}: the run is not isolated: {'; '.join(problems)}")
    return meta


def events(stream):
    stream = pathlib.Path(stream)
    for line in stream.read_text(encoding="utf-8", errors="replace").splitlines() if stream.is_file() else []:
        if line.startswith("{"):
            try:
                yield json.loads(line)
            except ValueError:
                continue


def blocks(stream):
    """The content blocks of the assistant events of a stream-json file, in order."""
    for ev in events(stream):
        message = ev.get("message") if ev.get("type") == "assistant" else None
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict):
                yield block


def skill_calls(stream):
    """The skill names of the Skill tool calls in a stream-json file, in order."""
    return [str((b.get("input") or {}).get("skill", "")) for b in blocks(stream)
            if b.get("type") == "tool_use" and b.get("name") == "Skill"]


def short(text, limit):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit] + " ..."


def tool_lines(stream):
    """The tool calls and the texts of the agent in a stream-json file, as Markdown list lines."""
    lines = []
    for b in blocks(stream):
        if b.get("type") == "tool_use":
            lines.append(f"- {b.get('name')}: {short(json.dumps(b.get('input'), ensure_ascii=False), 400)}")
        elif b.get("type") == "text" and str(b.get("text", "")).strip():
            lines.append(f"- text: {short(b['text'], 300)}")
    return lines


def write_conversation(run, turns, tools):
    """transcript.md (## Human and ## Agent parts) and tools.md (the tool calls of each agent turn)."""
    run = pathlib.Path(run)
    body = "\n".join(f"## {who}\n\n{(text or '').strip()}\n" for who, text in turns)
    (run / "transcript.md").write_text("# Transcript\n\n" + body, encoding="utf-8")
    parts = [f"## Turn {n}\n\n" + ("\n".join(lines) or "(no tool call)") + "\n" for n, lines in tools]
    (run / "tools.md").write_text("# Tool calls of the agent\n\n" + "\n".join(parts), encoding="utf-8")


def record_dir(args, run):
    """The folder of the claude records of a run, outside the run folder: <runs>/_records/<eval>/<variant>/<n>."""
    return args.runs / "_records" / pathlib.Path(run).relative_to(args.runs)


def run_home(record):
    """An empty HOME for a run that keeps its session files. Only the login file of Claude Code is linked."""
    home = pathlib.Path(record) / "home"
    (home / ".claude").mkdir(parents=True, exist_ok=True)
    login = pathlib.Path.home() / ".claude" / ".credentials.json"
    link = home / ".claude" / ".credentials.json"
    if login.is_file() and not link.exists():
        link.symlink_to(login)
    return home


def single(run, cwd, prompt, args, dirs=(), labels=None, disallowed=(), reset=None):
    """One agent run of one turn. Writes final.md, meta.json, transcript.md, and tools.md to run."""
    record = record_dir(args, run)
    meta = call(agent_cmd(args, dirs, disallowed), cwd, record, prompt, args, dirs=dirs, reset=reset)
    meta.update(labels or {})
    write_conversation(run, [("Human", prompt), ("Agent", meta["final"])], [(1, tool_lines(record / "stream.jsonl"))])
    harness.write_run(run, meta)
    return f"{pathlib.Path(run).relative_to(args.runs)} {meta['outcome']} ${meta['cost_usd']:.2f}"


HUMAN_PROMPT = """You play the human in a test of an AI agent. The answer sheet below tells you what the human knows and how the human answers. Follow the sheet. Never do the work of the agent, and never give a fact that the sheet does not give.

# Answer sheet

{sheet}

# The conversation so far

{conversation}

# Your task

Write the next message of the human, as a reply to the last message of the agent. Give only the text of the message, with no heading and no comment. When the last message of the agent asks nothing and the sheet gives no reply for it, give only this line: {no_reply}"""


def human_reply(sheet, turns, record, args):
    """The next reply of the simulated human, or None when the human has nothing to say. Returns (reply, cost)."""
    conversation_text = "\n".join(f"## {who}\n\n{(text or '').strip()}\n" for who, text in turns)
    prompt = HUMAN_PROMPT.format(sheet=sheet.strip(), conversation=conversation_text, no_reply=NO_REPLY)
    record = pathlib.Path(record)
    record.mkdir(parents=True, exist_ok=True)
    meta = call(judge_cmd(args, NO_TOOLS), record, record, prompt, args, model=args.grader_model, minutes=10)
    harness.write_run(record, meta)
    text = meta["final"].strip()
    reply = None if not text or NO_REPLY in text or meta["outcome"] != "ok" else text
    return reply, meta["cost_usd"]


def conversation(run, cwd, prompt, opening, sheet, args, dirs=(), labels=None, max_turns=12, reset=None, env=None):
    """A run with a simulated human. Each agent turn resumes the session of the turn before it.

    opening is the request of the human for transcript.md. The run ends when the agent writes RUN COMPLETE,
    when the human has no reply, when a turn does not end with "ok", or after max_turns agent turns. Writes
    final.md (the last agent message), meta.json (with the cost of the agent and of the human),
    transcript.md, and tools.md to run. Each turn runs with an empty HOME, because it keeps its session file."""
    record = record_dir(args, run)
    env = harness.child_env({"HOME": str(run_home(record)), **(env or {})})
    turns, tools, metas, human_cost, session = [("Human", opening)], [], [], 0.0, None
    for n in range(1, max_turns + 1):
        turn = record / f"turn-{n}"
        meta = call(agent_cmd(args, dirs, resume=session, keep_session=True), cwd, turn, prompt, args, dirs=dirs,
                    env=env, reset=reset if n == 1 else None)
        harness.write_run(turn, meta)
        metas.append(meta)
        turns.append(("Agent", meta["final"]))
        tools.append((n, tool_lines(turn / "stream.jsonl")))
        session = meta["session_id"]
        if DONE in meta["final"] or not session or meta["outcome"] != "ok" or n == max_turns:
            break
        reply, cost = human_reply(sheet, turns, record / f"human-{n}", args)
        human_cost += cost
        if reply is None:
            break
        turns.append(("Human", reply))
        prompt = reply
    write_conversation(run, turns, tools)
    last = metas[-1]
    total = {**{k: v for k, v in last.items() if k not in ("attempts", "final")}, **(labels or {}),
             "cost_usd": round(sum(m["cost_usd"] for m in metas), 4), "human_cost_usd": round(human_cost, 4),
             "turns": sum(m["turns"] for m in metas), "duration_ms": sum(m["duration_ms"] for m in metas),
             "agent_turns": len(metas), "complete": DONE in last["final"],
             "per_turn": [{k: m[k] for k in ("outcome", "attempts", "cost_usd", "session_id")} for m in metas]}
    harness.write_run(run, total, final=last["final"])
    return f"{pathlib.Path(run).relative_to(args.runs)} {last['outcome']} turns {len(metas)} ${total['cost_usd']:.2f}"


def run_jobs(jobs, fn, parallel):
    """Start fn(job) for each job, at most parallel at one time, and print the line that each returns."""
    with concurrent.futures.ThreadPoolExecutor(max(1, parallel)) as pool:
        for line in pool.map(fn, jobs):
            log(line)


def json_answer(text):
    """The JSON object of a judge answer (also in a code fence). Raise ValueError when there is none."""
    text = text or ""
    fence = re.search(r"\x60\x60\x60(?:json)?\s*(\{.*?\})\s*\x60\x60\x60", text, re.S)
    candidates = ([fence.group(1)] if fence else []) + [text[text.find("{"):text.rfind("}") + 1]]
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    # More than one object, for example a judge that corrects its first answer: the last object counts.
    decoder, last, start = json.JSONDecoder(), None, text.find("{")
    while start != -1:
        try:
            data, end = decoder.raw_decode(text, start)
        except ValueError:
            start = text.find("{", start + 1)
            continue
        if isinstance(data, dict):
            last = data
        start = text.find("{", end)
    if last is not None:
        return last
    raise ValueError("no JSON object in the answer")


def judges(ev):
    """The judge assertions of a case as (id, text). An assertion without an id gets J1, J2, ... in order."""
    out = []
    for a in ev.get("assertions") or []:
        if "judge" in a:
            out.append((a.get("id") or f"J{len(out) + 1}", a["judge"]))
    return out
