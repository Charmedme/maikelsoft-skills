"""Cost and safety parts of evals/measure.py: profiles, the cost plan, the budget limit, verify, and the pilot.

A profile of the manifest (key "profiles") says which models and efforts run, how many runs each one gets,
and whether the variant without the plugin runs again or comes from an earlier measure run. measure.py run
needs a profile, a root of its own (--root), a budget in USD (--budget), and a passed pilot of the same tree.

    verify   the checks without AI: the unit tests, the sync check, the manifest check, plugin validate, and
             the dev-stack self test. Writes <root>/.verify.json.
    pilot    one run of the first case of each set on the first combination of the profile, then its score
             and grade. Needs a passed verify of the same tree. Writes <root>/.pilot.json.
    plan     the runs to start and their cost, from the recorded cost of each set (cost_basis_root).
    budget   BudgetGuard stops new commands at 90 % of the budget and stops the measure run at 100 %.

Each function gets the measure module as ms, because measure.py runs as __main__ and imports this module.
Standard library only. Python 3.12 or later.
"""
import collections
import copy
import hashlib
import json
import os
import pathlib
import re
import statistics
import subprocess
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Folders below a run folder that never hold the meta.json of a run: the cost scan skips them.
PRUNE = {"repo", "node_modules", ".git", "bin", "obj", "_inputs", "_plugins", "fixture", "work"}
TREE_PATHS = ["evals", "plugins", "shared", "scripts"]


def load_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# Profiles ---------------------------------------------------------------------------------------------

def apply_profile(m, name, root):
    """A copy of the manifest for one profile and one root. The plan entries of the profile replace the
    models, efforts, and runs of the manifest. The top level stays the description of the cost basis."""
    profiles = {k: v for k, v in (m.get("profiles") or {}).items() if isinstance(v, dict)}
    if name not in profiles:
        raise SystemExit(f"no profile {name} in the manifest (known: {', '.join(profiles) or 'none'})")
    if not root:
        raise SystemExit("give --root: a profile run gets a folder of its own, for example "
                         "/var/tmp/maikelsoft-evals/2026-12-06-release")
    p = profiles[name]
    out = copy.deepcopy(m)
    out.update(root=str(root), profile=name, plan=p["plan"], reuse_without=bool(p.get("reuse_without")),
               only_without=bool(p.get("only_without")), sample=bool(p.get("sample")))
    out["report_dir"] = f"docs/work/measure/{pathlib.Path(root).name}"
    return out


# Tree identity, verify, and pilot stamps ---------------------------------------------------------------

def tree_id():
    """The commit and the uncommitted changes of the folders that a run uses. A pilot or verify of another
    tree does not count."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout
    h = hashlib.sha256()
    for part in (git("rev-parse", "HEAD"), git("status", "--porcelain", "--", *TREE_PATHS),
                 git("diff", "HEAD", "--", *TREE_PATHS)):
        h.update(part.encode())
    return h.hexdigest()[:16]


# A container on the default bridge network: the integration tests of the fixtures (Testcontainers) need it.
# On 2026-11-27 a kernel update without the modules of the running kernel broke it, and most runs that needed
# Docker could not run their tests. The runs went on and their records looked normal.
DOCKER_CHECK = ["docker", "run", "--rm", "alpine:3", "true"]


def docker_ok():
    try:
        return subprocess.run(DOCKER_CHECK, capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# The PDF cases of dev-stack (puppeteersharp) need the Chrome of the case. Without it, the probes fail for the
# correct solution too, and the score of a run is too low (docs/work/dev-stack/hard-cases/results.md).
# The version is Chrome.DefaultBuildId of PuppeteerSharp 25.14.0, the version of the fixtures. Do not move it to
# the build of a newer PuppeteerSharp (26.1.0: 159.0.8154.59) unless the fixtures move too.
CHROME_VERSION = "155.0.8059.79"
CHROME = (pathlib.Path.home() / ".cache" / "maikelsoft-evals" / "chrome-headless-shell" / CHROME_VERSION
          / "chrome-headless-shell-linux64" / "chrome-headless-shell")
CHROME_URL = (f"https://storage.googleapis.com/chrome-for-testing-public/{CHROME_VERSION}"
              "/linux64/chrome-headless-shell-linux64.zip")
CHROME_WRAPPER = ROOT / "evals" / "dev-stack" / "probes" / "puppeteersharp-invoice" / "chrome-wrapper.sh"


def chrome_env(environ=None):
    """Set EVAL_CHROME and PUPPETEER_EXECUTABLE_PATH when they are not set and the pinned Chrome is in CHROME.
    Each runner and scorer that measure.py starts gets them. Return the value of EVAL_CHROME, or None."""
    environ = os.environ if environ is None else environ
    if not environ.get("EVAL_CHROME") and CHROME.is_file():
        environ["EVAL_CHROME"] = str(CHROME)
    if environ.get("EVAL_CHROME"):
        environ.setdefault("PUPPETEER_EXECUTABLE_PATH", str(CHROME_WRAPPER))
    return environ.get("EVAL_CHROME")


def chrome_check():
    """The verify command that checks the Chrome of the PDF cases. It prints where to get it when it is missing."""
    script = (f'"${{EVAL_CHROME:-none}}" --version 2>/dev/null | grep -q "{CHROME_VERSION}" || '
              f'{{ echo "Chrome {CHROME_VERSION} missing: unzip {CHROME_URL} into {CHROME.parents[1]}, or set EVAL_CHROME"; exit 1; }}')
    return ["sh", "-c", script]


# The .NET SDKs of the fixtures: 10.0.405 is the pin in their global.json, and 11.0.101 is for a run that moves
# a fixture to .NET 11 (both are the security release of 2026-12-08). measure.py puts ~/.dotnet first on PATH.
DOTNET_SDKS = ("10.0.405", "11.0.101")
DOTNET_PLUGINS = ("dev-stack", "test-stack")


def sdk_check():
    """The verify command that checks the .NET SDKs of the fixtures. It prints what is missing."""
    tests = " && ".join(f'dotnet --list-sdks | grep -q "^{v} "' for v in DOTNET_SDKS)
    need = " and ".join(DOTNET_SDKS)
    return ["sh", "-c", f'{{ {tests}; }} || {{ echo ".NET SDK {need} needed in ~/.dotnet (dotnet-install.sh --version)"; exit 1; }}']


def verify_steps(names, quick=False):
    """The commands of verify: (name, command). None of them starts a model."""
    py = sys.executable
    steps = [("docker bridge network", DOCKER_CHECK),
             ("unit tests", [py, "-m", "unittest", "discover", "-s", "tests"]),
             ("sync check", [py, "scripts/sync_shared.py", "--check"]),
             ("manifest check", [py, "evals/measure.py", "check"])]
    for n in names:
        if (ROOT / "plugins" / n / ".claude-plugin" / "plugin.json").is_file():
            steps.append((f"plugin validate {n}", ["claude", "plugin", "validate", "--strict", f"./plugins/{n}"]))
    if any(n in DOTNET_PLUGINS for n in names):
        steps.append(("dotnet sdks of the fixtures", sdk_check()))
    if "dev-stack" in names:
        steps.append(("chrome of the PDF cases", chrome_check()))
    if "dev-stack" in names and not quick:
        steps.append(("dev-stack self test", [py, "evals/dev-stack/selftest.py"]))
    return steps


def verify(ms, m, names, quick=False):
    root = pathlib.Path(m["root"])
    root.mkdir(parents=True, exist_ok=True)
    results, tree = {}, tree_id()
    for name, cmd in verify_steps(names, quick):
        started = time.time()
        code = ms.execute(cmd, root / "logs" / "verify.log")
        results[name] = {"exit": code, "seconds": round(time.time() - started)}
        ms.log(f"verify {name}: exit {code}", root=root)
    ok = all(r["exit"] == 0 for r in results.values())
    (root / ".verify.json").write_text(json.dumps({"tree": tree, "ok": ok, "quick": quick, "plugins": names,
                                                   "results": results}, indent=1), encoding="utf-8")
    print(f"verify: {'passed' if ok else 'FAILED'} ({root / '.verify.json'})")
    return 0 if ok else 1


def check_verify(m, names):
    stamp = load_json(pathlib.Path(m["root"]) / ".verify.json", {})
    if stamp.get("tree") != tree_id() or not stamp.get("ok") or set(names) - set(stamp.get("plugins") or []):
        raise SystemExit("no passed verify of this tree for these plugins: run 'measure.py verify' first")


def active_sets(ms, m, names):
    """(plugin, set) of each set that starts runs for the plugins of the command line."""
    out = []
    for plugin in names:
        for s in m["plugins"][plugin].get("sets") or []:
            if not s.get("skip_run") and any(ms.cases_of(m, s, c) for c, _, _ in ms.combos(m)):
                out.append((plugin, s))
    return out


def pilot_manifest(m):
    """The pilot: one run of the first case of each set, on the first combination of the profile."""
    first = dict(m["plan"][0], runs=1, max_cases=1)
    return dict(m, root=str(pathlib.Path(m["root"]) / "_pilot"), plan=[first])


def pilot_results(ms, pm, names):
    """{plugin/set: "ok" or the reason} after a pilot. A set passes when each of its runs has a final.md and
    the outcome ok, the scorer ran, and the report gives a pass rate for each run."""
    out = {}
    combo, model, effort = ms.combos(pm)[0]
    for plugin, s in active_sets(ms, pm, names):
        key = f"{plugin}/{s['name']}"
        jobs = ms.jobs_of(pm, plugin, s, combo, model, effort)
        folders = [f for j in jobs for f in j["runs"]]
        runs = ms.runs_dir(pm, plugin, s, combo)
        missing = [f for f in folders if not (f / "final.md").is_file()]
        bad = [f for f in folders if (load_json(f / "meta.json", {}) or {}).get("outcome") != "ok"]
        if missing or bad:
            out[key] = f"{len(missing)} runs without final.md, {len(bad)} runs not ok"
            continue
        if s.get("score") and not (runs / ".measure-scored.json").is_file():
            out[key] = "no score"
            continue
        view = dict(s, cases=ms.cases_of(pm, s, combo), variants=ms.variants_of(pm, s))
        table, _ = ms.measure_report.collect(view, runs, 1, combo)
        empty = [k for k, v in table.items() if v["mean"] is None]
        out[key] = f"no pass rate for {empty}" if empty else "ok"
    return out


def write_pilot(m, results):
    path = pathlib.Path(m["root"]) / ".pilot.json"
    path.write_text(json.dumps({"tree": tree_id(), "profile": m.get("profile"), "sets": results}, indent=1),
                    encoding="utf-8")
    return path


def check_pilot(ms, m, names):
    stamp = load_json(pathlib.Path(m["root"]) / ".pilot.json", {})
    if stamp.get("tree") != tree_id():
        raise SystemExit("no pilot of this tree in this root: run 'measure.py pilot' first")
    sets = stamp.get("sets") or {}
    todo = [f"{p}/{s['name']}" for p, s in active_sets(ms, m, names) if sets.get(f"{p}/{s['name']}") != "ok"]
    if todo:
        raise SystemExit("the pilot did not pass for: " + ", ".join(todo))


# Cost ---------------------------------------------------------------------------------------------------

def _metas(folder):
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = [d for d in dirnames if d not in PRUNE]
        if "meta.json" in filenames:
            yield pathlib.Path(dirpath) / "meta.json"


def spent(folder):
    """The USD of each claude start below folder: runs, graders, and judges, finished or not. The meta.json of
    a turn counts only while its run has no meta.json of its own (that one holds the sum of its turns)."""
    total = 0.0
    for meta in _metas(folder):
        if meta.parent.parent.name == "logs" and (meta.parent.parent.parent / "meta.json").is_file():
            continue
        cost = (load_json(meta, {}) or {}).get("cost_usd")
        if isinstance(cost, (int, float)):
            total += cost
    return total


class BudgetGuard:
    """Watches the new cost below root. At 90 % of the budget: start no new command. At 100 %: stop.
    Each health_every polls, it also checks Docker: a run without a working Docker tests nothing, so stop."""

    def __init__(self, ms, root, budget, poll=15, health_every=20, health=docker_ok):
        self.ms, self.root, self.budget, self.poll = ms, pathlib.Path(root), float(budget), poll
        self.health_every, self.health, self.polls = health_every, health, 0
        self.start_cost = spent(self.root)
        self.done = threading.Event()

    def healthy(self):
        self.polls += 1
        if self.health is None or self.polls % self.health_every:
            return True
        if self.health():
            return True
        self.ms.log("health: Docker cannot start a container, stop", root=self.root)
        self.ms.STOPPING.set()
        self.ms.stop_self()
        return False

    def used(self):
        return spent(self.root) - self.start_cost

    def check(self):
        used = self.used()
        if used >= self.budget:
            self.ms.log(f"budget: USD {used:.2f} of {self.budget:.2f} used, stop", root=self.root)
            self.ms.STOPPING.set()
            self.ms.stop_self()
            return False
        if used >= 0.9 * self.budget and not self.ms.STOPPING.is_set():
            self.ms.log(f"budget: USD {used:.2f} of {self.budget:.2f} used, no new runs", root=self.root)
            self.ms.STOPPING.set()
        return True

    def watch(self):
        while not self.done.wait(self.poll) and self.check() and self.healthy():
            pass

    def start(self):
        threading.Thread(target=self.watch, daemon=True).start()
        return self


def run_costs(folder):
    """The cost_usd of each finished run below folder: a meta.json next to a final.md, not of a turn or judge."""
    out = []
    for meta in _metas(folder):
        if {"logs", "_records", "_graded"} & set(meta.parts) or "-graded" in str(meta) \
                or not (meta.parent / "final.md").is_file() \
                or re.match(r"(turn|human|try|grader|judge)-", meta.parent.name):
            continue
        data = load_json(meta, {}) or {}
        if isinstance(data.get("cost_usd"), (int, float)):
            out.append((data["cost_usd"], data.get("model") or "", data.get("effort")))
    return out


def basis_combos(ms, m):
    """The combinations of the cost basis: each model with each effort of the top level of the manifest."""
    return [(f"{ms.short(mo)}-{ef}", mo, ef) for mo in m["models"] for ef in m["efforts"]]


def factors(ms, m):
    """The cost factors of the models and efforts. The manifest gives a start value; the dev-stack runs of
    the cost basis replace it when they have 5 or more matched (case, variant) pairs."""
    est = m.get("estimate") or {}
    model_f, effort_f, basis = dict(est.get("model_factor") or {}), dict(est.get("effort_factor") or {}), []
    ds = m["plugins"].get("dev-stack", {}).get("sets") or []
    bm = dict(m, root=m.get("cost_basis_root") or m["root"])
    if ds:
        def means(combo):
            out = collections.defaultdict(list)
            base = ms.runs_dir(bm, "dev-stack", ds[0], combo)
            for meta in base.glob("*/*/*/meta.json"):
                data = load_json(meta, {}) or {}
                if (meta.parent / "final.md").is_file() and isinstance(data.get("cost_usd"), (int, float)):
                    out[meta.parent.parent.relative_to(base)].append(data["cost_usd"])
            return {k: statistics.mean(v) for k, v in out.items()}

        def ratio(a, b):
            ma, mb = means(a), means(b)
            pairs = [ma[k] / mb[k] for k in ma.keys() & mb.keys() if mb[k] > 0]
            return (statistics.median(pairs), len(pairs)) if len(pairs) >= 5 else (None, len(pairs))

        sonnet, opus = (next((x for x in m["models"] if ms.short(x) == n), None) for n in ("sonnet", "opus"))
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


def estimate(ms, m, plugin, s, model, effort, fac):
    """(USD for one run, basis) of a set and combination. In this order: the finished runs of this root, then
    of the cost basis (same combination first, else scaled); earlier runs (estimate_from), scaled; the guess
    of the manifest (cost_guess, for claude-sonnet-5-5 at medium effort), scaled."""
    model_f, effort_f, _ = fac

    def scale(cost, from_model, from_effort):
        k = model_f.get(model, 1.0) / model_f.get(from_model, model_f.get(model, 1.0))
        return cost * k * effort_f.get(effort, 1.0) / effort_f.get(from_effort or "default", 1.0)

    def capped(cost):
        return min(cost, s["budget"]) if s.get("budget") else cost

    roots = [(m, "")] + ([(dict(m, root=m["cost_basis_root"]), " of the cost basis")] if m.get("cost_basis_root") else [])
    for mm, where in roots:
        for combo, om, oe in sorted(basis_combos(ms, m), key=lambda c: (c[1], c[2]) != (model, effort)):
            found = run_costs(ms.runs_dir(mm, plugin, s, combo))
            if found:
                cost = statistics.mean(c for c, _, _ in found)
                scaled = "" if (om, oe) == (model, effort) else ", scaled"
                return capped(scale(cost, om, oe)), f"{len(found)} runs of {combo}{where}{scaled}"
    earlier = [x for pattern in s.get("estimate_from") or [] for x in run_costs(pattern)]
    if earlier:
        return capped(statistics.mean(scale(c, mo, ef) for c, mo, ef in earlier)), f"{len(earlier)} earlier runs, scaled"
    guess = s.get("cost_guess")
    if guess is None:
        return None, "no basis"
    sonnet = next((x for x in m["models"] if ms.short(x) == "sonnet"), model)
    return capped(scale(guess, sonnet, "medium")), "guess of the manifest, scaled"


def plan(ms, m, names, args, verbose=True):
    """Print the runs to start and their cost. Returns the estimated USD."""
    fac = factors(ms, m)
    rows, total = [], 0.0
    for plugin in names:
        cfg = m["plugins"][plugin]
        if not cfg.get("sets"):
            print(f"{plugin}: pending ({cfg.get('pending', 'no sets')})")
            continue
        for s in cfg["sets"]:
            for combo, model, effort in ms.combos(m, args.combo):
                jobs = ms.jobs_of(m, plugin, s, combo, model, effort)
                todo = [f for j in jobs for f in j["todo"]]
                expected = sum(len(j["runs"]) for j in jobs)
                if s.get("skip_run") or not expected:
                    continue
                if verbose:
                    for folder in todo:
                        print(f"would start {plugin}/{s['name']}/{combo}: {folder}")
                cost, basis = estimate(ms, m, plugin, s, model, effort, fac)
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
    print(f"total: {sum(per_plugin.values())} runs to start, estimated USD {total:.2f} "
          "(graders not counted: about 1 % of the run cost on 2026-11-27)")
    if fac[2]:
        print("cost factors: " + "; ".join(fac[2]))
    return total


# Commands --------------------------------------------------------------------------------------------------

def pilot_command(ms, m, names, args):
    """Verify must have passed. Run the pilot under a budget (default: 2 times its estimate, at least USD 5),
    then write the pilot stamp. Exit 0 only when each set passed."""
    check_verify(m, names)
    pm = pilot_manifest(m)
    budget = args.budget or max(5.0, 2 * plan(ms, pm, names, args, verbose=False))
    ms.log(f"pilot: budget USD {budget:.2f}", root=m["root"])
    ms.own_process_group()
    guard = BudgetGuard(ms, pm["root"], budget).start()
    try:
        ms.run_all(pm, names, args, command="run")
    finally:
        guard.done.set()
    results = pilot_results(ms, pm, names)
    for key, value in results.items():
        print(f"pilot {key}: {value}")
    print(f"pilot stamp: {write_pilot(m, results)}")
    return 0 if results and all(v == "ok" for v in results.values()) else 1


def run_command(ms, m, names, args):
    """The runs of a profile: only with --budget and a passed pilot of this tree."""
    if args.budget is None:
        raise SystemExit("give --budget USD: the measure run stops when its new cost reaches it")
    check_pilot(ms, m, names)
    estimate = plan(ms, m, names, args, verbose=False)
    if estimate > args.budget:
        ms.log(f"the estimate USD {estimate:.2f} is above the budget USD {args.budget:.2f}: "
               "the run stops at the budget", root=m["root"])
    ms.own_process_group()
    guard = BudgetGuard(ms, m["root"], args.budget).start()
    try:
        return ms.run_all(m, names, args)
    finally:
        guard.done.set()
