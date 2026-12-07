#!/usr/bin/env python3
"""Make the run folders of the dev-stack evals and start one headless claude run in each.

    python3 evals/dev-stack/run.py <runs> [--eval <name> ...] [--variant baseline skill | bare plugin]
                                   [--runs-per-variant 3] [--parallel 4] [--budget 10] [--model opus]

Each run gets <runs>/<eval>/<variant>/<n>/repo (made by prepare.make_repo) and writes stream.jsonl,
stderr.log and final.md next to it. The prompt is the common part of runner.md, with the skill line
for the variant 'skill'. A run folder that has a final.md is skipped.
The runs cannot use the Agent and Skill tools: the account skills of the machine (for example a personal
csharp or valkey-caching skill) must not reach either variant. The skill variant reads SKILL.md by path.
The variants bare and plugin (the set installed, installed.py) have the Skill tool. The variant plugin
installs copies of the stack plugins in <runs>/../_plugins, and neither prompt names a skill.
The runs also cannot use Monitor or start background tasks: a task notification after the report starts a
new turn, and its short answer replaced final.md once (E35).
Then score with: python3 evals/dev-stack/score.py <runs>

Needs claude, git, the dotnet CLI, and Docker.
"""
import argparse
import concurrent.futures
import json
import pathlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import harness  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import prepare  # noqa: E402
import cases  # noqa: E402
import installed  # noqa: E402
import skillrun  # noqa: E402

# grade.py used this name. The list itself is in the shared harness.
PARENT_VARS = harness.PARENT_VARS
KEEP_IMAGES = {"postgres", "mcr.microsoft.com/mssql/server", "valkey/valkey", "elasticsearch", "rabbitmq",
               "axllent/mailpit", "testcontainers/ryuk", "mcr.microsoft.com/dotnet/aspnet", "mcr.microsoft.com/dotnet/sdk"}
SUFFIX = ("\n\nDo not call any tool whose name starts with mcp__Agent_Mesh. "
          "Those tools reach a live system that is not part of this task.")


def common_part():
    text = (HERE / "runner.md").read_text(encoding="utf-8")
    m = re.search(r"## Common part\n\n(.*?)\n## Variant: skill", text, re.S)
    return m.group(1).strip()


def stack_paragraph(stack):
    """The first paragraph of the common part for another stack (section '## Stack: <stack>' of runner.md)."""
    text = (HERE / "runner.md").read_text(encoding="utf-8")
    m = re.search(rf"## Stack: {re.escape(stack)}\n\n.*?\n\n(.*?)\n(?:\n|$)", text, re.S)
    return m.group(1).strip() if m else None


def base_skill(ev):
    """Clone the pinned outside skill that both variants get (field 'base_skill' of the case) into .cache."""
    spec = ev["base_skill"]
    folder = HERE / ".cache" / f"{spec['repo'].rstrip('/').split('/')[-1]}-{spec['commit'][:7]}"
    if not folder.is_dir():
        subprocess.run(["git", "clone", "-q", spec["repo"], str(folder)], check=True)
        subprocess.run(["git", "-C", str(folder), "checkout", "-q", spec["commit"]], check=True)
    return folder / spec["path"]


def prompt_for(ev, variant, repo):
    text = common_part()
    other = stack_paragraph(ev["stack"]) if ev.get("stack") else None
    if other:
        text = other + text[text.index("\n\n"):]
    text = text.replace("<repo>", str(repo)).replace("<request>", ev["request"].replace("\n", "\n> "))
    lines = []
    if ev.get("base_skill"):
        official = base_skill(ev)
        lines.append(f"The official skill for this stack is in `{official}`. Read `{official}/SKILL.md` "
                     "and the references that it names when you need them.")
    if variant == "skill":
        skill = skill_folder(ev["skill"])
        lines.append(f"The skill is in `{skill}`. Read `{skill}/SKILL.md` and follow it.")
    if lines:
        text = text.replace("\nNobody can answer", "\n" + "\n".join(lines) + "\n\nNobody can answer", 1)
    if variant in installed.VARIANTS:
        text = installed.prompt(text)
    return text + SUFFIX


def skill_folder(name):
    """The folder of a stack skill. Since the split, a skill is in dev-stack, frontend-stack, or test-stack."""
    for plugin in ("dev-stack", "frontend-stack", "test-stack"):
        folder = ROOT / "plugins" / plugin / "skills" / name
        if (folder / "SKILL.md").is_file() and "This skill has a new name:" not in (folder / "SKILL.md").read_text(encoding="utf-8"):
            return folder
    raise FileNotFoundError(f"no stack skill named {name}")


def final_message(stream):
    """The answer of the run: the longest result text of the stream.

    A run that started a background task gets one more turn after the task notification. That turn ends
    with a second result event, often a short note, and must not replace the report of the main turn.
    """
    final = ""
    for line in stream.read_text(encoding="utf-8", errors="ignore").splitlines():
        if '"type":"result"' in line.replace(" ", ""):
            try:
                text = json.loads(line).get("result") or ""
            except ValueError:
                continue
            if len(text) >= len(final):
                final = text
    return final


def clean(repo):
    """Free disk space after a run: the scorer builds again. The Docker prune runs once after the batch
    (harness.docker_cleanup): a prune during parallel runs can remove a volume that another run needs."""
    for name in ("bin", "obj", "TestResults"):
        for folder in list(repo.rglob(name)):
            if folder.is_dir() and "node_modules" not in folder.parts:
                shutil.rmtree(folder, ignore_errors=True)


def start(run, ev, variant, args):
    """One isolated run through the shared harness (evals/harness.py): no user settings, plugins, MCP
    servers or home CLAUDE.md reach the run, and an infrastructure failure starts the run again."""
    repo = run / "repo"

    def reset():
        shutil.rmtree(repo, ignore_errors=True)
        prepare.make_repo(ev, repo)

    if not repo.exists():
        prepare.make_repo(ev, repo)
    cmd, dirs = command(variant, args)
    meta = harness.run_claude(cmd, repo, run, prompt_for(ev, variant, repo),
                              {"max_minutes": args.max_minutes, "stall_minutes": args.stall_minutes}, plugin_dirs=dirs,
                              model=args.model, reset=reset, log=lambda *a: print(*a, flush=True))
    meta.update(eval=ev["name"], variant=variant)
    if variant in installed.VARIANTS:
        stream = run / "stream.jsonl"
        problems = installed.isolation(harness.parse_stream(stream)["init"], variant, args.plugin_dirs,
                                       installed.personal_skills())
        meta.update(isolation=problems, skills_called=skillrun.skill_calls(stream))
        if problems:
            # meta.json without final.md: the run does not count, the pilot fails, and this runner stops.
            meta["outcome"] = "not_isolated"
            (run / "meta.json").write_text(json.dumps({k: v for k, v in meta.items() if k != "final"}, indent=2),
                                           encoding="utf-8")
            raise SystemExit(f"{run}: the run is not isolated: {'; '.join(problems)}")
    harness.write_run(run, meta)
    clean(repo)
    return f"{run.relative_to(args.runs)} {meta['outcome']} ${meta['cost_usd']:.2f}"


def command(variant, args):
    """The claude command of a variant and the plugin folders that it installs."""
    if variant not in installed.VARIANTS:
        return harness.command(args.model, args.budget, effort=args.effort), ()
    dirs = list(args.plugin_dirs) if variant == "plugin" else []
    return harness.command(args.model, args.budget, effort=args.effort, disallowed=installed.BLOCKED,
                           allow_tools=("Skill",), plugin_dirs=dirs), dirs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=pathlib.Path)
    parser.add_argument("--eval", nargs="*")
    parser.add_argument("--variant", nargs="*", default=["baseline", "skill"])
    parser.add_argument("--runs-per-variant", type=int, default=3)
    parser.add_argument("--parallel", type=int, default=4)
    parser.add_argument("--budget", type=float, default=10)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"],
                        help="reasoning effort of the runs (default: the model default, which meta.json cannot show)")
    parser.add_argument("--max-minutes", type=float, default=25, help="stop a run after this wall time")
    parser.add_argument("--stall-minutes", type=float, default=6, help="stop a run without output for this time")
    args = parser.parse_args(argv)
    args.runs = harness.check_run_dir(args.runs)
    args.plugin_dirs = installed.copy_plugins(args.runs.parent / "_plugins") if "plugin" in args.variant else []
    evals = cases.load_list()
    jobs = []
    for ev in evals:
        if args.eval and ev["name"] not in args.eval:
            continue
        for variant in args.variant:
            for n in range(1, args.runs_per_variant + 1):
                run = args.runs / ev["name"] / variant / str(n)
                if (run / "final.md").exists():
                    continue
                run.mkdir(parents=True, exist_ok=True)
                jobs.append((run, ev, variant))
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(lambda j: start(*j, args), jobs):
            print(line, flush=True)
    harness.docker_cleanup(KEEP_IMAGES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
