"""Tests for the page rules in plugins/dev-docs/shared/pagecheck_rules.py.

Run: python3 -m unittest discover -s tests. Each rule of the grill file (section
"Checker rules") fires on its match example and not on its no-match example, in
Dutch and in English. The clean sets and the fixture are in test_pagecheck.py.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_pagecheck import QUICK_EN, DESC, Fixture  # noqa: E402


STEPS = lambda n: "\n".join(f"{i}. Typ de titel." for i in range(1, n + 1))
# (rule, set, page, old text, match text, no-match text). None as no-match text: the clean page.
CASES = [
    ("PC-FM", "manual", "kanban/een-item-maken.md", "type: how-to", "type: guide", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "last_validated: 2026-12-01", "last_validated: 2027-13-01", None),
    ("PC-AGE", "manual", "kanban/een-item-maken.md", "last_validated: 2026-12-01", "last_validated: 2025-11-30",
     "last_validated: 2026-06-01"),
    ("PC-PARTS", "manual", "kanban/een-item-maken.md", "## Stappen", "## Werkwijze", None),
    ("PC-PARTS", "manual", "en/kanban/een-item-maken.md", "## Steps", "## Procedure", None),
    ("PC-PARTS", "manual", "naslag/rollen.md", "Deze lijst geeft", "1. Deze lijst geeft", None),
    ("PC-TITLE-CODE", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: De wizard /setup doorlopen",
     "title: Een project instellen"),
    ("PC-TITLE-CODE", "manual", "en/kanban/een-item-maken.md", "title: Create an item", "title: Run /setup",
     "title: Set up a project"),
    ("PC-TITLE-FORM", "manual", "kanban/een-item-maken.md", "title: Een item maken",
     "title: Instellingen van een project", "title: Inloggen"),
    ("PC-TITLE-FORM", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: Het bord van een project",
     "title: Kanban"),
    ("PC-TITLE-FORM", "manual", "en/kanban/een-item-maken.md", "title: Create an item", "title: Project settings",
     "title: Change the project settings"),
    ("PC-SUMMARY", "manual", "kanban/een-item-maken.md", "**Doel:** nieuw werk op het bord zetten.",
     "**Doel:** Een item maken.", None),
    ("PC-SUMMARY", "manual", "kanban/een-item-maken.md", ":::note[In het kort]", "Een alinea.\n\n:::note[In het kort]", None),
    ("PC-SUMMARY", "manual", "en/kanban/een-item-maken.md", "**Goal:** put new work on the board.",
     "**Goal:** Create an item.", None),
    ("PC-STEPS", "manual", "naslag/rollen.md", "Deze lijst geeft elke rol van het team.",
     "Deze lijst geeft elke rol.\n\n" + STEPS(13), "Deze lijst geeft elke rol.\n\n- " + STEPS(8).replace("\n", "\n- ")),
    ("PC-STEPS", "manual", "kanban/een-item-maken.md", "1. Kies **Nieuw item**.", STEPS(13), STEPS(8)),
    ("PC-LEN", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "Het item staat in de kolom Backlog. " * 100, "Het item staat in de kolom Backlog. " * 40),
    ("PC-TIME", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "Binnenkort kun je exporteren.", "Een nieuw item maken."),
    ("PC-TIME", "manual", "en/kanban/een-item-maken.md", "The item is in the column Backlog.",
     "This is currently in beta.", "Create a new invoice."),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Open /home/ann/docs/x.md",
     "Lees [Home](/home/start/)."),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "Deze afbeelding komt hier zodra hij klaar is.", "Het bestand komt hier terecht."),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "TODO: de kolom.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.",
     "```sh\ncurl http://localhost:8080\n```", None),
    ("PC-LEAK", "developer", "start-a-local-server.md", "You need Node.js 22",
     "Open http://localhost:8080 in the browser. You need Node.js 22", None),
    ("PC-LEAK", "developer", "make-your-first-call.md", "export PLANBORD_KEY=your-key", "export KEY=ghp_abc123",
     "git clone https://github.com/org/repo"),
    ("PC-LEAK", "developer", "make-your-first-call.md", "https://api.example.com/v2/projects",
     "https://api.acme-corp.io/v2/projects", "https://api.planbord.example.com/v2/projects"),
    ("PC-TERMS", "manual", "kanban/een-item-maken.md", "De [three amigos](../naslag/woordenlijst.md#three-amigos) bespreken het item eerst.",
     "De three amigos komen eerst samen.", "**Three amigos**: een overleg van drie rollen."),
    ("PC-TERMS", "manual", "en/kanban/een-item-maken.md", "The [three amigos](../naslag/woordenlijst.md#three-amigos) talk",
     "The three amigos meet first. They talk", "The [three amigos](../glossary.md#three-amigos) meet"),
    ("PC-LABELS", "manual", "kanban/een-item-maken.md", "kies **Opslaan**", "kies **Opslaan als**", "typ **admin**"),
    ("PC-LABELS", "manual", "kanban/een-item-maken.md", "Het item staat", "Kies **Bewaren**. Het item staat",
     "**Let op:** de wijziging is direct zichtbaar. Het item staat"),
    ("PC-LABELS", "manual", "en/kanban/een-item-maken.md", "Select **Save**.", "Select **Save changes**.", "Type **admin**."),
    ("PC-NL", "manual", "kanban/een-item-maken.md", "Je hebt een project nodig.",
     "Kies je project. Daarna ziet u het bord.", "Kies je project. Daarna zie je het bord."),
    ("PC-NL", "manual", "kanban/een-item-maken.md", "Je hebt een project nodig.", "Daarna ziet u uw bord.",
     "Het scherm vraagt \"Weet u het zeker?\". Kies a.u.b. een project."),
    ("PC-VERB", "manual", "kanban/een-item-maken.md", "Kies **Nieuw item**.", "Klik op **Nieuw item**.", None),
    ("PC-VERB", "manual", "en/kanban/een-item-maken.md", "Select **New item**.", "Click **New item**.", None),
    ("PC-CASE", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: Een Project Instellen",
     "title: Een project instellen in GitHub"),
    ("PC-CASE", "manual", "en/kanban/een-item-maken.md", "title: Create an item", "title: Create An Invoice",
     "title: Create an invoice in GitHub"),
    ("PC-ROLES", "manual", "kanban/index.md", "| optioneel | Toetst de criteria. |", "| misschien | Toetst de criteria. |", None),
    ("PC-ROLES", "manual", "kanban/index.md", "| optioneel | Toetst de criteria. |", "| optioneel |  |", None),
    ("PC-ROLES", "manual", "en/kanban/index.md", "| optional | Checks the criteria. |", "| maybe | Checks the criteria. |", None),
    ("PC-LINKS", "manual", "kanban/index.md", "- [Git bij het bord](../git/index.md)\n", "", None),
    ("PC-METHOD-IMG", "manual", "git/rebase.md", "![Twee branches voor en na een rebase](../img/rebase.svg)\n", "", None),
    ("PC-IMG", "manual", "kanban/index.md", "../img/bord.svg", "../img/nieuw.svg", None),
    ("PC-IMG", "manual", "kanban/index.md", "![Het bord met vier kolommen]", "![" + "Het bord. " * 20 + "]", None),
    ("PC-FACT", "manual", "git/rebase.md", "<!-- fact:F1 -->", "<!-- fact:F12 -->", "{/* fact:F1 */}"),
    ("PC-OPEN", "manual", "kanban/een-item-maken.md", "status: draft", "status: draft\nblocked_by: OPEN-9",
     "status: draft\nblocked_by: OPEN-3"),
    ("PC-OPEN", "manual", "kanban/een-item-maken.md", "status: draft", "status: ready\nblocked_by: OPEN-3", None),
    ("PC-CODE", "developer", "make-your-first-call.md", "This command gets the list of projects:\n", "",
     "Deze opdracht haalt de projecten op:\n"),
    ("PC-CODE", "developer", "make-your-first-call.md", "samples_tested: docs-samples\n", "", "samples_tested: no\n"),
    ("PC-QS", "developer", "make-your-first-call.md", "The API sends this answer:\n```json\n{\"projects\": []}\n```",
     "The API sends a list.", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", DESC["nl"], "Te kort.", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "status: draft\napplies_to: Planbord 4.2\n", "status: ready\n", "status: draft\n"),
    ("PC-FM", "manual", "en/kanban/een-item-maken.md", "source_commit: 3f2c1ab\n", "", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "status: draft", "status: draft\nslug: x", None),
    ("PC-FM", "manual", "kanban/een-item-maken.md", "audience: end-user", "audience: end-user, cfo", "audience: end-user, po"),
    ("PC-PARTS", "manual", "kanban/een-item-maken.md", "Past dit niet? Lees dan", "Lees dan", None),
    ("PC-PARTS", "manual", "en/kanban/een-item-maken.md", "## Related", "## Related\n## Undo", "## Undo\nUndo it.\n## Related"),
    ("PC-PARTS", "manual", "en/kanban/een-item-maken.md", "## Related", "## Roll back\nUndo it.\n## Related", None),  # old heading
    ("PC-TITLE-CODE", "manual", "kanban/een-item-maken.md", "title: Een item maken", "title: " + "Een item maken " * 5,
     "title: Een item maken op het bord van het team"),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Gebruik sk_live_123.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "-----BEGIN RSA PRIVATE KEY-----", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Sleutel AKIAABCDEFGHIJKLMNOP.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "De prijs is TBD.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "FIXME: de kolom.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Lorem ipsum dolor.", None),
    ("PC-LEAK", "manual", "kanban/een-item-maken.md", "Het item staat in de kolom Backlog.", "Open localhost in de browser.", None),
    ("PC-LEAK", "developer", "make-your-first-call.md", "export PLANBORD_KEY=your-key", "cat /Users/ann/key.txt", None),
    ("PC-TERMS", "manual", "kanban/een-item-maken.md", "De [three amigos](../naslag/woordenlijst.md#three-amigos) bespreken",
     "De three amigos bespreken", "De **three amigos** (een overleg van drie rollen) bespreken"),
    ("PC-NL", "manual", "kanban/een-item-maken.md", "Je hebt een project nodig.", "Daarna ziet u uw bord.", "Maak een U-bocht."),
    ("PC-ROLES", "manual", "kanban/index.md", "| optioneel | Toetst de criteria. |", "| optioneel | |",
     "| **optioneel** | `review` |"),
    ("PC-CODE", "developer", "make-your-first-call.md", "This command gets the list of projects:",
     "This command gets the list of projects.", "**This command gets the list of projects:**"),
    ("PC-QS", "developer", "make-your-first-call.md", "## First request\n", "## First request\nSee below.\n## Request\n", None),
]


class Rules(Fixture):
    def test_each_rule_fires_on_match_and_not_on_no_match(self):
        for rule, set_name, rel, old, match, nomatch in CASES:
            for new, fires in ((match, True), (nomatch if nomatch is not None else old, False)):
                with self.subTest(rule=rule, page=rel, text=new[:60], fires=fires):
                    self.reset(set_name)
                    self.edit(rel, old, new)
                    self.assertEqual(rule in self.rules(paths=[rel]), fires)

    def test_quickstart_order_in_both_languages(self):
        self.reset("developer")
        swap = lambda t, a, b: t.replace(a, "@").replace(b, a).replace("@", b)
        nl = QUICK_EN
        for en, dutch in zip(["Authentication", "First request", "Response", "Next steps"],
                             ["Authenticatie", "Eerste aanroep", "Antwoord", "Volgende stappen"]):
            nl = nl.replace("## " + en, "## " + dutch)
        for rel, text, a, b in (("make-your-first-call.md", QUICK_EN, "## Authentication", "## First request"),
                                ("nl/make-your-first-call.md", nl, "## Authenticatie", "## Eerste aanroep")):
            with self.subTest(page=rel):
                self.write(self.content / rel, swap(text, a, b))
                self.assertIn("PC-QS", self.rules(paths=[rel]))
                self.write(self.content / rel, text)
                self.assertNotIn("PC-QS", self.rules(paths=[rel]))

    def test_image_rows(self):
        rows = (self.meta / "images.md").read_text(encoding="utf-8")
        for old, new in (("| 1 | pass |", "| 3 | pass |"), ("| yes | bord.json", "| no | bord.json")):
            with self.subTest(row=new):
                self.write_meta("images.md", rows.replace(old, new))
                self.assertIn("PC-IMG", self.rules(paths=["kanban/index.md"]))
        self.write_meta("images.md", rows)
        self.assertNotIn("PC-IMG", self.rules(paths=["kanban/index.md"]))


# ---------- Q4: doc-contract.md, the interface of doc-manual and doc-site. Each rule is checked on both sides ----------
import datetime as dt  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

from test_sitecheck_rules import HOSTS, html  # noqa: E402  (puts doc-site/scripts on the path)
import pagecheck_rules  # noqa: E402
import sitecheck_rules  # noqa: E402

DOCS = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "dev-docs"
CONTRACT = (DOCS / "shared" / "doc-contract.md").read_text(encoding="utf-8")
SRC = DOCS / "skills" / "doc-site" / "assets" / "base" / "src"
SCHEMA = (SRC / "content.config.ts").read_text(encoding="utf-8")


def fm_table(text):
    start = text.index("| Field | Draft | Ready | Value |")
    return text[start:text.index("\n\n", start)]


def site_found(page_html, **ctx):
    base = {"lang": "nl", "profile": "manual", "today": dt.date(2026, 12, 21), "hosts": HOSTS, **ctx}
    return {f[2] for f in sitecheck_rules.check_page(sitecheck_rules.read(page_html), base)}


class Contract(unittest.TestCase):
    def test_page_types_has_the_copy_of_the_front_matter_table(self):
        self.assertEqual(fm_table((DOCS / "shared" / "page-types.md").read_text(encoding="utf-8")), fm_table(CONTRACT))

    def test_the_page_types_agree(self):
        section = CONTRACT[CONTRACT.index("## Page types"):CONTRACT.index("## Titles")]
        types = set(re.findall(r"`([a-z-]+)`", section.split("The site adds")[0]))
        self.assertEqual(types, set(pagecheck_rules.TYPES))
        self.assertEqual(types | {"overview"}, set(re.findall(r"'([a-z-]+)'", SCHEMA.split("] as const")[0])))
        self.assertTrue(types <= set(sitecheck_rules.TYPES))

    def test_the_required_fields_and_the_status_values_agree(self):
        rows = [r.split("|")[1:4] for r in fm_table(CONTRACT).splitlines()[2:]]
        draft = {f.strip(" `") for f, d, _ in rows if d.strip() == "required"}
        ready = {f.strip(" `") for f, _, r in rows if r.strip() == "required"}
        self.assertEqual(ready, set(pagecheck_rules.REQUIRED_FM))
        schema = {m for m in re.findall(r"^\t(\w+): z\.(?!.*optional\(\))", SCHEMA, re.M)}
        self.assertEqual(draft - {"title"}, schema)  # Starlight itself requires the title
        self.assertIn("status: z.enum(['draft', 'ready'])", SCHEMA)
        self.assertIn("`draft` or `ready`", CONTRACT)


class BothSides(Fixture):
    rel = "kanban/een-item-maken.md"

    def test_last_validated_a_draft_passes_and_a_ready_page_needs_it(self):
        self.edit(self.rel, "last_validated: 2026-12-01\n", "")
        self.assertNotIn("PC-FM", self.rules("--release", "--pre", paths=[self.rel]))
        self.assertNotIn("A18", site_found(html(head='<meta name="doc-type" content="how-to"><meta name="doc-status" content="draft">')))
        self.edit(self.rel, "status: draft", "status: ready")
        self.assertIn("PC-FM", self.rules("--release", paths=[self.rel]))
        self.assertIn("A18", site_found(html(head='<meta name="doc-type" content="how-to"><meta name="doc-status" content="ready">')))

    def test_titles_have_60_characters_on_both_sides(self):
        head = ('<meta name="doc-type" content="how-to"><meta name="last-validated" content="2026-12-01">'
                '<meta property="og:site_name" content="Planbord">')
        for title, fires in (("Een item maken " + "x" * 45, False), ("Een item maken " + "x" * 46, True)):
            with self.subTest(length=len(title)):
                self.write(self.content / self.rel, (self.content / self.rel).read_text(encoding="utf-8")
                           .replace("title: Een item maken\n", f"title: {title}\n", 1))
                self.assertEqual("PC-TITLE-CODE" in self.rules(paths=[self.rel]), fires)
                self.assertEqual("A4" in site_found(html(title=f"{title} | Planbord", head=head)), fires)
                self.write(self.content / self.rel, (self.content / self.rel).read_text(encoding="utf-8")
                           .replace(f"title: {title}\n", "title: Een item maken\n", 1))

    def test_an_example_domain_fails_on_both_sides_and_passes_in_code(self):
        self.edit(self.rel, "## Zie ook\n", "Typ partner@example.com.\n\n## Zie ook\n")
        self.assertIn("PC-EXAMPLE", self.rules(paths=[self.rel]))
        self.assertIn("A30", site_found(html("<p>Typ partner@example.com.</p>")))
        self.edit(self.rel, "Typ partner@example.com.", "Typ `partner@example.com`.")
        self.assertNotIn("PC-EXAMPLE", self.rules(paths=[self.rel]))
        self.assertNotIn("A30", site_found(html("<p>Typ <code>partner@example.com</code>.</p>")))

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_link_form_of_the_pages_is_the_form_that_the_site_rewrites(self):
        self.edit(self.rel, "## Zie ook\n", "## Zie ook\n\n- [Rebase](../git/rebase.md#stappen)\n")
        self.assertNotIn("PC-LINK-FORM", self.rules(paths=[self.rel]))
        script = ("import { rewrite } from '" + (SRC / "docs-html.mjs").as_uri() + "';"
                  "process.stdout.write(rewrite(process.argv[1], { source: 'kanban/een-item-maken.md', base: '/' }));")
        page = '<div class="sl-markdown-content"><p><a href="../git/rebase.md#stappen">R</a></p></div><footer></footer>'
        out = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script, page], capture_output=True, text=True).stdout
        self.assertIn('href="/git/rebase/#stappen"', out)

    def test_each_check_of_the_contract_exists_on_its_side(self):
        table = CONTRACT[CONTRACT.index("## Checks on both sides"):]
        manual = " ".join((DOCS / "shared" / n).read_text(encoding="utf-8") for n in ("pagecheck.py", "pagecheck_rules.py", "pagecheck_readers.py", "pagecheck_content.py"))
        site = (DOCS / "skills" / "doc-site" / "scripts" / "sitecheck_rules.py").read_text(encoding="utf-8")
        site += (DOCS / "skills" / "doc-site" / "scripts" / "sitecheck.py").read_text(encoding="utf-8")
        site += (DOCS / "skills" / "doc-site" / "scripts" / "sitecheck_structure.py").read_text(encoding="utf-8")  # A38-A42
        for rule in re.findall(r"PC-[A-Z-]+[A-Z]", table):
            self.assertIn(f'"{rule}"', manual)
        for rule in re.findall(r"\bA\d+\b", table):
            self.assertIn(f'"{rule}"', site)


SKILLS = DOCS / "skills"
WORKFLOW = (SKILLS / "doc-workflow" / "SKILL.md").read_text(encoding="utf-8")
RUN_STEPS = (SKILLS / "doc-workflow" / "references" / "run-steps.md").read_text(encoding="utf-8")


def skill_steps(skill):
    """{step number: step name} of the numbered steps of a SKILL.md ("1. **Read.** ...")."""
    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    return {int(n): name for n, name in re.findall(r"^(\d+)\. \*\*([^*]+?)\.\*\*", text, re.M)}


def workflow_rows():
    """The rows of "The rows" in doc-workflow as (number, step, skill cell, input, done when)."""
    section = WORKFLOW.split("## The rows", 1)[1].split("\n## ", 1)[0]
    cells = [[c.strip() for c in line.strip().strip("|").split("|")] for line in section.splitlines()]
    return [(int(c[0]), *c[1:]) for c in cells if len(c) == 5 and c[0].isdigit()]


def cited_steps(cell):
    """(skill, {number: name}) of a skill cell: "`doc-manual` 1 to 3 (Read, Collect the facts, Ask once)"."""
    skill = re.match(r"`(doc-[a-z]+)`", cell)
    found = {}
    for numbers, names in re.findall(r"(\d+(?: to \d+)?) \(([^)]+)\)", cell):
        first, _, last = numbers.partition(" to ")
        found.update(zip(range(int(first), int(last or first) + 1), [n.strip() for n in names.split(",")], strict=True))
    return (skill.group(1) if skill else "doc-workflow"), found


class Workflow(unittest.TestCase):
    """doc-workflow names the steps of doc-manual and doc-site by number and name: the three texts stay together."""

    def test_the_14_rows_cite_steps_that_the_two_skills_have(self):
        rows = workflow_rows()
        self.assertEqual([r[0] for r in rows], list(range(1, 15)))
        seen = 0
        for no, _step, cell, _input, done in rows:
            self.assertTrue(done, no)
            skill, found = cited_steps(cell)
            for number, name in found.items():
                seen += 1
                with self.subTest(row=no, skill=skill, step=number):
                    self.assertEqual(skill_steps(skill).get(number), name)
        self.assertGreaterEqual(seen, 14)

    def test_the_gates_have_the_order_of_the_run_and_the_install_comes_before_the_pages(self):
        rows = workflow_rows()
        first = {}
        for no, step, *_ in rows:
            for gate in ("G-plan", "G-install", "G-design", "G-release"):
                if gate in step:
                    first.setdefault(gate, no)
        self.assertEqual(sorted(first, key=first.get), ["G-plan", "G-install", "G-design", "G-release"])
        self.assertLess(first["G-install"], next(no for no, step, *_ in rows if "pages" in step))

    def test_the_run_file_template_follows_the_rows_and_passes_doccheck(self):
        template = re.search(r"```markdown\n(# Run of .*?)```", RUN_STEPS, re.S).group(1)
        table = re.findall(r"^\| (\d+) \| [^|]+ \| (doc-[a-z]+) \| (\w+) \|", template, re.M)
        self.assertEqual([(int(n), s) for n, s, _ in table], [(r[0], cited_steps(r[2])[0]) for r in workflow_rows()])
        self.assertTrue({state for *_, state in table} <= {"open", "done", "waiting", "skipped"})
        sys.path.insert(0, str(DOCS.parents[1] / "shared"))
        import doccheck
        findings, _ = doccheck.check(template, "run.md", "en", "standard")
        self.assertEqual([f.rule for f in findings if f.severity == "error"], [])

    def test_the_calls_cover_rows_2_to_13_and_both_skills_know_the_call(self):
        section = RUN_STEPS.split("## The calls of a run", 1)[1].split("\n## ", 1)[0]
        covered = []
        for cell in re.findall(r"^\| \d \| `doc-[a-z]+` \| ([^|]+) \|", section, re.M):
            numbers = [int(n) for n in re.findall(r"\d+", cell)]
            covered += list(range(numbers[0], numbers[-1] + 1))
        self.assertEqual(covered, list(range(2, 14)))
        self.assertIn("Workflow call from doc-workflow", RUN_STEPS)
        for skill in ("doc-manual", "doc-site"):
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("## Call from doc-workflow", text, skill)
            self.assertIn("Workflow call from doc-workflow", text, skill)
            self.assertIn("start `doc-workflow`", text, skill)
        # Row 6 is done when tokens_file has a value, so doc-site must write it.
        self.assertIn("as `tokens_file` in `style.md`", (SKILLS / "doc-site" / "SKILL.md").read_text(encoding="utf-8"))

    def test_each_description_sends_the_other_requests_away(self):
        for skill, others in (("doc-workflow", ("doc-manual", "doc-site", "update-docs")),
                              ("doc-manual", ("doc-site", "doc-workflow")), ("doc-site", ("doc-manual", "doc-workflow")),
                              ("update-docs", ("doc-manual", "doc-workflow"))):
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            not_for = re.search(r"^description: (.*)$", text, re.M).group(1).split("Not for", 1)[1]
            for other in others:
                with self.subTest(skill=skill, other=other):
                    self.assertIn(f"({other}", not_for)


# Q6 (dev-docs 2.4.0): the workflow and hand-over defects of demo 4 (D1 to D19) and its three reviews.
import re as _re  # noqa: E402
import subprocess as _sp  # noqa: E402
from test_pagecheck import page as _page  # noqa: E402
import pagecheck as _pagecheck  # noqa: E402

Q6_STEPS4 = "## Stappen\n" + "".join(f"{i}. Kies **Opslaan**.\n" for i in range(1, 5)) + "\nHet item staat op het bord.\n"
Q6_TODO = "   <!-- TODO: screen: het formulier van een item (OPEN-3) -->\n"


class Q6Pages(Fixture):
    rel = "kanban/vier-stappen.md"

    def found(self, *args, rel=None):
        return {f[3] for f in self.run_check(*args, paths=[rel or self.rel])[1]}

    def test_d4_pc_shot_accepts_the_todo_of_a_missing_screen_until_the_release(self):
        body = Q6_STEPS4.replace("1. Kies **Opslaan**.\n", "1. Kies **Opslaan**.\n" + Q6_TODO)
        self.write(self.content / self.rel, _page("Vier stappen", "how-to", body))
        self.assertIn("PC-SHOT", self.found())  # a TODO without blocked_by does not wait
        self.write(self.content / self.rel, _page("Vier stappen", "how-to", body, blocked_by="OPEN-3"))
        self.assertNotIn("PC-SHOT", self.found())
        self.assertIn("PC-SHOT", self.found("--release", "--pre"))

    def test_d9_a_label_with_a_placeholder_matches_its_filled_form(self):
        labels = (self.meta / "labels.md").read_text(encoding="utf-8")
        self.write_meta("labels.md", labels.rstrip("\n") + "\n| {name} goedkeuren | Approve {name} | Verzoek | nl.json | confirmed |\n")
        self.write(self.content / self.rel, _page("Vier stappen", "how-to", "## Stappen\n1. Kies **Sam goedkeuren**.\n"))
        self.assertFalse({"PC-LABEL-NEW", "PC-LABELS"} & self.found())  # the click check and the label check
        self.write_meta("labels.md", labels.rstrip("\n") + "\n| {name} | {name} | Verzoek | nl.json | confirmed |\n")
        self.write(self.content / self.rel, _page("Vier stappen", "how-to", "## Stappen\n1. Kies **Iets anders**.\n"))
        self.assertIn("PC-LABELS", self.found())  # a bare placeholder matches only itself
        self.write_meta("labels.md", labels.rstrip("\n") + "\n| {name} goedkeuren | Approve {name} | Verzoek | nl.json | confirmed |\n")
        self.write(self.content / self.rel, _page("Vier stappen", "how-to", "## Stappen\n1. Kies **Approve Sam**.\n"))
        self.assertIn("PC-LABELS", self.found())

    def test_d12_a_child_page_gives_the_design_caption_once(self):
        images = (self.meta / "images.md").read_text(encoding="utf-8")
        self.write_meta("images.md", images.rstrip("\n") + "\n| img/a-2x.png | mockup | none | A | no | a.html | 1 | pass |\n"
                                              "| img/b-2x.png | mockup | none | B | no | b.html | 1 | pass |\n")
        shot = '   ![Je lijst](../img/{}-2x.png "{}")\n'
        mark = "Zo ziet het er ongeveer uit"
        for second, warns in ((mark, True), ("", False)):
            with self.subTest(second=second):
                body = ("## Stappen\n1. Kies **Opslaan**.\n" + shot.format("a", mark) + "2. Kies **Opslaan**.\n"
                        + shot.format("b", second).replace(' "")', ")") + "\nJe ziet een vinkje.\n")
                self.write(self.content / "kinderen/dag.md", _page("Je dag zien", "how-to", body, reader="child"))
                msgs = [f for f in self.run_check(paths=["kinderen/dag.md"])[1] if f[3] == "PC-IMG"]
                self.assertEqual(any("caption once" in f[4] for f in msgs), warns, msgs)
                self.assertFalse(any(f[2] == "error" for f in msgs), msgs)

    def test_item1_an_image_in_another_language_than_the_page_fails(self):
        images = (self.meta / "images.md").read_text(encoding="utf-8").replace(
            "| file | kind | signs | alt | legend | source | rounds | verdict |",
            "| file | kind | signs | alt | legend | source | rounds | verdict | captured | lang |").replace("|---|" * 8, "|---|" * 10)
        images = images.replace("| 2 | pass |", "| 2 | pass | 2026-12-20 | en |").replace("| 1 | pass |", "| 1 | pass | 2026-12-20 | nl |")
        self.write_meta("images.md", images)
        body = Q6_STEPS4 + "\n![Twee branches](../img/rebase.svg)\n"
        self.write(self.content / self.rel, _page("Vier stappen", "how-to", body))
        self.assertTrue(any(f[3] == "PC-IMG" and "'en'" in f[4] for f in self.run_check(paths=[self.rel])[1]))

    def test_item9_a_process_page_shows_its_diagram(self):
        self.assertNotIn("PC-PROCESS-IMG", self.found(rel="kanban/index.md"))
        path = self.content / "kanban/index.md"
        self.write(path, _re.sub(r"!\[[^\]]*\]\([^)]*\.svg\)", "", path.read_text(encoding="utf-8")))
        self.assertIn("PC-PROCESS-IMG", self.found(rel="kanban/index.md"))

    def test_item9_a_summary_box_with_no_need_is_a_warning(self):
        self.edit("kanban/een-item-maken.md", "**Vooraf nodig:** een account.", "**Vooraf nodig:** niets.")
        found = [f for f in self.run_check(paths=["kanban/een-item-maken.md"])[1] if f[3] == "PC-SUMMARY"]
        self.assertEqual([f[2] for f in found], ["warning"])

    def test_contact_data_needs_a_g_contact_yes(self):
        rel = "kanban/een-item-maken.md"
        for line in ("Mail naar jan.jansen@household.nl.", "Bel +31 20 123 4567.", "Bel (020) 123 4567."):
            with self.subTest(line=line):
                self.edit(rel, "## Zie ook\n", line + "\n\n## Zie ook\n")
                self.assertIn("PC-CONTACT", self.found(rel=rel))
                scope = _re.search(r"\S+@\S+[^.]|[+(][\d ()]+\d", line).group()
                self.approvals([("2026-12-10", "G-plan", "7 pagina's", "ja", "x"), ("2026-12-10", "G-contact", scope, "open", "x")])
                self.assertIn("PC-CONTACT", self.found(rel=rel))  # open is no yes
                self.approvals([("2026-12-10", "G-plan", "7 pagina's", "ja", "x"), ("2026-12-10", "G-contact", scope, "ja", "x")])
                self.assertNotIn("PC-CONTACT", self.found(rel=rel))
                self.edit(rel, line + "\n\n", "")
        self.edit(rel, "## Zie ook\n", "<!-- mail jan@household.nl -->\nVersie 4.2.1 op 01-02-2026 10:30, `pip install foo@1.2.3`, astro@7.5.2.\n\n## Zie ook\n")
        self.assertNotIn("PC-CONTACT", self.found(rel=rel))

    def test_d2_d3_the_page_run_checks_the_start_source_not_the_index_mdx_of_the_site(self):
        site = self.root / "docs-site/src/content/docs"
        self.write(site / "index.mdx", _page("Start", "start", "Welkom.\n"))  # the scaffold of row 6: no hero
        self.write(site / "kanban/een-item-maken.md", (self.content / "kanban/een-item-maken.md").read_text(encoding="utf-8"))
        source = self.content / "index.md"
        self.write(source, _page("Start", "start", "Welkom.\n"))
        argv = ["--profile", "end-user", "--meta", str(self.meta), "--content", str(site), "--start", str(source)]
        found = _pagecheck.check(argv)[1]
        shots = [f[0] for f in found if f[3] == "PC-SHOT"]
        self.assertEqual(shots, [str(source)])  # the source is checked, index.mdx is skipped
        self.write(source, _page("Start", "start", '![Het bord](img/bord.svg "Ontwerp")\n\nWelkom.\n'))
        self.assertNotIn("PC-SHOT", {f[3] for f in _pagecheck.check(argv)[1]})


class Q6Plan(Fixture):
    def plan_rules(self):
        return {f[3]: f[4] for f in self.run_check("--plan")[1]}

    def test_d6_a_gap_question_has_no_search_words(self):
        tt = (self.meta / "task-test.md").read_text(encoding="utf-8")
        self.assertNotIn("PC-TASKS", self.plan_rules())
        self.write_meta("task-test.md", _re.sub(r"\| none \| none \| +\|", "| none | none | bord printen |", tt))
        self.assertIn("a gap has no search words", self.plan_rules().get("PC-TASKS", ""))

    def test_item4_a_section_name_is_not_a_banned_word(self):
        style = (self.meta / "style.md").read_text(encoding="utf-8")
        self.write_meta("style.md", style.replace("| three amigos | three amigos | Een overleg van drie rollen. | yes |  |",
                                                  "| three amigos | three amigos | Een overleg van drie rollen. | yes | Naslag |"))
        self.assertIn("PC-PLAN-SECTION", self.plan_rules())

    @unittest.skipUnless(__import__("shutil").which("git"), "git is not installed")
    def test_item8_a_feature_does_not_drop_out_of_coverage(self):
        cfg = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        git = lambda *a: _sp.run(["git", *cfg, "-C", str(self.root), *a], capture_output=True, check=True)
        git("init", "-q")
        git("add", ".")
        git("commit", "-qm", "plan")
        self.assertNotIn("PC-COVER", self.plan_rules())
        tt = (self.meta / "task-test.md").read_text(encoding="utf-8")
        self.write_meta("task-test.md", tt.replace("| Het bord printen | README.md |  | OPEN-3 |\n", ""))
        self.assertIn("left the Coverage table", self.plan_rules().get("PC-COVER", ""))



if __name__ == "__main__":
    unittest.main()
