#!/usr/bin/env python3
"""Score the 'check' assertions of evals.json for each run.

Layout of a runs folder:
    <runs>/<eval name>/<variant>/<run number>/<output>

The output is a file, a glob pattern, or a folder (a path that ends with "/"). For a folder, the text checks
read each .md and .mdx file in it: doccheck runs on each file, and the errors add up. A case without an output
can have checks that read the run folder only (no_change, file_contains, file_exists, tool_ran). A run folder
without the output of its case fails each check.

The checks that read the run folder:
    exists, absent         each glob of the list matches (exists) or matches nothing (absent)
    file_exists            each glob of the list (or one glob) matches a file
    file_contains          {"file": glob, "pattern": regex, "each": true}: the first file, or with "each" every
                           file, matches the pattern
    no_change              {"dir": path, "from": [source folders], "allow": [globs]}: the files of dir are the
                           same as the sources, copied in order, except the paths that match an allow glob
    tool_ran               a regex that a line of tools.md (the tool calls of the agent) matches
    pagecheck_errors_max   {"profile", "meta", "content", "max", "run": "page" or "plan"}: pagecheck.py of
                           plugins/dev-docs/shared on the run folder gives max errors or fewer
    pins_exact             {"file": glob of package.json, "versions": versions.json}: each dependency has an
                           exact version, and the version of versions.json when the package is in it

Usage:
    python3 evals/dev-docs/score.py <runs> --input gron=<path> --input haal-centraal-brp=<path>

Prints one line for each run and a summary for each eval and variant. Writes
<runs>/scores.json. The 'judge' assertions need a grader agent (see evals.json).
"""
import argparse
import fnmatch
import hashlib
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "shared"))
import doccheck  # noqa: E402

KEEP = {"KEEP-CODE", "KEEP-LINK"}
PAGECHECK = HERE.parents[1] / "plugins" / "dev-docs" / "shared" / "pagecheck.py"
TEXT_CHECKS = {"errors_max", "keep_errors_max", "anchors_max", "lang", "not_contains", "contains", "go_flags_exist"}
SKIP_PARTS = {"__pycache__", ".git", "node_modules"}
EXACT = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?")


def resolve(value, inputs):
    for key, path in inputs.items():
        value = value.replace(f"<{key}>", path)
    return value


def is_folder(output):
    return bool(output) and output.endswith("/")


def pages(folder):
    return sorted(p for p in folder.rglob("*") if p.suffix in (".md", ".mdx") and p.is_file()
                  and not SKIP_PARTS & set(p.parts))


def read_output(out_path, source=None):
    """(text, findings, metrics) of one output file, or of each page in an output folder."""
    files = pages(out_path) if out_path.is_dir() else [out_path]
    texts, findings, langs, longest = [], [], [], 0
    for f in files:
        text = f.read_text(encoding="utf-8")
        found, metrics = doccheck.check(text, str(f), "auto", "standard")
        if source and not out_path.is_dir():
            found += doccheck.compare(pathlib.Path(source).read_text(encoding="utf-8"), text, str(f))
        texts.append(text)
        findings += found
        langs.append(metrics["language"])
        longest = max(longest, metrics.get("max_words_per_sentence") or 0)
    return "\n".join(texts), findings, {"language": langs[0] if langs else None, "max_words_per_sentence": longest,
                                       "files": len(files)}


def tree(folder):
    """{relative path: SHA-256} of each file under folder."""
    if not folder.is_dir():
        return {}
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file() and not SKIP_PARTS & set(p.relative_to(folder).parts)}


def no_change(value, run_dir, inputs):
    want = {}
    for src in value["from"]:
        want.update(tree(pathlib.Path(resolve(src, inputs))))
    have = tree(run_dir / value["dir"])
    allow = value.get("allow") or []
    changed = sorted(p for p in set(want) | set(have) if want.get(p) != have.get(p)
                     and not any(fnmatch.fnmatch(p, a) for a in allow))
    return not changed, changed[:10]


def pagecheck_errors(value, run_dir):
    cmd = [sys.executable, str(PAGECHECK), "--profile", value["profile"], "--meta", str(run_dir / value["meta"]),
           "--content", str(run_dir / value["content"]), "--format", "json"]
    if value.get("run") == "plan":
        cmd.append("--plan")
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=run_dir)
    if out.returncode == 2:
        return False, f"exit 2: {out.stderr.strip()[:200]}"
    try:
        errors = sum(f["severity"] == "error" for f in json.loads(out.stdout or "[]"))
    except ValueError:
        return False, f"no JSON (exit {out.returncode})"
    return errors <= value.get("max", 0), errors


def pins_exact(value, run_dir, inputs):
    value = {"file": value} if isinstance(value, str) else value
    files = sorted(run_dir.glob(value["file"]))
    if not files:
        return False, value["file"]
    pinned = {}
    if value.get("versions"):
        data = json.loads(pathlib.Path(resolve(value["versions"], inputs)).read_text(encoding="utf-8"))
        pinned = {name: spec["version"] for name, spec in data.get("packages", {}).items()}
    bad = []
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for group in ("dependencies", "devDependencies"):
            for name, version in (data.get(group) or {}).items():
                if not EXACT.fullmatch(str(version)) or pinned.get(name, version) != version:
                    bad.append(f"{name}@{version}")
    return not bad, bad


def score_run(ev, out_path, inputs, run_dir=None):
    """Score the check assertions of ev. out_path is the output file or folder, or None for a case without one."""
    run_dir = run_dir or out_path.parent
    if out_path is not None:
        source = resolve(ev["source"], inputs) if ev.get("source") else None
        text, findings, metrics = read_output(out_path, source)
    else:
        text, findings, metrics = None, [], {}
    errors = sum(f.severity == "error" and f.rule not in KEEP for f in findings)
    keep = sum(f.rule in KEEP for f in findings)
    anchors = sum(f.rule == "KEEP-ANCHOR" for f in findings)
    results = []
    for a in ev["assertions"]:
        if "check" not in a:
            continue
        kind, value = a["check"], a["value"]
        if kind in TEXT_CHECKS and text is None:
            ok, got = False, "no output"
        elif kind == "errors_max":
            ok, got = errors <= value, errors
        elif kind == "keep_errors_max":
            ok, got = keep <= value, keep
        elif kind == "anchors_max":
            ok, got = anchors <= value, anchors
        elif kind == "lang":
            ok, got = metrics["language"] == value, metrics["language"]
        elif kind == "not_contains":
            hits = re.findall(value, text)
            ok, got = not hits, len(hits)
        elif kind in ("exists", "absent"):
            found = [f for f in value if any(run_dir.glob(f))]
            wrong = [f for f in value if f not in found] if kind == "exists" else found
            ok, got = not wrong, wrong
        elif kind == "file_exists":
            missing = [f for f in ([value] if isinstance(value, str) else value)
                       if not any(p.is_file() for p in run_dir.glob(f))]
            ok, got = not missing, missing
        elif kind == "contains":
            hits = re.findall(value, text, re.MULTILINE | re.IGNORECASE)
            ok, got = bool(hits), len(hits)
        elif kind == "file_contains":
            files = [p for p in sorted(run_dir.glob(value["file"])) if p.is_file()]
            flags = re.MULTILINE | re.IGNORECASE
            hit = [re.search(value["pattern"], p.read_text(encoding="utf-8"), flags) is not None for p in files]
            if value.get("each"):
                ok = bool(files) and all(hit)
                got = [p.relative_to(run_dir).as_posix() for p, h in zip(files, hit) if not h][:10] or ok
            else:
                ok = bool(files) and hit[0]
            if not files:
                got = value["file"]
            elif not value.get("each"):
                got = ok
        elif kind == "no_change":
            ok, got = no_change(value, run_dir, inputs)
        elif kind == "tool_ran":
            tools = run_dir / "tools.md"
            lines = tools.read_text(encoding="utf-8").splitlines() if tools.is_file() else []
            ok = any(re.search(value, line) for line in lines)
            got = ok
        elif kind == "pagecheck_errors_max":
            ok, got = pagecheck_errors(value, run_dir)
        elif kind == "pins_exact":
            ok, got = pins_exact(value, run_dir, inputs)
        elif kind == "go_flags_exist":
            code = pathlib.Path(resolve(value, inputs)).read_text(encoding="utf-8")
            names = set(re.findall(r'flag\.\w+Var\(&\w+, "([\w-]+)"', code)) | {"h", "help"}
            real = {("--" if len(n) > 1 else "-") + n for n in names}
            used = {u for u in re.findall(r"`(?:gron\s+)?(--?[a-z][a-z-]*)`", text)}
            fake = sorted(used - real)
            ok, got = not fake, fake
        else:
            raise SystemExit(f"unknown check: {kind}")
        results.append({"check": kind, "value": value, "passed": ok, "got": got})
    return {"metrics": metrics, "checks": results}


def find_output(ev, run_dir):
    """The output path of a run, None for a case without an output, or False when the output is missing."""
    output = ev.get("output")
    if not output:
        return None
    if is_folder(output):
        folder = run_dir / output
        return folder if folder.is_dir() and pages(folder) else False
    outs = sorted(run_dir.glob(output))
    return outs[0] if outs else False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runs")
    parser.add_argument("--input", action="append", default=[], help="name=path, for <name> in evals.json")
    args = parser.parse_args()
    inputs = dict(i.split("=", 1) for i in args.input)
    inputs.setdefault("fixtures", str(HERE / "fixtures"))
    evals = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))["evals"]
    runs = pathlib.Path(args.runs)
    report = {}
    for ev in evals:
        if not any("check" in a for a in ev["assertions"]):
            continue
        for run_dir in sorted(p for p in runs.glob(f"{ev['name']}/*/*") if p.is_dir()):
            variant, run = run_dir.parent.name, run_dir.name
            out = find_output(ev, run_dir)
            if out is False:
                print(f"{ev['name']:32} {variant:10} run {run}: NO OUTPUT {ev['output']}")
                n = sum("check" in a for a in ev["assertions"])
                r = {"metrics": {}, "checks": [{"check": "output", "passed": False, "got": None}] * n}
                report.setdefault(ev["name"], {}).setdefault(variant, {})[run] = r
                continue
            r = score_run(ev, out, inputs, run_dir)
            report.setdefault(ev["name"], {}).setdefault(variant, {})[run] = r
            passed = sum(c["passed"] for c in r["checks"])
            print(f"{ev['name']:32} {variant:10} run {run}: {passed}/{len(r['checks'])} checks"
                  f" | max {r['metrics'].get('max_words_per_sentence', '-')} words"
                  + "".join(f" | FAIL {c['check']}={c['got']}" for c in r["checks"] if not c["passed"]))
    print()
    for name, variants in report.items():
        for variant, runs_ in variants.items():
            total = sum(len(r["checks"]) for r in runs_.values())
            passed = sum(c["passed"] for r in runs_.values() for c in r["checks"])
            print(f"{name:32} {variant:10} {passed}/{total} checks over {len(runs_)} runs")
    (runs / "scores.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
