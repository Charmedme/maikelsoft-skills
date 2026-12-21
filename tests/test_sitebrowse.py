"""Tests for plugins/dev-docs/skills/doc-site/scripts/sitebrowse.py: the browser checks.

The exit codes run always: 3 without Playwright or axe-core, 2 for bad usage.
The browser tests need Playwright for Python, a Chromium, and axe-core: set
AXE_CORE_JS to the path of axe.min.js. Without them, the tests skip. They use the
fixture site of test_sitecheck.py (3 pages): the clean site passes, and a broken
site fails on reflow, axe, contrast, diagram text, the menu, search, and the
start page. Run: python3 -m unittest discover -s tests
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE.parent / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts" / "sitebrowse.py"
sys.path.insert(0, str(HERE))
import test_sitecheck as fixture  # noqa: E402

AXE = os.environ.get("AXE_CORE_JS", "")
HAS_PLAYWRIGHT = importlib.util.find_spec("playwright") is not None


def browse(dist, *args, env=None):
    """Run sitebrowse.py on the build folder. Return (exit code, findings, stderr)."""
    run = subprocess.run([sys.executable, str(SCRIPT), str(dist), "--format", "json", *args],
                         capture_output=True, text=True, env=env, timeout=600)
    found = json.loads(run.stdout) if run.returncode in (0, 1) and run.stdout.strip() else []
    return run.returncode, found, run.stderr


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dist = fixture.build_site(self.tmp / "site")

    def edit(self, rel, old, new):
        f = self.tmp / "site" / rel
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new), encoding="utf-8")


class ExitCodes(Base):
    def test_exit_3_without_playwright(self):
        fake = self.tmp / "fake" / "playwright"
        fake.mkdir(parents=True)
        (fake / "__init__.py").write_text("raise ImportError('no playwright in this test')\n", encoding="utf-8")
        code, _, err = browse(self.dist, env={**os.environ, "PYTHONPATH": str(fake.parent)})
        self.assertEqual(code, 3)
        self.assertIn("Playwright for Python is missing", err)

    @unittest.skipUnless(HAS_PLAYWRIGHT, "Playwright is not installed")
    def test_exit_3_without_axe(self):
        code, _, err = browse(self.dist, "--axe", str(self.tmp / "no-axe.js"))
        self.assertEqual(code, 3)
        self.assertIn("axe-core is missing", err)

    def test_exit_2_for_bad_usage(self):
        self.assertEqual(browse(self.tmp / "nothing")[0], 2)
        self.assertEqual(browse(self.dist, "--checks", "B99")[0], 2)


@unittest.skipUnless(HAS_PLAYWRIGHT and AXE and pathlib.Path(AXE).is_file(),
                     "needs Playwright for Python and AXE_CORE_JS (the path of axe.min.js)")
class Browser(Base):
    def run_checks(self, *args):
        code, found, err = browse(self.dist, "--axe", AXE, "--out", str(self.tmp / "shots"), *args)
        if code == 3:
            self.skipTest(f"Chromium does not start: {err.strip()[:200]}")
        return code, found

    def test_clean_site_passes_and_makes_the_screenshots(self):
        code, found = self.run_checks()
        self.assertEqual(code, 0, found)
        self.assertEqual([f["rule"] for f in found], ["B13"])
        shots = sorted(p.name for p in (self.tmp / "shots").glob("*.png"))
        self.assertEqual(len(shots), 24)  # 4 templates (start, how-to, about, 404) x 3 widths x 2 themes
        self.assertIn("taken-390-dark.png", shots)

    def test_broken_site_fails_each_check(self):
        self.edit("dist/taken/index.html", "<h2 id=\"voorbereiding\">",
                  '<div style="width: 600px">Een brede tabel zonder eigen scrollvak.</div>\n'
                  '<p style="color: #b8b8b8">Lichtgrijze tekst die slecht te lezen is.</p>\n'
                  '<svg role="img" viewBox="0 0 1200 120" width="1200" height="120"><title>Een breed schema</title>'
                  '<text x="10" y="24" font-size="14">Te doen</text></svg>\n'
                  '<figure><svg role="img" viewBox="0 0 1200 120" width="1200" height="120"><title>Een klein schema'
                  '</title><text x="10" y="24" font-size="14">Klaar</text></svg></figure>\n<h2 id="voorbereiding">')
        self.edit("dist/_astro/site.js", 'if (e.key === "Escape" && btn', 'if (e.key === "Esc" && btn')
        self.edit("dist/index.html", '<h2 id="waar-begin-je">', "<p>" + "Een lange inleiding. " * 120 + "</p>\n<h2 id=\"waar-begin-je\">")
        self.edit("sitecheck.json", '"expect": "/over/"', '"expect": "/taken/"')
        code, found = self.run_checks("--checks", "B1,B2,B3,B4,B6,B7,B14")
        rules = {f["rule"] for f in found}
        self.assertEqual(code, 1)
        self.assertEqual(rules, {"B1", "B2", "B3", "B4", "B6", "B7", "B14"}, found)
        self.assertTrue(any("color-contrast" in f["message"] for f in found if f["rule"] == "B1"))
        self.assertTrue(any("'fout'" in f["message"] for f in found if f["rule"] == "B7"))
        b3 = [f["message"] for f in found if f["rule"] == "B3"]
        self.assertTrue(any("does not fit" in m for m in b3) and any("At 390 px the text" in m for m in b3), b3)

    def test_b12_reads_the_lighthouse_result(self):
        stub = self.tmp / "bin" / "lighthouse"
        stub.parent.mkdir()
        stub.write_text('#!/bin/sh\necho \'{"audits": {"largest-contentful-paint": {"numericValue": 3200}, '
                        '"cumulative-layout-shift": {"numericValue": 0.02}}}\'\n', encoding="utf-8")
        stub.chmod(0o755)
        code, found, err = browse(self.dist, "--axe", AXE, "--checks", "B12",
                                  env={**os.environ, "PATH": f"{stub.parent}{os.pathsep}{os.environ.get('PATH', '')}"})
        if code == 3:
            self.skipTest(f"Chromium does not start: {err.strip()[:200]}")
        self.assertEqual(code, 1)
        self.assertTrue(found and all(f["rule"] == "B12" and "LCP 3.20 s" in f["message"] and "Lighthouse" in f["message"]
                                      for f in found), found)

    def test_keyboard_targets_spacing_print_and_theme(self):
        self.edit("dist/index.html", '<a class="skip" href="#inhoud">Naar de inhoud</a>', "")
        self.edit("dist/index.html", '<div class="cards">',
                  '<nav aria-label="Klein"><a href="/taken/" style="font-size: 8px; line-height: 1">a</a> '
                  '<a href="/over/" style="font-size: 8px; line-height: 1">b</a></nav>\n'
                  '<div style="width: 200px; height: 30px; overflow: hidden">Kort label met tekst</div>\n<div class="cards">')
        self.edit("dist/_astro/site.css", "@media print { header.top, nav, dialog { display: none; }",
                  "@media print { nav { display: block !important; }")
        self.edit("dist/_astro/site.js", 'localStorage.setItem("theme", sel.value);', "")
        code, found = self.run_checks("--checks", "B5,B8,B9,B10,B11")
        self.assertEqual(code, 1)
        self.assertEqual({f["rule"] for f in found}, {"B5", "B8", "B9", "B10", "B11"}, found)


if __name__ == "__main__":
    unittest.main()
