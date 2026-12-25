#!/usr/bin/env python3
"""sitepublish: the publish step of doc-site. The workflows of the repository, and the privacy pass before the first push.

Usage:
    python3 sitepublish.py --site docs-site --site-url URL [--profile manual|developer] [--static --pages docs/manual
                           --meta docs/_meta/manual] [--repo .] [--dry-run] [--force]
    python3 sitepublish.py --privacy [--repo .] [--site docs-site] [--allow-email ADDRESS]

Write mode renders assets/publish/check.yml.tmpl and deploy.yml.tmpl into .github/workflows/ of the repository
(references/publish.md). check.yml runs on each pull request to main; deploy.yml runs the same checks on a push to main
and then publishes dist/ with GitHub Pages. The checks are doccheck, the unit tests of the repository, the build (a
missing file stops it), sitecheck.py (A7 links and anchors, A43 root-absolute links outside the base path, A44 local
paths), and pagecheck.py. The static profile (--static) builds with build_site.py, so the script also copies the
checkers into scripts/ of the site. An existing workflow needs --force.

Privacy mode (--privacy) reads the files that a push sends (git ls-files and the untracked files that git does not
ignore) and the commits that are not on the remote yet. An error: an absolute local path (/home/name/, /Users/name/,
C:\\Users\\), a commit or the git config with an email address that is not a noreply address, an image that a page
shows but git does not track, or a workflow or script that calls ImageMagick (CI has no ImageMagick: commit the scaled
images). A warning: an HTML comment in a page (an internal note), and an email address in a pushed file (--allow-email
allows one). Python standard library only. Exit code: 0 pass, 1 findings with an error, 2 bad usage.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
STATIC_SCRIPTS = ("build_site.py", "scaffold_pages.py", "scaffold_plan.py", "site_markdown.py", "site_search.py",
                  "site_html.py", "site_theme.py", "site_build_meta.py", "site_variant.py", "sitetokens.py", "foreignset.py",
                  "sitecheck.py", "sitecheck_rules.py", "sitecheck_nav.py", "sitecheck_css.py", "sitecheck_structure.py",
                  "pngcheck.py", "doccheck.py", "mdxstrip.py", "pagecheck.py", "pagecheck_rules.py", "pagecheck_readers.py",
                  "pagecheck_voice.py", "pagecheck_content.py", "pagecheck_states.py", "pagecheck_i18n.py",
                  "pagecheck_foreign.py")
LOCAL = re.compile(r"(?<![\w/.-])(/home/[\w.-]+/|/Users/[\w.-]+/|[A-Za-z]:\\{1,2}Users\\{1,2})")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
NOREPLY = re.compile(r"@users\.noreply\.github\.com$|^noreply@|@noreply\.", re.I)
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
MAGICK = re.compile(r"\b(magick|convert\s+\S+\.(?:png|jpe?g|webp)|mogrify)\b")
TEXT = {".md", ".mdx", ".py", ".json", ".yml", ".yaml", ".toml", ".mjs", ".js", ".ts", ".astro", ".css", ".html", ".txt", ".svg"}


def git(repo: pathlib.Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else ""


def render(name: str, values: dict) -> str:
    text = (ASSETS / "publish" / name).read_text(encoding="utf-8")
    text = re.sub(r"@@(\w+)@@", lambda m: values.get(m.group(1), m.group(0)), text)
    if left := re.findall(r"@@\w+@@", text):
        raise ValueError(f"{name}: no value for {', '.join(sorted(set(left)))}")
    return text


def values(args) -> dict:
    versions = json.loads((ASSETS / "versions.json").read_text(encoding="utf-8"))
    out = {"SITE_DIR": args.site, "PROFILE": args.profile, "SITE_URL": args.site_url,
           "PAGECHECK_PROFILE": "end-user" if args.profile == "manual" else "developer"}
    for name, pin in versions["actions"].items():
        key = name.split("/")[-1].upper().replace("-", "_")
        out[f"SHA_{key}"], out[f"VER_{key}"] = pin["sha"], pin["version"]
    if args.static:
        out["SETUP"] = ""
        out["PAGES_DIR"] = args.pages
        out["BUILD"] = (f"python3 {args.site}/scripts/build_site.py --pages {args.pages} --meta {args.meta} --out {args.site} "
                        f"--profile {args.profile} --site-url {args.site_url} --force")
    else:
        out["SETUP"] = ("      - uses: actions/setup-node@" + out["SHA_SETUP_NODE"] + " # " + out["VER_SETUP_NODE"] + "\n"
                        "        with:\n          node-version: '24'\n          cache: npm\n"
                        f"          cache-dependency-path: {args.site}/package-lock.json\n"
                        f"      - name: Install the pinned packages\n        run: npm ci --prefix {args.site}\n")
        out["PAGES_DIR"] = f"{args.site}/src/content/docs"
        out["BUILD"] = f"npm run build --prefix {args.site}"
    return out


def write(args) -> tuple[int, list[str]]:
    repo = pathlib.Path(git(pathlib.Path(args.repo), "rev-parse", "--show-toplevel").strip() or args.repo)
    target = repo / ".github" / "workflows"
    files = {target / "check.yml": render("check.yml.tmpl", values(args)),
             target / "deploy.yml": render("deploy.yml.tmpl", values(args))}
    lines = [f"{'would write' if args.dry_run else 'write'}: {p}" for p in files]
    if exists := [p for p in files if p.exists() and not args.force]:
        return 2, [f"sitepublish: {p} exists: give --force to replace it" for p in exists]
    if args.dry_run:
        return 0, lines
    target.mkdir(parents=True, exist_ok=True)
    for path, text in files.items():
        path.write_text(text, encoding="utf-8")
    if args.static:
        scripts = repo / args.site / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        for name in STATIC_SCRIPTS:
            if (HERE / name).is_file():
                shutil.copyfile(HERE / name, scripts / name)
        lines.append(f"copied {len(STATIC_SCRIPTS)} checker scripts to {scripts}")
    return 0, lines


def pushed_files(repo: pathlib.Path) -> list[pathlib.Path]:
    names = git(repo, "ls-files", "--cached", "--others", "--exclude-standard").splitlines()
    return [repo / n for n in names if (repo / n).is_file()]


def privacy(args) -> tuple[int, list[str]]:
    repo = pathlib.Path(args.repo).resolve()
    if not git(repo, "rev-parse", "--git-dir"):
        return 2, [f"sitepublish: {repo} is not a Git repository"]
    errors, warnings = [], []
    allowed = {a.lower() for a in args.allow_email}
    files = pushed_files(repo)
    tracked = set(git(repo, "ls-files").splitlines())
    for f in files:
        rel = f.relative_to(repo).as_posix()
        if f.suffix not in TEXT or f.stat().st_size > 2_000_000:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if m := LOCAL.search(text):
            errors.append(f"{rel}:{text.count(chr(10), 0, m.start()) + 1}: an absolute local path '{m.group(1)}': use a relative path")
        if f.suffix in (".yml", ".yaml", ".py", ".sh", ".mjs") and (m := MAGICK.search(text)):
            errors.append(f"{rel}: '{m.group(1)}' calls ImageMagick: CI has no ImageMagick, so commit the scaled images")
        for m in EMAIL.finditer(text):
            if m.group(0).lower() not in allowed and not NOREPLY.search(m.group(0)) and not m.group(0).endswith((".png", ".svg")):
                warnings.append(f"{rel}: the email address '{m.group(0)}' goes public with the push (--allow-email allows it)")
                break
        if f.suffix in (".md", ".mdx"):
            if "<!--" in text:
                warnings.append(f"{rel}: an HTML comment: remove an internal note before the push")
            for src in IMAGE.findall(text):
                if re.match(r"^(https?:|data:|/)", src):
                    continue
                img = (f.parent / src.split("#")[0]).resolve()
                if img.is_file() and img.is_relative_to(repo) and img.relative_to(repo).as_posix() not in tracked:
                    errors.append(f"{rel}: the image {src} is not in git: commit the scaled image")
    upstream = git(repo, "rev-parse", "--abbrev-ref", "@{u}").strip()
    log = git(repo, "log", "--format=%ae %ce", f"{upstream}..HEAD" if upstream else "HEAD").split()
    me = git(repo, "config", "user.email").strip()
    for address in sorted(set(log + ([me] if me else []))):
        if not NOREPLY.search(address) and address.lower() not in allowed:
            errors.append(f"git: the commit email '{address}' is not a noreply address: set user.email to the noreply "
                          "address of the owner, and rewrite the commits that are not pushed yet")
    lines = [f"ERROR {e}" for e in errors] + [f"WARNING {w}" for w in warnings]
    lines.append(f"sitepublish: {len(errors)} errors, {len(warnings)} warnings | files={len(files)}")
    return (1 if errors else 0), lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default="docs-site")
    ap.add_argument("--site-url", default="")
    ap.add_argument("--profile", choices=["manual", "developer"], default="manual")
    ap.add_argument("--static", action="store_true")
    ap.add_argument("--pages", default="docs/manual")
    ap.add_argument("--meta", default="docs/_meta/manual")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--privacy", action="store_true")
    ap.add_argument("--allow-email", action="append", default=[])
    args = ap.parse_args(argv)
    if not args.privacy and not re.match(r"^https://", args.site_url):
        print("sitepublish: give --site-url https://... (the URL of the published site)", file=sys.stderr)
        return 2
    try:
        code, lines = privacy(args) if args.privacy else write(args)
    except ValueError as e:
        code, lines = 2, [f"sitepublish: {e}"]
    for line in lines:
        print(line, file=sys.stderr if code == 2 else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
