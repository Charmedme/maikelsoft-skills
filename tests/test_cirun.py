"""Tests of cirun.py of the release-plugin skill."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins/dev-build/skills/release-plugin/scripts"
sys.path.insert(0, str(SCRIPTS))
import cirun  # noqa: E402

WORKFLOW = """name: CI

on:
  push:
    branches: [main]
  pull_request:

env:
  GREETING: hello

jobs:
  checks:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        # two versions
        python: ["3.12", "3.15"]
    steps:
      - uses: actions/checkout@abc # v7
        with:
          persist-credentials: false
      - name: Setup that only uses an action
        uses: actions/setup-python@def
        with:
          python-version: @@{{ matrix.python }}
      - run: echo unnamed
      - name: Matrix value
        run: echo "python @@{{ matrix.python }}"
      - name: Block
        run: |
          npm install -g tool
          echo two \\
            | cat
          echo three
      - name: Folded
        run: >-
          echo a
          b
      - name: Expression
        run: echo @@{{ github.base_ref }}
      - name: Only on push
        if: github.event_name == 'push'
        run: echo push
      - name: PowerShell
        shell: pwsh
        run: Write-Host hi
  version:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
    - name: Same indent as the key
      run: echo version
  deploy:
    if: @@{{ github.event_name != 'pull_request' }}
    runs-on: ubuntu-latest
    steps:
      - run: echo deploy
""".replace("@@", "$")


class Parse(unittest.TestCase):
    def setUp(self):
        self.workflow = cirun.load(WORKFLOW)
        self.steps = {(job, name): (script, reason, env)
                      for job, name, script, reason, env, _ in cirun.steps_of(self.workflow)}

    def test_runs_on_pull_request(self):
        self.assertTrue(cirun.runs_on_pull_request(self.workflow))
        self.assertFalse(cirun.runs_on_pull_request(cirun.load("on:\n  push:\njobs:\n  a:\n    steps: []\n")))
        self.assertTrue(cirun.runs_on_pull_request(cirun.load("on: [push, pull_request]\njobs: {}\n")))

    def test_a_name_of_an_action_step_does_not_move_to_the_next_run_step(self):
        self.assertIn(("checks", "echo unnamed"), self.steps)
        self.assertNotIn(("checks", "Setup that only uses an action"), self.steps)

    def test_matrix_takes_the_first_value(self):
        script, reason, _ = self.steps[("checks", "Matrix value")]
        self.assertEqual(script, 'echo "python 3.12"')
        self.assertIsNone(reason)

    def test_literal_block_keeps_the_lines(self):
        script, _, _ = self.steps[("checks", "Block")]
        self.assertEqual(script, "npm install -g tool\necho two \\\n  | cat\necho three")

    def test_folded_block_joins_the_lines(self):
        self.assertEqual(self.steps[("checks", "Folded")][0], "echo a b")

    def test_skips(self):
        self.assertIn("expression", self.steps[("checks", "Expression")][1])
        self.assertIn("push", self.steps[("checks", "Only on push")][1])
        self.assertIn("pwsh", self.steps[("checks", "PowerShell")][1])
        self.assertIsNone(self.steps[("version", "Same indent as the key")][1])
        self.assertIsNotNone(self.steps[("deploy", "echo deploy")][1])

    def test_env_of_the_workflow(self):
        self.assertEqual(self.steps[("checks", "Folded")][2], {"GREETING": "hello"})

    def test_install_line(self):
        self.assertTrue(cirun.INSTALL_LINE.match("npm install -g tool"))
        self.assertTrue(cirun.INSTALL_LINE.match("python3 -m pip install x"))
        self.assertFalse(cirun.INSTALL_LINE.match("echo two"))

    def test_repository_workflow_has_the_expected_steps(self):
        workflow = cirun.load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
        steps = [(job, name, reason) for job, name, _, reason, _, _ in cirun.steps_of(workflow)]
        self.assertIn(("checks", "Unit tests of the checker and the converter", None), steps)
        self.assertIn(("validate", "Install Claude Code", None), steps)
        self.assertTrue(all(reason is None for *_, reason in steps))


class Run(unittest.TestCase):
    def test_pass_fail_and_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".github/workflows").mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".github/workflows/ci.yml").write_text(
                "on: pull_request\njobs:\n  a:\n    steps:\n      - name: ok\n        run: echo fine\n"
                "      - name: bad\n        run: |\n          echo broken\n          exit 3\n")
            out = subprocess.run([sys.executable, str(SCRIPTS / "cirun.py"), str(root)], capture_output=True, text=True)
            self.assertEqual(out.returncode, 1)
            self.assertIn("PASS ci.yml / a / ok", out.stdout)
            self.assertIn("FAIL ci.yml / a / bad", out.stdout)
            self.assertIn("broken", out.stdout)
            self.assertIn("2 step(s) run, 1 failed", out.stdout)
            out = subprocess.run([sys.executable, str(SCRIPTS / "cirun.py"), str(root), "--skip", "/ bad"],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stdout)
            self.assertIn("SKIP ci.yml / a / bad: --skip / bad", out.stdout)
            self.assertIn("1 step(s) run, 0 failed", out.stdout)

    def test_a_file_that_changes_during_the_run_fails_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".github/workflows").mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".github/workflows/ci.yml").write_text(
                "on: pull_request\njobs:\n  a:\n    steps:\n      - name: edit\n        run: echo x > new.txt\n")
            out = subprocess.run([sys.executable, str(SCRIPTS / "cirun.py"), str(root)], capture_output=True, text=True)
            self.assertEqual(out.returncode, 1, out.stdout)
            self.assertIn("PASS ci.yml / a / edit", out.stdout)
            self.assertIn("changed during the run", out.stdout)
            (root / ".github/workflows/ci.yml").write_text(
                "on: pull_request\njobs:\n  a:\n    steps:\n      - name: read\n        run: cat new.txt\n")
            out = subprocess.run([sys.executable, str(SCRIPTS / "cirun.py"), str(root)], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stdout)  # a step that only reads changes nothing


if __name__ == "__main__":
    unittest.main()
