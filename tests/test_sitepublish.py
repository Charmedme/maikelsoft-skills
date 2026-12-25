"""Tests for doc-site/scripts/sitepublish.py: the workflows of the publish step and the privacy pass before a push.

Run: python3 -m unittest tests.test_sitepublish
"""
import contextlib
import io
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins/dev-docs/skills/doc-site/scripts"))
import sitepublish  # noqa: E402


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = sitepublish.main(list(argv))
    return code, out.getvalue()


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "config", "user.email", "1+owner@users.noreply.github.com"], check=True)
        subprocess.run(["git", "-C", str(self.repo), "config", "user.name", "Owner"], check=True)

    def add(self, rel, text, commit=True):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text) if isinstance(text, bytes) else path.write_text(text, encoding="utf-8")
        if commit:
            subprocess.run(["git", "-C", str(self.repo), "add", rel], check=True)


class Workflows(Repo):
    def test_both_workflows_have_pinned_actions_and_the_checks(self):
        code, out = run("--site", "docs-site", "--site-url", "https://owner.example.io/repo/", "--repo", str(self.repo))
        self.assertEqual(code, 0, out)
        deploy = (self.repo / ".github/workflows/deploy.yml").read_text(encoding="utf-8")
        check = (self.repo / ".github/workflows/check.yml").read_text(encoding="utf-8")
        self.assertIn("pull_request:", check)
        self.assertIn("branches: [main]", deploy)
        for step in ("doccheck.py", "unittest discover", "sitecheck.py docs-site/dist", "pagecheck.py", "missing image"):
            self.assertIn(step, check)
            self.assertIn(step, deploy)
        for action in ("configure-pages", "upload-pages-artifact", "deploy-pages"):
            self.assertRegex(deploy, rf"actions/{action}@[0-9a-f]{{40}} # v")
        self.assertNotIn("@@", deploy + check)
        self.assertIn("id-token: write", deploy)

    def test_an_existing_workflow_needs_force(self):
        args = ("--site-url", "https://owner.example.io/", "--repo", str(self.repo))
        self.assertEqual(run(*args)[0], 0)
        self.assertEqual(run(*args)[0], 2)
        self.assertEqual(run(*args, "--force")[0], 0)

    def test_the_static_profile_builds_with_build_site_and_copies_the_checkers(self):
        code, out = run("--static", "--site-url", "https://owner.example.io/", "--repo", str(self.repo))
        self.assertEqual(code, 0, out)
        self.assertIn("build_site.py --pages docs/manual", (self.repo / ".github/workflows/deploy.yml").read_text())
        self.assertNotIn("setup-node", (self.repo / ".github/workflows/check.yml").read_text())
        self.assertTrue((self.repo / "docs-site/scripts/sitecheck_structure.py").is_file())

    def test_a_site_url_is_needed(self):
        self.assertEqual(run("--repo", str(self.repo))[0], 2)


class Privacy(Repo):
    def test_a_clean_repository_passes(self):
        self.add("docs/manual/a.md", "# A\n\nEen pagina.\n")
        code, out = run("--privacy", "--repo", str(self.repo))
        self.assertEqual(code, 0, out)

    def test_a_local_path_an_untracked_image_and_magick_fail(self):
        self.add("docs/manual/a.md", "# A\n\n![Scherm](img/a.png)\n\nZie /home/someone/project/x.\n")
        self.add("docs/manual/img/a.png", b"\x89PNG", commit=False)
        self.add(".github/workflows/x.yml", "run: magick a.png -resize 50% b.png\n")
        code, out = run("--privacy", "--repo", str(self.repo))
        self.assertEqual(code, 1)
        self.assertIn("absolute local path", out)
        self.assertIn("is not in git", out)
        self.assertIn("ImageMagick", out)

    def test_a_personal_commit_email_fails_and_a_comment_warns(self):
        self.add("docs/manual/a.md", "# A\n\n<!-- note for the team -->\nTekst.\n")
        subprocess.run(["git", "-C", str(self.repo), "config", "user.email", "person@mail.invalid"], check=True)
        code, out = run("--privacy", "--repo", str(self.repo))
        self.assertEqual(code, 1)
        self.assertIn("not a noreply address", out)
        self.assertIn("HTML comment", out)
        self.assertEqual(run("--privacy", "--repo", str(self.repo), "--allow-email", "person@mail.invalid")[0], 0)


if __name__ == "__main__":
    unittest.main()
