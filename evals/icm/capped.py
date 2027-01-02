#!/usr/bin/env python3
"""Run the eval runs of the ICM test under a hard cost cap, in batches, in a seeded order.

    python3 evals/icm/capped.py run --plan <plan.json>
    python3 evals/icm/capped.py cmd --area <folder> --cap <USD> [--claude-version V] -- <command> [args ...]
    python3 evals/icm/capped.py spent --area <folder>

The plan (JSON) has: "area" (the folder of all runs, graders, and probes of this test; its spend counts),
"cap_usd", "parallel", "batch" (runs for each batch, default 25), "seed", "claude_version" (the pinned
version), "claude_bin" (a folder with a copy of that claude, first in PATH of each child), "frozen" (the frozen copies to check), "model", "effort", "budget", and "jobs": a list of
{"kind", "root" (frozen copy), "runs", "eval", "n", "variant"}. The jobs with the same "eval" and "n" form a
unit: one start of each variant. The units go in a random order (seed), so drift hits each variant alike.

The spend is the sum over each claude session below the area: the last total_cost_usd of the session
(it is cumulative in a resumed session), from each stream file (stream.jsonl, turn-N.jsonl, also failed
attempts) and each grader result (grader.json). A stream without a result (a failed attempt, a run that was
cut off or still runs) counts 0.25 USD. A run
that is still running counts the mean cost of the finished runs (at least 0.5 USD).

Before each batch: each frozen copy matches its manifest, the claude version is the pinned version, and
(for dev-stack jobs) Docker answers. A failure stops the plan. During a batch a monitor checks the spend
every 30 s (and Docker every 5 minutes): at 90 % of the cap no new run starts; at 100 % each process
whose working folder is below the area gets SIGTERM, then SIGKILL, and the plan stops. After the last
batch the manifests are checked again. A run that stops on the usage limit or a rate limit of the
account (exit 75 of the runner harness, or its text) is a fault: the other running runs get killed, no
new run starts, and the plan stops with status 5. Each batch writes a line with the spend to <area>/capped.log.

Standard library only. Python 3.12 or later.
"""
import argparse
import datetime
import json
import os
import pathlib
import random
import re
import signal
import subprocess
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import freeze  # noqa: E402

# A stream without a result event: a failed attempt, a run cut off, or a run still running.
ATTEMPT_RESERVE = 0.25
RUNNING_RESERVE = 0.5


def _results(path):
    """(session id, last total_cost_usd, has result) of a stream file or a grader.json."""
    session, cost, has = None, 0.0, False
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    if path.name == "grader.json":
        try:
            data = json.loads(text)
        except ValueError:
            return str(path), 0.0, False
        items = data if isinstance(data, list) else [data]
        for d in items:
            if isinstance(d, dict) and d.get("type") == "result":
                return d.get("session_id") or str(path), d.get("total_cost_usd") or 0.0, True
        return str(path), 0.0, False
    for line in text.splitlines():
        if '"session_id"' not in line or not line.startswith("{"):
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        session = session or d.get("session_id")
        if d.get("type") == "result":
            cost, has = d.get("total_cost_usd") or 0.0, True
    return session or str(path), cost, has


def spent(area):
    """{"usd", "sessions", "no_result"} of everything below area."""
    area = pathlib.Path(area)
    sessions, no_result = {}, 0
    files = list(area.rglob("*.jsonl")) + list(area.rglob("grader.json")) if area.is_dir() else []
    for f in files:
        if f.name != "grader.json" and not (f.name == "stream.jsonl" or f.name.startswith("turn-")):
            continue
        try:
            session, cost, has = _results(f)
        except OSError:
            continue
        if has:
            sessions[session] = max(sessions.get(session, 0.0), cost)
        else:
            no_result += 1
    return {"usd": round(sum(sessions.values()) + ATTEMPT_RESERVE * no_result, 4), "sessions": len(sessions),
            "no_result_attempts": no_result}


def kill_under(area):
    """SIGTERM, then SIGKILL, to each process whose working folder is below area. Return the pids."""
    area = str(pathlib.Path(area).resolve())
    pids = []
    for proc in pathlib.Path("/proc").iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        try:
            cwd = os.readlink(proc / "cwd")
        except OSError:
            continue
        if cwd == area or cwd.startswith(area + "/"):
            pids.append(int(proc.name))
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid in pids:
            try:
                os.kill(pid, sig)
            except (ProcessLookupError, PermissionError):
                pass
        time.sleep(5 if sig == signal.SIGTERM else 0)
    return pids


def run_env(plan=None):
    """The environment of the children: no auto update, and the folder of the pinned claude first in PATH."""
    env = {**os.environ, "DISABLE_AUTOUPDATER": "1", "DISABLE_UPDATES": "1"}
    pin = (plan or {}).get("claude_bin")
    if pin:
        env["PATH"] = pin + os.pathsep + env.get("PATH", "")
    return env


def claude_version(plan=None):
    out = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=60,
                         env=run_env(plan)).stdout.strip()
    return out.split(" ")[0]


def docker_ok(tries=3):
    """True when docker info answers, in one of tries attempts (a busy daemon can be slow)."""
    for i in range(tries):
        try:
            if subprocess.run(["docker", "info"], capture_output=True, timeout=90).returncode == 0:
                return True
        except (OSError, subprocess.TimeoutExpired):
            pass
        time.sleep(10 * (i + 1))
    return False


def units(jobs, seed):
    """The jobs grouped by (eval, n), the groups in a seeded random order, the variants in a seeded order."""
    groups = {}
    for job in jobs:
        groups.setdefault((job["eval"], job["n"]), []).append(job)
    keys = sorted(groups)
    rng = random.Random(seed)
    rng.shuffle(keys)
    out = []
    for key in keys:
        group = sorted(groups[key], key=lambda j: j.get("variant", ""))
        rng.shuffle(group)
        out.append(group)
    return out


def batches(unit_list, size):
    """Units in batches of about size runs (a unit is never split)."""
    out, cur = [], []
    for unit in unit_list:
        if cur and sum(len(u) for u in cur) + len(unit) > size:
            out.append(cur)
            cur = []
        cur.append(unit)
    if cur:
        out.append(cur)
    return out


LIMIT_EXIT = 75
LIMIT_TEXT = re.compile(r"hit your (?:\w+ )?limit|usage limit|rate limit|limit\b.{0,40}\bresets", re.I)


def limit_hit(returncode, output):
    """True when a run stopped on the usage limit or a rate limit of the account (exit 75 of the runner
    harness, or its text). Each next run fails the same way until the limit resets, so this is a fault."""
    return returncode == LIMIT_EXIT or bool(LIMIT_TEXT.search(output or ""))


def launch_cmd(job, plan):
    return [sys.executable, str(HERE / "launch.py"), "--kind", job["kind"], "--root", job["root"], "--runs", job["runs"],
            "--eval", job["eval"], "--n", str(job["n"]), "--model", plan.get("model", "claude-sonnet-5-5"),
            "--effort", plan.get("effort", "medium"), "--budget", str(plan.get("budget", 2.0))]


class Monitor(threading.Thread):
    """Checks the spend every interval seconds; sets stop_new at 90 % and kills at 100 % of the cap."""

    def __init__(self, area, cap, running, docker=False, interval=30):
        super().__init__(daemon=True)
        self.area, self.cap, self.running, self.docker, self.interval = area, cap, running, docker, interval
        self.stop_new = threading.Event()
        self.killed = threading.Event()
        self.limit = threading.Event()
        self.done = threading.Event()
        self.last = {"usd": 0.0}
        self.reason = ""
        self.finished_costs = []

    def estimate(self):
        s = spent(self.area)
        mean = max(RUNNING_RESERVE, sum(self.finished_costs) / len(self.finished_costs)) if self.finished_costs else RUNNING_RESERVE
        s["estimate"] = round(s["usd"] + mean * len(self.running), 4)
        return s

    def check(self):
        s = self.estimate()
        self.last = s
        if s["estimate"] >= self.cap:
            self.reason = f"cap reached: {s['estimate']:.2f} of {self.cap:.2f} USD"
            self.stop_new.set()
            self.killed.set()
            kill_under(self.area)
        elif s["estimate"] >= 0.9 * self.cap:
            self.reason = f"90 % of the cap: {s['estimate']:.2f} of {self.cap:.2f} USD"
            self.stop_new.set()
        return s

    def run(self):
        last_docker = time.time()
        while not self.done.wait(self.interval):
            self.check()
            if self.docker and time.time() - last_docker >= 300:
                last_docker = time.time()
                if not docker_ok():
                    self.reason = "Docker does not answer"
                    self.stop_new.set()


def log_line(area, text):
    line = f"{datetime.datetime.now().isoformat(timespec='seconds')} {text}"
    print(line, flush=True)
    with open(pathlib.Path(area) / "capped.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def preflight(plan, area):
    """The problems that stop a batch: manifests, claude version, Docker."""
    problems = []
    for root in plan.get("frozen", []):
        bad = freeze.verify(root)
        if bad:
            problems.append(f"manifest of {root}: {len(bad)} differences, first {bad[0]}")
    want = plan.get("claude_version")
    have = claude_version(plan)
    if want and have != want:
        problems.append(f"claude version {have}, pinned {want}")
    if any(j["kind"] == "dev-stack" for j in plan["jobs"]) and not docker_ok():
        problems.append("Docker does not answer")
    return problems


def run_plan(plan):
    area = pathlib.Path(plan["area"])
    area.mkdir(parents=True, exist_ok=True)
    env = run_env(plan)
    running = {}
    mon = Monitor(area, float(plan["cap_usd"]), running, docker=any(j["kind"] == "dev-stack" for j in plan["jobs"]))
    todo = [j for j in plan["jobs"] if not (pathlib.Path(j["runs"]) / j["eval"] /
                                             ("plugin" if j["kind"] == "dev-docs" else "skill") / str(j["n"]) / "final.md").exists()]
    plan_batches = batches(units(todo, plan.get("seed", 1)), plan.get("batch", 25))
    mon.start()
    status = 0
    for i, batch in enumerate(plan_batches, start=1):
        problems = preflight(plan, area)
        s = mon.check()
        log_line(area, f"batch {i}/{len(plan_batches)}: {sum(len(u) for u in batch)} runs; spend {s['usd']:.2f} "
                       f"(estimate {s['estimate']:.2f}) of cap {plan['cap_usd']}; problems {problems}")
        if problems or mon.stop_new.is_set():
            log_line(area, f"STOP before batch {i}: {problems or mon.reason}")
            status = 2
            break
        queue = [job for unit in batch for job in unit]
        while queue or running:
            while queue and len(running) < plan.get("parallel", 4) and not mon.stop_new.is_set():
                job = queue.pop(0)
                proc = subprocess.Popen(launch_cmd(job, plan), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True)
                running[proc.pid] = (proc, job)
            for pid, (proc, job) in list(running.items()):
                if proc.poll() is not None:
                    out = proc.stdout.read().strip().splitlines()
                    del running[pid]
                    tail = out[-1] if out else ""
                    log_line(area, f"  {job['kind']} {job['eval']} n{job['n']} {job.get('variant', '')}: exit {proc.returncode} {tail}")
                    if limit_hit(proc.returncode, "\n".join(out[-5:])) and not mon.limit.is_set():
                        mon.limit.set()
                        mon.reason = "usage limit of the account: fault, the whole plan stops"
                        mon.stop_new.set()
                    try:
                        cost = float(tail.rsplit("$", 1)[1].split()[0])
                        mon.finished_costs.append(cost)
                    except (IndexError, ValueError):
                        pass
            if mon.stop_new.is_set() and queue:
                log_line(area, f"no new starts: {mon.reason}; {len(queue)} runs of this batch not started")
                queue = []
            if mon.limit.is_set() and running:
                for proc, job in running.values():
                    proc.kill()
                    proc.wait()
                    log_line(area, f"  {job['kind']} {job['eval']} n{job['n']} {job.get('variant', '')}: killed after the usage limit")
                running.clear()
            if mon.limit.is_set() and not running:
                status = 5
                break
            if mon.killed.is_set():
                for proc, _ in running.values():
                    proc.kill()
                running.clear()
                status = 3
                break
            time.sleep(2)
        if status:
            break
        if mon.stop_new.is_set():
            status = 2
            break
    mon.done.set()
    after = [f"{r}: {len(freeze.verify(r))} differences" for r in plan.get("frozen", []) if freeze.verify(r)]
    s = mon.check() if not mon.killed.is_set() else mon.last
    log_line(area, f"END status {status}; spend {s['usd']:.2f} of cap {plan['cap_usd']}; manifests after: "
                   f"{after or 'OK'}; reason: {mon.reason or '-'}")
    return 4 if after else status


def run_cmd(area, cap, command, version=None, claude_bin=None):
    """One command (for example a grading pass) under the cap monitor."""
    area = pathlib.Path(area)
    area.mkdir(parents=True, exist_ok=True)
    plan = {"claude_bin": claude_bin}
    if version and claude_version(plan) != version:
        log_line(area, f"STOP: claude version {claude_version(plan)}, pinned {version}")
        return 2
    running = {}
    mon = Monitor(area, cap, running)
    s = mon.check()
    if mon.stop_new.is_set():
        log_line(area, f"STOP before {command[:3]}: {mon.reason}")
        return 2
    log_line(area, f"cmd {' '.join(command)[:200]}; spend {s['usd']:.2f} of cap {cap}")
    mon.start()
    proc = subprocess.Popen(command, env=run_env(plan))
    while proc.poll() is None:
        if mon.killed.is_set():
            proc.kill()
            break
        time.sleep(2)
    mon.done.set()
    s = mon.check() if not mon.killed.is_set() else mon.last
    log_line(area, f"cmd end exit {proc.returncode}; spend {s['usd']:.2f} of cap {cap}; {mon.reason or '-'}")
    return 3 if mon.killed.is_set() else proc.returncode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("--plan", required=True, type=pathlib.Path)
    c = sub.add_parser("cmd")
    c.add_argument("--area", required=True, type=pathlib.Path)
    c.add_argument("--cap", required=True, type=float)
    c.add_argument("--claude-version")
    c.add_argument("--claude-bin", help="folder with the pinned claude, first in PATH")
    c.add_argument("command", nargs=argparse.REMAINDER)
    s = sub.add_parser("spent")
    s.add_argument("--area", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    if args.what == "run":
        return run_plan(json.loads(args.plan.read_text(encoding="utf-8")))
    if args.what == "cmd":
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        return run_cmd(args.area, args.cap, command, args.claude_version, args.claude_bin)
    print(json.dumps(spent(args.area)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
