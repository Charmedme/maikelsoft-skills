"""Tests of evals/icm/freeze.py: copy, overlay, append, padding, read-only, manifest check."""
import os
import subprocess
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import freeze  # noqa: E402

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


class Freeze(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.src = base / "src"
        (self.src / "plugins/p/skills/s").mkdir(parents=True)
        (self.src / "plugins/p/skills/s/SKILL.md").write_text("skill\n", encoding="utf-8")
        (self.src / "evals/x").mkdir(parents=True)
        (self.src / "evals/x/evals.json").write_text(json.dumps({"evals": [{"name": "old"}]}), encoding="utf-8")
        (self.src / "docs/work/icm").mkdir(parents=True)
        (self.src / "docs/work/icm/secret.md").write_text("B text", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.src, check=True)
        self.cases = base / "cases"
        (self.cases / "overlay/evals/x/fixtures").mkdir(parents=True)
        (self.cases / "overlay/evals/x/fixtures/new.md").write_text("fixture", encoding="utf-8")
        (self.cases / "append/evals/x").mkdir(parents=True)
        (self.cases / "append/evals/x/evals.json").write_text(json.dumps({"evals": [{"name": "new"}]}), encoding="utf-8")
        self.dest = base / "frozen"

    def tearDown(self):
        for root, dirs, files in os.walk(self.tmp.name):
            for name in dirs + files:
                os.chmod(os.path.join(root, name), 0o755)
        self.tmp.cleanup()

    def test_make_and_verify(self):
        freeze.make(self.src, self.dest, self.cases, [("plugins/p/skills/s/SKILL.md", "200")])
        names = [e["name"] for e in json.loads((self.dest / "evals/x/evals.json").read_text())["evals"]]
        self.assertEqual(names, ["old", "new"])
        self.assertTrue((self.dest / "evals/x/fixtures/new.md").is_file())
        self.assertFalse((self.dest / "docs/work/icm/secret.md").exists())
        self.assertEqual((self.dest / "plugins/p/skills/s/SKILL.md").stat().st_size, 200)
        self.assertFalse(os.access(self.dest / "plugins/p/skills/s/SKILL.md", os.W_OK))
        self.assertEqual(freeze.verify(self.dest), [])
        os.chmod(self.dest / "plugins/p/skills/s/SKILL.md", 0o644)
        (self.dest / "plugins/p/skills/s/SKILL.md").write_text("changed", encoding="utf-8")
        self.assertEqual(freeze.verify(self.dest), [("plugins/p/skills/s/SKILL.md", "changed")])

    def test_overlay_never_replaces_and_names_are_unique(self):
        (self.cases / "overlay/evals/x/evals.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(SystemExit):
            freeze.make(self.src, self.dest, self.cases)

    def test_pad_text_size(self):
        self.assertEqual(len(freeze.pad_text(100, 400)), 300)
        self.assertEqual(freeze.pad_text(500, 400), "")


if __name__ == "__main__":
    unittest.main()
