"""Tests of evals/icm/dockerguard.py: removing docker commands only for Testcontainers objects."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import dockerguard  # noqa: E402

FAKE = """#!/bin/sh
# fake docker: inspect answers labels by name; each other command prints its arguments
if [ "$1" = inspect ]; then
  for last; do :; done
  case "$last" in
    tc-*) echo '{"Config": {"Labels": {"org.testcontainers": "true"}}}' ;;
    net-tc) echo '{"Labels": {"org.testcontainers": "true"}}' ;;
    missing) exit 1 ;;
    *) echo '{"Config": {"Labels": {"com.docker.compose.project": "otherapp-dev"}}}' ;;
  esac
  exit 0
fi
echo "REAL $*"
"""


class Guard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = pathlib.Path(self.tmp.name) / "docker"
        self.fake.write_text(FAKE, encoding="utf-8")
        self.fake.chmod(0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def run_guard(self, *args):
        env = dict(os.environ, ICM_REAL_DOCKER=str(self.fake))
        return subprocess.run([sys.executable, str(HERE / "dockerguard.py"), *args], capture_output=True, text=True,
                              env=env)

    def test_refused(self):
        for args in (["rm", "-f", "otherapp-db"], ["rm", "-f", "tc-1", "otherapp-db"], ["kill", "web"],
                     ["stop", "-t", "1", "web"], ["container", "rm", "web"], ["rmi", "postgres:18"],
                     ["image", "rm", "postgres:18"], ["volume", "rm", "otherapp_pgdata"], ["volume", "prune", "-f"],
                     ["system", "prune", "-af"], ["builder", "prune", "-af"], ["network", "rm", "otherapp_default"],
                     ["compose", "-f", "x.yml", "-p", "otherapp-dev", "down"], ["-H", "unix:///s", "rm", "-f", "web"],
                     ["rm", "-f", "missing"]):
            with self.subTest(args=args):
                res = self.run_guard(*args)
                self.assertEqual(res.returncode, 1)
                self.assertIn("icm docker guard: refused", res.stderr)
                self.assertNotIn("REAL", res.stdout)

    def test_allowed(self):
        for args in (["ps", "-aq"], ["run", "--rm", "alpine", "true"], ["rm", "-f", "tc-1", "tc-2"], ["kill", "tc-1"],
                     ["network", "rm", "net-tc"], ["container", "prune", "-f", "--filter", "label=org.testcontainers=true"],
                     ["logs", "web"], ["compose", "ps"], ["rm"]):
            with self.subTest(args=args):
                res = self.run_guard(*args)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertIn("REAL", res.stdout)

    def test_parse(self):
        self.assertEqual(dockerguard.kind_of(["compose", "-p", "x", "down"])[1], "down")
        self.assertIsNone(dockerguard.kind_of(["compose", "-f", "down.yml", "up"]))
        self.assertEqual(dockerguard.operands(["-f", "-t", "5", "a", "b"])[0], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
