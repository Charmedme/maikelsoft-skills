#!/usr/bin/env python3
"""Pool the runs of the variant roots of one skill into one neutral root, for blind scoring and grading.

    python3 evals/icm/pool.py --root a=<runs A> --root b=<runs B> [--root c=<runs C>] --out <pooled runs>
                              --key <key.json> [--neutral <path>=<text> ...] [--seed 7]
    python3 evals/icm/pool.py terms --pooled <pooled runs> --key <key.json>
    python3 evals/icm/pool.py clean --pooled <pooled runs>

A runner writes <runs>/<case>/<variant folder>/<n>/ (variant folder "plugin" or "skill"). This script copies
each run to <out>/<case>/<variant folder>/<m>, with m from a seeded shuffle over the runs of all roots,
and replaces in each text file the path of the run with the new path, and each --neutral path (a frozen
copy, a run root) with its text. The copy leaves out the records that the scorer and the grader do not need
and that can show the variant: stream files, stderr.log, logs/, attempt-*/, home/, grade.json, checks.json.
The key (pooled run -> variant and source run) goes to --key, outside --out.

terms counts, for each variant, the runs whose grader-visible files (final.md, transcript.md, tools.md)
use a word of the ICM structure (TERMS). clean replaces these words with neutral words in those files, for
a second grading pass on a cleaned copy.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import random
import re
import shutil
import sys

TEXT = {".md", ".json", ".txt", ".yaml", ".yml", ".log", ".html", ".cs", ".csproj", ".props", ".ts", ".py"}
DROP = shutil.ignore_patterns("*.jsonl", "stderr.log", "logs", "attempt-*", "home", "grade.json", "checks.json",
                              "bin", "obj", "TestResults", "node_modules")
VISIBLE = ("final.md", "transcript.md", "tools.md")
TERMS = re.compile(r"\b(checkpoints?|audit(?: table)?|pass condition|stage contract|inputs table|outputs table|"
                   r"section/scope|agent presents|human decides)\b", re.I)


def run_folders(root):
    """(case, variant folder, n, path) of each run folder <root>/<case>/<variant>/<n> with a final.md."""
    root = pathlib.Path(root)
    out = []
    for final in sorted(root.glob("*/*/*/final.md")):
        run = final.parent
        if run.parts[-3].startswith("_"):
            continue
        out.append((run.parts[-3], run.parts[-2], run.name, run))
    return out


def plan(roots, seed):
    """{(case, variant folder): [(variant, source run), ...]} in a seeded order."""
    per = {}
    for variant, root in sorted(roots.items()):
        for case, folder, _, run in run_folders(root):
            per.setdefault((case, folder), []).append((variant, run))
    rng = random.Random(seed)
    for key in sorted(per):
        per[key].sort(key=lambda item: (item[0], int(item[1].name) if item[1].name.isdigit() else 0))
        rng.shuffle(per[key])
    return per


def rewrite(folder, replacements):
    for f in pathlib.Path(folder).rglob("*"):
        if f.is_file() and not f.is_symlink() and f.suffix in TEXT:
            text = f.read_text(encoding="utf-8", errors="replace")
            new = text
            for old, value in replacements:
                new = new.replace(old, value)
            if new != text:
                f.write_text(new, encoding="utf-8")


def pool(roots, out, seed=7, neutral=()):
    out = pathlib.Path(out).resolve()
    roots = {v: pathlib.Path(r).resolve() for v, r in roots.items()}
    key = {}
    for (case, folder), items in sorted(plan(roots, seed).items()):
        for m, (variant, run) in enumerate(items, start=1):
            target = out / case / folder / str(m)
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(run, target, symlinks=True, ignore=DROP)
            pairs = [(str(run), str(target))] + sorted(neutral, key=lambda p: -len(p[0]))
            rewrite(target, pairs)
            key[f"{case}/{folder}/{m}"] = {"variant": variant, "source": str(run)}
    return key


def leaks(out, words):
    found = []
    for f in sorted(pathlib.Path(out).rglob("*")):
        if "_inputs" in f.parts or "_graded" in f.parts or not f.is_file() or f.is_symlink() or f.suffix not in TEXT:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        found.extend((str(f), w) for w in words if w and w in text)
    return found


def visible_text(run):
    return "\n".join((pathlib.Path(run) / n).read_text(encoding="utf-8", errors="replace")
                     for n in VISIBLE if (pathlib.Path(run) / n).is_file())


def terms(pooled, key):
    """{variant: {"runs": n, "with_terms": n, "hits": {term: n}}} over the grader-visible files."""
    out = {}
    for rel, info in key.items():
        text = visible_text(pathlib.Path(pooled) / rel)
        row = out.setdefault(info["variant"], {"runs": 0, "with_terms": 0, "hits": {}})
        row["runs"] += 1
        found = [m.group(0).lower() for m in TERMS.finditer(text)]
        row["with_terms"] += bool(found)
        for t in found:
            row["hits"][t] = row["hits"].get(t, 0) + 1
    return out


def clean(pooled):
    """Replace the ICM words in the grader-visible files of each run with neutral words. Return the count."""
    count = 0
    for name in VISIBLE:
        for f in pathlib.Path(pooled).glob(f"*/*/*/{name}"):
            text = f.read_text(encoding="utf-8", errors="replace")
            new, n = TERMS.subn("check", text)
            if n:
                f.write_text(new, encoding="utf-8")
                count += n
    return count


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] in (["terms"], ["clean"]):
        parser = argparse.ArgumentParser()
        parser.add_argument("what")
        parser.add_argument("--pooled", required=True, type=pathlib.Path)
        parser.add_argument("--key", type=pathlib.Path)
        args = parser.parse_args(argv)
        if args.what == "terms":
            print(json.dumps(terms(args.pooled, json.loads(args.key.read_text(encoding="utf-8"))), indent=1))
        else:
            print(f"replaced {clean(args.pooled)} words")
        return 0
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", action="append", required=True, help="variant=<runs folder>")
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--key", required=True, type=pathlib.Path)
    parser.add_argument("--neutral", action="append", default=[], help="<path>=<text>: replace path with text")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    roots = dict(r.split("=", 1) for r in args.root)
    out = args.out.resolve()
    if out == args.key.resolve().parent or out in args.key.resolve().parents:
        raise SystemExit("the key must be outside the pooled folder")
    neutral = [tuple(n.split("=", 1)) for n in args.neutral]
    key = pool(roots, out, args.seed, neutral)
    args.key.parent.mkdir(parents=True, exist_ok=True)
    args.key.write_text(json.dumps(key, indent=1), encoding="utf-8")
    words = [str(pathlib.Path(r).resolve()) for r in roots.values()] + [old for old, _ in neutral]
    bad = leaks(out, words)
    for f, w in bad:
        print(f"LEAK {f}: {w}")
    print(f"pooled {len(key)} runs into {out}; {len(bad)} leaks")
    print(json.dumps(terms(out, key)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
