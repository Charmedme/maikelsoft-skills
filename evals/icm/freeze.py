#!/usr/bin/env python3
"""Frozen, read-only copies of the repository for each variant of the ICM test, with a hash manifest.

    python3 evals/icm/freeze.py make --src <worktree> --dest <frozen folder> [--cases <cases folder>]
                                     [--pad <path in repo>=<target bytes>]
    python3 evals/icm/freeze.py verify --dest <frozen folder>

make copies the files of the worktree that git knows (tracked and untracked, not ignored; with the changes
of the working tree; not docs/work/icm/ and evals/icm/) to --dest, then merges the new eval cases of --cases into the copy:

- <cases>/overlay/<path>: a new file at <path>. An overlay file never replaces a file of the worktree.
- <cases>/append/<path>: a JSON object {"evals": [...]}; its entries go to the end of the "evals" list of
  the JSON file <path> of the copy. A name that is already in the list stops the freeze.

--pad appends neutral padding (an HTML comment with lines of the same filler sentence) to the end of a
file until it has the target size in bytes. It makes the length-matched control "A-long".

Then plugins/ and shared/ become read-only, and MANIFEST.json gets the sha256 of each file of the copy
(not __pycache__ and .cache). verify compares the copy with the manifest and exits 1 on a difference.
The runners run from the copy: their ROOT is the copy, so the plugin folders are the frozen ones.

Standard library only. Python 3.12 or later.
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys

SKIP = ("__pycache__", ".cache")
# The test tools and the records of the test stay out of the copy: a run must not find the other variants.
EXCLUDE = ("docs/work/icm/", "evals/icm/")
FILLER = "This line is padding. It has no instruction and no fact."
READ_ONLY = ("plugins", "shared")


def git_files(src):
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=src, capture_output=True,
                         check=True).stdout.decode()
    return sorted(f for f in out.split("\0") if f and (pathlib.Path(src) / f).is_file() and not f.startswith(EXCLUDE))


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def manifest(dest):
    dest = pathlib.Path(dest)
    out = {}
    for f in sorted(dest.rglob("*")):
        rel = f.relative_to(dest)
        if f.is_file() and not any(p in SKIP for p in rel.parts) and str(rel) != "MANIFEST.json":
            out[str(rel)] = sha256(f)
    return out


def pad_text(size_now, target):
    """The padding that brings a file of size_now bytes to target bytes (empty when it is already larger)."""
    head, tail = "\n<!-- padding\n", "-->\n"
    room = target - size_now - len(head) - len(tail)
    if room <= 0:
        return ""
    line = FILLER + "\n"
    body = line * (room // len(line))
    body += " " * (room - len(body))
    return head + body + tail


def merge(dest, cases):
    """Copy the overlay files and append the case entries. Return the list of the changed paths."""
    dest, cases = pathlib.Path(dest), pathlib.Path(cases)
    changed = []
    for f in sorted((cases / "overlay").rglob("*")) if (cases / "overlay").is_dir() else []:
        if not f.is_file():
            continue
        rel = f.relative_to(cases / "overlay")
        target = dest / rel
        if target.exists():
            raise SystemExit(f"overlay would replace an existing file: {rel}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, target)
        changed.append(str(rel))
    for f in sorted((cases / "append").rglob("*.json")) if (cases / "append").is_dir() else []:
        rel = f.relative_to(cases / "append")
        target = dest / rel
        data = json.loads(target.read_text(encoding="utf-8"))
        names = {e.get("name") for e in data["evals"]}
        for entry in json.loads(f.read_text(encoding="utf-8"))["evals"]:
            if entry.get("name") in names:
                raise SystemExit(f"case {entry.get('name')} exists already in {rel}")
            data["evals"].append(entry)
            names.add(entry.get("name"))
        target.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        changed.append(str(rel))
    return changed


def make(src, dest, cases=None, pads=()):
    src, dest = pathlib.Path(src).resolve(), pathlib.Path(dest).resolve()
    if dest.exists():
        raise SystemExit(f"{dest} exists: a frozen copy is never made twice")
    for rel in git_files(src):
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / rel, target)
    merged = merge(dest, cases) if cases else []
    for rel, target_size in pads:
        f = dest / rel
        f.write_text(f.read_text(encoding="utf-8") + pad_text(f.stat().st_size, int(target_size)), encoding="utf-8")
    for top in READ_ONLY:
        for f in (dest / top).rglob("*") if (dest / top).is_dir() else []:
            mode = f.stat().st_mode
            f.chmod(mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    files = manifest(dest)
    (dest / "MANIFEST.json").write_text(json.dumps({"source": str(src), "merged": merged, "pads": list(pads),
                                                    "files": files}, indent=1), encoding="utf-8")
    os.chmod(dest / "MANIFEST.json", 0o444)
    return files


def verify(dest):
    """The differences between the copy and its manifest: [(path, problem)]."""
    dest = pathlib.Path(dest)
    want = json.loads((dest / "MANIFEST.json").read_text(encoding="utf-8"))["files"]
    have = manifest(dest)
    out = [(p, "missing") for p in want if p not in have]
    out += [(p, "new file") for p in have if p not in want]
    out += [(p, "changed") for p in want if p in have and have[p] != want[p]]
    return sorted(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--src", required=True, type=pathlib.Path)
    m.add_argument("--dest", required=True, type=pathlib.Path)
    m.add_argument("--cases", type=pathlib.Path)
    m.add_argument("--pad", action="append", default=[], help="<path in repo>=<target bytes>")
    v = sub.add_parser("verify")
    v.add_argument("--dest", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    if args.cmd == "make":
        files = make(args.src, args.dest, args.cases, [tuple(p.split("=", 1)) for p in args.pad])
        print(f"frozen {len(files)} files to {args.dest}")
        return 0
    bad = verify(args.dest)
    for path, problem in bad:
        print(f"MANIFEST {problem}: {path}")
    print("manifest OK" if not bad else f"manifest FAIL: {len(bad)} differences")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
