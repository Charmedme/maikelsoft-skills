"""Shared setup of test_scaffold.py and test_scaffold_sets.py: the imports, the paths, run(), and ScaffoldTestCase."""
import contextlib
import hashlib
import io
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "dev-docs" / "skills" / "doc-site" / "scripts"
ASSETS = SCRIPTS.parent / "assets"
sys.path.insert(0, str(SCRIPTS))
import scaffold  # noqa: E402
import scaffold_pages  # noqa: E402
import scaffold_plan  # noqa: E402
import sitetokens  # noqa: E402

DOCCHECK = ROOT / "shared" / "doccheck.py"
SHA = re.compile(r"^\s*-?\s*uses:\s*[\w.-]+/[\w.-]+@([0-9a-f]{40}) # v\S+$")


def run(*argv):
    """Run scaffold.main and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = scaffold.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class ScaffoldTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, profile, lang, *extra, name="site"):
        out = self.dir / name
        code, stdout, stderr = run("--profile", profile, "--lang", lang, "--out", str(out),
                                   "--today", "2026-12-21", *extra)
        self.assertEqual(code, 0, stderr)
        return out
