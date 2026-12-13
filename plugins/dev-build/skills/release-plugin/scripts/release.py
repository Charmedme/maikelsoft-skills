#!/usr/bin/env python3
"""Release helper for a Claude Code plugin marketplace repository.

    release.py status [<plugin dir> ...] [--json]     version, tag, changelog, commits, proposed version
    release.py apply <plugin dir> <version> [<plugin dir> <version> ...] [--date YYYY-MM-DD]
                                                      write each new version in all release files
    release.py bump-check [--base <ref>] [--head <ref>]
                                                      exit 1 when a changed plugin has no higher version
    release.py pr [<plugin dir> ...] [--head <branch>] [--base <branch>] [--title <t>] [--notes-file <f>]
                                                      open one pull request for the release
    release.py tag <plugin dir> [<plugin dir> ...] [--push]
                                                      tag each version that has no tag (on the default branch)

Without a plugin dir, status and pr take each plugin that changed since the default branch.
The tag form follows the tags of the repository: "<plugin>-v<version>" or "<plugin>--v<version>"
(the form of "claude plugin tag"). With no tags, the script uses the "--v" form.
The script uses only the Python standard library. It runs from any folder in the repository.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from release_files import (LINK, SEMVER, UNRELEASED, VERSION_HEADING, bumped, newest_section,  # noqa: E402
                           parse_version, propose_bump, readme_rows, unreleased_sections)

# Changes in these sub-folders of a plugin do not reach the user, so they need no new version.
NO_BUMP_DIRS = ("evals/",)
# The two tag forms: "--v" is the form of "claude plugin tag", "-v" the older form of many repositories.
CLAUDE_FORM, SHORT_FORM = "--v", "-v"
# A tag in each form. The short form must not end the plugin name with "-".
DOUBLE_TAG = re.compile(r"^[\w.-]+--v\d+\.\d+\.\d+$")
SINGLE_TAG = re.compile(r"^[\w.-]*[\w.]-v\d+\.\d+\.\d+$")
# Commits to show when a plugin has no tag yet.
MAX_COMMITS = 30
# Name of the file in the git folder that holds the body of the pull request.
BODY_FILE = "RELEASE_PR_BODY.md"


def git(*args, cwd=None, check=True):
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and out.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout.strip()


def repo_root(start: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(git("rev-parse", "--show-toplevel", cwd=start))


def load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))




def marketplace(root: pathlib.Path):
    path = root / ".claude-plugin" / "marketplace.json"
    return (path, load_json(path)) if path.is_file() else (path, None)


def plugin_info(plugin_dir: pathlib.Path):
    manifest = plugin_dir / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        raise SystemExit(f"{plugin_dir}: no .claude-plugin/plugin.json. Give the folder of one plugin.")
    return manifest, load_json(manifest)


def default_branch(root) -> str:
    """The ref of the default branch: origin/HEAD, else origin/main, else main."""
    ref = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD", cwd=root, check=False)
    if ref:
        return ref
    for candidate in ("origin/main", "origin/master", "main", "master"):
        if git("rev-parse", "-q", "--verify", candidate, cwd=root, check=False):
            return candidate
    return "main"


def tag_form(root) -> str:
    """The tag form that most tags of the repository use. With no tags: the form of claude plugin tag."""
    tags = git("tag", "-l", cwd=root, check=False).split()
    double = sum(1 for t in tags if DOUBLE_TAG.match(t))
    single = sum(1 for t in tags if SINGLE_TAG.match(t) and not DOUBLE_TAG.match(t))
    return SHORT_FORM if single > double else CLAUDE_FORM


def tags_for(root, name, form):
    pattern = re.compile("^" + re.escape(name + form) + r"(\d+\.\d+\.\d+)$")
    found = [(parse_version(m.group(1)), t) for t in git("tag", "-l", cwd=root, check=False).split()
             if (m := pattern.match(t))]
    return [t for _, t in sorted(found)]












def readme_versions(root, name):
    readme = root / "README.md"
    if not readme.is_file():
        return []
    lines = readme.read_text(encoding="utf-8").splitlines()
    return [lines[i].strip().strip("|").split("|")[col].strip() for i, col in readme_rows(lines, name)]


def changed_plugins(root, base, head="HEAD"):
    """[(name, relative folder, changed files)] for each local plugin with a change that reaches the user."""
    _, market = marketplace(root)
    if not market:
        raise SystemExit("No .claude-plugin/marketplace.json in the repository.")
    found = []
    for entry in market.get("plugins", []):
        source = entry.get("source")
        if not isinstance(source, str) or not source.startswith("./"):
            continue  # a remote source is released in its own repository
        rel = source[2:].rstrip("/") + "/"
        if head == "HEAD":  # also the changes that are not committed yet, so a check before the commit agrees
            since = git("merge-base", base, "HEAD", cwd=root)
            files = git("diff", "--name-only", since, "--", rel, cwd=root).splitlines()
            files += git("ls-files", "--others", "--exclude-standard", "--", rel, cwd=root).splitlines()
        else:
            files = git("diff", "--name-only", f"{base}...{head}", "--", rel, cwd=root).splitlines()
        files = [f for f in files if not f[len(rel):].startswith(NO_BUMP_DIRS)]
        if files:
            found.append((entry.get("name"), rel, files))
    return found


def plugin_dirs_or_changed(root, dirs):
    if dirs:
        return [pathlib.Path(d).resolve() for d in dirs]
    changed = changed_plugins(root, default_branch(root))
    if not changed:
        raise SystemExit(f"No plugin changed since {default_branch(root)}. Give the plugin folders.")
    return [root / rel for _, rel, _ in changed]


def commits_since(root, rel, last_tag):
    rng = [f"{last_tag}..HEAD"] if last_tag else [f"-{MAX_COMMITS}"]
    return git("log", "--oneline", *rng, "--", rel, cwd=root, check=False).splitlines()


def status(plugin_dir: pathlib.Path) -> dict:
    root = repo_root(plugin_dir)
    _, data = plugin_info(plugin_dir)
    name, version_text = data.get("name"), data.get("version")
    problems = []
    if not version_text:
        problems.append("plugin.json has no version. Users then get each commit. Add a version.")
        version_text = "0.0.0"
    version = parse_version(version_text)
    changelog_path = plugin_dir / "CHANGELOG.md"
    changelog = changelog_path.read_text(encoding="utf-8") if changelog_path.is_file() else ""
    if not changelog:
        problems.append("The plugin has no CHANGELOG.md.")
    released = VERSION_HEADING.findall(changelog)
    newest = released[0][0] if released else None
    if newest and newest != version_text:
        problems.append(f"plugin.json has {version_text}, but the newest changelog version is {newest}.")
    form = tag_form(root)
    for label, url in LINK.findall(changelog):
        if ("/compare/" in url or "/releases/tag/" in url) and not re.search(
                re.escape(name + form) + r"\d", url):
            problems.append(f"Changelog link [{label}] does not use the tag form {name}{form}<version>: {url}")
    _, market = marketplace(root)
    market_version = None
    if market:
        entries = [p for p in market.get("plugins", []) if p.get("name") == name]
        if not entries:
            problems.append(f"marketplace.json has no entry for {name}.")
        elif "version" in entries[0]:
            market_version = entries[0]["version"]
            if market_version != version_text:
                problems.append(f"marketplace.json has {market_version}, plugin.json has {version_text}. "
                                "plugin.json wins, so remove the marketplace version or make them equal.")
    for v in readme_versions(root, name):
        if v != version_text:
            problems.append(f"The README table shows {v} for {name}, plugin.json has {version_text}.")
    sections = unreleased_sections(changelog)
    bump, reason = propose_bump(version, sections)
    tags = tags_for(root, name, form)
    rel = str(plugin_dir.relative_to(root))
    return {
        "plugin": name,
        "folder": rel,
        "version": version_text,
        "marketplace_version": market_version,
        "tag_form": f"{name}{form}<version>",
        "last_tag": tags[-1] if tags else None,
        "tag_for_version_exists": f"{name}{form}{version_text}" in tags,
        "commits_since_last_tag": commits_since(root, rel, tags[-1] if tags else None),
        "unreleased": sections,
        "proposed_bump": bump,
        "proposed_version": bumped(version, bump) if bump else None,
        "reason": reason,
        "problems": problems,
    }


def apply(plugin_dir: pathlib.Path, new_version: str, date: str):
    root = repo_root(plugin_dir)
    manifest, data = plugin_info(plugin_dir)
    name, old = data["name"], data.get("version", "0.0.0")
    if parse_version(new_version) <= parse_version(old):
        raise SystemExit(f"{name}: {new_version} is not higher than the current version {old}.")
    changelog_path = plugin_dir / "CHANGELOG.md"
    text = changelog_path.read_text(encoding="utf-8")
    m = UNRELEASED.search(text)
    if not m or not unreleased_sections(text):
        raise SystemExit(f"{name}: [Unreleased] has no entries. Write the changelog entries first.")
    released = VERSION_HEADING.findall(text)
    previous = released[0][0] if released else None
    body = m.group(1).strip("\n")
    text = text[:m.start()] + f"## [Unreleased]\n\n## [{new_version}] - {date}\n\n{body}\n\n" + text[m.end():]
    links = LINK.findall(text)
    if links:  # keep the style of the changelog: links only when it has links
        form = tag_form(root)
        repo_url = repo_web_url(root, [url for _, url in links])
        text = LINK.sub("", text).rstrip() + "\n\n"
        new_links = {"Unreleased": f"{repo_url}/compare/{name}{form}{new_version}...HEAD",
                     new_version: (f"{repo_url}/compare/{name}{form}{previous}...{name}{form}{new_version}"
                                   if previous else f"{repo_url}/releases/tag/{name}{form}{new_version}")}
        for label, url in links:
            if label not in new_links and label.lower() != "unreleased":
                new_links[label] = url
        text += "\n".join(f"[{k}]: {v}" for k, v in new_links.items()) + "\n"
    changelog_path.write_text(text, encoding="utf-8")
    raw = manifest.read_text(encoding="utf-8")
    manifest.write_text(re.sub(r'("version"\s*:\s*")[^"]*(")', r"\g<1>" + new_version + r"\2", raw, count=1),
                        encoding="utf-8")
    changed = [str(manifest.relative_to(root)), str(changelog_path.relative_to(root))]
    market_path, market = marketplace(root)
    if market and any(p.get("name") == name and "version" in p for p in market.get("plugins", [])):
        raw = market_path.read_text(encoding="utf-8")
        pattern = r'("name"\s*:\s*"' + re.escape(name) + r'"[^{}]*?"version"\s*:\s*")[^"]*(")'
        market_path.write_text(re.sub(pattern, r"\g<1>" + new_version + r"\2", raw, count=1, flags=re.S),
                               encoding="utf-8")
        changed.append(str(market_path.relative_to(root)))
    readme = root / "README.md"
    if readme.is_file():
        lines = readme.read_text(encoding="utf-8").splitlines(keepends=True)
        hit = False
        for i, col in list(readme_rows([ln.rstrip("\n") for ln in lines], name)):
            parts = lines[i].split("|")  # parts[0] is the text before the first "|"
            cell = parts[col + 1]
            parts[col + 1] = cell.replace(cell.strip(), new_version) if cell.strip() else f" {new_version} "
            lines[i] = "|".join(parts)
            hit = True
        if hit:
            readme.write_text("".join(lines), encoding="utf-8")
            changed.append("README.md")
    return changed


def repo_web_url(root, known_links=()):
    """The web URL of the repository: from an existing changelog link, else from the git remote."""
    for link in known_links:
        m = re.match(r"(https://[^/]+/[^/]+/[^/]+)/(?:compare|releases)/", link)
        if m:
            return m.group(1)
    slug = github_slug(root)
    return f"https://github.com/{slug}" if slug else "https://github.com/OWNER/REPO"


def github_slug(root):
    """owner/repo when origin is on GitHub (or on the host in GH_HOST), else None."""
    url = git("remote", "get-url", "origin", cwd=root, check=False)
    hosts = ["github.com"] + ([os.environ["GH_HOST"]] if os.environ.get("GH_HOST") else [])
    for host in hosts:
        m = re.search(re.escape(host) + r"[:/](.+?)(?:\.git)?/?$", url)
        if m:
            return m.group(1)
    return None


def bump_check(root: pathlib.Path, base: str, head: str = "HEAD") -> int:
    errors = 0
    changed = changed_plugins(root, base, head)
    for name, rel, files in changed:
        manifest = f"{rel}.claude-plugin/plugin.json"
        old_raw = git("show", f"{base}:{manifest}", cwd=root, check=False)
        new_raw = ((root / manifest).read_text(encoding="utf-8") if head == "HEAD" and (root / manifest).is_file()
                   else git("show", f"{head}:{manifest}", cwd=root, check=False))
        old = json.loads(old_raw).get("version") if old_raw else None
        new = json.loads(new_raw).get("version") if new_raw else None
        if not new:
            continue  # the plugin folder is gone or has no manifest: the marketplace validation finds it
        if old and (not SEMVER.match(old) or not SEMVER.match(new) or parse_version(new) <= parse_version(old)):
            errors += 1
            print(f"ERROR {name}: {len(files)} changed file(s), but the version is {new} (was {old}). "
                  f"Raise the version in {manifest} and add a changelog entry.")
        else:
            print(f"OK    {name}: {old or 'new'} -> {new}")
    if not changed:
        print(f"OK    no plugin has a change that reaches the user since {base}")
    return 1 if errors else 0




def pr_body(dirs, notes):
    rows, parts = [], []
    for d in dirs:
        _, data = plugin_info(d)
        changelog = (d / "CHANGELOG.md").read_text(encoding="utf-8") if (d / "CHANGELOG.md").is_file() else ""
        rows.append(f"| {data['name']} | {data.get('version')} |")
        parts.append(f"### {data['name']} {data.get('version')}\n\n{newest_section(changelog, data.get('version', ''))}")
    body = "## Release\n\n| Plugin | Version |\n|--------|---------|\n" + "\n".join(rows) + "\n\n" + "\n\n".join(parts)
    return body + ("\n\n## Checks\n\n" + notes.strip() if notes.strip() else "") + "\n"


def open_pr(root, dirs, head, base, title, notes_file):
    head = head or git("rev-parse", "--abbrev-ref", "HEAD", cwd=root)
    base = base or default_branch(root).split("/", 1)[-1]
    infos = [plugin_info(d)[1] for d in dirs]
    title = title or "Release " + ", ".join(f"{i['name']} {i.get('version')}" for i in infos)
    notes = pathlib.Path(notes_file).read_text(encoding="utf-8") if notes_file else ""
    body_path = pathlib.Path(git("rev-parse", "--absolute-git-dir", cwd=root)) / BODY_FILE
    body_path.write_text(pr_body(dirs, notes), encoding="utf-8")
    print(f"BODY {body_path}")
    slug = github_slug(root)
    if not slug:  # gh cannot help, and a call would go to the wrong repository
        origin = git("remote", "get-url", "origin", cwd=root, check=False) or "(no origin)"
        print(f"NOT MADE: origin {origin} is not a GitHub repository.")
        print(f"Open the pull request on the host of origin: base {base}, head {head}, title \"{title}\", "
              f"body in {body_path}.")
        return 1
    out = subprocess.run(["gh", "pr", "create", "--repo", slug, "--base", base, "--head", head, "--title", title,
                          "--body-file", str(body_path)], cwd=root, capture_output=True, text=True)
    if out.returncode == 0:
        print(f"PR {out.stdout.strip().splitlines()[-1]}")
        return 0
    first_error = out.stderr.strip()[:300]
    payload = {"title": title, "head": head, "base": base, "body": body_path.read_text(encoding="utf-8")}
    out = subprocess.run(["gh", "api", "-X", "POST", f"repos/{slug}/pulls", "--input", "-", "--jq", ".html_url"],
                         input=json.dumps(payload), cwd=root, capture_output=True, text=True)
    if out.returncode == 0:
        print(f"PR {out.stdout.strip()} (gh pr create failed: {first_error}; gh api worked)")
        return 0
    print(f"NOT MADE: gh pr create gave: {first_error}")
    print(f"NOT MADE: gh api gave: {out.stderr.strip()[:300]}")
    print(f"Open the pull request in the browser: https://github.com/{slug}/compare/{base}...{head}?expand=1")
    return 1


def make_tags(root, dirs, push):
    """Tag the current version of each plugin at HEAD of the default branch. Push only with push=True."""
    default = default_branch(root)
    branch = default.split("/", 1)[-1] if default.startswith("origin/") else default
    current = git("rev-parse", "--abbrev-ref", "HEAD", cwd=root)
    if current != branch:
        raise SystemExit(f"HEAD is on {current}. Run: git checkout {branch} && git pull --ff-only")
    if git("status", "--porcelain", "--untracked-files=no", cwd=root):  # an untracked file is not in the tag
        raise SystemExit("The working tree has changes to tracked files. Commit or remove them first.")
    if default.startswith("origin/") and git("rev-parse", "HEAD", cwd=root) != git("rev-parse", default, cwd=root):
        raise SystemExit(f"HEAD is not equal to {default}. Run: git fetch origin && git pull --ff-only")
    form, made, errors = tag_form(root), [], 0
    for d in dirs:
        _, data = plugin_info(d)
        name, version = data["name"], data.get("version")
        changelog = (d / "CHANGELOG.md").read_text(encoding="utf-8") if (d / "CHANGELOG.md").is_file() else ""
        released = VERSION_HEADING.findall(changelog)
        if not version or not released or released[0][0] != version:
            errors += 1
            print(f"ERROR {name}: plugin.json has {version}, the newest changelog version is "
                  f"{released[0][0] if released else 'none'}. No tag.")
            continue
        tag = f"{name}{form}{version}"
        if git("rev-parse", "-q", "--verify", f"refs/tags/{tag}", cwd=root, check=False):
            print(f"EXISTS {tag}")
            continue
        git("tag", "-a", tag, "-m", f"{name} {version}", cwd=root)
        print(f"TAGGED {tag}")
        made.append(tag)
    if made and push:
        git("push", "origin", *made, cwd=root)
        print("PUSHED " + " ".join(made))
    elif made:
        print("Not pushed. To push, run: git push origin " + " ".join(made))
    return 1 if errors else 0


def apply_pairs(items):
    if len(items) % 2:
        raise SystemExit("Give pairs: <plugin dir> <version> [<plugin dir> <version> ...].")
    pairs = list(zip(items[::2], items[1::2]))
    for _, version in pairs:
        parse_version(version)
    return pairs


def print_status(result):
    print(f"Plugin:   {result['plugin']} {result['version']} ({result['folder']})")
    print(f"Last tag: {result['last_tag'] or 'none'} (tag form {result['tag_form']})")
    for line in result["commits_since_last_tag"]:
        print(f"Commit    {line}")
    for section, entries in result["unreleased"].items():
        print(f"Unreleased {section}: {len(entries)}")
    if result["proposed_bump"]:
        print(f"Proposed: {result['proposed_bump']} -> {result['proposed_version']} ({result['reason']})")
    else:
        print(f"Proposed: nothing to release ({result['reason']}) Write the entries from the commits.")
    for problem in result["problems"]:
        print(f"PROBLEM   {problem}")
    print(f"{len(result['problems'])} problem(s)\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.add_argument("plugin_dirs", nargs="*")
    s.add_argument("--json", action="store_true")
    a = sub.add_parser("apply")
    a.add_argument("items", nargs="+", metavar="DIR VERSION")
    a.add_argument("--date", default=datetime.date.today().isoformat())
    b = sub.add_parser("bump-check")
    b.add_argument("--base", help="default: origin/$GITHUB_BASE_REF in a pull request, else the default branch")
    b.add_argument("--head", default="HEAD")
    p = sub.add_parser("pr")
    p.add_argument("plugin_dirs", nargs="*")
    p.add_argument("--head")
    p.add_argument("--base")
    p.add_argument("--title")
    p.add_argument("--notes-file", help="Markdown with the check and test results")
    t = sub.add_parser("tag")
    t.add_argument("plugin_dirs", nargs="+")
    t.add_argument("--push", action="store_true")
    args = parser.parse_args()
    root = repo_root(pathlib.Path.cwd())

    if args.cmd == "status":
        results = [status(d) for d in plugin_dirs_or_changed(root, args.plugin_dirs)]
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            for result in results:
                print_status(result)
        return 1 if any(r["problems"] for r in results) else 0
    if args.cmd == "apply":
        date = args.date
        datetime.date.fromisoformat(date)
        for folder, version in apply_pairs(args.items):
            for path in apply(pathlib.Path(folder).resolve(), version, date):
                print(f"CHANGED {path}")
        return 0
    if args.cmd == "bump-check":
        base = args.base or (f"origin/{os.environ['GITHUB_BASE_REF']}" if os.environ.get("GITHUB_BASE_REF")
                             else default_branch(root))
        return bump_check(root, base, args.head)
    if args.cmd == "tag":
        return make_tags(root, [pathlib.Path(d).resolve() for d in args.plugin_dirs], args.push)
    return open_pr(root, plugin_dirs_or_changed(root, args.plugin_dirs), args.head, args.base, args.title,
                   args.notes_file)


if __name__ == "__main__":
    sys.exit(main())
