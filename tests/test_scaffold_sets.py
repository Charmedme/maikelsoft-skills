"""Tests for the sets of pages of doc-site/scripts/scaffold.py (continues test_scaffold.py)."""
import json
import re
import shutil
import subprocess
import unittest

from _scaffold_helpers import ASSETS, ScaffoldTestCase, run, sitetokens


PLAN = """# Plan

## Pages

| path | type | title | section | audience | owner | writer | process | status | old_paths | reader |
|---|---|---|---|---|---|---|---|---|---|---|
| index.md | start | Gezin handleiding | Start | end-user | T | doc-manual | | draft | | |
| aan-de-slag/opzetten.md | tutorial | Je gezin opzetten | Aan de slag | end-user | T | doc-tutorial | | draft | | |
| kinderen/afronden.md | how-to | Een klusje afronden | Voor kinderen | end-user | T | doc-howto | | draft | | child |
| taken/maken.md | how-to | Een klusje maken | Klusjes | end-user | T | doc-howto | klusjes | draft | | |
| taken/toewijzen.md | how-to | Een klusje toewijzen | Klusjes | end-user | T | doc-howto | klusjes | draft | | |
| naslag/statussen.md | reference | Statussen | Naslag | end-user | T | doc-reference | | draft | | |
"""
INDEX = """---
title: Gezin handleiding
description: "De handleiding van Gezin voor ouders en kinderen: klusjes plannen, afronden en goedkeuren, en beloningen verdienen."
type: start
owner: Team Gezin
last_validated: 2026-12-21
audience: end-user
status: draft
---

Gezin geeft je gezin één overzicht van de klusjes in huis.

![Het scherm Vandaag.](img/vandaag.png)

## Wat wil je doen?

### Voor ouders

- [Ons gezin klaarzetten](aan-de-slag/opzetten.md)
- [Een klusje maken dat elke week terugkomt](taken/maken.md#stappen)

### Voor kinderen

- [Mijn klusje klaar melden](kinderen/afronden.md)

<!-- TODO: de link naar support (OPEN-2) -->
Lukt iets niet? Lees [Statussen](naslag/statussen.md).
"""


class SetTests(ScaffoldTestCase):
    """Q2: the sidebar from plan.md, the start page from index.md, the design profile, no invented facts."""

    def make_set(self, *extra):
        meta = self.dir / "docs" / "_meta" / "manual"
        meta.mkdir(parents=True)
        (meta / "plan.md").write_text(PLAN, encoding="utf-8")
        (meta / "task-test.md").write_text("# Task test\n", encoding="utf-8")
        (self.dir / "docs" / "manual").mkdir(parents=True)
        (self.dir / "docs" / "manual" / "index.md").write_text(INDEX, encoding="utf-8")
        return self.make("manual", "nl", "--meta", str(meta), *extra)

    def test_sidebar_follows_plan_with_a_group_for_the_child_reader(self):
        out = self.make_set()
        config = (out / "astro.config.mjs").read_text(encoding="utf-8")
        labels = re.findall(r'"label": "([^"]+)"', config.split("sidebar:")[1])
        # A section of one page is a direct link with the page title; a section for a child is a group (run 2).
        self.assertEqual(labels[:2], ["Je gezin opzetten", "Voor kinderen"])
        self.assertIn('"link": "/aan-de-slag/opzetten/"', config.split("sidebar:")[1].split("Voor kinderen")[0])
        nav = json.loads((out / "src" / "nav.json").read_text(encoding="utf-8"))
        self.assertEqual(nav["readers"], {"Voor kinderen": "child"})
        self.assertIn("/taken/maken/", nav["planned"])
        check = json.loads((out / "sitecheck.json").read_text(encoding="utf-8"))
        self.assertTrue(check["plan"].endswith("plan.md") and check["task_test"].endswith("task-test.md"))
        self.assertEqual(check["templates"], ["/", "/taken/maken/", "/naslag/statussen/", "/kinderen/afronden/",
                                              "/kinderen/", "/404.html"])

    def test_start_page_comes_from_index_md(self):
        out = self.make_set()
        start = (out / "src/content/docs/index.mdx").read_text(encoding="utf-8")
        self.assertIn('lead="Gezin geeft je gezin één overzicht van de klusjes in huis."', start)
        self.assertIn("import heroImage from './img/vandaag.png';", start)
        self.assertIn('<Card title="Voor kinderen" icon="sparkles" tone={2}', start)
        self.assertIn('"href": "/taken/maken/#stappen"', start)
        self.assertIn("<TopicList", start)
        self.assertIn('text="Lukt iets niet? Lees Statussen."', start)
        self.assertNotIn("TODO", start)
        self.assertNotIn("template: splash", start)
        self.assertNotRegex(start, r"(?i)\bbord\b|planbord")  # no text of the sample product

    def test_task_count_outside_8_to_12_gives_a_note(self):
        meta = self.dir / "m"
        meta.mkdir()
        (meta / "plan.md").write_text(PLAN, encoding="utf-8")
        (self.dir / "p").mkdir()
        (self.dir / "p" / "index.md").write_text(INDEX, encoding="utf-8")
        code, stdout, _ = run("--profile", "manual", "--lang", "nl", "--out", str(self.dir / "s"), "--meta", str(meta),
                              "--pages", str(self.dir / "p"), "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("the start page has 3 task links", stdout)

    def test_no_invented_version_owner_or_report_link(self):
        out = self.make("manual", "nl")
        site = json.loads((out / "src" / "site.json").read_text(encoding="utf-8"))
        self.assertEqual((site["version"], site["owner"], site["report_url"]), ("", "", ""))
        self.assertNotIn("ds-badge--draft", (out / "src" / "components" / "Footer.astro").read_text(encoding="utf-8"))
        title = (out / "src" / "components" / "PageTitle.astro").read_text(encoding="utf-8")
        self.assertIn("const preview = process.env.DOCS_SHOW_DRAFTS === '1';", title)  # one draft bar, no badge (Q6)

    def test_warm_design_tokens_keep_the_contrast(self):
        for accent in ("#7F5BDD", "#E07020", "#1F4FD1", "#13703A", "#888888"):
            themes = sitetokens.palette(accent, "warm")
            self.assertEqual(sitetokens.check(themes), [], accent)
            self.assertNotEqual(themes["light"]["accent-2"], themes["light"]["accent"])
        out = self.make("manual", "nl", "--design", "warm", "--accent", "#7F5BDD")
        tokens = (out / "src/styles/tokens.css").read_text(encoding="utf-8")
        self.assertIn("--ds-radius-card: 20px;", tokens)
        self.assertIn("--ds-text-child: 1.25rem;", tokens)
        self.assertEqual(json.loads((out / "src" / "site.json").read_text(encoding="utf-8"))["design"], "warm")

    def test_docs_html_removes_comments_and_makes_table_boxes(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        html = ('<html><body><!-- TODO: x --><div class="sl-markdown-content"><p><img src="/a.png" loading="lazy" '
                'title="Het scherm"></p><table><thead><tr><th>A</th><th>B</th><th>C</th></tr></thead><tbody><tr>'
                '<td>1</td><td>2</td><td>3</td></tr></tbody></table></div><footer></footer></body></html>')
        script = ("import { rewrite } from '" + (ASSETS / "base" / "src" / "docs-html.mjs").as_uri() + "';"
                  "process.stdout.write(rewrite(process.argv[1]));")
        out = subprocess.run([node, "--input-type=module", "-e", script, html], capture_output=True, text=True).stdout
        self.assertNotIn("TODO", out)
        self.assertIn('loading="eager"', out)
        self.assertIn('<figure class="ds-figure ds-figure--screen"><img data-zoom="true"', out)
        self.assertIn("<figcaption>Het scherm</figcaption>", out)
        self.assertIn('class="ds-table ds-table--stack" role="region" tabindex="0" aria-label="A, B, C"', out)
        self.assertIn('<td data-label="B"><span class="ds-cell">2</span></td>', out)

if __name__ == "__main__":
    unittest.main()
