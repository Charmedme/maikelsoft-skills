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
    """[(name, model, effort)] for each model and effort, for example ('sonnet-medium', 'claude-sonnet-5-5', 'medium')."""
    out = [(f"{short(model)}-{effort}", model, effort) for model in m["models"] for effort in m["efforts"]]
    return [c for c in out if not only or c[0] in only]


def fill(template, values):
    """The command of a template: each {key} replaced, and python3 replaced by this interpreter. The part
    {cases} becomes one part for each case of the set."""
    out = []
    for part in template:
        if part == "{cases}":
            out += [str(c) for c in values.get("cases") or []]
            continue
        for key, value in values.items():
            if key == "cases":
                continue
            part = part.replace("{" + key + "}", str(value))
        out.append(sys.executable if part == "python3" else part)
    return out


def runs_dir(m, plugin, s, combo):
    return pathlib.Path(fill([s.get("runs", "{root}/{plugin}/{set}/{combo}")],
                             {"root": m["root"], "plugin": plugin, "set": s["name"], "combo": combo})[0])


def values(m, plugin, s, combo, model, effort):
    runs = runs_dir(m, plugin, s, combo)
    return {"runs": runs, "graded": f"{runs}-graded", "model": model, "effort": effort, "n": m["runs_per_variant"],
            "grader_model": m["grader_model"], "root": m["root"], "repo": ROOT, "cases": s["cases"]}


def jobs_of(m, plugin, s, combo, model, effort):
    """The runner commands of one set and combination: one for each case (with a case_flag) and each variant
    (with a variant_flag), else one command for all of them. A job takes job_slots slots (default 1); its
    runner command then has --parallel with the same number. Each job has its run folders and the ones to do."""
    out = []
    runs = runs_dir(m, plugin, s, combo)
    groups = [[c] for c in s["cases"]] if s.get("case_flag") else [s["cases"]]
    variant_groups = [[v] for v in s["variants"]] if s.get("variant_flag") else [s["variants"]]
    for cases in groups:
        for variants in variant_groups:
            folders = [measure_report.run_folder(s, runs, combo, c, v, n) for c in cases for v in variants
                       for n in range(1, m["runs_per_variant"] + 1)]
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
            return subprocess.run(cmd, cwd=ROOT, stdout=out, stderr=err, text=True, env=command_env()).returncode
        finally:
            if stdout_file:
                out.close()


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
    stamp = runs / ".measure-scored.json"
    last = measure_report.load_json(stamp, {})
    logs = runs.parent / "logs"
    if force or last.get("finals") != finals:
        for step in s.get("score") or []:
            weight = slots.acquire(step.get("slots", 1), priority=0)
            try:
                out = runs / step["stdout"] if step.get("stdout") else None
                code = execute(fill(step["cmd"], vals), logs / f"{combo}-score.log", out)
            finally:
                slots.release(weight)
            log(f"{plugin}/{s['name']}/{combo} score exit {code}", root=m["root"])
        stamp.write_text(json.dumps({"finals": finals, "at": datetime.datetime.now().isoformat()}), encoding="utf-8")
    for step in s.get("grade") or []:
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


def run_all(m, names, args):
    pathlib.Path(m["root"]).mkdir(parents=True, exist_ok=True)
    harness.check_run_dir(m["root"])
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
                target = score_and_grade if args.command == "score" else pipeline
                extra = (slots, True) if args.command == "score" else (slots, setup_done)
                threads.append(threading.Thread(target=target, args=(m, plugin, s, combo, model, effort, *extra)))
    log(f"{args.command} {' '.join(names)}: {len(threads)} set and combination pipelines, "
        f"{slots.total} slots", root=m["root"])
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return 0


def run_costs(folder):
    """The cost_usd of each finished run below folder: a meta.json next to a final.md, not of a turn or judge."""
    out = []
    for meta in pathlib.Path(folder).glob("**/meta.json"):
        skip = {"logs", "_records", "_graded"}
        if skip & set(meta.parts) or "-graded" in str(meta) or not (meta.parent / "final.md").is_file() \
                or re.match(r"(turn|human|try|grader|judge)-", meta.parent.name):
            continue
        data = measure_report.load_json(meta, {})
        if isinstance(data.get("cost_usd"), (int, float)):
            out.append((data["cost_usd"], data.get("model") or "", data.get("effort")))
    return out


def factors(m):
    """The cost factors of the models and efforts. The manifest gives a start value; the dev-stack runs of
    this measure run replace it when they have 5 or more matched (case, variant) pairs."""
    est = m.get("estimate") or {}
    model_f = dict(est.get("model_factor") or {})
    effort_f = dict(est.get("effort_factor") or {})
    basis = []
    ds = m["plugins"].get("dev-stack", {}).get("sets") or []
    if ds:
        def means(combo):
            out = collections.defaultdict(list)
            base = runs_dir(m, "dev-stack", ds[0], combo)
            for meta in base.glob("*/*/*/meta.json"):
                data = measure_report.load_json(meta, {})
                if (meta.parent / "final.md").is_file() and isinstance(data.get("cost_usd"), (int, float)):
                    out[meta.parent.parent.relative_to(base)].append(data["cost_usd"])
            return {k: statistics.mean(v) for k, v in out.items()}

        def ratio(a, b):
            ma, mb = means(a), means(b)
            pairs = [ma[k] / mb[k] for k in ma.keys() & mb.keys() if mb[k] > 0]
            return (statistics.median(pairs), len(pairs)) if len(pairs) >= 5 else (None, len(pairs))

        sonnet, opus = (next((x for x in m["models"] if short(x) == n), None) for n in ("sonnet", "opus"))
        if sonnet and opus:
            r, k = ratio("opus-medium", "sonnet-medium")
            if r:
                model_f[opus] = r * model_f.get(sonnet, 1.0)
                basis.append(f"opus/sonnet {r:.2f} from {k} dev-stack pairs")
        r, k = ratio("sonnet-high", "sonnet-medium")
        if r:
            effort_f["high"] = r * effort_f.get("medium", 1.0)
            basis.append(f"high/medium {r:.2f} from {k} dev-stack pairs")
    return model_f, effort_f, basis


def estimate(m, plugin, s, model, effort, fac):
    """(USD for one run, basis) of a set and combination. In this order: the finished runs of the same
    combination; the finished runs of another combination, scaled; earlier runs (estimate_from), scaled;
    the guess of the manifest (cost_guess, for claude-sonnet-5-5 at medium effort), scaled."""
    model_f, effort_f, _ = fac

    def scale(cost, from_model, from_effort):
        k = model_f.get(model, 1.0) / model_f.get(from_model, model_f.get(model, 1.0))
        return cost * k * effort_f.get(effort, 1.0) / effort_f.get(from_effort or "default", 1.0)

    def capped(cost):
        return min(cost, s["budget"]) if s.get("budget") else cost

    for combo, other_model, other_effort in sorted(combos(m), key=lambda c: (c[1], c[2]) != (model, effort)):
        found = run_costs(runs_dir(m, plugin, s, combo))
        if found:
            cost = statistics.mean(c for c, _, _ in found)
            basis = f"{len(found)} runs of {combo}" + ("" if (other_model, other_effort) == (model, effort) else ", scaled")
            return capped(scale(cost, other_model, other_effort)), basis
    earlier = [x for pattern in s.get("estimate_from") or [] for x in run_costs(pattern)]
    if earlier:
        return capped(statistics.mean(scale(c, mo, ef) for c, mo, ef in earlier)), f"{len(earlier)} earlier runs, scaled"
    guess = s.get("cost_guess")
    if guess is None:
        return None, "no basis"
    sonnet = next((x for x in m["models"] if short(x) == "sonnet"), model)
    return capped(scale(guess, sonnet, "medium")), "guess of the manifest, scaled"


def dry_run(m, names, args):
    fac = factors(m)
    rows, total = [], 0.0
    for plugin in names:
        cfg = m["plugins"][plugin]
        if not cfg.get("sets"):
            print(f"{plugin}: pending ({cfg.get('pending', 'no sets')})")
            continue
        for s in cfg["sets"]:
            for combo, model, effort in combos(m, args.combo):
                todo = [f for j in jobs_of(m, plugin, s, combo, model, effort) for f in j["todo"]]
                expected = len(s["cases"]) * len(s["variants"]) * m["runs_per_variant"]
                if s.get("skip_run"):
                    rows.append((plugin, s["name"], combo, 0, expected - len(todo), expected, None, "started elsewhere"))
                    continue
                for folder in todo:
                    print(f"would start {plugin}/{s['name']}/{combo}: {folder}")
                cost, basis = estimate(m, plugin, s, model, effort, fac)
                if cost is not None:
                    total += cost * len(todo)
                rows.append((plugin, s["name"], combo, len(todo), expected - len(todo), expected,
                             None if cost is None else cost * len(todo), basis))
    print()
    print(f"{'plugin':<14} {'set':<10} {'combination':<14} {'to start':>8} {'done':>6} {'all':>6} {'USD':>9}  basis")
    per_plugin = collections.Counter()
    for plugin, name, combo, todo, done, expected, cost, basis in rows:
        per_plugin[plugin] += todo
        print(f"{plugin:<14} {name:<10} {combo:<14} {todo:>8} {done:>6} {expected:>6} "
              f"{'-' if cost is None else f'{cost:9.2f}':>9}  {basis}")
    print()
    for plugin, todo in per_plugin.items():
        print(f"{plugin}: {todo} runs to start")
    print(f"total: {sum(per_plugin.values())} runs to start, estimated USD {total:.2f} without graders")
    if fac[2]:
        print("cost factors: " + "; ".join(fac[2]))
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
    for name in ("run", "score"):
        cmd = sub.add_parser(name)
        cmd.add_argument("plugin", nargs="+", help="one or more plugins of the manifest, or all")
        cmd.add_argument("--slots", type=int, help="the most claude runs at the same time (default: slots of the manifest)")
        cmd.add_argument("--combo", nargs="*", help="only these combinations, for example sonnet-medium")
        if name == "run":
            cmd.add_argument("--dry-run", action="store_true", help="list the runs and the cost; start nothing")
    sub.add_parser("report").add_argument("plugin", nargs="+")
    sub.add_parser("check")
    args = parser.parse_args(argv)
    m = load_manifest(args.manifest)
    if args.command == "check":
        return measure_cases.check(m)
    names = selected(m, args.plugin)
    if args.command == "report":
        return report(m, names)
    if args.command == "run" and args.dry_run:
        return dry_run(m, names, args)
    own_process_group()
    return run_all(m, names, args)


if __name__ == "__main__":
    sys.exit(main())
