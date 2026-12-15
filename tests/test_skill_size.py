"""Each SKILL.md stays small enough to survive a compaction.

After a compaction, Claude Code keeps the first 5,000 tokens of each skill, about 20,000 bytes of English text.
The skills docs (code.claude.com/docs/en/skills) also say: keep SKILL.md under 500 lines.
"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAX_LINES = 500  # the hard limit of the docs
MAX_BYTES = 20_000  # about 5,000 tokens: the part of a skill that a compaction keeps
# Skills that were larger than MAX_BYTES when this test came. Each may not grow; move detail to references/.
KNOWN_LARGE = {
    "dev-stack/aspnetcore": 22_581,
    "test-stack/dotnet-testing": 20_899,
    "dev-stack/wolverine": 20_576,
}


class SkillSize(unittest.TestCase):
    def test_each_skill_md_is_under_the_limits(self):
        files = sorted(ROOT.glob("plugins/*/skills/*/SKILL.md"))
        self.assertTrue(files)
        for f in files:
            key = f"{f.parents[2].name}/{f.parent.name}"
            with self.subTest(skill=key):
                data = f.read_bytes()
                self.assertLess(data.count(b"\n"), MAX_LINES)
                self.assertLessEqual(len(data), KNOWN_LARGE.get(key, MAX_BYTES),
                                     "SKILL.md is too large: move detail to references/")

    def test_known_large_skills_still_exist(self):
        for key in KNOWN_LARGE:
            plugin, skill = key.split("/")
            self.assertTrue((ROOT / "plugins" / plugin / "skills" / skill / "SKILL.md").is_file(), key)


if __name__ == "__main__":
    unittest.main()
