"""scaffold_langs: the languages of a docs site for scaffold.py (doc-site).

The source language is the root locale of Starlight (no URL prefix). Each other language gets its own folder
(/en/, /de/) and a label in its own language for the language picker. A language without its own UI strings in
assets/base/src/content/i18n/ gets a copy of the English strings, and scaffold.py names the file to translate.
Python standard library only.
"""
from __future__ import annotations

import re

# The name of each language in that language: the language picker shows it so (W3C: "français", not "French").
LANG_LABEL = {"nl": "Nederlands", "en": "English", "de": "Deutsch", "fr": "Français", "es": "Español", "it": "Italiano",
              "pt": "Português", "pl": "Polski", "tr": "Türkçe", "da": "Dansk", "sv": "Svenska", "nb": "Norsk bokmål",
              "fi": "Suomi", "cs": "Čeština", "uk": "Українська", "ar": "العربية"}
RTL = {"ar", "he", "fa", "ur"}
LANG_CODE = re.compile(r"^[a-z]{2,3}(-[A-Z]{2})?$")


def locales(lang: str, source: str) -> dict:
    """The Starlight locales: the source language is the root (no URL prefix), each other language its own folder."""
    def one(code: str) -> dict:
        entry = {"label": LANG_LABEL.get(code, code), "lang": code}
        return {**entry, "dir": "rtl"} if code.split("-")[0] in RTL else entry
    langs = languages(lang, source)
    return {"root": one(langs[0]), **{code: one(code) for code in langs[1:]}}


def languages(lang: str, source: str) -> list[str]:
    """The languages of the site, the source first. --lang is nl, en, both (nl and en), or a comma list (nl,en,de)."""
    if lang == "both":
        return [source, "en" if source == "nl" else "nl"]
    codes = [c.strip() for c in lang.split(",") if c.strip()]
    return [source] + [c for c in codes if c != source] if source in codes else codes


def translate_sidebar(items: list[dict], langs: list[str], content, plan_rows: list[dict], nav_groups=None) -> None:
    """Give each sidebar link and group the label of each other language, in place (review A of run 2: the English menu
    was Dutch). A link takes the title of its translated page (content/<lang>/<path>.md). A group takes the column
    section_<lang> of plan.md, else the label that it has. nav_groups (the sections of src/nav.json) get the same group
    names: the overview page and the breadcrumb read them (fix pass of run 3: /en/abonnement/ had a Dutch title)."""
    def title(lang: str, link: str):
        for ext in (".md", ".mdx"):
            for name in (link.strip("/") + ext, link.strip("/") + "/index" + ext):
                path = content / lang / name
                if path.is_file():
                    m = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", path.read_text(encoding="utf-8"), re.M)
                    return m.group(1) if m else None
        return None
    sections: dict[str, dict] = {}
    for r in plan_rows:  # the first row of a section with a section_<lang> value names the group
        if r.get("section", "") not in sections or not any(v for k, v in sections[r.get("section", "")].items() if k.startswith("section_")):
            sections[r.get("section", "")] = r
    for group in nav_groups or []:
        for lang in langs[1:]:
            if own := (sections.get(group["label"]) or {}).get(f"section_{lang}", "").strip():
                group.setdefault("translations", {})[lang] = own
    for item in items:
        for lang in langs[1:]:
            if "link" in item and (t := title(lang, item["link"])):
                item.setdefault("translations", {})[lang] = t
            elif "items" in item:
                own = (sections.get(item["label"]) or {}).get(f"section_{lang}", "").strip()
                if own:
                    item.setdefault("translations", {})[lang] = own
                translate_sidebar(item["items"], [langs[0], lang], content, plan_rows)


def extra_ui_strings(langs: list[str], i18n_dir) -> dict[str, str]:
    """{language: the text of its i18n JSON} for each language without a file of its own: a copy of en.json."""
    english = (i18n_dir / "en.json").read_text(encoding="utf-8")
    return {code: english for code in langs if not (i18n_dir / f"{code}.json").is_file()}
