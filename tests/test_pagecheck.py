"""Tests for plugins/dev-docs/shared/pagecheck.py. Run: python3 -m unittest discover -s tests

The runs --plan, page, --release --pre, and --release, the exit codes, the
front-matter parser, and odd input. A clean set passes each
run with no finding, so that no rule flags normal text. The match and no-match
cases of each rule are in test_pagecheck_rules.py.
"""
import contextlib
import hashlib
import io
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs" / "shared"))
import pagecheck  # noqa: E402

DESC = {"nl": "Deze pagina laat zien hoe het werk op het bord loopt, met de stappen, de rollen en de controle aan het einde.",
        "en": "This page shows how the work on the board moves, with the steps, the roles, and the check at the end of the work."}
APPLIES = {"tutorial", "quickstart", "how-to", "reference", "troubleshooting"}


def page(title, kind, body, lang="nl", audience="end-user", **extra):
    fields = {"title": title, "description": DESC[lang], "type": kind, "owner": "Team Docs",
              "last_validated": "2026-12-01", "audience": audience, "status": "draft"}
    if kind in APPLIES:
        fields["applies_to"] = "Planbord 4.2"
    if audience == "end-user":
        fields["search_terms"] = "werk, taak" if lang == "nl" else "work, task"
    fields.update(extra)
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in fields.items()) + "---\n\n" + body


def table(name, cols, *rows):
    return (f"## {name}\n\n| {' | '.join(cols)} |\n|{'---|' * len(cols)}\n"
            + "".join(f"| {' | '.join(r)} |\n" for r in rows) + "\n")


def style(lang, pronoun, verbs, terms=()):
    dec = [("languages", "nl, en"), ("source_language", lang), ("pronoun", pronoun), ("ui_verb", verbs),
           ("menu_separator", ">"), ("tokens_file", ""), ("title_verbs", ""), ("names", "Planbord, GitHub"),
           ("allowed_domains", "planbord.example.com")]
    return ("# Style\n\n" + table("Decisions", ["key", "value"], *dec)
            + table("Terms", ["term_nl", "term_en", "definition", "explain", "banned"], *terms)
            + table("Open decisions", ["id", "question", "owner", "date", "status"],
                    ("OPEN-3", "Gebruiken we je?", "PO", "2026-12-21", "open")))


PLAN = ("# Plan\n\n" + table(
    "Pages", ["path", "type", "title", "section", "audience", "owner", "writer", "process", "status", "old_paths",
              "reader", "translate"],  # the owner left 3 pages out of the English scope at G-plan
    ("index.md", "start", "Start", "Start", "end-user", "Docs", "doc-manual", "", "draft", "", "", ""),
    ("kanban/index.md", "process", "Werken met het bord", "Kanban", "end-user", "Docs", "doc-manual", "kanban", "draft", "", "", ""),
    ("kanban/een-item-maken.md", "how-to", "Een item maken", "Kanban", "end-user", "Docs", "doc-howto", "kanban", "draft", "", "", ""),
    ("release/index.md", "process", "Een release maken", "Release", "end-user", "Docs", "doc-manual", "release", "draft", "", "", "no"),
    ("git/index.md", "explanation", "Git in het team", "Git", "end-user", "Docs", "doc-explanation", "", "draft", "", "", "no"),
    ("git/rebase.md", "how-to", "Een branch rebasen", "Git", "end-user", "Docs", "doc-howto", "", "draft", "", "", "no"),
    ("naslag/rollen.md", "reference", "Rollen", "Naslag", "end-user", "Docs", "doc-reference", "", "draft", "", "", "no"))
    + table("Roles", ["id", "title", "page"], ("po", "Productowner", "naslag/rollen.md"))
    + table("Processes", ["id", "title", "page"], ("kanban", "Werken met het bord", "kanban/index.md"),
            ("release", "Een release maken", "release/index.md"))
    + table("Subtopics", ["id", "title", "section", "used_by", "methods"], ("git", "Git", "Git", "kanban, release", "3")))

SUMMARY_NL = ":::note[In het kort]\n**Doel:** {}\n**Voor wie:** teamleden.\n**Wanneer:** als er nieuw werk is.\n**Vooraf nodig:** een account.\n:::\n\n"
SUMMARY_EN = ":::note[In short]\n**Goal:** {}\n**For:** team members.\n**When:** when new work comes in.\n**Needs:** an account.\n:::\n\n"
HOWTO_TERMS = "werk, taak, kaart, hoe zet ik nieuw werk op het bord, mijn item staat niet op het bord"  # the whole questions too
HOWTO_NL = page("Een item maken", "how-to", SUMMARY_NL.format("nieuw werk op het bord zetten.") + """## Voorbereiding
Je hebt een project nodig. De [three amigos](../naslag/woordenlijst.md#three-amigos) bespreken het item eerst.
## Stappen
1. Kies **Nieuw item**.
2. Typ de titel.
3. Kies **Instellingen > Account** en kies **Opslaan**.
## Controleren of het werkt
Het item staat in de kolom Backlog. Zodra de import klaar is, zie je het item.
Past dit niet? Lees dan [Een release maken](../release/index.md).
Per ongeluk gemaakt? Verwijder het item dan weer.
## Zie ook
- [Werken met het bord](../kanban/index.md)
""", search_terms=HOWTO_TERMS)
HOWTO_EN = page("Create an item", "how-to", SUMMARY_EN.format("put new work on the board.") + """## Before you start
You need a project. The [three amigos](../naslag/woordenlijst.md#three-amigos) talk about the item first.
## Steps
1. Select **New item**.
2. Type the title.
3. Select **Save**. As soon as the import ends, you see the item.
## Make sure that it works
The item is in the column Backlog.
If this does not apply, read [Work with the board](index.md).
Did it by mistake? Delete the item again.
## Related
- [Work with the board](../kanban/index.md)
""", lang="en", source_commit="3f2c1ab")
PROCESS_NL = page("Werken met het bord", "process", SUMMARY_NL.format("werk zichtbaar maken van idee tot klaar.") + """## Het proces
![Het bord met vier kolommen](../img/bord.svg)
Het bord heeft vier kolommen. Het werk gaat van links naar rechts.
## Rollen
| Rol | Status | Wat de rol inbrengt |
|---|---|---|
| Productowner | verplicht | Zet de volgorde van het werk. |
| Tester | optioneel | Toetst de criteria. |
## Taken
- [Een item maken](een-item-maken.md)
- [Git bij het bord](../git/index.md)
""", search_terms="werk, taak, ik zie geen kolommen, de release lukt niet")
PROCESS_EN = page("Work with the board", "process", SUMMARY_EN.format("make work visible from idea to done.") + """## The process
The board has four columns. The work moves from left to right.
## Roles
| Role | Status | What the role brings |
|---|---|---|
| Product owner | required | Sets the order of the work. |
| Tester | optional | Checks the criteria. |
## Tasks
- [Git on the board](../git/index.md)
""", lang="en", source_commit="3f2c1ab")
RELEASE_NL = PROCESS_NL.replace("Werken met het bord", "Een release maken")
REBASE_NL = page("Een branch rebasen", "how-to", SUMMARY_NL.format("je branch bijwerken met de laatste versie.") + """## Voorbereiding
Je hebt een branch op GitHub. GitHub bewaart een branch 90 dagen na de merge. <!-- fact:F1 -->
## Stappen
1. Open de branch.
2. Kies **Opslaan**.
![Twee branches voor en na een rebase](../img/rebase.svg)
## Controleren of het werkt
De branch staat bovenaan.
Past dit niet? Lees dan [Een item maken](../kanban/een-item-maken.md).
Per ongeluk gedaan? Zet de branch dan terug.
## Zie ook
- [Werken met het bord](../kanban/index.md)
""", search_terms="werk, taak, mijn branch is oud")
ROLES_NL = page("Rollen", "reference", "Deze lijst geeft elke rol van het team.\n\n| Rol | Taak |\n|---|---|\n| Productowner | Zet de volgorde. |\n"
                "\n## Zie ook\n- [Werken met het bord](../kanban/index.md)\n",
                search_terms="werk, taak, ik weet niet wie de volgorde zet")
QUICK_EN = page("Make your first call", "quickstart", SUMMARY_EN.format("get a first answer from the API.") + """## Authentication
Each request sends the key in a header. This command stores the key:
```sh
export PLANBORD_KEY=your-key
```
## First request
This command gets the list of projects:
```sh
curl -H "Authorization: Bearer $PLANBORD_KEY" https://api.example.com/v2/projects
```
## Response
The API sends this answer:
```json
{"projects": []}
```
## Next steps
- [Start a local server](../start-a-local-server.md)
""", lang="en", audience="developer", samples_tested="docs-samples")
LOCAL_EN = page("Start a local server", "how-to", SUMMARY_EN.format("run the API on your computer.") + """## Before you start
You need Node.js 22 from [nodejs.org](https://nodejs.org/).
## Steps
1. Start the server. This command starts it:
   ```sh
   npm run dev -- --port 8080
   ```
2. Send a test request. This command asks for the health status:
   ```sh
   curl http://localhost:8080/health
   ```
## Make sure that it works
The server answers with this text:
```text
ok
```
When this does not fit: read [Make your first call](../make-your-first-call.md).
## Related
- [Make your first call](../make-your-first-call.md)
""", lang="en", audience="developer", samples_tested="docs-samples")
PAGES = {"manual": {"kanban/een-item-maken.md": HOWTO_NL, "en/kanban/een-item-maken.md": HOWTO_EN,
                    "kanban/index.md": PROCESS_NL, "en/kanban/index.md": PROCESS_EN, "release/index.md": RELEASE_NL,
                    "git/rebase.md": REBASE_NL, "naslag/rollen.md": ROLES_NL},
         "developer": {"make-your-first-call.md": QUICK_EN, "start-a-local-server.md": LOCAL_EN}}
QUESTIONS = (("Q1", "end-user", "task", "Hoe zet ik nieuw werk op het bord?", "kanban/een-item-maken.md", "2", "item maken"),
             ("Q2", "end-user", "problem", "Mijn item staat niet op het bord.", "kanban/een-item-maken.md", "3", "item kolom"),
             ("Q3", "end-user", "problem", "Ik zie geen kolommen.", "kanban/index.md", "Het proces", "kolommen, bord"),
             ("Q4", "end-user", "problem", "De release lukt niet.", "release/index.md", "Taken", "release"),
             ("Q5", "end-user", "problem", "Mijn branch is oud.", "git/rebase.md", "1", "branch"),
             ("Q6", "end-user", "problem", "Ik weet niet wie de volgorde zet.", "naslag/rollen.md", "-", "volgorde, rol"),
             ("Q7", "end-user", "gap", "Kan ik het bord printen?", "none", "none", ""))
TASK_TEST = "# Task test\n\n" + table("Questions", ["id", "audience", "kind", "question", "answer_page", "answer_step", "search"],
                                       *QUESTIONS)
COVERAGE = (("Een item maken", "README.md", "kanban/een-item-maken.md", ""), ("Het bord printen", "README.md", "", "OPEN-3"))
SYNONYMS = (("item", "kaart"),)
TASK_TEST += table("Coverage", ["feature", "source", "page", "open"], *COVERAGE) + table("Synonyms", ["word", "synonyms"], *SYNONYMS)
TERMS = [("three amigos", "three amigos", "Een overleg van drie rollen.", "yes", "")]


class Fixture(unittest.TestCase):
    """A clean set in a temporary folder: docs/_meta/<set>/ and docs/<set>/."""
    set_name = "manual"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.meta = self.root / "docs/_meta" / self.set_name
        self.content = self.root / "docs" / self.set_name
        dev = self.set_name == "developer"
        self.write_meta("style.md", style("en", "", "en=select", TERMS) if dev else style("nl", "je", "nl=kies, en=select", TERMS))
        self.write_meta("plan.md", PLAN if not dev else "# Plan\n")
        self.write_meta("labels.md", "# Labels\n\n" + table("Labels", ["label_nl", "label_en", "screen", "source", "status"],
                        ("Nieuw item", "New item", "Bord", "nl.json", ""), ("Opslaan", "Save", "Item", "nl.json", "confirmed"),
                        ("Instellingen", "Settings", "Menu", "nl.json", ""), ("Account", "Account", "Menu", "nl.json", "")))
        if not dev:
            self.write_meta("task-test.md", TASK_TEST)
        self.write_meta("facts.md", "# Facts\n\n" + table("Facts", ["id", "fact", "url", "fetched", "condition"],
                        ("F1", "GitHub bewaart een branch 90 dagen.", "https://help.example.com/x", "2026-12-20", "")))
        self.write_meta("images.md", "# Images\n\n" + table(
            "Images", ["file", "kind", "signs", "alt", "legend", "source", "rounds", "verdict"],
            ("img/bord.svg", "diagram", "kolom, kaart", "Het bord", "yes", "bord.json", "1", "pass"),
            ("img/rebase.svg", "diagram", "none", "Twee branches", "no", "rebase.json", "2", "pass")))
        self.approvals([("2026-12-10", "G-plan", "7 pagina's", "ja", "3f2c1ab")])
        self.verify()
        for rel, text in PAGES[self.set_name].items():
            self.write(self.content / rel, text)

    def tearDown(self):
        self.tmp.cleanup()

    def reset(self, set_name):
        self.tearDown()
        self.set_name = set_name
        self.setUp()

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        for src in re.findall(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)", text) if path.suffix in (".md", ".mdx") else []:
            (path.parent / src).parent.mkdir(parents=True, exist_ok=True)  # PC-IMG-FILE: the image of a page exists
            (path.parent / src).touch()

    def write_meta(self, name, text):
        self.write(self.meta / name, text)

    def approvals(self, rows):
        self.write_meta("approvals.md", "# Approvals\n\n" + table("Approvals", ["date", "gate", "scope", "words", "ref"], *rows))

    def verify(self, tokens=""):
        digest = hashlib.sha256((self.meta / "style.md").read_bytes()).hexdigest()
        self.write_meta("verify.md", "# Verify run\n\n" + table("Run", ["key", "value"], ("date", "2026-12-20"),
                        ("style_hash", digest), ("tokens_hash", tokens))
                        + table("Facts", ["id", "verdict", "quote", "fetched"],
                                ("F1", "SUPPORTED", "\"kept for 90 days\"", "2026-12-20")))

    def run_check(self, *args, paths=()):
        profile = "developer" if self.set_name == "developer" else "end-user"
        argv = ["--profile", profile, "--meta", str(self.meta), "--content", str(self.content), "--today", "2026-12-21"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                code, found, _, _ = pagecheck.check(argv + list(args) + [str(self.content / p) for p in paths])
            except pagecheck.UsageError:
                return 2, []
        return code, found

    def rules(self, *args, paths=()):
        return {f[3] for f in self.run_check(*args, paths=paths)[1]}

    def edit(self, rel, old, new):
        path = self.content / rel
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, f"{old!r} must be once in {rel}")
        path.write_text(text.replace(old, new), encoding="utf-8")



class CleanSets(Fixture):
    def test_clean_manual_has_no_finding(self):
        self.assertEqual(self.run_check(), (0, []))

    def test_clean_developer_set_has_no_finding(self):
        self.reset("developer")
        self.assertEqual(self.run_check(), (0, []))

    def test_clean_plan_has_no_finding(self):
        self.assertEqual(self.run_check("--plan"), (0, []))

    def test_release_pre_passes_before_the_g_release_row(self):
        self.assertEqual(self.run_check("--release", "--pre"), (0, []))

    def test_release_needs_g_release_and_no_draft(self):
        code, found = self.run_check("--release")
        self.assertEqual((code, {f[3] for f in found}), (1, {"PC-APPROVE", "PC-STATUS"}))
        for rel in PAGES["manual"]:
            path = self.content / rel
            path.write_text(path.read_text(encoding="utf-8").replace("status: draft", "status: ready"), encoding="utf-8")
        self.approvals([("2026-12-10", "G-plan", "7 pagina's", "ja", "3f2c1ab"),
                        ("2026-12-21", "G-release", "7 pagina's", "ja", "https://preview.example.com")])
        self.assertEqual(self.run_check("--release"), (0, []))


class Plan(Fixture):
    def test_plan_rules(self):
        row = next(x for x in PLAN.splitlines() if x.startswith("| naslag/rollen.md"))
        moved = PLAN.replace(row + "\n", "").replace("| kanban/index.md", row + "\n| kanban/index.md", 1)
        for rule, plan in (("PC-PLAN-ORDER", moved), ("PC-PLAN-SUB", PLAN.replace("| git | Git | Git |", "| git | Git | Kanban |")),
                           ("PC-PLAN-TYPE", PLAN.replace("| Docs | doc-howto | kanban", "| Docs | doc-reference | kanban")),
                           ("PC-PLAN-TYPE", PLAN.replace("| git/index.md | explanation", "| git/index.md | concept"))):
            with self.subTest(rule=rule):
                self.write_meta("plan.md", plan)
                self.assertIn(rule, self.rules("--plan"))
                self.write_meta("plan.md", PLAN)
                self.assertNotIn(rule, self.rules("--plan"))

    def test_navigation_label_and_overview_page(self):
        self.write_meta("plan.md", PLAN.replace("| Kanban |", "| Werken met het bord van het hele team |"))
        self.assertIn("PC-TITLE-CODE", self.rules(paths=["kanban/index.md"]))
        self.write(self.content / "git/index.md", page("Git in het team", "explanation", "Git bewaart elke versie.\n"))
        self.assertNotIn("PC-METHOD-IMG", self.rules(paths=["git/index.md"]))


class Release(Fixture):
    def test_drift(self):
        self.write_meta("style.md", (self.meta / "style.md").read_text(encoding="utf-8") + "\n")
        self.assertIn("PC-DRIFT", self.rules("--release", "--pre"))

    def test_tokens_hash_only_with_tokens_file(self):
        text = (self.meta / "style.md").read_text(encoding="utf-8")
        self.write_meta("style.md", text.replace("| tokens_file |  |", "| tokens_file | docs-site/tokens.json |"))
        self.write(self.root / "docs-site/tokens.json", "{}")
        self.verify()
        self.assertIn("PC-DRIFT", self.rules("--release", "--pre"))
        self.verify(hashlib.sha256(b"{}").hexdigest())
        self.assertNotIn("PC-DRIFT", self.rules("--release", "--pre"))

    def test_praise_or_open_is_no_approval(self):
        for words, fires in (("mooi", True), ("open", True), ("nee", True), ("ja", False), ("Yes, approved", False)):
            with self.subTest(words=words):
                self.approvals([("2026-12-10", "G-plan", "7 pagina's", words, "3f2c1ab")])
                self.assertEqual("PC-APPROVE" in self.rules("--release", "--pre"), fires)

    def test_fact_needs_a_quote_in_the_release_run(self):
        self.write_meta("verify.md", (self.meta / "verify.md").read_text(encoding="utf-8").replace("SUPPORTED", "WRONG"))
        self.assertNotIn("PC-FACT", self.rules())
        self.assertIn("PC-FACT", self.rules("--release", "--pre"))

    def test_g_release_before_g_plan(self):
        self.approvals([("2026-12-10", "G-plan", "x", "ja", "a"), ("2026-12-09", "G-release", "x", "ja", "b")])
        self.assertIn("PC-APPROVE", self.rules("--release"))

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_page_written_before_g_plan(self):
        git = ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        env = {"GIT_AUTHOR_DATE": "2026-12-01T10:00:00", "GIT_COMMITTER_DATE": "2026-12-01T10:00:00", "PATH": "/usr/bin:/bin"}
        for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "pages"]):
            subprocess.run(git + cmd, cwd=self.root, env=env, capture_output=True, check=True)
        self.assertIn("PC-APPROVE", self.rules("--release", "--pre"))
        self.approvals([("2026-11-30", "G-plan", "7 pagina's", "ja", "3f2c1ab")])
        self.assertNotIn("PC-APPROVE", self.rules("--release", "--pre"))


class Edges(Fixture):
    def test_todo_with_blocked_by_and_pronoun_majority(self):
        self.edit("kanban/een-item-maken.md", "status: draft", "status: draft\nblocked_by: OPEN-3")
        self.edit("kanban/een-item-maken.md", "Het item staat", "<!-- TODO: de kolom. --> Het item staat")
        self.assertNotIn("PC-LEAK", self.rules(paths=["kanban/een-item-maken.md"]))
        self.write_meta("style.md", (self.meta / "style.md").read_text(encoding="utf-8").replace("| pronoun | je |", "| pronoun |  |"))
        self.edit("kanban/een-item-maken.md", "Je hebt een project", "Daarna ziet u het bord. Je hebt een project")
        found = [f for f in self.run_check(paths=["kanban/een-item-maken.md"])[1] if f[3] == "PC-NL"]
        self.assertEqual([f[4] for f in found], ["'u': this set uses 'je'"])

    def test_length_with_and_without_variant_headings(self):
        words = "Het item staat in de kolom Backlog. " * 200
        self.edit("kanban/een-item-maken.md", "2. Typ de titel.", "2. Typ de titel.\n" + words)
        self.assertEqual(sum(f[3] == "PC-LEN" for f in self.run_check(paths=["kanban/een-item-maken.md"])[1]), 2)
        self.edit("kanban/een-item-maken.md", "2. Typ de titel.\n", "### In de browser\n2. Typ de titel.\n### Op de telefoon\n")
        self.assertEqual(sum(f[3] == "PC-LEN" for f in self.run_check(paths=["kanban/een-item-maken.md"])[1]), 1)

    def test_odd_input_does_not_crash(self):
        mdx = "import Card from './card.astro';\n\n" + HOWTO_NL.split("---\n\n", 1)[1]
        cases = {"a.mdx": HOWTO_NL.replace("---\n\n", "---\n\n" + mdx.split("\n")[0] + "\n\n", 1),
                 "b.md": HOWTO_NL.replace("\n", "\r\n"), "c.md": "\ufeff" + HOWTO_NL, "d.md": "# Geen front matter\n",
                 "e.md": "", "f.md": HOWTO_NL.replace("**Doel:**", "Een losse regel.\n**Doel:**")}
        for name, text in cases.items():
            with self.subTest(page=name):
                self.write(self.content / "kanban" / name, text)
                found = self.rules(paths=["kanban/" + name])
                self.assertEqual("PC-FM" in found, name in ("d.md", "e.md"))
        self.write_meta("style.md", (self.meta / "style.md").read_text(encoding="utf-8").replace("| nl |", "| de |"))
        self.assertEqual(self.run_check()[0], 2)


class Cli(Fixture):
    def main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = pagecheck.main(list(args))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def base(self):
        return ["--profile", "end-user", "--meta", str(self.meta), "--content", str(self.content), "--today", "2026-12-21"]

    def test_exit_codes(self):
        self.assertEqual(self.main(*self.base())[0], 0)
        self.edit("kanban/een-item-maken.md", "type: how-to", "type: guide")
        self.assertEqual(self.main(*self.base())[0], 1)
        self.assertEqual(self.main(*self.base(), str(self.content / "geen.md"))[0], 2)
        self.assertEqual(self.main(*self.base(), "--pre")[0], 2)
        self.assertEqual(self.main("--meta", str(self.meta))[0], 2)
        (self.meta / "labels.md").unlink()
        self.assertEqual(self.main(*self.base())[0], 2)
        self.assertEqual(self.main(*self.base(), "--plan")[0], 0)
        self.write_meta("plan.md", "# Plan\n\n## Pages\n\n| path | type |\n|---|---|\n")
        self.assertEqual(self.main(*self.base(), "--plan")[0], 2)

    def test_text_and_json_output(self):
        self.edit("kanban/een-item-maken.md", "type: how-to", "type: guide")
        code, out = self.main(*self.base())
        self.assertRegex(out, r"een-item-maken\.md:\d+: ERROR PC-FM type 'guide'")
        self.assertIn("pagecheck: ", out)
        code, out = self.main(*self.base(), "--format", "json")
        self.assertIn('"rule": "PC-FM"', out)

    def test_list_absolutes(self):
        self.edit("kanban/een-item-maken.md", "Typ de titel.", "Typ altijd de titel.")
        code, out = self.main(*self.base(), "--list-absolutes")
        self.assertEqual(code, 0)
        self.assertIn("Typ altijd de titel.", out)

    def test_front_matter_parser_reads_flat_keys_and_lists(self):
        ok, fm, at, bad, body = pagecheck.parse_front_matter(
            ["---", "title: \"Een item maken\"", "audience: end-user, po, dev", "  nested: x", "---", "# Body"])
        self.assertTrue(ok)
        self.assertEqual(fm["title"], "Een item maken")
        self.assertEqual(pagecheck.rules.items(fm["audience"]), ["end-user", "po", "dev"])
        self.assertEqual((at["audience"], bad, body), (3, [4], 5))
        self.assertFalse(pagecheck.parse_front_matter(["# No front matter"])[0])
