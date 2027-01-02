#!/usr/bin/env python3
"""Docker guard for the ICM eval runs; installed as <claude_bin>/docker, first in PATH of each run (capped.py).

The model under test runs docker commands on the host. A run must not remove, stop, or kill containers,
volumes, images, or networks of other projects on the host. This shim passes each command to the real
docker, except a removing command (rm, kill, stop, rmi, container rm/kill/stop/prune, system prune,
volume prune/rm, image prune/rm, network prune/rm, builder prune, compose down). For such a command it
allows only targets that carry the Testcontainers label org.testcontainers=true (checked with docker
inspect), and a prune only with the filter label=org.testcontainers=true. Else it refuses with exit 1.
Testcontainers itself talks to the socket, not the CLI, so Ryuk still cleans up.

ICM_REAL_DOCKER names the real docker; else the first docker in PATH that is not this file.
Standard library only. Python 3.12 or later.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys

LABEL = "org.testcontainers"
GLOBAL_WITH_VALUE = {"-H", "--host", "-c", "--context", "--config", "-l", "--log-level", "--tlscacert", "--tlscert",
                     "--tlskey"}
WITH_VALUE = {"-t", "--time", "-s", "--signal", "--timeout", "--filter", "--format"}
COMPOSE_WITH_VALUE = {"-f", "--file", "-p", "--project-name", "--project-directory", "--env-file", "--profile"}
TOP = {"rm": "container", "kill": "container", "stop": "container", "rmi": "image"}
GROUP = {("container", "rm"), ("container", "remove"), ("container", "kill"), ("container", "stop"),
         ("container", "prune"), ("system", "prune"), ("volume", "prune"), ("volume", "rm"), ("volume", "remove"),
         ("image", "prune"), ("image", "rm"), ("image", "remove"), ("network", "prune"), ("network", "rm"),
         ("network", "remove"), ("builder", "prune"), ("buildx", "prune"), ("compose", "down"), ("compose", "rm"),
         ("compose", "kill"), ("compose", "stop")}


def real_docker():
    if os.environ.get("ICM_REAL_DOCKER"):
        return os.environ["ICM_REAL_DOCKER"]
    me = pathlib.Path(__file__).resolve()
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        cand = pathlib.Path(folder or ".") / "docker"
        if cand.is_file() and os.access(cand, os.X_OK) and cand.resolve() != me:
            return str(cand)
    return shutil.which("docker") or "/usr/bin/docker"


def split(args):
    """(global options, words after them)."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in GLOBAL_WITH_VALUE else 1
    return args[:i], args[i:]


def operands(words):
    """The non-option words, and the values of --filter."""
    out, filters, i = [], [], 0
    while i < len(words):
        w = words[i]
        if w == "--":
            out += words[i + 1:]
            break
        if w.startswith("--filter="):
            filters.append(w.split("=", 1)[1])
        elif w in WITH_VALUE:
            if w == "--filter" and i + 1 < len(words):
                filters.append(words[i + 1])
            i += 1
        elif not w.startswith("-"):
            out.append(w)
        i += 1
    return out, filters


def kind_of(words):
    """(object type, verb, rest) of a removing command, or None."""
    if not words:
        return None
    if words[0] in TOP:
        return TOP[words[0]], words[0], words[1:]
    if words[0] == "compose":
        rest, i = words[1:], 0
        while i < len(rest) and rest[i].startswith("-"):
            i += 2 if rest[i] in COMPOSE_WITH_VALUE else 1
        if i < len(rest) and ("compose", rest[i]) in GROUP:
            return "compose", rest[i], rest[i + 1:]
        return None
    if len(words) > 1 and (words[0], words[1]) in GROUP:
        return words[0], words[1], words[2:]
    return None


def labelled(docker, glob, kind, target):
    cmd = [docker, *glob, "inspect", "--format", "{{json .}}"]
    if kind in ("container", "image", "volume", "network"):
        cmd += ["--type", kind]
    res = subprocess.run(cmd + [target], capture_output=True, text=True)
    if res.returncode:
        return False
    try:
        data = json.loads(res.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return False
    labels = (data.get("Config") or {}).get("Labels") or data.get("Labels") or {}
    return str(labels.get(LABEL, "")).lower() == "true"


def refuse(text):
    print(f"icm docker guard: refused: {text}. Only Testcontainers objects (label {LABEL}=true) of this run "
          "may be removed; other containers, volumes, images, and networks on this host belong to other projects.",
          file=sys.stderr)
    return 1


def check(args, docker):
    """0 when the command may run, else 1 (with a message)."""
    glob, words = split(args)
    found = kind_of(words)
    if not found:
        return 0
    kind, verb, rest = found
    targets, filters = operands(rest)
    if kind == "compose":
        return refuse(f"docker compose {verb}")
    if verb == "prune":
        if f"label={LABEL}=true" in filters:
            return 0
        return refuse(f"docker {kind} prune without the filter label={LABEL}=true")
    bad = [t for t in targets if not labelled(docker, glob, kind, t)]
    if bad:
        return refuse(f"docker {' '.join(words[:2])} of {', '.join(bad[:5])}")
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    docker = real_docker()
    if check(args, docker):
        return 1
    os.execv(docker, [docker, *args])


if __name__ == "__main__":
    sys.exit(main())
