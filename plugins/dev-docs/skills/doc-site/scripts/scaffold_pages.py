"""scaffold_pages: the sidebar, the start page, the 404 page, and the sample pages of scaffold.py.

The texts of the start page and the 404 page are in ../assets/pages/start.json. A sample
set is in ../assets/samples/<profile>/<lang>/: the pages as <path>.md.tmpl and the data of
the start page (task path, cards, news) in start.json. Python standard library only.
"""
from __future__ import annotations

import json
import pathlib
import re
import unicodedata

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
# Section folders and labels in order (concept 4.1 and 4.2): (folder by source language, nl, en).
SECTIONS = {
    "manual": [
        ({"nl": "zo-werkt-het", "en": "how-it-works"}, "Zo werkt het", "How it works"),
        ({"nl": "aan-de-slag", "en": "get-started"}, "Aan de slag", "Get started"),
        ({"nl": "processen", "en": "processes"}, "Processen", "Processes"),
        ({"nl": "taken", "en": "tasks"}, "Taken", "Tasks"),
        ({"nl": "beheer", "en": "administration"}, "Beheer", "Administration"),
        ({"nl": "naslag", "en": "reference"}, "Naslag", "Reference"),
        ({"nl": "problemen-oplossen", "en": "troubleshooting"}, "Problemen oplossen", "Troubleshooting"),
        ({"nl": "wat-is-er-nieuw", "en": "whats-new"}, "Wat is er nieuw", "What is new"),
        ({"nl": "over", "en": "about"}, "Over deze handleiding", "About this manual"),
    ],
    "developer": [
        ({"nl": "aan-de-slag", "en": "get-started"}, "Aan de slag", "Get started"),
        ({"nl": "concepten", "en": "concepts"}, "Concepten", "Concepts"),
        ({"nl": "handleidingen", "en": "guides"}, "Handleidingen", "Guides"),
        ({"nl": "api-naslag", "en": "api-reference"}, "API-naslag", "API reference"),
        ({"nl": "sdks", "en": "sdks"}, "SDK's", "SDKs"),
        ({"nl": "fouten-en-limieten", "en": "errors-and-limits"}, "Fouten en limieten", "Errors and limits"),
        ({"nl": "wijzigingen", "en": "changelog"}, "Wijzigingen", "Changelog"),
        ({"nl": "migratiehandleidingen", "en": "migration-guides"}, "Migratiehandleidingen", "Migration guides"),
        ({"nl": "ondersteuning", "en": "support"}, "Ondersteuning", "Support"),
    ],
}


def slug(text: str) -> str:
    """Lower case, ASCII, words joined by "-" (concept 4.5)."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-") or "site"


def url(path: str) -> str:
    """Turn a content path of plan.md (taken/x.md, en/taken/index.mdx) into a site URL."""
    path = re.sub(r"\.(md|mdx)$", "", path.strip().strip("/"))
    path = re.sub(r"(^|/)index$", "", path)
    return "/" + (path + "/" if path else "")


def table(text: str, heading: str) -> list[dict[str, str]]:
    """Return the rows of the first Markdown table after "## <heading>" as dicts."""
    rows, header, inside = [], None, False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line[3:].strip() == heading
            header = None
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("\x60") for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif not all(set(c) <= set("-: ") for c in cells):
            rows.append(dict(zip(header, cells)))
    return rows


def texts(profile: str, lang: str, pronoun: str = "je") -> dict:
    """The texts of start.json. Dutch with pronoun "u" takes the formal texts of the key nl_u over nl."""
    data = json.loads((ASSETS / "pages" / "start.json").read_text(encoding="utf-8"))[profile]
    result = dict(data.get(lang) or data["en"])  # a third language starts with the English texts until its translation
    if lang == "nl" and pronoun == "u":
        result.update(data.get("nl_u", {}))
    return result


def default_title(profile: str, lang: str, product: str) -> str:
    return texts(profile, lang)["site_title"].replace("@@PRODUCT@@", product)


def sidebar(profile: str, langs: list[str], content: pathlib.Path, planned: set[pathlib.Path]) -> list[dict]:
    """One group per section folder that has pages on disk or in the plan, in the order of the profile."""
    source = langs[0]
    used = {p.relative_to(content).parts[0] for p in planned if content in p.parents and len(p.relative_to(content).parts) > 1}
    if content.is_dir():
        used |= {d.name for d in content.iterdir() if d.is_dir() and d.name not in langs}
    groups, known = [], set()
    for folders, label_nl, label_en in SECTIONS[profile]:
        folder = folders[source]
        known.add(folder)
        if folder not in used:
            continue
        labels = {"nl": label_nl, "en": label_en}
        group = {"label": labels[source], "items": [{"autogenerate": {"directory": folder}}]}
        if len(langs) > 1:
            group["translations"] = {langs[1]: labels[langs[1]]}
        groups.append(group)
    for folder in sorted(used - known):
        groups.append({"label": folder.replace("-", " ").capitalize(), "items": [{"autogenerate": {"directory": folder}}]})
    return groups


def samples(profile: str, lang: str, content: pathlib.Path) -> dict[pathlib.Path, str]:
    """Return {target: template text} of the sample set of the profile in the source language."""
    folder = ASSETS / "samples" / profile / lang
    if not folder.is_dir():
        raise ValueError(f"no sample set for profile {profile} in language {lang}")
    return {content / src.relative_to(folder).as_posix().removesuffix(".tmpl"): src.read_text(encoding="utf-8")
            for src in sorted(folder.rglob("*.tmpl"))}


def start_data(profile: str, lang: str, with_samples: bool) -> dict:
    """The task path, cards, and news of the sample set, or an empty start page without samples."""
    if not with_samples:
        return {}
    return json.loads((ASSETS / "samples" / profile / lang / "start.json").read_text(encoding="utf-8"))


def _front(title: str, description: str, values: dict[str, str], audience: str, extra: str = "") -> str:
    # No splash template: the start page and the 404 page keep the header menu and the sidebar (B6).
    return (f"---\ntitle: {_yaml(title)}\ndescription: {_yaml(description)}\ntype: start\n"
            f"owner: {_yaml(values.get('OWNER') or 'Docs')}\nlast_validated: {values['TODAY']}\naudience: {audience}\n"
            f"status: draft\ntableOfContents: false\n{extra}---\n\n")


def _yaml(value: str) -> str:
    """Quote a front-matter value when plain YAML would misread it (a colon, a hash)."""
    return json.dumps(value, ensure_ascii=False) if re.search(r": |#|^[\[{&*!|>'\"%@\x60]", value) else value


def _js(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _imports(prefix: str, names: list[str]) -> str:
    up = "../" * (prefix.count("/") + 1)
    return "".join(f"import {n} from '{up}components/{n}.astro';\n" for n in names) + "\n"


def _href(prefix: str, path: str) -> str:
    return path if path.startswith(("http", "mailto:")) else prefix + path.lstrip("/")


def _fill(text: str, values: dict[str, str]) -> str:
    for key, value in values.items():
        text = text.replace(f"@@{key}@@", value)
    return text


def _links(items: list[dict], prefix: str) -> list[dict]:
    return [{**item, "href": _href(prefix, item["href"])} if item.get("href") else item for item in items]


def start_page(profile: str, lang: str, title: str, values: dict[str, str], data: dict, prefix: str,
               pronoun: str = "je") -> str:
    """Render index.mdx: the manual start page or the developer landing page (design.md, section 8)."""
    t = {k: _fill(v, values) for k, v in texts(profile, lang, pronoun).items()}
    loc = data.get(lang) or data
    cards = [{**c, "links": _links(c.get("links", []), prefix)} for c in _links(loc.get("cards", []), prefix)]
    news, steps = _links(loc.get("news", []), prefix), _links(loc.get("steps", []), prefix)
    audience = "developer" if profile == "developer" else "end-user"
    own = (data.get("start") or {}).get("description", "")
    values = {**values, "OWNER": values.get("OWNER") or (data.get("start") or {}).get("owner", "")}
    page = _front(title, own if 100 <= len(own) <= 160 else t["description"], values, audience)
    if profile == "manual":
        start = data.get("start") or {}
        lead = start.get("lead") or t["lead"]
        if start.get("cards"):
            cards = [{**c, "links": c.get("links", [])} for c in start["cards"]]
        names = ["StartHero", "CardGrid", "Card", "TopicList", "HelpLine", "WhatsNew"]
        page += _imports(prefix, names)
        hero = start.get("hero")
        if hero:
            up = "./" if prefix == "/" else "../"  # the image of index.md is in the source language folder
            page = page.rstrip("\n") + f"\nimport heroImage from '{up}{hero['src'].lstrip('./')}';\n\n"
        picture = f" picture={{heroImage}} pictureAlt={_js(hero.get('alt', ''))}" if hero else ""
        picture += f" caption={_js(hero['caption'])}" if hero and hero.get("caption") else ""
        page += (f"<StartHero title={_js(title)} product={_js(values['PRODUCT'])} lead={_js(lead)} "
                 f"search={_js(t['search'])} design={_js(data.get('design', 'calm'))}{picture} "
                 + (f"pathLabel={_js(t['path_label'])} steps={{{_js(steps)}}} " if steps else "")  # no label without steps
                 + "/>\n\n")
        page += f"## {start.get('choose') or t['choose']}\n\n"
        if cards:
            page += "<CardGrid>\n" + "".join(
                f"\t<Card title={_js(c['title'] or t['choose'])} icon={_js(c.get('icon', 'users'))} tone={{{i % 2 + 1}}} "
                f"links={{{_js(c['links'])}}} />\n" for i, c in enumerate(cards)) + "</CardGrid>\n\n"
        # The main topics: an H2, the summary, and its "read on" link (owner, run 1), two columns from 800 px.
        # They replace the list "Alle onderwerpen": both on one page made it 4351 px high at 390 px (review C, run 1).
        blocks = []
        for topic in start.get("topics", []):
            links = "".join(f"\n\n[{link['label']}]({link['href']})" for link in topic["links"][-1:])  # hrefs of the source
            text = " ".join(topic["text"]).replace("{", "(").replace("<", "(")  # the summary, no MDX expression
            blocks.append(f'<section class="ds-start-topic">\n\n## {topic["title"]}\n\n{text}{links}\n\n</section>\n')
        if blocks:
            page += '<div class="ds-start-topics">\n\n' + "\n".join(blocks) + "\n</div>\n\n"
        elif data.get("topics"):
            page += f"## {t['topics']}\n\n<TopicList items={{{_js(data['topics'])}}} />\n\n"
        for item in start.get("help", [])[:2]:
            page += f"<HelpLine title={_js(t['help'])} text={_js(item['text'])} links={{{_js(item['links'])}}} />\n\n"
    else:
        page += _imports(prefix, ["DevHero", "FirstCallCard", "CardGrid", "Card", "WhatsNew"])
        primary = {"label": t["primary"], "href": _href(prefix, loc.get("quickstart", ""))}
        secondary = {"label": t["secondary"], "href": _href(prefix, loc.get("reference", ""))}
        page += (f"<DevHero title={_js(title)} lead={_js(_fill(loc.get('lead') or t['lead'], values))} primary={{{_js(primary)}}} "
                 f"secondary={{{_js(secondary)}}}>\n")
        call = loc.get("call")
        if call:
            page += (f"\t<FirstCallCard method={_js(call['method'])} path={_js(call['path'])} "
                     f"request={{{_js(call['request'])}}} response={{{_js(call['response'])}}} />\n")
        page += "</DevHero>\n\n"
        if cards:
            page += f"## {t['choose']}\n\n<CardGrid>\n" + "".join(
                f"\t<Card title={_js(c['title'])} icon={_js(c.get('icon', 'book-open'))} href={_js(c['href'])}>"
                f"{c['text']}</Card>\n" for c in cards) + "</CardGrid>\n\n"
    if news:
        page += f"## {t['news']}\n\n<WhatsNew entries={{{_js(news)}}} />\n"
    return page


def not_found_page(profile: str, lang: str, values: dict[str, str], data: dict, prefix: str,
                   pronoun: str = "je", others: tuple | list = ()) -> str:
    """Render 404.mdx: the h1, the search box, and links to the start page and the top tasks.

    TaskLinks shows only the task links of pages that the build has, so a task of plan.md without a
    page yet is no dead link in the first build (defect S1 of demo 2)."""
    t = texts(profile, lang, pronoun)
    audience = "developer" if profile == "developer" else "end-user"
    page = _front(t["404_title"], t["404_description"], values, audience, "pagefind: false\n")
    page += _imports(prefix, ["SearchBox", "TaskLinks"])
    page += (f'<div class="ds-404 not-content">\n\t<p class="ds-404__code" aria-hidden="true">404</p>\n'
             f'\t<h1 id="_top">{t["404_title"]}</h1>\n\t<p class="ds-lead">{t["404_lead"]}</p>\n</div>\n\n')
    page += f"<SearchBox label={_js(t['search'])} />\n\n## {t['404_top']}\n\n"
    top = (data.get(lang) or data).get("top") or [l for c in (data.get("start") or {}).get("cards", []) for l in c["links"]][:5]
    links = [{"label": t["404_home"], "href": prefix}] + (_links(top, prefix) if not data.get("start") else top)
    page += f"<TaskLinks links={{{_js(links)}}} />\n"
    # The host serves the root 404 page for each missing address, also under /en/: one line in each other
    # language, with lang, leads to the start page of that language (run 3, review C of run 2).
    for code in others:
        o = texts(profile, code, pronoun)
        page += f'\n<p lang="{code}" class="ds-404__other">{o["404_lead"]} <a href="/{code}/">{o["404_home"]}</a></p>\n'
    return page
