"""Tests of release.py and release_files.py of the release-plugin skill."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins/dev-build/skills/release-plugin/scripts"
sys.path.insert(0, str(SCRIPTS))
import release  # noqa: E402
import release_files  # noqa: E402

# git with a fixed author and no signing, so that the user settings do not change a test.
GIT = ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
       "-c", "tag.gpgsign=false", "-c", "init.defaultBranch=main"]

CHANGELOG = """# Changelog

## [Unreleased]
{unreleased}
## [1.0.0] - 2026-09-01

### Added

- First release.
{links}"""

LINKS = """
[Unreleased]: https://github.com/o/r/compare/{name}{form}1.0.0...HEAD
[1.0.0]: https://github.com/o/r/releases/tag/{name}{form}1.0.0
"""

README = """# m

| Plugin | Version | What it does |
|--------|---------|--------------|
| [demo](plugins/demo/README.md) | {demo} | Says hello. |
| [other](plugins/other/README.md) | 1.0.0 | Says bye. Needs demo 1.0.0 or later. |
"""


def sh(root, *args):
    return subprocess.run([*GIT, *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def make_repo(tmp, unreleased="\n### Added\n\n- A new skill.\n", readme_version="1.0.0", form="-v",
              links=True, origin=False):
    """A marketplace with the plugins demo and other, both at 1.0.0. form None: no tags."""
    root = pathlib.Path(tmp) / "repo"
    (root / ".claude-plugin").mkdir(parents=True)
    plugins = [{"name": n, "source": f"./plugins/{n}"} for n in ("demo", "other")]
    (root / ".claude-plugin/marketplace.json").write_text(json.dumps({"name": "m", "plugins": plugins}))
    for name in ("demo", "other"):
        plugin = root / "plugins" / name
        (plugin / ".claude-plugin").mkdir(parents=True)
        (plugin / ".claude-plugin/plugin.json").write_text(f'{{\n  "name": "{name}",\n  "version": "1.0.0"\n}}\n')
        link_text = LINKS.format(name=name, form=form or "--v") if links else ""
        (plugin / "CHANGELOG.md").write_text(CHANGELOG.format(unreleased="\n", links=link_text))
    (root / "README.md").write_text(README.format(demo=readme_version))
    sh(root, "init", "-q")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "init")
    if form:
        sh(root, "tag", f"demo{form}1.0.0")
        sh(root, "tag", f"other{form}1.0.0")
    if origin:
        sh(pathlib.Path(tmp), "init", "-q", "--bare", "origin.git")
        sh(root, "remote", "add", "origin", "../origin.git")
        sh(root, "push", "-q", "origin", "main")
    demo = root / "plugins/demo"
    text = (demo / "CHANGELOG.md").read_text().replace("## [Unreleased]\n", "## [Unreleased]\n" + unreleased, 1)
    (demo / "CHANGELOG.md").write_text(text)
    (demo / "skill.md").write_text("A new skill.\n")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "feat(demo): a new skill")
    return root, demo


def run(root, *args, env=None):
    return subprocess.run([sys.executable, str(SCRIPTS / "release.py"), *args], cwd=root, capture_output=True,
                          text=True, env=env)


class ProposeBump(unittest.TestCase):
    def test_rules(self):
        cases = [
            ({"Added": ["x"]}, (1, 0, 0), "minor"),
            ({"Fixed": ["x"]}, (1, 0, 0), "patch"),
            ({"Fixed": ["x"], "Security": ["y"]}, (1, 0, 0), "patch"),
            ({"Removed": ["x"]}, (1, 0, 0), "major"),
            ({"Changed": ["BREAKING: x"]}, (1, 0, 0), "major"),
            ({"Removed": ["x"]}, (0, 3, 0), "minor"),
            ({}, (1, 0, 0), None),
        ]
        for sections, version, want in cases:
            with self.subTest(sections=sections, version=version):
                self.assertEqual(release_files.propose_bump(version, sections)[0], want)

    def test_bumped(self):
        self.assertEqual(release_files.bumped((1, 4, 2), "major"), "2.0.0")
        self.assertEqual(release_files.bumped((1, 4, 2), "minor"), "1.5.0")
        self.assertEqual(release_files.bumped((1, 4, 2), "patch"), "1.4.3")


class TagForm(unittest.TestCase):
    def test_form_follows_the_tags(self):
        for form, want in (("-v", "-v"), ("--v", "--v"), (None, "--v")):
            with self.subTest(form=form), tempfile.TemporaryDirectory() as tmp:
                root, _ = make_repo(tmp, form=form)
                self.assertEqual(release.tag_form(root), want)

    def test_majority_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp, form="-v")
            sh(root, "tag", "demo--v0.9.0")
            self.assertEqual(release.tag_form(root), "-v")
            self.assertEqual(release.tags_for(root, "demo", "-v"), ["demo-v1.0.0"])


class Status(unittest.TestCase):
    def test_clean_repo_proposes_minor(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp)
            s = release.status(demo)
            self.assertEqual(s["problems"], [])
            self.assertEqual(s["proposed_version"], "1.1.0")
            self.assertEqual(s["last_tag"], "demo-v1.0.0")
            self.assertEqual(len(s["commits_since_last_tag"]), 1)

    def test_finds_other_tag_form_and_readme_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp, readme_version="0.9.0")
            text = (demo / "CHANGELOG.md").read_text().replace("demo-v1.0.0", "demo--v1.0.0")
            (demo / "CHANGELOG.md").write_text(text)
            problems = release.status(demo)["problems"]
            self.assertTrue(any("tag form demo-v" in p for p in problems))
            self.assertTrue(any("README" in p and "0.9.0" in p for p in problems))

    def test_version_in_a_description_cell_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp)
            self.assertEqual(release.readme_versions(root, "demo"), ["1.0.0"])

    def test_empty_unreleased(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp, unreleased="\n")
            self.assertIsNone(release.status(demo)["proposed_bump"])

    def test_without_folders_takes_the_changed_plugins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp, origin=True)
            out = run(root, "status", "--json")
            self.assertEqual([r["plugin"] for r in json.loads(out.stdout)], ["demo"])


class Apply(unittest.TestCase):
    def test_writes_all_files_in_the_tag_form_of_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, demo = make_repo(tmp)
            release.apply(demo, "1.1.0", "2026-10-13")
            self.assertIn('"version": "1.1.0"', (demo / ".claude-plugin/plugin.json").read_text())
            text = (demo / "CHANGELOG.md").read_text()
            self.assertIn("## [Unreleased]\n\n## [1.1.0] - 2026-10-13\n\n### Added\n\n- A new skill.", text)
            self.assertIn("[Unreleased]: https://github.com/o/r/compare/demo-v1.1.0...HEAD", text)
            self.assertIn("[1.1.0]: https://github.com/o/r/compare/demo-v1.0.0...demo-v1.1.0", text)
            self.assertIn("[1.0.0]: https://github.com/o/r/releases/tag/demo-v1.0.0", text)
            readme = (root / "README.md").read_text()
            self.assertIn("| [demo](plugins/demo/README.md) | 1.1.0 | Says hello. |", readme)
            self.assertIn("| [other](plugins/other/README.md) | 1.0.0 | Says bye. Needs demo 1.0.0 or later. |", readme)
            self.assertEqual(release.status(demo)["problems"], [])

    def test_no_tags_gives_the_claude_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp, form=None)
            release.apply(demo, "1.1.0", "2026-10-13")
            self.assertIn("compare/demo--v1.0.0...demo--v1.1.0", (demo / "CHANGELOG.md").read_text())

    def test_changelog_without_links_gets_no_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp, links=False)
            release.apply(demo, "1.1.0", "2026-10-13")
            self.assertNotIn("]: ", (demo / "CHANGELOG.md").read_text())

    def test_two_plugins_in_one_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp)
            other = root / "plugins/other"
            text = (other / "CHANGELOG.md").read_text().replace("## [Unreleased]\n", "## [Unreleased]\n\n### Fixed\n\n- A fix.\n", 1)
            (other / "CHANGELOG.md").write_text(text)
            out = run(root, "apply", "plugins/demo", "1.1.0", "plugins/other", "1.0.1", "--date", "2026-12-13")
            self.assertEqual(out.returncode, 0, out.stderr)
            readme = (root / "README.md").read_text()
            self.assertIn("| [demo](plugins/demo/README.md) | 1.1.0 |", readme)
            self.assertIn("| [other](plugins/other/README.md) | 1.0.1 | Says bye. Needs demo 1.0.0 or later. |", readme)
            self.assertIn("## [1.0.1] - 2026-12-13", (other / "CHANGELOG.md").read_text())
            self.assertEqual(run(root, "apply", "plugins/demo").returncode, 1)

    def test_marketplace_version_follows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, demo = make_repo(tmp)
            path = root / ".claude-plugin/marketplace.json"
            data = json.loads(path.read_text())
            data["plugins"][0]["version"] = "1.0.0"
            path.write_text(json.dumps(data, indent=2))
            release.apply(demo, "1.1.0", "2026-10-13")
            self.assertEqual(json.loads(path.read_text())["plugins"][0]["version"], "1.1.0")
            self.assertNotIn("version", json.loads(path.read_text())["plugins"][1])

    def test_refuses_lower_version_and_empty_unreleased(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp)
            with self.assertRaises(SystemExit):
                release.apply(demo, "1.0.0", "2026-10-13")
        with tempfile.TemporaryDirectory() as tmp:
            _, demo = make_repo(tmp, unreleased="\n")
            with self.assertRaises(SystemExit):
                release.apply(demo, "1.1.0", "2026-10-13")


class BumpCheck(unittest.TestCase):
    def commit(self, root, message):
        sh(root, "add", "-A")
        sh(root, "commit", "-qm", message)

    def test_evals_pass_docs_fail_release_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp)
            sh(root, "checkout", "-q", "-b", "feat", "main~1")
            other = root / "plugins/other"
            (other / "evals").mkdir()
            (other / "evals/case.md").write_text("x")
            self.commit(root, "evals")
            self.assertEqual(run(root, "bump-check", "--base", "main~1").returncode, 0)
            (other / "README.md").write_text("A typo fix.\n")
            self.commit(root, "docs: typo")
            out = run(root, "bump-check", "--base", "main~1")
            self.assertEqual(out.returncode, 1)
            self.assertIn("ERROR other", out.stdout)
            text = (other / "CHANGELOG.md").read_text().replace("## [Unreleased]\n", "## [Unreleased]\n\n### Fixed\n\n- Typo.\n", 1)
            (other / "CHANGELOG.md").write_text(text)
            release.apply(other, "1.0.1", "2026-10-13")
            self.commit(root, "release")
            self.assertEqual(run(root, "bump-check", "--base", "main~1").returncode, 0)

    def test_lower_version_fails_and_head_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, demo = make_repo(tmp)
            manifest = demo / ".claude-plugin/plugin.json"
            manifest.write_text(manifest.read_text().replace("1.0.0", "0.9.0"))
            self.commit(root, "lower")
            self.assertEqual(run(root, "bump-check", "--base", "main~2").returncode, 1)
            self.assertEqual(run(root, "bump-check", "--base", "main~2", "--head", "main~1").returncode, 1)
            self.assertEqual(run(root, "bump-check", "--base", "main~2", "--head", "main~2").returncode, 0)

    def test_change_that_is_not_committed_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp)
            (root / "plugins/other/new.md").write_text("new\n")
            out = run(root, "bump-check", "--base", "main~1")
            self.assertEqual(out.returncode, 1)
            self.assertIn("ERROR other", out.stdout)


class Tag(unittest.TestCase):
    def released(self, tmp):
        root, demo = make_repo(tmp, origin=True)
        release.apply(demo, "1.1.0", "2026-12-13")
        sh(root, "commit", "-qam", "release demo 1.1.0")
        sh(root, "push", "-q", "origin", "main")
        return root, demo

    def test_tags_at_head_of_main_and_pushes_only_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = self.released(tmp)
            env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "tag.gpgsign", "GIT_CONFIG_VALUE_0": "false",
                   "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}
            (root / "notes.txt").write_text("untracked")  # an untracked file does not stop the tag
            out = run(root, "tag", "plugins/demo", "plugins/other", env=env)
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            self.assertIn("TAGGED demo-v1.1.0", out.stdout)
            self.assertIn("EXISTS other-v1.0.0", out.stdout)
            self.assertEqual(sh(root, "ls-remote", "--tags", "origin"), "")
            self.assertEqual(sh(root, "rev-parse", "demo-v1.1.0^{commit}"), sh(root, "rev-parse", "HEAD"))
            sh(root, "tag", "-d", "demo-v1.1.0")
            out = run(root, "tag", "plugins/demo", "--push", env=env)
            self.assertIn("PUSHED demo-v1.1.0", out.stdout)
            self.assertIn("refs/tags/demo-v1.1.0", sh(root, "ls-remote", "--tags", "origin"))

    def test_refuses_other_branch_dirty_tree_and_stale_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, demo = self.released(tmp)
            sh(root, "checkout", "-q", "-b", "feat")
            self.assertIn("HEAD is on feat", run(root, "tag", "plugins/demo").stderr)
            sh(root, "checkout", "-q", "main")
            with (demo / "CHANGELOG.md").open("a") as fh:
                fh.write("x\n")
            self.assertIn("working tree", run(root, "tag", "plugins/demo").stderr)
            sh(root, "add", "-A")
            sh(root, "commit", "-qm", "local only")
            self.assertIn("not equal to origin/main", run(root, "tag", "plugins/demo").stderr)
            self.assertEqual(sh(root, "tag", "-l", "demo-v1.1.0"), "")


class PullRequest(unittest.TestCase):
    def test_no_github_origin_gives_not_made_without_gh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, demo = make_repo(tmp, origin=True)
            release.apply(demo, "1.1.0", "2026-12-13")
            bin_dir = pathlib.Path(tmp) / "bin"
            bin_dir.mkdir()
            marker = pathlib.Path(tmp) / "gh-called"
            (bin_dir / "gh").write_text(f"#!/bin/sh\ntouch {marker}\nexit 1\n")
            (bin_dir / "gh").chmod(0o755)
            env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
            out = run(root, "pr", "plugins/demo", "plugins/other", env=env)
            self.assertEqual(out.returncode, 1)
            self.assertIn("NOT MADE: origin", out.stdout)
            self.assertFalse(marker.exists())
            body = (root / ".git" / release.BODY_FILE).read_text()
            self.assertIn("| demo | 1.1.0 |", body)
            self.assertIn("| other | 1.0.0 |", body)
            self.assertIn("- A new skill.", body)

    def test_slug(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = make_repo(tmp)
            sh(root, "remote", "add", "origin", "git@github.com:o/r.git")
            self.assertEqual(release.github_slug(root), "o/r")


if __name__ == "__main__":
    unittest.main()
