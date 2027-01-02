"""Find the .NET test projects that a change can break. checks.py uses this module.

The graph comes from the project files that git knows: project references, linked files, symbolic
links, and test packages. When something is not clear, the answer is "run all tests".
Python 3.12 or later, standard library only.
"""
import contextlib
import fnmatch
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ElementTree

SHARED_BUILD = ["Directory.*.props", "Directory.*.targets", "global.json", "nuget.config", "*.sln", "*.slnx",
                "*.slnf", "*.props", "*.targets", "*.runsettings", "testconfig.json", ".editorconfig", ".globalconfig"]
TEST_PACKAGES = re.compile(r"(Microsoft\.NET\.Test\.Sdk|Microsoft\.Testing\.|MSTest|xunit|NUnit|TUnit)", re.IGNORECASE)
PACKAGE_ITEMS = {"PackageReference", "GlobalPackageReference"}
FILE_ITEMS = {"Compile", "Content", "None", "EmbeddedResource", "AdditionalFiles", "Import", "Reference"}


def ignored(path, globs):
    """True when a glob matches the path. A glob without "/" also matches the file name."""
    return any(fnmatch.fnmatch(path, g) or ("/" not in g and fnmatch.fnmatch(path.rsplit("/", 1)[-1], g)) for g in globs)


def git(root, *args, env=None):
    """The output of a git command, or None when it fails."""
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="surrogateescape", env=env)
    except FileNotFoundError:
        return None
    return proc.stdout if proc.returncode == 0 else None


@contextlib.contextmanager
def all_staged(root):
    """An environment where the index of git also has each edit and each new file, or None. The real index stays as it is."""
    index, top = git(root, "rev-parse", "--path-format=absolute", "--git-path", "index"), git(root, "rev-parse", "--show-toplevel")
    if index is None or top is None:
        yield None
        return
    with tempfile.TemporaryDirectory() as folder:
        copy, source = pathlib.Path(folder) / "index", pathlib.Path(index.rstrip("\n"))
        if source.is_file():
            shutil.copyfile(source, copy)
            shutil.copystat(source, copy)  # git compares this time with the files to find a quick edit
        env = dict(os.environ, GIT_INDEX_FILE=str(copy))
        yield env if git(top.rstrip("\n"), "add", "--all", env=env) is not None else None


def changed_files(root, base):
    """The absolute paths that differ from the base: commits, uncommitted edits, deletions, and new files."""
    top = git(root, "rev-parse", "--show-toplevel")
    if top is None:
        return None
    top = pathlib.Path(top.rstrip("\n"))
    diff = git(top, "diff", "--name-only", "--no-renames", "--ignore-submodules=none", "-z", base, "--")
    new = git(top, "ls-files", "--others", "--exclude-standard", "-z")
    if diff is None or new is None:
        return None
    return sorted({top / name for name in (diff + new).split("\0") if name})


def elements(path):
    """The elements of an MSBuild file as (name without namespace, attributes, text), or None when it is not XML."""
    try:
        tree = ElementTree.fromstring(path.read_bytes())
    except (OSError, ElementTree.ParseError):
        return None
    return [(e.tag.rsplit("}", 1)[-1], e.attrib, (e.text or "").strip()) for e in tree.iter() if isinstance(e.tag, str)]


def has_tests(parts):
    """True or False when the file says so with a test package, a test SDK, or IsTestProject, else None."""
    for tag, attributes, text in parts:
        if tag == "IsTestProject" and text.lower() in ("true", "false"):
            return text.lower() == "true"
    for tag, attributes, _ in parts:
        named = attributes.get("Include", "") if tag in PACKAGE_ITEMS else attributes.get("Sdk", "")
        if TEST_PACKAGES.match(named) or (tag == "Sdk" and TEST_PACKAGES.match(attributes.get("Name", ""))):
            return True
    return None


def read_project(path):
    """Return (referenced projects, other paths that it reads, is a test project). None: not clear."""
    parts = elements(path)
    if parts is None:
        return None
    references, links = set(), set()
    for tag, attributes, _ in parts:
        value = attributes.get("Project" if tag == "Import" else "Include", "")
        for item in (v.strip() for v in value.split(";")):
            if tag == "ProjectReference" and item:
                if re.search(r"[$@*?]", item):
                    return None
                references.add(pathlib.Path(os.path.normpath(path.parent / item.replace("\\", "/"))))
            elif "$(" in item and (tag in FILE_ITEMS or re.search(r"[\\/]", item)) and "Sdk" not in attributes:
                return None
            elif ".." in item:
                fixed = re.split(r"[*?]", item)[0].replace("\\", "/")
                links.add(pathlib.Path(os.path.normpath(path.parent / fixed)))
    test = has_tests(parts)
    return references, links, bool(re.search(r"\.?Tests?$", path.stem)) if test is None else test


def imports(path, parts):
    """The files that an MSBuild file imports, or None when a path is not clear. An SDK and a search upward do not count."""
    found = set()
    for tag, attributes, _ in parts:
        item = attributes.get("Project", "") if tag == "Import" and "Sdk" not in attributes else ""
        if not item or "GetPathOfFileAbove" in item or "GetDirectoryNameOfFileAbove" in item:
            continue  # read_projects reads each file of that kind
        item = item.replace("$(MSBuildThisFileDirectory)", "./").replace("\\", "/")
        if re.search(r"[$*?]", item):
            return None
        found.add(pathlib.Path(os.path.normpath(path.parent / item)))
    return found


def git_files(root, *args):
    """The paths below root that git tracks, or would track, as absolute paths."""
    listing = git(root, "ls-files", "-z", *args) or ""
    return sorted({root / name for name in listing.split("\0") if name and (root / name).is_file()})


def read_projects(root):
    """Return ({project: facts}, reason). The projects are None when the graph is not clear."""
    files = git_files(root, "--cached", "--others", "--exclude-standard")
    projects = {}
    for path in files:
        if path.suffix.lower() in (".csproj", ".fsproj", ".vbproj"):
            facts = read_project(path)
            if facts is None:
                return None, f"{path.relative_to(root)} has a reference that is not clear"
            projects[path] = facts
    top = pathlib.Path((git(root, "rev-parse", "--show-toplevel") or str(root)).rstrip("\n"))
    for path, (references, _, _) in projects.items():
        if references - projects.keys():
            return None, f"{path.relative_to(root)} refers to a project that is not in this repository"
    above = [f for folder in root.parents if folder == top or folder.is_relative_to(top)
             for f in (folder / "Directory.Build.props", folder / "Directory.Build.targets") if f.is_file()]
    todo = [f for f in files if f.suffix.lower() in (".props", ".targets")] + above
    known, seen = {*files, *above}, set()
    for project in projects:
        todo += imports(project, elements(project)) or ()
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen.add(path)
        parts = elements(path) if path in known else None
        more = imports(path, parts) if parts is not None else None
        if more is None or any(tag in ("ProjectReference", "Compile") for tag, _, _ in parts):
            return None, f"{path.name} is not clear, or adds references or code to projects"
        todo += more
        if has_tests([part for part in parts if part[0] != "IsTestProject" or part[2].lower() == "true"]):
            automatic = path.name.lower().startswith(("directory.build.", "directory.packages."))
            for project, (references, links, _) in projects.items():
                if not automatic or project.is_relative_to(path.parent):
                    projects[project] = references, links, True
    for row in (git(root, "ls-files", "--stage", "-z") or "").split("\0"):
        if row.startswith("120000 "):  # a symbolic link: its project also reads the target
            link = root / row.split("\t", 1)[1]
            for project, (_, links, _) in projects.items():
                if link.is_relative_to(project.parent):
                    links.add(link.resolve())
    return projects, ""


def users(projects, start):
    """The projects of start, and each project that refers to one of them, also through other projects."""
    hit = set(start) & projects.keys()
    while more := {p for p, (references, _, _) in projects.items() if references & hit} - hit:
        hit |= more
    return hit


def affected_tests(root, changed, globs, tests_for=()):
    """Return (test projects that the change can break, reason). None as projects: run all tests."""
    return affected(root, changed, globs, tests_for)[:2]


def affected(root, changed, globs, tests_for=()):
    """Return (test projects, reason, each project that the change can break). The last one is None when not clear."""
    files = [p for p in changed if not (p.is_relative_to(root) and ignored(p.relative_to(root).as_posix(), globs))]
    if not files:
        return [], "no changed file that a test reads", set()
    projects, reason = read_projects(root)
    if projects is None:
        return None, reason, None
    hit = set()
    for path in files:
        shown = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
        if any(fnmatch.fnmatch(path.name.lower(), g.lower()) for g in SHARED_BUILD):
            return None, f"{shown} is a shared build file", None
        if path.is_dir():
            return None, f"{shown} is a submodule or a folder", None
        # The default items of a project hold each folder below it, also the folder of another project.
        found = {p for p, (_, links, _) in projects.items() if path.is_relative_to(p.parent)
                 or any(path.is_relative_to(link) for link in links)}
        for glob, names in tests_for:
            if ignored(shown, [glob]):
                named = {p for p in projects if p.stem in names and projects[p][2]}
                if {p.stem for p in named} != set(names):
                    return None, f"delivery.md names a test project for {glob} that does not exist", None
                found |= named
        if not found and (path.suffix.lower() == ".md" or path.name == ".gitignore"):
            continue  # a text outside each project: the full run at the end also covers a test that reads it
        if not found:
            return None, f"{shown} is outside each project", None
        hit |= found
    hit = users(projects, hit)
    tests = sorted(p for p in hit if projects[p][2])
    if tests and len(tests) == sum(1 for facts in projects.values() if facts[2]):
        return None, "the change can break each test project", hit
    return tests, f"{len(files)} changed files, {len(tests)} test projects", hit
