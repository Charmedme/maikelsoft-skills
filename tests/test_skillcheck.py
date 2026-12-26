"""Tests for skillcheck.py of the build-skill skill. Run: python3 -m unittest discover -s tests"""
import pathlib
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-build" / "skills" / "build-skill" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import skillcheck  # noqa: E402

GOOD = "---\nname: my-skill\ndescription: Checks things. Use when the user wants things checked.\n---\n\n# My skill\n\nDo it.\n"


def make(files, name="my-skill"):
    tmp = tempfile.TemporaryDirectory()
    folder = pathlib.Path(tmp.name) / name
    for rel, content in files.items():
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return tmp, folder


def rules(folder, severity=None):
    return {r["rule"] for r in skillcheck.check(folder) if severity in (None, r["severity"])}


class SkillCheck(unittest.TestCase):
    def test_good_skill_has_no_errors(self):
        tmp, f = make({"SKILL.md": GOOD, "references/language.md": "x"})
        self.assertEqual(rules(f, "error"), set())
        self.assertEqual(rules(f), set())

    def test_missing_skill_md(self):
        tmp, f = make({"other.md": "x"})
        self.assertIn("SK-FILE", rules(f, "error"))

    def test_name_must_match_folder_and_charset(self):
        tmp, f = make({"SKILL.md": GOOD.replace("my-skill", "My_Skill")})
        self.assertIn("SK-NAME", rules(f, "error"))
        tmp2, f2 = make({"SKILL.md": GOOD}, name="other")
        self.assertIn("SK-NAME", rules(f2, "error"))

    def test_reserved_word_in_name(self):
        tmp, f = make({"SKILL.md": GOOD.replace("my-skill", "claude-helper")}, name="claude-helper")
        self.assertIn("SK-NAME", rules(f, "error"))

    def test_description_too_long_and_tags(self):
        long = GOOD.replace("Checks things.", "x" * 1100)
        tmp, f = make({"SKILL.md": long})
        self.assertIn("SK-DESC", rules(f, "error"))
        tmp2, f2 = make({"SKILL.md": GOOD.replace("Checks things.", "Checks <b>things</b>.")})
        self.assertIn("SK-DESC", rules(f2, "error"))

    def test_first_person_and_missing_trigger(self):
        tmp, f = make({"SKILL.md": "---\nname: my-skill\ndescription: I help with things.\n---\nbody\n"})
        r = rules(f, "warning")
        self.assertIn("SK-DESC3", r)
        self.assertIn("SK-TRIG", r)

    def test_unknown_and_cc_fields(self):
        tmp, f = make({"SKILL.md": GOOD.replace("---\n\n#", "foo: 1\nmodel: haiku\n---\n\n#", 1)})
        r = rules(f, "warning")
        self.assertIn("SK-FIELD", r)
        self.assertIn("SK-PORT", r)

    def test_length_limits(self):
        tmp, f = make({"SKILL.md": GOOD + "line\n" * 320})
        self.assertIn("SK-LEN", rules(f, "warning"))
        tmp2, f2 = make({"SKILL.md": GOOD + "line\n" * 520})
        self.assertIn("SK-LEN", rules(f2, "error"))

    def test_em_dash_and_caps(self):
        tmp, f = make({"SKILL.md": GOOD + "Do this — now.\nYou MUST do it.\n"})
        self.assertIn("HOUSE-DASH", rules(f, "error"))
        self.assertIn("SK-CAPS", rules(f, "warning"))

    def test_broken_link_and_deep_reference(self):
        tmp, f = make({"SKILL.md": GOOD + "See [a](references/a.md) and [b](missing.md).\n",
                       "references/a.md": "See [c](c.md).\n", "references/c.md": "x"})
        r = rules(f)
        self.assertIn("SK-LINK", r)
        self.assertIn("SK-DEEP", r)

    def test_missing_script(self):
        tmp, f = make({"SKILL.md": GOOD + "Run scripts/nope.py now.\n"})
        self.assertIn("SK-SCRIPT", rules(f, "error"))

    def test_long_reference_needs_contents(self):
        tmp, f = make({"SKILL.md": GOOD + "[a](references/a.md)\n", "references/a.md": "line\n" * 120})
        self.assertIn("SK-TOC", rules(f, "warning"))

    def skill(self, desc, extra=""):
        return make({"SKILL.md": f"---\nname: my-skill\ndescription: {desc}\n{extra}---\nbody\n", "references/language.md": "x"})

    def test_unescaped_quote_in_double_quoted_value_is_an_error(self):
        # The case of dev-docs 2.4.1: the skill did not load, and skillcheck gave no finding.
        tmp, f = self.skill('"Use when the user wants a site ("zet een site op") made."')
        self.assertIn("SK-YAML", rules(f, "error"))

    def test_escaped_quotes_and_unicode_escape_pass(self):
        tmp, f = self.skill('"Use when the user wants a site (\\"zet een site op\\") made, caf\\u00e9."')
        self.assertNotIn("SK-YAML", rules(f))
        desc = skillcheck.parse_frontmatter((f / "SKILL.md").read_text().splitlines())[0]["description"]
        self.assertEqual(desc, 'Use when the user wants a site ("zet een site op") made, café.')

    def test_single_quotes_and_unknown_escape(self):
        tmp, f = self.skill("'Use when it''s needed.'")
        self.assertNotIn("SK-YAML", rules(f))
        tmp2, f2 = self.skill("'Use when it's needed.'")
        self.assertIn("SK-YAML", rules(f2, "error"))
        tmp3, f3 = self.skill('"Use when C:\\data is used."')
        self.assertIn("SK-YAML", rules(f3, "error"))

    def test_quote_not_closed_is_an_error(self):
        tmp, f = self.skill('"Use when the user wants things.')
        self.assertIn("SK-YAML", rules(f, "error"))

    def test_plain_value_with_colon_or_comment_is_a_warning(self):
        tmp, f = self.skill("Use when the user wants things. Language: English.")
        self.assertIn("SK-YAML", rules(f, "warning"))
        self.assertNotIn("SK-YAML", rules(f, "error"))
        tmp2, f2 = self.skill("Use when the user wants item #3 #4.")
        self.assertIn("SK-YAML", rules(f2, "warning"))

    def test_nested_map_and_block_scalar_pass(self):
        tmp, f = self.skill("Use when the user wants things.", 'metadata:\n  verified: "2026-12-11"\n  note: a: b\n')
        self.assertNotIn("SK-YAML", rules(f))
        tmp2, f2 = self.skill(">-\n  Use when the user wants things: all of them.")
        self.assertNotIn("SK-YAML", rules(f2))


if __name__ == "__main__":
    unittest.main()
