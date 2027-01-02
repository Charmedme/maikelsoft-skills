#!/usr/bin/env python3
"""Start exactly one eval run with the runner of a frozen copy (evals/icm/freeze.py).

    python3 evals/icm/launch.py --kind dev-docs|dev-stack|product-flow --root <frozen copy> --runs <runs>
                                --eval <case> --n <run number> [--model claude-sonnet-5-5] [--effort medium]
                                [--budget 2]

The runners of the repository start all missing runs of a case in order. The ICM test needs one run at a
time, in a seeded random order over cases and variants (evals/icm/capped.py). This script imports the runner
of the frozen copy (so ROOT, the plugins, the cases, and the harness are those of the copy) and calls its
start function for one run folder:

    dev-docs      <runs>/<case>/plugin/<n>   (variant "plugin": the Skill tool selects the skill)
    dev-stack     <runs>/<case>/skill/<n>    (variant "skill": the prompt names SKILL.md by path)
    product-flow  <runs>/<case>/skill/<n>    (variant "skill", human replies of humans/<file>.md)

A run folder with a final.md is skipped. Standard library only. Python 3.12 or later.
"""
import argparse
import importlib.util
import pathlib
import sys

VARIANT = {"dev-docs": "plugin", "dev-stack": "skill", "product-flow": "skill"}
RUNNER = {"dev-docs": "evals/dev-docs/run.py", "dev-stack": "evals/dev-stack/run.py",
          "product-flow": "evals/product-flow/v2/run.py"}


def load_runner(root, kind):
    path = pathlib.Path(root) / RUNNER[kind]
    sys.path.insert(0, str(path.parent))
    sys.path.insert(0, str(pathlib.Path(root) / "evals"))
    spec = importlib.util.spec_from_file_location(f"icm_runner_{kind.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_folder(runs, kind, case, n):
    return pathlib.Path(runs) / case / VARIANT[kind] / str(n)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kind", required=True, choices=sorted(VARIANT))
    parser.add_argument("--root", required=True, type=pathlib.Path)
    parser.add_argument("--runs", required=True, type=pathlib.Path)
    parser.add_argument("--eval", required=True)
    parser.add_argument("--n", required=True, type=int)
    parser.add_argument("--model", default="claude-sonnet-5-5")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--budget", type=float, default=2.0)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    run = run_folder(args.runs, args.kind, args.eval, args.n)
    if (run / "final.md").exists():
        print(f"{run} done already")
        return 0
    mod = load_runner(root, args.kind)
    if args.kind == "dev-docs":
        a = mod.skillrun.check_args(argparse.Namespace(
            runs=args.runs, model=args.model, effort=args.effort, budget=args.budget, max_minutes=30.0,
            stall_minutes=8.0, variant=["plugin"], runs_per_variant=args.n, parallel=1))
        ev = next(e for e in mod.SET["evals"] if e["name"] == args.eval)
        mod.PRISTINE.update(mod.clone_inputs(a.runs, set(mod.names_in(ev))))
        print(mod.start((a.runs / ev["name"] / "plugin" / str(args.n), ev, "plugin"), a, mod.PRISTINE), flush=True)
    elif args.kind == "dev-stack":
        runs = mod.harness.check_run_dir(args.runs)
        ev = mod.cases.load()[args.eval]
        a = argparse.Namespace(runs=runs, model=args.model, effort=args.effort, budget=args.budget, max_minutes=25.0,
                               stall_minutes=6.0, plugin_dirs=[], variant=["skill"])
        folder = runs / ev["name"] / "skill" / str(args.n)
        folder.mkdir(parents=True, exist_ok=True)
        print(mod.start(folder, ev, "skill", a), flush=True)
    else:
        runs = mod.harness.check_run_dir(args.runs)
        import json
        ev = next(e for e in json.loads((mod.HERE / "evals.json").read_text(encoding="utf-8"))["evals"]
                  if e["name"] == args.eval)
        a = argparse.Namespace(runs=runs, model=args.model, effort=args.effort, budget=args.budget, max_turns=4,
                               timeout=900)
        print(mod.start(runs / ev["name"] / "skill" / str(args.n), ev, "skill", a), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
