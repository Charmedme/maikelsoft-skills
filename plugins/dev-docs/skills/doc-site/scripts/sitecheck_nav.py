"""sitecheck_nav: check A29 of sitecheck.py (doc-site): the sidebar follows plan.md.

It also reads the search words of the question set of task-test.md for check B16 of sitebrowse.py.

The groups of the sidebar and the pages in each group must have the order and the sections of
the rows of plan.md (lesson 3). The check reads the sidebar of the built start page (Starlight and
build_site.py: the list "top-level" in the sidebar) and the table Pages of plan.md. A page of plan.md that
is not in the sidebar (a draft in a release build, or no page yet) is not an error. The path of
plan.md comes from --plan or from the key "plan" of sitecheck.json (relative to the site folder).
Python standard library only.
"""
from __future__ import annotations

import html as html_lib
import pathlib
import re
from urllib.parse import urlsplit

GROUP = re.compile(r'<span class="large"[^>]*>(.*?)</span>|<a\b[^>]*href="([^"]+)"|(</details>)', re.DOTALL)
# A section of plan.md with 2 or more pages is a group of the sidebar (scaffold_plan.MIN_GROUP). A top-level link
# passes A29 only for a section of one page.


def sidebar(page_html: str) -> list[tuple[str, str]]:
    """Return (group label, link path) for each link of the sidebar, in order."""
    start = page_html.find('<ul class="top-level"')
    if start < 0:
        return []
    ends = [e for e in (page_html.find("</sl-sidebar-state-persist>", start), page_html.find("</nav>", start)) if e > 0]
    block = page_html[start:min(ends) if ends else None]  # Starlight: the persist element; build_site.py: the nav
    out, group = [], ""
    for m in GROUP.finditer(block):
        if m.group(3):  # the end of a group: a link after it is on the top level
            group = ""
        elif m.group(1) is not None:
            group = html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        else:
            path = urlsplit(html_lib.unescape(m.group(2))).path
            out.append((group, path if path.endswith("/") else path + "/"))
    return out


def plan_rows(text: str) -> list[tuple[str, str]]:
    """Return (section, page path) for each row of the table Pages, except the start page."""
    rows, header, inside = [], None, False
    for line in text.splitlines():
        if line.startswith("## "):
            inside, header = line[3:].strip() == "Pages", None
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("\x60") for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        row = dict(zip(header, cells))
        path = re.sub(r"\.(md|mdx)$", "", row.get("path", "")).strip("/")
        path = re.sub(r"(^|/)index$", "", path)
        if path and row.get("type") != "start":
            rows.append((row.get("section", ""), "/" + path + "/"))
    return rows


def check_order(page_html: str, plan_text: str, base: str = "/") -> list[tuple[int, str, str, str]]:
    """A29: the sidebar groups and links have the order and the sections of plan.md."""
    plan = plan_rows(plan_text)
    want = {path: (i, section) for i, (section, path) in enumerate(plan)}
    size = {s: sum(1 for x, _ in plan if x == s) for s, _ in plan}
    found, last = [], -1
    for group, path in sidebar(page_html):
        local = "/" + path[len(base):] if path.startswith(base) else path
        if local not in want:
            continue
        index, section = want[local]
        if section and group != section and not (group == "" and size[section] == 1):
            found.append((0, "error", "A29", f"The sidebar puts {local} in the group '{group}', plan.md in '{section}'"))
        if index < last:
            found.append((0, "error", "A29", f"The sidebar puts {local} after a page that comes later in plan.md"))
        last = max(last, index)
    return found


def check_plan(root: pathlib.Path, config: dict, plan_arg: str, base: str, add) -> None:
    """Run A29 when plan.md is known: --plan, else the key plan of sitecheck.json."""
    rel = plan_arg or config.get("plan", "")
    if not rel:
        return
    plan = pathlib.Path(rel) if plan_arg else config_path(root, config, rel)
    if not plan.is_file():
        add(str(plan), 0, "error", "A29", f"plan.md is not found at {plan} (the key plan of sitecheck.json is relative to "
                                          "the folder of sitecheck.json): give --plan, or fix the key")
        return
    # The start page first; an old start page with the splash template has no sidebar.
    for page in [root / "index.html", *sorted(root.rglob("index.html"))]:
        text = page.read_text(encoding="utf-8", errors="replace")
        if '<ul class="top-level"' in text:
            for line, sev, rule, msg in check_order(text, plan.read_text(encoding="utf-8"), base):
                add(page.relative_to(root).as_posix(), line, sev, rule, msg)
            return


def config_dir(root: pathlib.Path, cfg: dict) -> pathlib.Path:
    """The folder of sitecheck.json (key _dir, set by the script that read it), else the site folder. A path of
    sitecheck.json is relative to it; an absolute path stays."""
    return pathlib.Path(cfg.get("_dir") or root.parent)


def config_path(root: pathlib.Path, cfg: dict, rel: str) -> pathlib.Path:
    """A path of sitecheck.json, relative to its folder. A site folder that moved after the scaffold keeps a path that
    no longer resolves: then the part from docs/_meta/ on is tried under each folder above the site folder."""
    path = config_dir(root, cfg) / rel
    if path.is_file() or "docs/_meta/" not in rel.replace("\\", "/"):
        return path
    tail = "docs/_meta/" + rel.replace("\\", "/").split("docs/_meta/", 1)[1]
    for folder in [config_dir(root, cfg), *config_dir(root, cfg).resolve().parents]:
        if (folder / tail).is_file():
            return folder / tail
    return path


def _task_test(root: pathlib.Path, cfg: dict, given: str) -> pathlib.Path | None:
    path = pathlib.Path(given) if given else (config_path(root, cfg, cfg["task_test"]) if cfg.get("task_test") else None)
    return path if path is not None and path.is_file() else None


def task_synonyms(root: pathlib.Path, cfg: dict, given: str) -> list[tuple[str, str]]:
    """(synonym, word) for each synonym of the table Synonyms of task-test.md (columns word, synonyms)."""
    path = _task_test(root, cfg, given)
    out, header, inside = [], None, False
    for line in path.read_text(encoding="utf-8").splitlines() if path else []:
        if line.startswith("## "):
            inside, header = line[3:].strip() == "Synonyms", None
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif not all(set(c) <= set("-: ") for c in cells):
            row = dict(zip(header, cells))
            word = (row.get("word") or "").strip()
            if (row.get("lang") or "").strip():  # a row of a second language: B17 types the questions of the source
                continue
            out += [(s.strip(), word) for s in (row.get("synonyms") or "").split(",") if s.strip() and word]
    return out


def task_searches(root: pathlib.Path, cfg: dict, given: str) -> list[tuple[str, str, str]]:
    """(search, answer page route) for each question with an answer page and each search word of the
    question set of task-test.md, with the severity of no hit: a search word is an error, the
    whole question a warning (Pagefind finds a page only when it has each word of the search)."""
    path = _task_test(root, cfg, given)
    if path is None:
        return []
    out, header, inside = [], None, False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside, header = line[3:].strip() in ("Questions", "Question set"), None
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif not all(set(c) <= set("-: ") for c in cells):
            row = dict(zip(header, cells))
            page = re.sub(r"\.(md|mdx)$", "", (row.get("answer_page") or row.get("answer page") or "").strip())
            page = "/" + re.sub(r"(^|/)index$", "", page).strip("/") + "/" if page and page != "none" else ""
            if row.get("question") and page:
                out.append((row["question"], page, "warning"))
            out += [(q.strip(), page, "error") for q in (row.get("search") or "").split(",") if q.strip()]
    return out


MENU_LINK = re.compile(r'<a href="([^"#?]+)"[^>]*>\s*(?:<span[^>]*>)?([^<]+)<')


def _menu_links(page_html: str) -> list[tuple[str, str]]:
    """(path, label) of each link of the sidebar and of the breadcrumb."""
    out = []
    for start_mark in ('<ul class="top-level"', 'class="ds-breadcrumb"'):
        start = page_html.find(start_mark)
        if start >= 0:
            end = page_html.find("</nav>", start)
            out += [(urlsplit(html_lib.unescape(h)).path, html_lib.unescape(t).strip())
                    for h, t in MENU_LINK.findall(page_html[start:end if end > 0 else None])]
    return out


def check_ui_language(site, add) -> None:
    """A37: on a page of a second language, a menu or breadcrumb link to a translated page shows the title of that
    page, not the label of the source language (reviews A and C of run 2: the English menu was half Dutch)."""
    seen = set()  # one finding for each link, not one on each page that shows the menu
    for rel in sorted(site.pages):
        lang = site.locale(rel)
        source = site.key(rel)
        if lang == site.root_lang or source == rel or source not in site.pages:
            continue
        html = (site.root / rel).read_text(encoding="utf-8", errors="replace")
        mine, src_title = site.pages[rel].title.split(" | ")[0].strip(), site.pages[source].title.split(" | ")[0].strip()
        own_page = "data-pagefind-body" in html or 'name="doc-type" content="overview"' in html  # a fallback page has neither
        if mine == src_title and own_page and not rel.endswith("404/index.html"):
            add(rel, 0, "error", "A37", f"The page has the title of the source language ('{mine}'): give it its own title")
        own = _menu_links(html)
        theirs = dict(_menu_links((site.root / source).read_text(encoding="utf-8", errors="replace")))
        for path, label in own:
            target = path.removeprefix(site.base).strip("/")
            target = (target + "/index.html") if target else "index.html"
            page = site.pages.get(target)
            src_path = site.base + site.key(target).removesuffix("index.html")
            title = page.title.split(" | ")[0].strip() if page else ""
            if page and site.locale(target) == lang and target != f"{lang}/index.html" and theirs.get(src_path) == label and title and title != label \
                    and (path, label) not in seen:
                seen.add((path, label))
                add(rel, 0, "error", "A37", f"The link to {path} shows '{label}', the label of the source language: "
                                            f"give it the title of the page ('{title}')")
