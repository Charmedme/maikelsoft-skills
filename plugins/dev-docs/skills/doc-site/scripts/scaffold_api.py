"""scaffold_api: the API reference page of scaffold.py (doc-site, profile developer with --openapi).

Scalar renders the OpenAPI file inside the Starlight page shell at /reference/api/ (and
/<lang>/reference/api/). scaffold.py imports this module. Python standard library only.
"""
from __future__ import annotations

import json
import os
import pathlib

import scaffold_pages as pages

OPENAPI = pathlib.Path(__file__).resolve().parent.parent / "assets" / "openapi"
API_ROUTE = "reference/api/"
API_FOLDER = {"nl": "api-naslag", "en": "api-reference"}
API_TEXT = {
    "nl": ("API-naslag", "Alle endpoints", "Alle endpoints van de API van {p}, met hun parameters, antwoorden, "
           "fouten en voorbeelden. Probeer een aanroep uit in de sandbox."),
    "en": ("API reference", "All endpoints", "All endpoints of the {p} API, with their parameters, responses, "
           "errors, and examples. Try a request in the sandbox."),
}
# The JS budget of the API reference route (A17): the size that phase 3 measured, plus 10%.
API_JS_KB = 3740


def api_sidebar(sections: list[dict], langs: list[str]) -> list[dict]:
    """Put the link to the API reference route first in the group API reference (made when missing)."""
    source = langs[0]
    link = {"label": API_TEXT[source][1], "link": "/" + API_ROUTE}
    if len(langs) > 1:
        link["translations"] = {langs[1]: API_TEXT[langs[1]][1]}
    folders = [folders[source] for folders, _, _ in pages.SECTIONS["developer"]]
    position = len(sections)
    for index, group in enumerate(sections):
        directory = next((i.get("autogenerate", {}).get("directory") for i in group["items"] if "autogenerate" in i), None)
        if directory == API_FOLDER[source]:
            group["items"].insert(0, link)
            return sections
        if directory in folders and folders.index(directory) > folders.index(API_FOLDER[source]):
            position = min(position, index)
    group = {"label": API_TEXT[source][0], "items": [link]}
    if len(langs) > 1:
        group["translations"] = {langs[1]: API_TEXT[langs[1]][0]}
    return sections[:position] + [group] + sections[position:]


def api_start(start: dict, langs: list[str]) -> dict:
    """Point the API reference button and card of the developer start page to the API reference route."""
    start = json.loads(json.dumps(start))
    for lang in langs:
        loc = start.setdefault(lang, {})
        loc["reference"] = API_ROUTE
        for card in loc.get("cards", []):
            if card.get("href", "").startswith(API_FOLDER[lang] + "/"):
                card["href"] = API_ROUTE
    return start


def api_files(args, out: pathlib.Path, langs: list[str], values: dict, render) -> dict:
    """The files of the API reference page: the component, the theme, the copy script, one route per language."""
    spec = args.openapi.resolve()
    source = pathlib.Path(os.path.relpath(spec, out)).as_posix()
    files: dict[pathlib.Path, str | pathlib.Path] = {
        out / "src" / "components" / "ApiReference.astro": OPENAPI / "ApiReference.astro",
        out / "src" / "styles" / "scalar.css": OPENAPI / "scalar.css",
        out / "scripts" / "copy-scalar.mjs": render((OPENAPI / "copy-scalar.mjs.tmpl").read_text(encoding="utf-8"),
                                                   {"SPEC_SOURCE": source, "SPEC": spec.name}, "copy-scalar.mjs"),
    }
    template = (OPENAPI / "api.astro.tmpl").read_text(encoding="utf-8")
    for index, lang in enumerate(langs):
        folder = out / "src" / "pages" / ("" if index == 0 else lang) / "reference"
        title, _, description = API_TEXT[lang]
        depth = "../" * (len(folder.relative_to(out / "src").parts))
        files[folder / "api.astro"] = render(template, {
            "ROUTE": ("/" if index == 0 else f"/{lang}/") + API_ROUTE, "COMPONENT": depth + "components/ApiReference.astro",
            "LANG": lang, "TITLE": title, "DESCRIPTION": description.format(p=values["PRODUCT"]).replace('"', "'"),
            "SPEC": spec.name, "TODAY": values["TODAY"]}, "api.astro")
    return files
