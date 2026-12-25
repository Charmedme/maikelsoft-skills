"""site_build_meta: the nav data, the meta files, and the sub-path of build_site.py (doc-site, static profile).

- news_of: the last entries of the what's new page for the start page.
- neighbours: previous and next in the order of the sidebar; a page of a track links to the next page of its track.
- write_meta: nav.json (with the tracks of plan.md and the version of an old build), sitecheck.json, tokens.css,
  and tokens.json. The paths in sitecheck.json are relative to the folder of sitecheck.json (site_path).
- rebase: a site URL with a sub-path (https://owner.example.io/repo/) puts each root-absolute URL of the built
  files under that path, so the site works under /repo/ (check A43).
Python standard library only.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
from urllib.parse import urlsplit

import scaffold_plan as plan
import site_markdown as smd
import site_variant as svariant
import sitetokens


def news_of(pages: dict) -> list[tuple[str, str, str]]:
    """The last 3 entries of the what's new page: (heading, first sentence, link)."""
    page = next((p for p in pages.values() if p.front.get("type") in ("whats-new", "changelog")), None)
    if page is None:
        return []
    out = []
    for m in re.finditer(r"^##\s+(.+)\n+(.+)", page.md, re.MULTILINE):
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m.group(2)).replace("**", "").replace("\x60", "").strip()
        first = re.split(r"(?<=[.!?])\s", text)[0].rstrip(".")
        out.append((m.group(1).strip(), first, page.route + "#" + smd.slug(m.group(1))))
    return out[:3]



def neighbours(groups: list[dict], readers: dict, route: str):
    """Previous and next in the order of the sidebar, inside the pages of one reader (a child or an adult)."""
    group_of = {i["link"]: g["label"] for g in groups for i in g["items"]}
    if route not in group_of:
        return None, None, ""
    child = readers.get(group_of[route]) == "child"
    order = [(i["link"], i["label"]) for g in groups for i in g["items"] if (readers.get(g["label"]) == "child") == child]
    k = [r for r, _ in order].index(route)
    return (order[k - 1] if k else None), (order[k + 1] if k + 1 < len(order) else None), group_of[route]


def track_next(nxt, tracks: dict, route: str, labels: dict):
    """The next link of a page: the next page of its track (A41), else the next page of the sidebar."""
    step = tracks.get(route) or {}
    if step.get("next") and step["next"] in labels:
        return (step["next"], labels[step["next"]])
    return nxt



def pages_by(pages: dict, route: str):
    return next(p for p in pages.values() if p.route == route)


def site_path(path: pathlib.Path, out: pathlib.Path) -> str:
    """A path for sitecheck.json: relative to the site folder (--out, the folder of sitecheck.json), or absolute
    when the two folders have no common folder below the root."""
    a, b = path.resolve(), out.resolve()
    common = pathlib.Path(os.path.commonpath([a, b]))
    return os.path.relpath(a, b).replace(os.sep, "/") if common != pathlib.Path(common.anchor) else a.as_posix()


def tokens_css(args, themes: dict) -> str:
    """tokens.css of the base design, or of the variant of --variant."""
    if args.variant:
        return svariant.tokens_css(args.variant, args.profile, args.design)
    return sitetokens.tokens_css(themes, args.profile, "inter", args.design)


def write_meta(args, themes: dict, groups: list[dict], nav: dict, title: str = "") -> None:
    """nav.json, sitecheck.json (the keys of build_site.py; other keys stay), tokens.css, and tokens.json.
    The paths in sitecheck.json are relative to its folder (site_path)."""
    out = args.out
    data = {"groups": groups, "readers": nav["readers"], "planned": nav["planned"], "tracks": nav.get("tracks", {})}
    if nav.get("version"):
        data["version"] = nav["version"]
    (out / "nav.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    cfg_file = out / "sitecheck.json"
    cfg = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.is_file() else {"exclude": {}}
    if title:
        cfg["site_title"] = title  # A4 counts the page part of the tab title, before " | <site title>"
    cfg.pop("version", None)
    if nav.get("version"):
        cfg["version"] = nav["version"]  # A42: the banner of an old build
    if nav["plan"]:
        cfg["plan"] = site_path(nav["plan"], out)
        cfg["templates"] = plan.templates(plan.rows(nav["plan"].read_text(encoding="utf-8")))
        task_test = nav["plan"].parent / "task-test.md"
        if task_test.is_file():
            cfg["task_test"] = site_path(task_test, out)
    cfg_file.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "tokens.css").write_text(tokens_css(args, themes), encoding="utf-8")
    data = svariant.tokens_json(args.variant, args.profile) if args.variant else sitetokens.tokens_json(themes, args.profile, "inter", args.design)
    (out / "tokens.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")



def base_path(site_url: str) -> str:
    """The path of the site URL with a slash at both ends: '/' or '/repo/'."""
    path = urlsplit(site_url or "").path.strip("/")
    return f"/{path}/" if path else "/"


ROOT_URL = re.compile(r"""((?:href|src|action|poster)=["']|url\(["']?|import\(["']|"u":")/(?!/)""")
SRCSET = re.compile(r"""(srcset=["'])([^"']*)""")


def rebase(dist: pathlib.Path, base: str) -> int:
    """Put each root-absolute URL of the HTML, CSS, JS, and the search index under base. Return the count of files."""
    if base == "/":
        return 0
    count = 0
    for f in dist.rglob("*"):
        if f.suffix not in (".html", ".css", ".js", ".json") or not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        new = ROOT_URL.sub(lambda m: m.group(1) + base, text)
        new = SRCSET.sub(lambda m: m.group(1) + re.sub(r"(^|,\s*)/(?!/)", lambda n: n.group(1) + base, m.group(2)), new)
        if new != text:
            f.write_text(new, encoding="utf-8")
            count += 1
    return count
