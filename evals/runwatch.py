"""Run one headless claude process and stop it early when it is stuck.

Used by the run scripts of the evals. The watch reads the stream-json output while the run goes on and
stops the process when one of these is true:

- wall time: the run takes longer than `max_minutes`;
- stall: the stream has no new output for `stall_minutes`;
- loop: the same failing tool call (same tool, same input, same error) comes back `max_repeats` times;
- errors: `max_errors` tool errors come one after the other, with no success between them.

The stop reason goes to `<run>/stop.json`, so the scorer can report it. A run that ends by itself has no stop.json.
"""
import hashlib
import json
import os
import pathlib
import signal
import subprocess
import threading
import time

DEFAULTS = {"max_minutes": 25, "stall_minutes": 6, "max_repeats": 4, "max_errors": 8, "poll_seconds": 10}


def _key(tool_use):
    raw = json.dumps({"name": tool_use.get("name"), "input": tool_use.get("input")}, sort_keys=True)
    return hashlib.sha1(raw.encode()).hexdigest()


class _Reader:
    """Reads the new lines of stream.jsonl and keeps the error counters."""

    def __init__(self, path):
        self.path, self.pos, self.buf = path, 0, ""
        self.calls, self.repeats, self.streak, self.tools = {}, {}, 0, 0

    def poll(self):
        """Read new output. Return the number of new bytes."""
        try:
            with open(self.path, encoding="utf-8", errors="ignore") as f:
                f.seek(self.pos)
                data = f.read()
                self.pos = f.tell()
        except OSError:
            return 0
        self.buf += data
        *lines, self.buf = self.buf.split("\n")
        for line in lines:
            if line.startswith("{"):
                try:
                    self._event(json.loads(line))
                except ValueError:
                    pass
        return len(data)

    def _event(self, d):
        if d.get("type") == "assistant":
            for c in d.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    self.calls[c["id"]] = _key(c)
                    self.tools += 1
        elif d.get("type") == "user":
            content = d.get("message", {}).get("content")
            for c in content if isinstance(content, list) else []:
                if c.get("type") != "tool_result":
                    continue
                if c.get("is_error"):
                    self.streak += 1
                    err = hashlib.sha1(json.dumps(c.get("content"), sort_keys=True)[:500].encode()).hexdigest()
                    k = (self.calls.get(c.get("tool_use_id")), err)
                    self.repeats[k] = self.repeats.get(k, 0) + 1
                else:
                    self.streak = 0

    def worst_repeat(self):
        return max(self.repeats.values(), default=0)


def _stop_group(proc):
    """End the process group of proc: SIGTERM, then SIGKILL for what is left after 30 seconds."""
    try:
        pgid = os.getpgid(proc.pid)
    except ProcessLookupError:
        pgid = None
    if pgid is None:
        if proc.poll() is None:
            proc.kill()
        return
    for sig, wait in ((signal.SIGTERM, 30), (signal.SIGKILL, 0)):
        try:
            os.killpg(pgid, sig)
        except ProcessLookupError:
            break
        deadline = time.time() + wait
        while time.time() < deadline:
            proc.poll()  # reap claude itself: a zombie keeps the group alive
            try:
                os.killpg(pgid, 0)
            except ProcessLookupError:
                break
            time.sleep(1)
        else:
            continue
        break
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        pass


# The runs that are still going in this process. A signal that stops the runner also stops them: each run
# has a process group of its own, so without this a stopped runner leaves its claude runs going on.
_LIVE = set()
_LIVE_LOCK = threading.Lock()


def _stop_live(signum, frame):
    """Signal handler: end the process group of each live run (SIGTERM, then SIGKILL after 10 s), then exit."""
    stop_all(128 + signum)


def stop_all(code):
    """End the process group of each live run (SIGTERM, then SIGKILL after 10 s), then exit with code."""
    with _LIVE_LOCK:
        procs = list(_LIVE)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for proc in procs:
            try:
                os.killpg(proc.pid, sig)
            except (ProcessLookupError, PermissionError):
                pass
        deadline = time.time() + 10
        while sig == signal.SIGTERM and time.time() < deadline and any(p.poll() is None for p in procs):
            time.sleep(0.5)
    os._exit(code)


def install_stop_handler():
    """Stop the live runs when this process gets SIGTERM, SIGINT, or SIGHUP. Only in the main thread, and
    only for a signal that has no handler of its own yet."""
    if threading.current_thread() is not threading.main_thread():
        return
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(sig) in (signal.SIG_DFL, signal.default_int_handler):
            signal.signal(sig, _stop_live)


install_stop_handler()


def run_watched(cmd, cwd, env, run_dir, limits=None, log=print, stdin_text=None):
    """Start cmd with stdout to run_dir/stream.jsonl. Return the exit code, or the stop reason.

    stdin_text goes to the standard input of cmd. Give the prompt this way, not as an argument: a prompt in
    the argument list shows in the process list, and a run that calls `pkill -f <text of the prompt>` then
    stops the other runs.
    """
    lim = dict(DEFAULTS, **(limits or {}))
    run_dir = pathlib.Path(run_dir)
    stream = run_dir / "stream.jsonl"
    start = last_output = time.time()
    with open(stream, "w") as out, open(run_dir / "stderr.log", "w") as err:
        # A process group of its own: a stop must also end the children of the run (dotnet test, npm,
        # test hosts). Without it they keep running, hold ports and CPU, and slow down the next runs.
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=out, stderr=err, start_new_session=True,
                                stdin=subprocess.PIPE if stdin_text is not None else None)
        with _LIVE_LOCK:
            _LIVE.add(proc)
        if stdin_text is not None:
            proc.stdin.write(stdin_text.encode("utf-8"))
            proc.stdin.close()
        reader = _Reader(stream)
        reason = None
        while proc.poll() is None:
            time.sleep(lim["poll_seconds"])
            if reader.poll():
                last_output = time.time()
            now = time.time()
            if now - start > lim["max_minutes"] * 60:
                reason = f"wall time over {lim['max_minutes']} min"
            elif now - last_output > lim["stall_minutes"] * 60:
                reason = f"no output for {lim['stall_minutes']} min"
            elif reader.worst_repeat() >= lim["max_repeats"]:
                reason = f"the same failing tool call {reader.worst_repeat()} times"
            elif reader.streak >= lim["max_errors"]:
                reason = f"{reader.streak} tool errors in a row"
            if reason:
                _stop_group(proc)
                break
        reader.poll()
        # Children that outlive a normal end of claude (a test host that did not stop) go too.
        _stop_group(proc)
        with _LIVE_LOCK:
            _LIVE.discard(proc)
    minutes = round((time.time() - start) / 60, 1)
    if reason:
        (run_dir / "stop.json").write_text(json.dumps({"reason": reason, "minutes": minutes, "tool_calls": reader.tools}),
                                           encoding="utf-8")
        log(f"STOP {run_dir}: {reason} after {minutes} min")
        return "stopped: " + reason
    return proc.returncode
