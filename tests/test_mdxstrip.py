"""Tests for plugins/dev-docs/shared/mdxstrip.py. Run: python3 -m unittest discover -s tests

mdxstrip.py blanks the import and export statements, the JSX lines, and both
comment forms of an .mdx page, and keeps the line count. Its output through
doccheck.py gives 0 errors on a good .mdx page, and the line number of an
error is the line in the page.
"""
import contextlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins" / "dev-docs" / "shared" / "mdxstrip.py"
sys.path.insert(0, str(SCRIPT.parent))
import mdxstrip  # noqa: E402

PAGE = """---
title: Waar begin je?
description: De startpagina van de handleiding.
---
import { Card, CardGrid } from '@astrojs/starlight/components';
import {
  LinkCard,
} from '@astrojs/starlight/components';
import './extra.css';
export const meta = {
  owner: 'Team Docs',
};
export const kort = 1;

{/* fact:F12 */}
<!-- een notitie
over twee regels -->

Kies een taak om te beginnen.

<CardGrid>
  <Card title="Taken beheren"
        icon="list">
    Maak een nieuwe taak op het bord.
  </Card>
  <LinkCard title="Over" href="/over/" />
</CardGrid>

{frontmatter.title}

```mdx
import X from 'y';
<Card />
{/* keep */}
```

Tekst met {/* inline */} commentaar en <kbd>Ctrl</kbd>.
"""


def lines_of(text):
    return mdxstrip.strip(text).split("\n")


class Strip(unittest.TestCase):
    def test_keeps_the_line_count(self):
        self.assertEqual(len(lines_of(PAGE)), len(PAGE.split("\n")))

    def test_blanks_imports_exports_jsx_and_expressions(self):
        out, src = lines_of(PAGE), PAGE.split("\n")
        code_start = src.index("```mdx")
        blank = ("import", "export", "  LinkCard,", "} from", "  owner:", "};", "<CardGrid>", "</CardGrid>",
                 '  <Card title="Taken beheren"', '        icon="list">', "  </Card>", "  <LinkCard", "{frontmatter")
        hits = [i for i, line in enumerate(src[:code_start]) if line.startswith(blank)]
        self.assertEqual(len(hits), 16)
        for i in hits:
            with self.subTest(line=src[i]):
                self.assertEqual(out[i], "")

    def test_blanks_both_comment_forms(self):
        text = mdxstrip.strip(PAGE)
        self.assertNotIn("fact:F12", text)
        self.assertNotIn("een notitie", text)
        self.assertNotIn("over twee regels", text)
        self.assertNotIn("inline", text)
        self.assertIn("Tekst met  commentaar en <kbd>Ctrl</kbd>.", text)

    def test_keeps_front_matter_text_and_code_blocks(self):
        out = lines_of(PAGE)
        src = PAGE.split("\n")
        for keep in ("title: Waar begin je?", "Kies een taak om te beginnen.", "    Maak een nieuwe taak op het bord.",
                     "import X from 'y';", "<Card />", "{/* keep */}"):
            with self.subTest(keep=keep):
                self.assertEqual(out[src.index(keep)], keep)

    def test_plain_markdown_does_not_change(self):
        text = "# Titel\n\nEen zin met een <a href=\"/x\">link</a>.\n\n- import is hier een woord\n"
        self.assertEqual(mdxstrip.strip(text), text)

    def test_a_prose_line_that_starts_with_import_or_export_stays(self):
        text = ("# Data\n\nYou can\nimport the data with the tool and\nexport the result to a file.\n\n"
                "The next part stays too.\n")
        self.assertEqual(mdxstrip.strip(text), text)

    def test_main_reads_a_file_and_stdin(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp) / "index.mdx"
            page.write_text(PAGE, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(mdxstrip.main([str(page)]), 0)
            self.assertEqual(out.getvalue(), mdxstrip.strip(PAGE))
        run = subprocess.run([sys.executable, str(SCRIPT)], input=PAGE, capture_output=True, text=True)
        self.assertEqual((run.returncode, run.stdout), (0, mdxstrip.strip(PAGE)))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(mdxstrip.main(["/no/such/page.mdx"]), 2)


class ThroughDoccheck(unittest.TestCase):
    def doccheck(self, text):
        strip = subprocess.run([sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True)
        run = subprocess.run([sys.executable, str(ROOT / "shared" / "doccheck.py"), "--level", "standard",
                              "--format", "json"], input=strip.stdout, capture_output=True, text=True)
        return run.returncode, json.loads(run.stdout)[0]["findings"]

    def test_good_mdx_page_gives_0_errors(self):
        code, found = self.doccheck(PAGE)
        self.assertEqual(code, 0, found)
        self.assertEqual([f for f in found if f["severity"] == "error"], [])

    def test_an_error_keeps_the_line_of_the_page(self):
        bad = PAGE.replace("Kies een taak om te beginnen.",
                           "Het werk wordt door het team dat het bord gebruikt en elke week alle nieuwe taken van de "
                           "klanten bekijkt en daarna met de eigenaar bespreekt zo snel mogelijk gepland en uitgevoerd.")
        code, found = self.doccheck(bad)
        line = PAGE.split("\n").index("Kies een taak om te beginnen.") + 1
        self.assertEqual(code, 1)
        self.assertIn(line, {f["line"] for f in found if f["severity"] == "error"})


if __name__ == "__main__":
    unittest.main()
