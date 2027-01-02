"""Plan the .NET checks of a change: the solution, the test projects, and the files. checks.py uses this module.

The solution is the one that holds the changed projects and the projects that use them. When more than one does, the
nearest one wins.
Python 3.12 or later, standard library only.
"""
import collections
import fnmatch
import os
import pathlib
import re

from checks_affected import SHARED_BUILD, affected, elements, has_tests, ignored, read_project, read_projects, users

SKIP_DIRS = {".git", "bin", "obj", "node_modules", "dist", ".angular", "TestResults", "coverage"}
PROJECT_FILES = ["*.csproj", "*.fsproj", "*.vbproj"]
FACTS = ".claude/rules/delivery.md"
QUICK_FORMAT = ["dotnet", "format", "whitespace", ".", "--folder", "--verify-no-changes", "--include"]
# kind: build, test, or format for a check that is compared with the base commit, else empty.
# target: the solution or the project. projects: the test projects that a test check can run.
# folder: the folder of the command. None: the root folder. compile: the projects to compile again in a build.
Check = collections.namedtuple("Check", "name command reason kind target projects folder compile", defaults=("", None, (), None, ()))


class NoChoice(Exception):
    """There is more than one solution, and nothing says which one to use."""


def find(root, patterns, max_depth=4):
    """Return the files below root that match one of the glob patterns, skipping build folders."""
    hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = pathlib.Path(dirpath).relative_to(root)
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        if len(rel.parts) >= max_depth:
            dirnames[:] = []
        for name in filenames:
            if any(pathlib.PurePath(name).match(p) for p in patterns):
                hits.append(pathlib.Path(dirpath) / name)
    return sorted(hits)


def members(solution):
    """The projects in a .sln or .slnx file."""
    text = solution.read_text(encoding="utf-8-sig", errors="ignore")
    pattern = r'<Project\b[^>]*?\bPath="([^"]+)"' if solution.suffix == ".slnx" else r'^Project\("[^"]*"\)\s*=\s*"[^"]*",\s*"([^"]+proj)"'
    return {pathlib.Path(os.path.normpath(solution.parent / name.replace("\\", "/"))) for name in re.findall(pattern, text, re.MULTILINE)}


def touched_projects(changed, projects):
    """The projects that hold a changed file. A shared build file touches each project below its folder."""
    found = set()
    for path in changed:
        above = [p for p in projects if path.is_relative_to(p.parent)]
        if above:
            nearest = max(len(p.parent.parts) for p in above)
            found |= {p for p in above if len(p.parent.parts) == nearest}
        elif any(fnmatch.fnmatch(path.name.lower(), g.lower()) for g in SHARED_BUILD):
            found |= {p for p in projects if p.is_relative_to(path.parent)}
    return found


def is_test(project, graph=None):
    facts = (graph or {}).get(project) or read_project(project)  # the graph also knows the packages of a props file
    if facts:
        return facts[2]
    marked = has_tests(elements(project) or [])  # a project with a reference that is not clear still names its packages
    return bool(re.search(r"Tests?$", project.stem)) if marked is None else marked


def choose(root, solutions, projects, needed, chosen=None):
    """The solutions to check. A project that is necessary and in no solution is checked by itself."""
    if chosen:
        solutions = [chosen]
    content, rest, result = {s: members(s) for s in solutions}, set(needed), []
    top = [s for s in solutions if s.parent == root]
    if len(solutions) == 1 or (len(top) == 1 and not rest):
        result = solutions if len(solutions) == 1 else top
        rest -= content[result[0]]
    elif not rest:
        if solutions:
            raise NoChoice("there is more than one solution. Add --solution with one of these: "
                           + ", ".join(s.relative_to(root).as_posix() for s in solutions))
        return projects
    while rest:
        def rank(solution):
            hit = content[solution] & rest
            near = min((len(pathlib.Path(os.path.commonpath([solution.parent, p.parent])).parts) for p in hit), default=0)
            return len(hit), all(p.is_relative_to(solution.parent) for p in hit), near, -len(content[solution]), str(solution)
        best = max(solutions, key=rank, default=None)
        if best is None or not content[best] & rest:
            return result + sorted(p for p in rest if p.is_file())
        result.append(best)
        rest -= content[best]
    return result


def home(root, target):
    """The folder to start dotnet in: the nearest one with a global.json, because that file selects the SDK."""
    for folder in target.parents:
        if folder == root or (folder / "global.json").is_file():
            return folder
    return root


def relative(path, folder):
    return os.path.relpath(path, folder).replace(os.sep, "/")


def testing_platform(folder):
    """True when global.json selects Microsoft.Testing.Platform: dotnet test then needs --project or --solution."""
    for place in (folder, *folder.parents):
        path = place / "global.json"
        if path.is_file():
            return bool(re.search(r'"runner"\s*:\s*"Microsoft\.Testing\.Platform"', path.read_text(encoding="utf-8-sig", errors="ignore")))
    return False


def test_command(folder, target):
    """One test project at a time. Each can start its own database and browser, and together they can use all the memory."""
    name, solution = relative(target, folder), target.suffix in (".sln", ".slnx")
    if not testing_platform(folder):
        return ["dotnet", "test", name, *(["-m:1"] if solution else [])]
    return ["dotnet", "test", *(["--solution", name, "--max-parallel-test-modules", "1"] if solution else ["--project", name])]


def dotnet_checks(root, base, changed, full, globs=(), tests_for=(), chosen=None, fallback=None):
    """Return (checks, scope, gap). changed: the changed files, or None when the base commit is not known.
    gap tells which check that can be necessary is left out: then the run is no proof for land.py."""
    solutions, projects = find(root, ["*.sln", "*.slnx"], 6), find(root, PROJECT_FILES, 8)
    if not solutions and not projects:
        return [], "", ""
    relevant = [p for p in changed or [] if not (p.is_relative_to(root) and ignored(p.relative_to(root).as_posix(), globs))]
    touched, hit = touched_projects(relevant, projects), None
    if base:
        tests, reason, hit = affected(root, changed, globs, tests_for)
    else:
        tests, reason = None, "no base commit is known. Give --base <commit>"
    if tests == [] and not touched and not full:
        return [], reason, ""
    graph, unclear = read_projects(root)
    if hit is None and touched and graph is not None:
        hit = users(graph, touched)
    # A deleted project also counts: the solution that names it must still build.
    gone = {p for p in relevant if any(p.match(g) for g in PROJECT_FILES)}
    needed = {p for p in touched | gone | (hit or set()) if p.is_relative_to(root)}
    try:
        targets = choose(root, solutions, projects, needed, chosen or (fallback if not needed else None))
    except NoChoice:
        if not base or full:
            raise
        return [], f"no .NET check: {reason}", "" if tests == [] else "a changed file is outside each project. Add --solution to check a solution"
    inside = {t: members(t) if t.suffix in (".sln", ".slnx") else {t} for t in targets}
    outside = [p for p in (projects if tests is None else tests) if is_test(p, graph) and not any(p in group for group in inside.values())]
    left = outside if tests is None and len(solutions) > 1 else []  # the other solutions: too many to run, and maybe necessary
    sources = [p for p in relevant if p.suffix == ".cs" and p.is_file() and p.is_relative_to(root)]
    checks = []

    def add(kind, target, command, reason, among=None, compile=()):
        """command(folder) gives the command for that folder."""
        folder = home(root, target)
        name = kind if len(targets) == 1 and target in targets and among is None else f"{kind}-{target.stem}"
        checks.append(Check(name, command(folder), reason, kind, target, among or projects, folder, compile))

    for target in targets:
        again = touched if not full else hit if hit is not None else inside[target]
        add("build", target, lambda f: ["dotnet", "build", relative(target, f), "--nologo", *([] if base else ["-warnaserror"])],
            ".NET project", compile=sorted(again & inside[target]))
    if full or tests is None:
        # Microsoft.Testing.Platform fails for a target without a test project. A solution is left out only when that is sure.
        holds = [t for t in targets if any(is_test(p, graph) for p in inside[t]) or (t not in inside[t] and (graph is None or not inside[t]))]
        for target in [*holds, *(p for p in outside if p not in left and p not in targets)]:
            add("test", target, lambda f: test_command(f, target), ".NET project")
    else:
        for project in tests:
            add("test", project, lambda f: test_command(f, project), "affected", [project])
    if not base:
        for target in targets:
            add("format", target, lambda f: ["dotnet", "format", relative(target, f), "--verify-no-changes"], ".NET project")
    elif sources and full:
        for target in targets:
            add("format", target, lambda f: ["dotnet", "format", relative(target, f), "--no-restore", "--verify-no-changes",
                                             "--include", *(relative(p, f) for p in sources)], "changed files")
    elif sources:
        checks.append(Check("format", [*QUICK_FORMAT, *(relative(p, root) for p in sources)], "changed files", "format"))
    scope = reason if tests is not None else f"all tests of {', '.join(t.name for t in targets)}: {reason}"
    gap = (f"{len(left)} test projects in other solutions did not run. Name the test projects of that file in {FACTS}: "
           "\"- Tests for `<glob>`: `<test project>`\"") if left else ""
    held = set().union(*(group for target, group in inside.items() if target not in group))
    unsure = [p for p in projects if graph is None and p not in held and not is_test(p) and has_tests(elements(p) or []) is None]
    if unsure and not gap:
        gap = (f"{unclear}, so it is not known if these projects hold tests: {', '.join(p.stem for p in unsure[:5])}. "
               "Repair that reference, or write IsTestProject (true or false) in each project file")
    return checks, f"the full suite. Affected: {scope}" if full and base else scope, gap
