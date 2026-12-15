#!/usr/bin/env python3
"""Run the run: steps of the GitHub Actions pull request workflows locally, before a push.

    python3 cirun.py [repo folder] [--workflow ci.yml] [--skip TEXT] [--list]

The script reads each workflow in .github/workflows/ that runs on pull_request. It runs each run: step
with bash in the repository root (or in its working-directory), job by job, in file order.
- A job with a matrix runs one time, with the first value of each matrix key in ${{ matrix.<key> }}.
- A step or a job whose "if:" runs only on another event (for example push) is skipped.
- A step with another ${{ }} expression is skipped, because only GitHub can fill it in.
- A line that installs a tool (npm, pip, apt) is removed, because the tool must already be on this
  computer. A missing tool shows as a failed step.
- --skip TEXT skips each step whose "<workflow> / <job> / <step>" label has TEXT in it (repeatable). Use it
  for a step that needs a tool that this computer does not have.

At the end, the script checks that no file of the repository changed during the run. A test that reads
the files while someone edits them can see half an edit and fail once. Then the script fails the run and asks
for a new run.

Exit 0 when all steps pass, else 1. The output has one line per step:
    PASS <workflow> / <job> / <step>
    FAIL <workflow> / <job> / <step>   followed by the last lines of its output
    SKIP <workflow> / <job> / <step>   with the reason
The script uses only the Python standard library, so it reads only the usual workflow form of YAML.
"""
import argparse
import hashlib
import os
import pathlib
import re
import subprocess
import sys

# A line that installs a tool. The tool must be on this computer already.
INSTALL_LINE = re.compile(r"^\s*(sudo\s+)?(npm|pnpm|yarn|pip3?|python3? -m pip|apt(-get)?|brew)\b.*\binstall\b")
# Lines of output to show for a failed step.
TAIL_LINES = 25
# A mapping key and its value: "name: value", also with a quoted key.
KEY = re.compile(r"""^("[^"]*"|'[^']*'|[^\s#'"\-][^:]*?|-[^\s][^:]*?)\s*:(?:\s+(.*))?$""")
# The header of a block scalar: | or > with an optional chomping sign and indent digit.
BLOCK = re.compile(r"^[|>][+-]?\d?[+-]?$")
# A matrix value in a step: ${{ matrix.python }}.
MATRIX_EXPR = re.compile(r"\$\{\{\s*matrix\.([\w-]+)\s*\}\}")
# An event test in an "if:" condition.
EVENT_IS = re.compile(r"github\.event_name\s*==\s*['\"](\w+)['\"]")
EVENT_NOT = re.compile(r"github\.event_name\s*!=\s*['\"]pull_request['\"]")
# Shells that the script can run.
BASH_SHELLS = (None, "bash", "sh")


def scalar(value: str):
    """A plain, quoted, or flow-list scalar, without its comment."""
    value = value.strip()
    if value[:1] in "\"'":
        end = value.find(value[0], 1)
        return value[1:end] if end > 0 else value[1:]
    value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
    if value.startswith("[") and value.endswith("]"):
        return [scalar(v) for v in value[1:-1].split(",") if v.strip()]
    return value


class Yaml:
    """A small parser for the YAML subset of workflows: mappings, sequences, scalars, and block scalars."""

    def __init__(self, text):
        self.lines = text.splitlines()
        self.i = 0

    def skip(self):
        while self.i < len(self.lines) and (not self.lines[self.i].strip()
                                            or self.lines[self.i].lstrip().startswith("#")):
            self.i += 1

    def indent(self):
        line = self.lines[self.i]
        return len(line) - len(line.lstrip())

    def at(self, ind):
        self.skip()
        return self.i < len(self.lines) and self.indent() == ind

    def is_item(self):
        return self.lines[self.i].lstrip()[:2] in ("- ", "-")

    def node(self, ind):
        self.skip()
        if self.i >= len(self.lines) or self.indent() < ind:
            return None
        cur = self.indent()
        return self.seq(cur) if self.is_item() else self.map(cur)

    def seq(self, ind):
        out = []
        while self.at(ind) and self.is_item():
            rest = self.lines[self.i].lstrip()[1:]
            if not rest.strip():
                self.i += 1
                out.append(self.node(ind + 1))
                continue
            sub = ind + 1 + len(rest) - len(rest.lstrip())
            if KEY.match(rest.strip()):
                self.lines[self.i] = " " * sub + rest.strip()  # read "- key: v" as a mapping at its own indent
                out.append(self.map(sub))
            else:
                out.append(scalar(rest))
                self.i += 1
        return out

    def map(self, ind):
        out = {}
        while self.at(ind) and not self.is_item():
            m = KEY.match(self.lines[self.i].strip())
            if not m:
                raise ValueError(f"line {self.i + 1}: cannot read {self.lines[self.i].strip()!r}")
            key, value = m.group(1).strip("\"'"), (m.group(2) or "").strip()
            self.i += 1
            head = re.split(r"\s+#", value, maxsplit=1)[0].strip()
            if BLOCK.match(head):
                out[key] = self.block(ind, head)
            elif value and not value.startswith("#"):
                out[key] = scalar(value)
            elif self.at(ind) and self.is_item():
                out[key] = self.seq(ind)  # a sequence at the indent of its key
            else:
                out[key] = self.node(ind + 1)
        return out

    def block(self, ind, head):
        raw = []
        while self.i < len(self.lines) and (not self.lines[self.i].strip()
                                            or len(self.lines[self.i]) - len(self.lines[self.i].lstrip()) > ind):
            raw.append(self.lines[self.i])
            self.i += 1
        strip = min((len(b) - len(b.lstrip()) for b in raw if b.strip()), default=0)
        lines = [b[strip:] for b in raw]
        while lines and not lines[-1].strip():
            lines.pop()
        if head.startswith("|"):
            return "\n".join(lines)
        text, para = [], []
        for line in lines:  # folded: the lines of a paragraph join with a space
            if line.strip() and not line.startswith(" "):
                para.append(line)
                continue
            if para:
                text.append(" ".join(para))
            para = []
            text.append(line)
        if para:
            text.append(" ".join(para))
        return "\n".join(text)


def load(text):
    return Yaml(text).node(0) or {}


def runs_on_pull_request(workflow) -> bool:
    on = workflow.get("on", workflow.get("true"))
    if isinstance(on, str):
        return on.startswith("pull_request")
    return any(str(e).startswith("pull_request") for e in (on or []))


def skip_reason(condition):
    """Why an "if:" condition does not run on a pull request, or None."""
    if not isinstance(condition, str):
        return None
    events = EVENT_IS.findall(condition)
    if EVENT_NOT.search(condition) or (events and "pull_request" not in events and "||" not in condition):
        return f"runs only when {condition.strip()}"
    return None


def first_matrix(job):
    matrix = (job.get("strategy") or {}).get("matrix") or {}
    if not isinstance(matrix, dict):
        return {}
    return {k: (v[0] if isinstance(v, list) and v else v) for k, v in matrix.items()
            if k not in ("include", "exclude") and isinstance(v, (list, str))}


def steps_of(workflow):
    """Yield (job, step name, script, skip reason or None, env, working directory) for each run step."""
    env_top = workflow.get("env") or {}
    for job_id, job in (workflow.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        job_skip = skip_reason(job.get("if"))
        matrix = first_matrix(job)

        def fill(text):
            return MATRIX_EXPR.sub(lambda m: str(matrix.get(m.group(1), m.group(0))), str(text))

        env_job = {**env_top, **(job.get("env") or {})}
        for step in job.get("steps") or []:
            if not isinstance(step, dict) or "run" not in step:
                continue
            script = fill(step["run"])
            name = step.get("name") or script.splitlines()[0][:60]
            env = {k: fill(v) for k, v in {**env_job, **(step.get("env") or {})}.items()}
            reason = job_skip or skip_reason(step.get("if"))
            if not reason and step.get("shell") not in BASH_SHELLS:
                reason = f"runs in the shell {step.get('shell')}"
            if not reason and ("${{" in script or any("${{" in v for v in env.values())):
                reason = "uses a GitHub expression"
            yield job_id, name, script, reason, env, step.get("working-directory")


def tree_state(root):
    """A fingerprint of the changes to tracked files and of the untracked files (name, size, time)."""
    diff = subprocess.run(["git", "diff", "HEAD", "--binary"], cwd=root, capture_output=True).stdout
    others = subprocess.run(["git", "ls-files", "-z", "--others", "--exclude-standard"], cwd=root,
                            capture_output=True).stdout
    digest = hashlib.sha256(diff + others)
    for name in filter(None, others.split(b"\0")):
        path = root / os.fsdecode(name)
        if path.is_file():
            stat = path.stat()
            digest.update(f"{stat.st_size}:{stat.st_mtime_ns}".encode())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--workflow", action="append", help="only this workflow file (repeatable)")
    parser.add_argument("--list", action="store_true", help="show the steps, run nothing")
    parser.add_argument("--skip", action="append", default=[], help="skip each step whose label has this text (repeatable)")
    args = parser.parse_args()
    root = pathlib.Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=args.repo,
                                       capture_output=True, text=True).stdout.strip() or args.repo)
    folder = root / ".github" / "workflows"
    files = sorted(folder.glob("*.y*ml")) if folder.is_dir() else []
    if args.workflow:
        files = [f for f in files if f.name in args.workflow]
    if not files:
        print("No workflow found in .github/workflows/. Nothing to run.")
        return 0
    failed = ran = 0
    before = None if args.list else tree_state(root)
    for wf in files:
        try:
            workflow = load(wf.read_text(encoding="utf-8"))
        except ValueError as err:
            print(f"FAIL {wf.name}: the script cannot read the workflow ({err}). Run its steps by hand.")
            failed += 1
            continue
        if not runs_on_pull_request(workflow):
            print(f"SKIP {wf.name}: does not run on pull_request")
            continue
        for job, name, script, reason, env, workdir in steps_of(workflow):
            label = f"{wf.name} / {job} / {name}"
            reason = reason or next((f"--skip {t}" for t in args.skip if t in label), None)
            if reason:
                print(f"SKIP {label}: {reason}")
                continue
            kept = [ln for ln in script.splitlines() if not INSTALL_LINE.match(ln)]
            if not any(ln.strip() for ln in kept):
                print(f"SKIP {label}: only installs a tool")
                continue
            if args.list:
                print(f"STEP {label}\n  " + "\n  ".join(kept))
                continue
            ran += 1
            out = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", "\n".join(kept)], cwd=root / (workdir or "."),
                                 env={**os.environ, **env}, capture_output=True, text=True)
            if out.returncode == 0:
                print(f"PASS {label}")
            else:
                failed += 1
                print(f"FAIL {label}")
                tail = (out.stdout + out.stderr).strip().splitlines()[-TAIL_LINES:]
                print("  " + "\n  ".join(tail))
    if not args.list:
        print(f"{ran} step(s) run, {failed} failed")
        if tree_state(root) != before:
            failed += 1
            print("FAIL the files of the repository changed during the run, so a step can have read half an edit. "
                  "Run cirun.py again when nobody edits the files.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
