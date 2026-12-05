#!/usr/bin/env python3
"""Run, score, grade, and report the full measure run of each plugin from one manifest (evals/measure.json).

    python3 evals/measure.py run <plugin ...|all> [--slots 6] [--dry-run] [--combo sonnet-medium ...]
    python3 evals/measure.py score <plugin ...|all> [--slots 6]    # score and grade now, also an incomplete set
    python3 evals/measure.py report <plugin ...|all>                # write docs/work/measure/<date>/<plugin>.md
    python3 evals/measure.py check                              # the case lists of the manifest against the evals

The manifest names the date, the models, the efforts, the runs per variant, the grader model, and for each
plugin its eval sets. A set has the runner command, the score and grade commands, the variants (one of them
without the plugin), and the full case list. The combinations are each model with each effort.

run starts one runner command for each set, combination, case, and variant, with --parallel 1, so that
--slots limits the claude runs of the whole measure run. A set without a case flag or a variant flag (stack-split,
codefix, and the trigger sets, whose runners share a plan file) gets one command for all its cases or variants,
with --parallel job_slots; that command takes job_slots slots. A score or grade command takes the slots that
its set gives it. The commands of "prepare" run once for each set and combination before its runners. The runners go through evals/harness.py, so each claude start is isolated and recorded. A run
folder with a final.md is done: the runner skips it, so a second run command resumes the measure run. When
each run of a set and combination has a final.md, run scores and grades that set and combination. A set
with "skip_run" (a set that another driver runs) is only a source for the report.
With --dry-run, run lists each run that it would start, with the count for each plugin and combination and
an estimate of the cost (see estimate()). It starts nothing.

Standard library only. Python 3.9 or later.
"""
import argparse
import collections
import datetime
import heapq
import importlib.util
import itertools
import json
import os
import pathlib
import re
import statistics
import signal
import subprocess
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import measure_cases  # noqa: E402
import measure_plan  # noqa: E402
import measure_report  # noqa: E402

MANIFEST = HERE / "measure.json"
_LOG_LOCK = threading.Lock()


def log(*parts, root=None):
    line = f"{datetime.datetime.now().isoformat(timespec='seconds')} " + " ".join(str(p) for p in parts)
    with _LOG_LOCK:
        print(line, flush=True)
        if root:
            with open(pathlib.Path(root) / "measure.log", "a", encoding="utf-8") as f:
                f.write(line + "\n")


def load_manifest(path=MANIFEST):
    """The manifest, with the set_defaults of a plugin in each of its sets. In a set with set_file, each
    {set_file} becomes that file. A trigger set without labels gets the labels of its queries."""
    m = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    for key in ("date", "root", "models", "efforts", "runs_per_variant", "grader_model", "plugins"):
        if key not in m:
            raise SystemExit(f"{path}: the key {key} is missing")
    for cfg in m["plugins"].values():
        sets = []
        for s in cfg.get("sets") or []:
            s = {**(cfg.get("set_defaults") or {}), **s}
            if s.get("set_file"):
                s = json.loads(json.dumps(s).replace("{set_file}", s["set_file"]))
            if (s.get("source") or {}).get("kind") == "triggers" and "labels" not in s:
                s["labels"] = measure_cases.trigger_labels(s["source"]["path"])
            sets.append(s)
        cfg["sets"] = sets
    return m


def short(model):
    """claude-sonnet-5-5 -> sonnet: the name of the combination folders (the dev-stack driver uses it too)."""
    found = re.match(r"claude-([a-z]+)-", model)
    return found.group(1) if found else model


def combos(m, only=None):
    """[(name, model, effort)], for example ('sonnet-medium', 'claude-sonnet-5-5', 'medium'): the entries of
    the plan of a profile, else each model with each effort of the manifest."""
    if m.get("plan"):
        out = [(f"{short(e['model'])}-{e['effort']}", e["model"], e["effort"]) for e in m["plan"]]
    else:
        out = [(f"{short(model)}-{effort}", model, effort) for model in m["models"] for effort in m["efforts"]]
    return [c for c in out if not only or c[0] in only]


def entry(m, combo):
    """The plan entry of a combination of a profile, or {}."""
    return next((e for e in m.get("plan") or [] if f"{short(e['model'])}-{e['effort']}" == combo), {})


def runs_of(m, combo):
    return entry(m, combo).get("runs", m["runs_per_variant"])


def variants_of(m, s):
    """The variants that run. With reuse_without, the variant without the plugin comes from the cost basis and
    does not run, except in a set whose runner always runs each variant (fixed_variants). With only_without,
    only that variant runs."""
    v = list(s.get("variants") or [])
    w = s.get("without")
    if w in v and not s.get("fixed_variants"):
        if m.get("only_without"):
            return [w]
        if m.get("reuse_without") and len(v) > 1:
            v.remove(w)
    return v


def cases_of(m, s, combo):
    """The cases that run: the cases of --case when given, and at most max_cases of the plan entry."""
    c = [x for x in s.get("cases") or [] if not m.get("only_cases") or x in m["only_cases"]]
    k = entry(m, combo).get("max_cases")
    return c[:k] if k else c


def fill(template, values):
    """The command of a template: each {key} replaced, and python3 replaced by this interpreter. The part
    {cases} becomes one part for each case of the set."""
    out = []
    for part in template:
        if part in ("{cases}", "{variants}"):
            out += [str(c) for c in values.get(part[1:-1]) or []]
            continue
        for key, value in values.items():
            if key in ("cases", "variants"):
                continue
            part = part.replace("{" + key + "}", str(value))
        out.append(sys.executable if part == "python3" else part)
    return out


def runs_dir(m, plugin, s, combo):
    return pathlib.Path(fill([s.get("runs", "{root}/{plugin}/{set}/{combo}")],
                             {"root": m["root"], "plugin": plugin, "set": s["name"], "combo": combo})[0])


def values(m, plugin, s, combo, model, effort):
    runs = runs_dir(m, plugin, s, combo)
    return {"runs": runs, "graded": f"{runs}-graded", "model": model, "effort": effort, "n": runs_of(m, combo),
            "grader_model": m["grader_model"], "root": m["root"], "repo": ROOT, "cases": cases_of(m, s, combo),
            "variants": variants_of(m, s)}


def jobs_of(m, plugin, s, combo, model, effort):
    """The runner commands of one set and combination: one for each case (with a case_flag) and each variant
    (with a variant_flag), else one command for all of them. A job takes job_slots slots (default 1); its
    runner command then has --parallel with the same number. Each job has its run folders and the ones to do."""
    out = []
    runs = runs_dir(m, plugin, s, combo)
    all_cases, all_variants = cases_of(m, s, combo), variants_of(m, s)
    if not all_cases or not all_variants:
        return out
    groups = [[c] for c in all_cases] if s.get("case_flag") else [all_cases]
    variant_groups = [[v] for v in all_variants] if s.get("variant_flag") else [all_variants]
    for cases in groups:
        for variants in variant_groups:
            folders = [measure_report.run_folder(s, runs, combo, c, v, n) for c in cases for v in variants
                       for n in range(1, runs_of(m, combo) + 1)]
            cmd = fill(s["runner"], values(m, plugin, s, combo, model, effort))
            if s.get("case_flag"):
                cmd += [s["case_flag"], cases[0]]
            if s.get("variant_flag"):
                cmd += [s["variant_flag"], variants[0]]
            todo = [f for f in folders if not (f / "final.md").is_file()]
            name = "-".join((cases[:1] if s.get("case_flag") else []) + (variants[:1] if s.get("variant_flag") else [])) or "all"
            out.append({"name": name, "cmd": cmd, "runs": folders, "todo": todo, "slots": s.get("job_slots", 1)})
    return out


def selected(m, wanted):
    """The plugin names of the command line: one or more names, or all."""
    names = list(m["plugins"]) if "all" in wanted else list(dict.fromkeys(wanted))
    for n in names:
        if n not in m["plugins"]:
            raise SystemExit(f"no plugin {n} in the manifest (known: {', '.join(m['plugins'])})")
    return names


class Slots:
    """A counting lock for the concurrency limit: a waiter with a lower priority number goes first, then the
    oldest. Score and grade jobs have priority 0, run jobs 1, so that results come in while runs go on."""

    def __init__(self, total):
        self.total, self.free, self.cv, self.queue, self.seq = total, total, threading.Condition(), [], itertools.count()

    def acquire(self, weight, priority=1):
        weight = max(1, min(weight, self.total))
        me = (priority, next(self.seq))
        with self.cv:
            heapq.heappush(self.queue, me)
            while self.queue[0] != me or self.free < weight:
                self.cv.wait()
            heapq.heappop(self.queue)
            self.free -= weight
            self.cv.notify_all()
        return weight

    def release(self, weight):
        with self.cv:
            self.free += weight
            self.cv.notify_all()


def command_env():
    """The environment of each command: the .NET SDK of ~/.dotnet first. The fixtures pin SDK 10.0.402 in
    global.json, and dev-stack/score.py takes DOTNET_ROOT (default /root/.dotnet) as the SDK to use."""
    dotnet = str(pathlib.Path.home() / ".dotnet")
    env = dict(os.environ, DOTNET_ROOT=dotnet)
    rest = [p for p in env.get("PATH", "").split(os.pathsep) if p and p not in (dotnet, dotnet + "/tools")]
    env["PATH"] = os.pathsep.join([dotnet, dotnet + "/tools"] + rest)
    return env


# Set by the stop handler. After a stop, execute() starts no new command: the worker threads go on while the
# handler waits, and each runner that ends frees a slot for the next job.
STOPPING = threading.Event()


def execute(cmd, log_file, stdout_file=None):
    """Run one command from the repository root. Output goes to log_file; stdout to stdout_file when given.
    After a stop signal, start nothing and give exit 143."""
    if STOPPING.is_set():
        return 128 + signal.SIGTERM
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as err:
        err.write(f"\n$ {' '.join(map(str, cmd))}\n")
        err.flush()
        out = open(stdout_file, "w", encoding="utf-8") if stdout_file else err
        try:
            code = subprocess.run(cmd, cwd=ROOT, stdout=out, stderr=err, text=True, env=command_env()).returncode
        finally:
            if stdout_file:
                out.close()
    if code == harness.LIMIT_EXIT and not STOPPING.is_set():
        log(f"usage limit of the account: stop the measure run ({' '.join(map(str, cmd[:3]))})")
        STOPPING.set()
        stop_self()
    return code


def pin_plugins(s, runs, model):
    """Copy the plugins of a review-flow or delivery set once before the runs, with each agent on the model.
    The runners copy them at their first run: two runners of the same folder at the same time would collide."""
    if not s.get("pin_plugins"):
        return
    spec = importlib.util.spec_from_file_location("reviewflow_run_measure", HERE / "review-flow" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in s["pin_plugins"]:
        module.pinned_copy(ROOT / "plugins" / name, runs / "_plugins" / name, model)


def score_and_grade(m, plugin, s, combo, model, effort, slots, force=False):
    """Score, then grade, one set and combination. Skip the scorers when no run finished since the last score."""
    vals = values(m, plugin, s, combo, model, effort)
    runs = vals["runs"]
    finals = sum(1 for f in runs.glob("**/final.md") if "-graded" not in str(f))
    no_ai = bool(m.get("no_ai"))
    stamp = runs / (".measure-scored-noai.json" if no_ai else ".measure-scored.json")
    last = measure_report.load_json(stamp, {})
    logs = runs.parent / "logs"
    if force or last.get("finals") != finals:
        for step in s.get("score") or []:
            if no_ai and step.get("ai"):
                log(f"{plugin}/{s['name']}/{combo}: no-ai, so not: {' '.join(step['cmd'][:2])}", root=m["root"])
                continue
            weight = slots.acquire(step.get("slots", 1), priority=0)
            try:
                out = runs / step["stdout"] if step.get("stdout") else None
                code = execute(fill(step["cmd"], vals), logs / f"{combo}-score.log", out)
            finally:
                slots.release(weight)
            log(f"{plugin}/{s['name']}/{combo} score exit {code}", root=m["root"])
        stamp.write_text(json.dumps({"finals": finals, "at": datetime.datetime.now().isoformat()}), encoding="utf-8")
    for step in [] if no_ai else s.get("grade") or []:
        weight = slots.acquire(step.get("slots", 1), priority=0)
        try:
            code = execute(fill(step["cmd"], vals), logs / f"{combo}-grade.log")
        finally:
            slots.release(weight)
        log(f"{plugin}/{s['name']}/{combo} grade exit {code}", root=m["root"])


def pipeline(m, plugin, s, combo, model, effort, slots, setup_done):
    """The runs of one set and combination, then its score and grade when each run has a final.md."""
    runs = runs_dir(m, plugin, s, combo)
    runs.mkdir(parents=True, exist_ok=True)
    if not jobs_of(m, plugin, s, combo, model, effort):
        return
    jobs = [j for j in jobs_of(m, plugin, s, combo, model, effort) if j["todo"]]
    if jobs:
        setup_done(s)
        pin_plugins(s, runs, model)
        # The commands that make the shared parts of the runs folder (for example the input clones of
        # dev-docs) before parallel runners use them.
        for cmd in s.get("prepare") or []:
            code = execute(fill(cmd, values(m, plugin, s, combo, model, effort)), runs.parent / "logs" / f"{combo}-prepare.log")
            log(f"{plugin}/{s['name']}/{combo} prepare exit {code}", root=m["root"])

    def one(job):
        weight = slots.acquire(job["slots"])
        try:
            name = job["name"]
            log(f"start {plugin}/{s['name']}/{combo} {name}: {len(job['todo'])} runs", root=m["root"])
            code = execute(job["cmd"], runs.parent / "logs" / f"{combo}-{name}.log")
            log(f"end {plugin}/{s['name']}/{combo} {name}: exit {code}", root=m["root"])
        finally:
            slots.release(weight)

    if jobs:
        threads = [threading.Thread(target=one, args=(j,)) for j in jobs]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    missing = [str(f) for j in jobs_of(m, plugin, s, combo, model, effort) for f in j["todo"]]
    if missing:
        log(f"{plugin}/{s['name']}/{combo}: {len(missing)} runs have no final.md, so no score. "
            "Start run again to resume.", root=m["root"])
        return
    score_and_grade(m, plugin, s, combo, model, effort, slots)


def run_all(m, names, args, command=None):
    pathlib.Path(m["root"]).mkdir(parents=True, exist_ok=True)
    harness.check_run_dir(m["root"])
    command = command or args.command
    slots = Slots(args.slots or m.get("slots", 6))
    lock, done = threading.Lock(), set()

    def setup_done(s):
        """The setup commands of a set (for example the fixtures of the delivery suite), once in each run."""
        with lock:
            for cmd in s.get("setup") or []:
                key = json.dumps(cmd)
                if key not in done:
                    done.add(key)
                    code = execute(fill(cmd, {"repo": ROOT, "root": m["root"]}), pathlib.Path(m["root"]) / "setup.log")
                    if code:
                        raise SystemExit(f"setup failed ({code}): {' '.join(cmd)}")

    threads = []
    for plugin in names:
        cfg = m["plugins"][plugin]
        if not cfg.get("sets"):
            log(f"{plugin}: not started here ({cfg.get('pending') or 'no sets'})", root=m["root"])
            continue
        for s in cfg["sets"]:
            if s.get("skip_run"):
                log(f"{plugin}/{s['name']}: not started here ({s['skip_run']})", root=m["root"])
                continue
            for combo, model, effort in combos(m, args.combo):
                if not jobs_of(m, plugin, s, combo, model, effort):
                    continue
                target = score_and_grade if command == "score" else pipeline
                extra = (slots, True) if command == "score" else (slots, setup_done)
                threads.append(threading.Thread(target=target, args=(m, plugin, s, combo, model, effort, *extra)))
    log(f"{command} {' '.join(names)}: {len(threads)} set and combination pipelines, "
        f"{slots.total} slots", root=m["root"])
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return 0


def report(m, names):
    commit = subprocess.run(["git", "log", "-1", "--format=%H", "--", "evals/measure.json"], cwd=ROOT,
                            capture_output=True, text=True).stdout.strip()
    out_dir = ROOT / m.get("report_dir", f"docs/work/measure/{m['date']}")
    for plugin in names:
        if not m["plugins"][plugin].get("sets"):
            print(f"{plugin}: pending, no report")
            continue
        print(measure_report.write_report(m, plugin, combos(m), runs_dir, out_dir, commit))
    return 0


def _stop_group(signum, frame):
    """Signal handler of the driver: pass the signal to the runner processes (each one stops its own claude
    runs, see runwatch), wait for them, and exit. Without it the runners go on starting runs. STOPPING keeps
    the worker threads from starting a new runner; the second killpg stops a runner that started just before
    the flag was set."""
    STOPPING.set()
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, signal.SIG_IGN)
    _kill_group()
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            if os.waitpid(-1, os.WNOHANG) == (0, 0):
                time.sleep(0.5)
        except ChildProcessError:
            break
    _kill_group()
    os._exit(128 + signum)


def _kill_group():
    try:
        os.killpg(os.getpgrp(), signal.SIGTERM)
    except ProcessLookupError:
        pass


def stop_self():
    """Stop the measure run as a stop signal does (the budget guard calls it)."""
    os.kill(os.getpid(), signal.SIGTERM)


def own_process_group():
    """Make the driver the leader of a process group of its own, so that a stop reaches only its runners."""
    if os.getpgrp() != os.getpid():
        os.setpgid(0, 0)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, _stop_group)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", type=pathlib.Path, default=MANIFEST)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "score", "pilot", "plan", "verify", "report"):
        cmd = sub.add_parser(name)
        cmd.add_argument("plugin", nargs="+", help="one or more plugins of the manifest, or all")
        cmd.add_argument("--profile", help="a profile of the manifest, for example change or release")
        cmd.add_argument("--root", help="the folder of the runs of this profile run")
        if name in ("run", "score", "pilot", "plan"):
            cmd.add_argument("--combo", nargs="*", help="only these combinations, for example sonnet-medium")
            cmd.add_argument("--case", nargs="*", help="only these cases")
        if name in ("run", "score", "pilot"):
            cmd.add_argument("--slots", type=int, help="the most claude runs at the same time (default: slots of the manifest)")
        if name in ("run", "pilot"):
            cmd.add_argument("--budget", type=float, help="USD: the run stops when its new cost reaches this")
        if name == "run":
            cmd.add_argument("--dry-run", action="store_true", help="the same as plan")
        if name == "plan":
            cmd.add_argument("--quiet", action="store_true", help="only the table, not each run folder")
        if name == "score":
            cmd.add_argument("--no-ai", action="store_true", help="only the scorers without a model; no grader")
        if name == "verify":
            cmd.add_argument("--quick", action="store_true", help="without the dev-stack self test")
    sub.add_parser("check")
    args = parser.parse_args(argv)
    m = load_manifest(args.manifest)
    if args.command == "check":
        return measure_cases.check(m)
    names = selected(m, args.plugin)
    ms = sys.modules[__name__]
    if args.profile:
        m = measure_plan.apply_profile(m, args.profile, args.root)
    elif args.command in ("run", "pilot", "plan", "verify") and m.get("profiles"):
        raise SystemExit("give --profile: one of " + ", ".join(k for k, v in m["profiles"].items() if isinstance(v, dict)))
    if getattr(args, "case", None):
        m["only_cases"] = args.case
    if args.command == "report":
        return report(m, names)
    if args.command == "plan" or (args.command == "run" and args.dry_run):
        measure_plan.plan(ms, m, names, args, verbose=not getattr(args, "quiet", False))
        return 0
    if args.command == "verify":
        return measure_plan.verify(ms, m, names, args.quick)
    if args.command == "score":
        m["no_ai"] = args.no_ai
        own_process_group()
        return run_all(m, names, args)
    if args.command == "pilot":
        measure_plan.check_verify(m, names)
        pm = measure_plan.pilot_manifest(m)
        budget = args.budget or max(5.0, 2 * measure_plan.plan(ms, pm, names, args, verbose=False))
        log(f"pilot: budget USD {budget:.2f}", root=m["root"])
        own_process_group()
        guard = measure_plan.BudgetGuard(ms, pm["root"], budget).start()
        run_all(pm, names, args, command="run")
        guard.done.set()
        results = measure_plan.pilot_results(ms, pm, names)
        for key, value in results.items():
            print(f"pilot {key}: {value}")
        print(f"pilot stamp: {measure_plan.write_pilot(m, results)}")
        return 0 if results and all(v == "ok" for v in results.values()) else 1
    if args.budget is None:
        raise SystemExit("give --budget USD: the measure run stops when its new cost reaches it")
    measure_plan.check_pilot(ms, m, names)
    estimate = measure_plan.plan(ms, m, names, args, verbose=False)
    if estimate > args.budget:
        log(f"the estimate USD {estimate:.2f} is above the budget USD {args.budget:.2f}: "
            "the run stops at the budget", root=m["root"])
    own_process_group()
    guard = measure_plan.BudgetGuard(ms, m["root"], args.budget).start()
    try:
        return run_all(m, names, args)
    finally:
        guard.done.set()


if __name__ == "__main__":
    sys.exit(main())
