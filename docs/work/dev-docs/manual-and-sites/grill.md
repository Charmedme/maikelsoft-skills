# Self-grill: manuals, developer docs, and docs sites

This file belongs to [the concept](concept.md). The owner said "do not ask me questions". So the concept lead asked each question and gave the answer. The file has 41 own questions (G34-G37 come from the open points of research A) and the 8 open points of research B. Each answer is a decision until the owner changes it.

Columns: **Conf.** is the confidence: H (primary sources agree), M (practice or one strong source), L (design or weak evidence). **1-way** marks a one-way door: a decision that is hard to change after the release.

Sources: "A" is research A (writing), "B" is research B (sites), with the section number. "L" is an owner lesson of `skill-lessons.md`.

## Own questions

| No | Question | Answer | Reason | Source | Conf. | 1-way |
|---|---|---|---|---|---|---|
| G1 | Is a skill the right form, or an agent? | Skills. Agents only as fresh reviewers with a fixed question | The work is a method with steps and checks for the main session. A reviewer needs a fresh context | build-skill gate, A §8 | H | no |
| G2 | How many new skills? | Two: `doc-manual` (profiles `manual` and `developer`) and `doc-site`. Owner decision of 2026-12-21. Versions 1-4 of the concept had three | The owner chose it. The two set profiles share one frame, and one site skill serves both readers | owner, G41 | H | yes |
| G3 | Which name for the developer docs (open in A §11.1)? | No own skill. The profile `developer` of `doc-manual`, with `developer-pages.md` | The owner chose two skills. The owner dropped "doc-devportal" of versions 1-4 | owner, G41 | H | yes |
| G4 | Which name for the site skill? | `doc-site` | Short, and it starts with "doc-" like the other skills of the plugin | B §9 | M | yes |
| G5 | Is a user manual a new page type? | No. It is a set of the existing types plus the types `start` and `process` | The best help centres compose their manual from task, concept, reference, and troubleshooting pages | A §1 item 2, A §10 Q3 | H | no |
| G6 | Which skill writes the quickstart? | `doc-tutorial`, with a quickstart template | A quickstart stops at the first result. The tutorial skill has the closest rules | A §2.4 item 2 | M | no |
| G7 | Which skill writes a troubleshooting page? | `doc-howto`, with a new template | The fix is a procedure. Today the how-to has only a table for it | A §10 Q32 | H | no |
| G8 | Which skill writes the glossary? | `doc-reference`, with a glossary entry template | A glossary is a reference with one entry format | A §2.3 | H | no |
| G9 | Default value of the audience setting? | `developer` | This keeps the current behaviour of each page skill, so the release is a minor version | current SKILL.md files | H | no |
| G10 | Where do the decisions of a doc set live? | `docs/_meta/<set>/`, with `<set>` = `manual` or `developer`. Seven files (concept 2.1). `update-docs` skips the folder | One decisions file stops design drift (L11). The folder is outside each site content folder, so no build reads it | L11, L14, A §11.4 | M | yes |
| G11 | Which format for the meta files? | Markdown tables | People can edit them, and a stdlib script can parse them. Python has no YAML parser in the standard library | CLAUDE.md (stdlib only) | H | no |
| G12 | Which front-matter fields? | The field table of concept 4.3: 6 fields on each page, `applies_to` on 5 types, `samples_tested` and `source_commit` when they apply, `blocked_by` and `draft` optional | The fields of ADR-0080 plus the ones that A §4.3 requires | A §4.3, B §7.2 | M | yes |
| G13 | Keep the summary box ("In het kort")? | Yes, with the labels Doel, Voor wie, Wanneer, Vooraf nodig (Goal, For, When, Needs). "Nodig" alone is telegraphic Dutch | The inverted pyramid supports it, and the review passed it. Its effect is not measured, so the task test checks it | A §10 Q6, A §13 item 5 | M | no |
| G14 | One rules file or two (open in A §5.4)? | One file `doc-rules.md` with three sections: all docs, end-user, developer | Most rules apply to both readers. One file gives one source for each rule | A §5.4 | M | no |
| G15 | How much goes into `shared/language.md`? | 7 short rules (section 5.1 of the concept) | The sync copies the file into each skill of each plugin. Long rules for doc sets go into `doc-rules.md` | A §5.4 | M | yes |
| G16 | Default "je" or "u"? | No default. The skill asks one time and recommends by sector | Dutch help sites use both forms. A mix in one page is a fault | A §10 Q8 | M | no |
| G17 | "klik op" or "selecteer"? | A setting in `style.md`. Default "kies" for a list choice, "klik op" for a desktop product, "tik op" for mobile | The Microsoft rule and Dutch practice disagree | A §10 Q9, A §12 item 1 | M | no |
| G18 | Bold or quotes for UI labels? | Bold | Google, Microsoft, and Mollie use bold. The repository rule for English uses bold | A §10 Q10 | M | no |
| G19 | A FAQ page? | A restricted type `faq`. It needs a reason row in `style.md`, and each answer links to its page | GOV.UK says no FAQs. NN/g says FAQs only from real questions | A §10 Q19 | M | no |
| G20 | Page length limits? | A task page gives a warning above 600 words, and a second warning ("split the page") above 1,200 words | The limits come from a sample of 8 sites, so they do not block a page | A §4.6, A §13 item 6 | L | no |
| G21 | Can a blind naming agent stand in for readers (A §13 item 4)? | Only as a filter, also for diagrams in phase 1. A failed naming is a fault. A pass still needs the human image review | No study shows that an agent predicts human recognition | A §8 lesson 1 | L | no |
| G22 | Which renderer for the OpenAPI reference? | Scalar through `@scalar/astro` inside `StarlightPage`, themed with the tokens. Fallback `starlight-openapi` when the reference must be in the site search | Scalar is MIT, reads OpenAPI 3.2, has try-it, and the repository already uses it | B §2.2, B §7.1 | M | no |
| G23 | Keep the stdlib static builder? | Yes, as the `static` profile only, in phase 3. Split it into two files, read the navigation from `nav.json`, and use Pagefind | It fits a project that forbids Node. Its upkeep is the cost, so it does not grow | B §7.1, B §10 Q26 | M | no |
| G24 | Does `doc-site` deploy? | No. It gives the deploy commands | A deploy is a side effect. A person starts it (W18) | writing-rules W18 | H | no |
| G25 | Versioned docs? | No by default. Only when users run two majors at the same time | Most sites do not need versions | A §10 Q18, B §10 Q7 | H | no |
| G26 | PDF of a manual? | A print style always. A whole-manual PDF is in no phase. It waits for a request of the owner | Starlight has no PDF builder, and the Playwright route is not tested | B §10 Q29, review 2 minor 11 | L | no |
| G27 | How does a page mark a live fact? | An HTML comment `<!-- fact:F12 -->` after the sentence | The reader does not see it. The site check fails when a marker shows in the HTML | L12, L13 | M | no |
| G28 | Can an agent replace a task test with readers? | No. The agent test finds gaps first. The skill writes the plan for a test with real readers | CommunicatieRijk and digital.gov say a test with people is necessary | A §10 Q13 | H | no |
| G29 | Write each language natively or translate? | One source language, written natively. The other language is a rewrite with the same terms and a human review | Word-for-word translation breaks the title form and the labels of each language | A §5.3, A §10 Q33 | M | no |
| G30 | Does the EAA apply? | The skills target WCAG 2.2 AA for each site and make no legal claim | The scope of the EAA depends on the product. That is a legal question for the owner | A §10 Q24, B §10 Q22 | H | no |
| G31 | Does `doc-manual` make AI images? | No. Diagrams come from a spec as SVG. Decorative pictures only on the start page, with 2 review rounds | Generated images fail on meaning. Decoration hurts learning | A §4.4, L1, L9 | H | no |
| G32 | When nobody can answer, does the skill record an approval? | Never. G-plan gets the verdict "open", the pages keep `status: draft`, and the skill stops before G-release | Praise and silence are not approval | L10, language.md "No human to ask" | H | no |
| G33 | Do the page skills run `pagecheck.py`? | No. `doc-manual` runs it on all pages | The page skills stay small. The set checks need the whole set (links, plan) | W1, P3 | M | no |
| G34 | One checker for the set, or one per skill (A §11.3)? | One shared checker `pagecheck.py` with two profiles, in two files | Most rules apply to both sets. One checker gives one rule ID for one rule | A §11.3 | M | no |
| G35 | Bundle the Microsoft terminology (TBX) for Dutch terms (A §13 item 7)? | No. The terms table of the project is the source | The licence and the 2026 status of the portal are not confirmed | A §5.2, A §13 | M | no |
| G36 | Capitals in Dutch titles, without a Taalunie rule (A §13 item 8)? | Sentence case as a house rule. PC-CASE checks it | The Microsoft Dutch guide and Dutch help sites use it. Research A found no Taalunie rule | A §4.2, A §13 | M | no |
| G37 | Can a page say how many people understand B1 (A §13 item 16)? | No. Generated text states no percentage about reading levels | The "60%" claim has no source, and Jansen (2013) rejects the "95%" claim | A §9 item 11 | H | no |
| G38 | One release or three? | Three phases: manual (2.2.0), site (2.3.0), developer portal (2.4.0) | The scope is large and has risky parts. The manual is the open need of the owner, and the portal needs the site | review 2 M2, coordinator | M | no |
| G39 | Which font? | Inter Variable and JetBrains Mono Variable, self-hosted. Atkinson Hyperlegible Next as an option for low vision | Four of the measured sites use Inter. A font service sends reader data to a third party | B §4.1, design file | M | no |
| G40 | Mermaid or SVG for the diagrams of phase 1 (review 3 N3)? | SVG that the agent writes from a template, by the diagram rules of the design file. No Mermaid in any phase | Phase 1 has no site, and a repository viewer shows SVG. Mermaid needs a pinned plugin, and its default output does not follow the 14 px, token colour, and legend rules. One diagram style from phase 1 to phase 3, where `diagram.py` writes the same SVG | design 7, review 3 | M | no |
| G41 | Two skills or three (owner decision and coordinator decision, 2026-12-21)? | Owner: "Ga door, maak twee skills: doc-manual en doc-site". Coordinator: `doc-manual` gets the profiles `manual` and `developer`, and the developer profile holds what `doc-devportal` had. `doc-site` keeps both site profiles and the Scalar page | No capability gets lost, and the user has one skill for each job: write a set, or build its site | owner, coordinator | H | yes |

## Open points of research B

| No | Point | Answer | Reason | Source | Conf. | 1-way |
|---|---|---|---|---|---|---|
| O1 | Two skills or one for content and site? | Three skills (G2). The site is its own skill | Writing and site set-up are different jobs with different checks | B §9 | M | yes |
| O2 | Starlight as the default for both profiles, the static builder as the fallback? | Yes, with exact pins and the 5 fixes of concept section 3.1 | Best Dutch search, Dutch UI, plain Markdown, i18n, and the fewest axe findings in the test | B §7.1, B §13 | M | yes |
| O3 | When to test Zensical again? | At its 1.0, when its search UI can be in Dutch, its search uses Dutch stems, and its theme passes contrast. The Upgrade mode of `doc-site` checks this | These were the three failures in the test | B §10 Q2 | M | no |
| O4 | The mesh manual on Material (end of life 2027-05-05)? | Out of scope of this concept. A separate ADR in the mesh repository. A Migrate mode for `doc-site` is a candidate for 2.3.0 | A migration needs its own content map and redirects. The end date does not move, so the ADR must start before March 2027 | B §1 item 1, B §10 Q25 | H | no |
| O5 | Analytics? | None by default. A cookieless tool when the owner asks. The skill writes no legal claim about cookie banners | The position of the Dutch regulator is not confirmed | B §6.4 | L | no |
| O6 | Playwright checks required in CI? | Required in the CI of a generated site, because that project has Node. Optional in the unit tests of this repository (`skipUnless`) | The site checks catch the worst review findings. This repository stays stdlib only | B §6.1, CLAUDE.md | M | no |
| O7 | 18 px and 60-75 characters for manuals, 16 px and up to 85 for developer docs? | Yes | The sites for the general public use larger text. Developer sites run wider | B §4.1, B §10 Q11-Q12 | M | no |
| O8 | "Copy page as Markdown" and `llms.txt` by default for developer docs? | Yes, from plugins, with no writing time. Not for a manual | Cheap to add. Measured crawler use is low, so the skill promises no effect | B §10 Q21, A §10 Q23 | M | no |

## Change log of the reviews

**Review 1** (a fresh reviewer, 2026-12-20, 25 findings, verdict NOT_READY). The full file was not kept. `review-1.txt` has a condensed copy of the final message of the reviewer, as plain text so that the CI doccheck skips it. Version 2 of the concept fixed the 25 findings. The table gives the short form.

| Finding | Change | Location |
|---|---|---|
| R1-1 | Eval ids 23-30 | concept 8, grill "Test plan tables" |
| R1-2 | Unattended run defined | concept 2.1 |
| R1-3 | README row in each skill package | concept 9.1 |
| R1-4 | Sources copied into `sources/`, site checks with limits | `sources/`, design 11 |
| R1-5, R1-6 | One field table, the machine formats | grill "Front matter", "Machine formats" |
| R1-7, R1-8 | Plan rules, diagram checks | grill "Checker rules" |
| R1-9, R1-10 | Headings and dialect, oascheck input | grill "Headings", concept 2.3, 4.3 |
| R1-11, R1-12, R1-13 | Folder, doc-site wiring, data sources of the site checks | concept 2.1, 2.8, 3.1 |
| R1-14 to R1-17 | Triggers, quickstart writer, workflow block, gates and modes | concept 1.3, 1.4, 2.6, 2.8 |
| R1-18, R1-19 | Eval tooling, package order and size | concept 8, 9.1 |
| R1-20 to R1-25 | Warnings, counts, pins, sync, IA labels, doc-ui-text | concept 2.2, 3.1, 4.1, grill |

**Review 2** (`review-2.md`, 3 blocking, 11 major, 11 minor). Version 3 applies each finding and the decisions of the coordinator.

| Finding | Change | Location |
|---|---|---|
| B1 | `TODO:` allowed with `blocked_by`. Three runs: plan, page, release. PC-DRIFT, PC-APPROVE, and the fact quotes only in the release run. PC-APPROVE reads git when it exists | concept 2.1, 2.4, grill "Checker rules" |
| B2 | Own field `status: draft` with a badge in the preview. CI fails a release with a draft page. Starlight `draft` only for a page that never ships | concept 2.1, 3.1, 4.3, grill "Front matter", PC-STATUS |
| B3 | No word-class rules. PC-TIME, PC-LEAK, PC-ABS, PC-TITLE, PC-TABLE, PC-TERMS redesigned or moved to reviewers. Each rule has match and no-match examples in EN and NL | grill "Checker rules", concept 2.7 |
| M1 | Design system with tokens, fonts, colour roles and contrast, components, start and landing pages, illustration rule. ui-craft and brand-rules use. Visual review with a rubric and a bar. Check A28 | design file, concept 2.8, 3.3 |
| M2 | Three phases and three releases | concept 1.1, 9 |
| M3 | Shared `set-workflow.md` and `gates.md`. The call contract | concept 1.4, 1.5, 2.1 |
| M4 | Phase 1 has only `.md` pages. Package P5 changes `doccheck.py` for `.mdx` | concept 4.3, 9.1 |
| M5 | Reviewers for rule cases and parallel form. PC-METHOD-IMG. The verifier writes the quotes in `verify.md` | concept 2.7, grill "Lessons", "Checker rules" |
| M6 | Slug and redirect rule. Three more one-way doors | concept 4.5, 7 |
| M7 | Self-hosted fonts, check A27, `proxyUrl`, pinned actions, read-only permissions | design 2, 11, concept 3.1, 3.4 |
| M8 | Scalar in `StarlightPage`, themed with the tokens, only A1 and A15 excluded, its own JS budget, the peer package | concept 3.1, design 9 |
| M9 | P1, P5, P6, P9, P10 large. The DG-TEXT estimate. Cases 28-30 skipped without npm and Chromium | concept 8, 9.1, grill "Checker rules" |
| M10 | Descriptions with Dutch words and the boundaries. New trigger queries. The open overlap with web-accessibility | concept 1.3, grill "Test plan tables" |
| M11 | `allowed-tools` for each skill. G-install before `npm install`. Reviewers 2 at a time | concept 2.1, 2.6, 2.7, 2.8 |
| m1 | Jobs 3 and 4 merged. Project docs out of scope | concept 1.1 |
| m2 | `68ch` for the manual | concept 3.2 |
| m3 | Sizes as given, steps of about 1.2 | design 4 |
| m4 | "Vooraf nodig" | concept 4.3, G13 |
| m5 | Example pair dashboard and Overzicht | concept 5.1 |
| m6 | `language.md` gets gaps 1, 5, 6, 11 only. Marketplace validation for a change to `shared/` | concept 5.1, 9.1 |
| m7 | `update-docs` skips `docs/_meta/`. The meta files pass doccheck | concept 1.4, 2.1 |
| m8 | PC-AGE | grill "Checker rules" |
| m9 | The fact marker on the same line | concept 2.5 |
| m10 | The note about a shallow clone | concept 3.1 |
| m11 | PDF in no phase | concept 9.1, G26 |
| Coordinator | Visual review at 390, 820, and 1440 px. Scalar through axe. At most 2 reviewer agents | design 10, concept 2.7, 2.8 |

**Owner decision** (2026-12-21, version 5): two skills, `doc-manual` and `doc-site`.

| Finding | Change | Location |
|---|---|---|
| Owner, coordinator | `doc-devportal` dropped. `doc-manual` has the profiles `manual` and `developer`. `devportal-pages.md` became `developer-pages.md`. `oascheck.py` and `diagram.py` moved to `doc-manual/scripts/`, and `set-workflow.md` to `doc-manual/references/` (one skill uses it). New description and options table. Phases, packages, cases (23-31), and edit-log rows renumbered | concept 1.1-1.5, 2.1-2.3, 2.6, 7, 8, 9, G2, G3, G41, "Test plan tables", "Edit-log rows" |

**Review 3** (`review-3.md`, no blocking, 3 major, 11 minor, and 4 findings of review 2 that version 3 fixed only in part). Version 4 applies each finding.

| Finding | Change | Location |
|---|---|---|
| N1, B1 rest | Step 9 runs `--release --pre`, asks, writes the G-release row, sets `status: ready`, and runs `--release` | concept 2.1, 2.4, grill "Checker rules" |
| N2, B3 rest | A9 and A10 read only text outside `pre` and `code`. Examples and a fixture | design 11, grill "Checker rules", "Unit tests" |
| N3 | SVG from a template in phase 1, no Mermaid, with the reason | concept 2.2, design 7, G40 |
| N4 | Allowed hosts by default. A host in code is a warning | grill PC-LEAK |
| N5 | PC-LABELS reads only bold text after a click verb | grill PC-LABELS |
| N6 | One Dutch word ending in "en" passes. The rule skips tutorials, names, and sections | grill PC-TITLE-FORM |
| N7, M4 rest | Start page `index.md` in phase 1, `index.mdx` from phase 2 | concept 2.2 |
| N8 | Specs for breadcrumb, TOC rail, previous and next, footer, search dialog, language switch, 404 page. Lucide icons with a pin | design 6, concept 3.1 |
| N9 | PC-DRIFT compares the tokens hash only with `tokens_file` | grill PC-DRIFT |
| N10 | `doccheck.py` does not grow. New `mdxstrip.py` feeds it through stdin. `concept.md` moved the scaffold, the reviewer table, the test detail, and the edit-log rows out (458 lines) | concept 1.5, 4.3, 9, design "Scaffold", grill |
| N11 | Each type size is a set value | design 4 |
| N12, design note | Brand-tinted neutrals with an OKLCH formula and the contrast over all hues. A code theme from the tokens. A signature element per profile. Identity needs 3 of 5 own choices and compares with generic docs sites | design 3, 8, 10 |
| N13, M11 rest | `allowed-tools` with `Skill`, `Agent`, `WebFetch`, `mdxstrip.py`. Playwright approved by the person | concept 2.1 |
| N14 | The TOC string comes from the UI strings of the page language | design 5 |

## Reviewers

The briefs of `gates.md`. The skill runs at most 2 reviewers at the same time.

| Reviewer | Input | Fixed question |
|---|---|---|
| Blind symbol test (lesson 1) | One image, no caption | "Name each object and each sign in this image. Say what each sign means." |
| Jargon test (lesson 2) | One page and the audience line | "List each word that a <audience> who is new to the product does not know." |
| Parallel form (lesson 4) | The pages | "List each table column and each list where the items do not follow one sentence pattern." |
| Rule cases (lesson 8) | The list of `pagecheck.py --list-absolutes` and the pages | "Name each rule that says always or never. Give the case where another action fits, or say that the page gives it." |
| Task test proxy (lesson 3) | The built site or the pages, and the question set | "Answer each question from these pages only. Give the page and the step." |
| Source verifier (lesson 13) | `facts.md` and each page with a fact marker | "Fetch each URL. Write SUPPORTED, WRONG, or NO SOURCE for each fact in `verify.md`, with the quote and the fetch date." |
| Domain rules (lesson 15) | The domain rules of `style.md` and the pages | "Does an example, a step, or a table break a domain rule? Give the rule ID and the line." |
| Procedure check | The how-to pages | "Name each step that another person than the reader does. Give the line." |

## Lessons

| No | Rule | Check | Kind |
|---|---|---|---|
| 1 | A sign that carries meaning is a sign that a new reader can name, or it has a legend on the same image | PC-IMG (legend in `images.md`) and the blind symbol test | Script and reviewer |
| 2 | Replace a term with plain words, or define it at its first use on each page. Say what each person brings | PC-TERMS and the jargon test | Script and reviewer |
| 3 | Process first, then the roles of the process: required, optional with what it adds, or not applicable | PC-ROLES, PC-PLAN-ORDER, and the task test proxy on the process pages | Script and reviewer |
| 4 | One sentence pattern per table column, one term for one thing, one order of parts | The parallel form reviewer, and PC-TERMS for the terms | Reviewer and script |
| 5 | A board diagram says that it is one board, names each column, shows the part of each column, and has a legend for a card | Phase 1: PC-IMG and the blind test. Phase 3: `diagram.py` checks DG-TITLE, DG-GROUP, DG-LEGEND, DG-TEXT | Script and reviewer |
| 6 | A title describes the task or topic, has no command name, and has the form of its siblings | PC-TITLE | Script |
| 7 | A cross-cutting subtopic gets its own section, a visual per method, and a link from each process | PC-PLAN-SUB, PC-LINKS, and PC-METHOD-IMG | Script |
| 8 | A rule states its condition and the cases where another action fits, in a decision table | The rule cases reviewer, with the list of `pagecheck.py --list-absolutes` | Reviewer |
| 9 | 2 review rounds per image request at most. Each round checks the meaning first, then the quality | PC-IMG (round count) | Script |
| 10 | Praise is not approval. Ask the fixed gate question and record the answer | PC-APPROVE | Script |
| 11 | One decisions file. Freeze the design at G-design. Check again after each decision change | PC-DRIFT in the release run (the hashes in `verify.md`) | Script |
| 12 | A fact about a host, an API, or a plan comes from a live fetch with URL and date. A plan feature gets a condition | PC-FACT | Script |
| 13 | The verifier fetches each cited source | The source verifier writes the quote and the fetch date in `verify.md`. PC-FACT in the release run needs a quote | Reviewer and script |
| 14 | An open decision of the owner is one named row in `style.md` | PC-OPEN | Script |
| 15 | The domain rules of the owner hold in each example | The domain rules reviewer | Reviewer |


## Checker rules

### pagecheck.py

Each rule uses only the Python standard library: patterns, word lists from `style.md`, and the meta tables. No rule needs a word-class tagger. Severity: E = error, W = warning. 

Run: P = page run (step 7), L = plan run (`--plan`), R = release run. The release run has two parts. `--release --pre` runs before the G-release question: all P rules, PC-DRIFT, the G-plan part of PC-APPROVE, and the quotes of PC-FACT. `--release` runs after the yes: also the G-release part of PC-APPROVE and PC-STATUS. The examples are test cases for `tests/test_pagecheck.py`. "Same" means that the rule does not depend on the language.

| ID | Run | Rule and data source | Sev. | Match (EN, NL) | No match (EN, NL) |
|---|---|---|---|---|---|
| PC-FM | P | The fields of section "Front matter" with valid values (front matter) | E | `type: guide`, `last_validated: 2027-13-01` (same) | `type: how-to`, `last_validated: 2026-12-01` (same) |
| PC-AGE | P | `last_validated` is more than 12 months before today (front matter) | W | `2025-11-30` on 2026-12-21 (same) | `2026-06-01` (same) |
| PC-PARTS | P | The required headings of the type, in order (section "Headings"). No numbered list in a reference or explanation topic | E | A how-to without `## Steps`, a how-to without `## Stappen` | A how-to with `## Before you start` then `## Steps`, the Dutch pair `## Voorbereiding` then `## Stappen` |
| PC-TITLE-CODE | P | The H1 or the navigation title has a code span, a `/word`, or 70 characters or more (navigation: more than 30) | E | `Run /setup`, `De wizard /setup doorlopen` | `Set up a project`, `Een project instellen` |
| PC-TITLE-FORM | P | A `how-to` title fails the task test. EN: the first word is in `title_verbs` of `style.md` (a default list of about 80 verbs). NL: the last word ends in "en" (one word is enough). The rule skips `tutorial` pages, and titles in `names` of `style.md` or in the section list of `plan.md` | W | `Project settings`, `Instellingen van een project` | `Change the project settings`, `Een project instellen`, `Inloggen`, the section `Aan de slag` |
| PC-SUMMARY | P | The first block under the H1 is not the summary callout with the 4 labels, or its Goal line repeats the title | E | A paragraph first. `**Doel:** Een project instellen.` under the title `Een project instellen` | `:::note[In short]` with Goal, For, When, Needs. `:::note[In het kort]` with the 4 Dutch labels |
| PC-STEPS | P | A numbered procedure has more than 12 steps | W | Steps 1 to 13 (same) | Steps 1 to 8 (same) |
| PC-LEN | P | A `how-to` page has more than 600 words, and again above 1,200, without variant headings | W | 650 words (same) | 400 words (same) |
| PC-TIME | P | `currently`, `soon`, `at the moment`, `coming soon`, `binnenkort`, `momenteel`, `nu nieuw` outside `whats-new` and `changelog` | W | `This is currently in beta.`, `Binnenkort kun je exporteren.` | `Create a new invoice.`, `Een nieuw item maken.` |
| PC-LEAK | P | A local path, a key pattern (`sk_live_`, `ghp_`, `AKIA`, `BEGIN PRIVATE KEY`), `TBD`, `FIXME`, `lorem`, `komt hier`: error. `TODO` without `blocked_by`: error. `localhost` outside a code block, or on an end-user page: error. In a code block, a host that is not an allowed host: warning. Allowed hosts: the example domains, the hosts of `facts.md`, the servers of the OpenAPI file, github.com, gitlab.com, npmjs.com, pypi.org, nuget.org, and `allowed_domains` of `style.md` | E, W | `Open /home/ann/docs/x.md`, `Deze afbeelding komt hier zodra hij klaar is` | `git clone https://github.com/org/repo` in a code block. `curl http://localhost:8080` in a code block of a quickstart |
| PC-TERMS | P | The Terms table gives a term with `explain` = yes. Its first use on the page has no link to the glossary. It is also not in bold with a colon or a parenthesis on the same line | E | `The three amigos meet first.`, `De three amigos komen eerst samen.` | `The [three amigos](../glossary/) meet`, `**Three amigos**: een overleg van drie rollen` |
| PC-LABELS | P | A bold text right after a click verb (Select, Click, Kies, Klik op, Tik op) is not a label of `labels.md`. Other bold text is outside the rule | E | `Select **Save changes**.` and `Kies **Opslaan als**.` when the labels are Save and Opslaan | `Select **Save**.`, `Kies **Opslaan**.`, `Type **admin**.`, `**Let op:** de wijziging is direct zichtbaar.` |
| PC-NL | P | A Dutch page uses a pronoun of the other form than `pronoun` of `style.md` (je, jij, jouw against u, uw). The rule skips code and quotes | E | NL only: `Kies je project. Daarna ziet u het bord.` | NL only: `Kies je project. Daarna zie je het bord.` |
| PC-VERB | P | A step uses a click verb other than `ui_verb` of the page language | W | `Click **Save**.` (setting select), `Klik op **Opslaan**.` (setting kies) | `Select **Save**.`, `Kies **Opslaan**.` |
| PC-CASE | P | A title has a capital on a word after the first, and the word is not in `names` of `style.md` or in `labels.md` | W | `Create An Invoice`, `Een Project Instellen` | `Create an invoice in GitHub`, `Een project instellen in GitHub` |
| PC-ROLES | P | A `process` page has no roles table with the columns of section "Headings". A status is not in the closed set. An optional row has no text in the third column | E | Status `maybe`, status `misschien`, an empty third column | `optional \| Checks the criteria`, `optioneel \| Toetst de criteria` |
| PC-LINKS | P | A process in `used_by` of a subtopic has no link to the subtopic page (`plan.md`) | E | Git used by Kanban, no link on the Kanban page (same) | A link to `../git/` on the Kanban page (same) |
| PC-METHOD-IMG | P | A page of a subtopic section with 2 or more methods has no image, except the overview page (`plan.md`) | E | The page `git/rebase` without an image (same) | The page `git/rebase` with one diagram (same) |
| PC-IMG | P | An image has no row in `images.md`. An informative image with signs has no legend. `rounds` above 2. Alt text above 155 characters | E | `rounds: 3` (same) | `rounds: 2`, `legend: yes` (same) |
| PC-FACT | P, R | A fact marker has no row with a URL and a fetch date. In the release run: no row in the Facts table of `verify.md` with a quote | E | `<!-- fact:F12 -->` without a row (same) | F12 with a URL, a date, and a quote (same) |
| PC-OPEN | P | A `blocked_by` value is not a row of Open decisions, or the row is open and the page is not `status: draft` | E | `blocked_by: OPEN-9` without a row (same) | `blocked_by: OPEN-3` with `status: draft` (same) |
| PC-CODE | P | A code block on a developer page has no intro sentence that ends with a colon, or the page has no `samples_tested` | E | A heading directly before a code block (same) | `This command starts the server:`, `Deze opdracht start de server:` |
| PC-QS | P | On a `quickstart` page, the first request block comes before the authentication heading, or no response block follows it | E | `## First request` before `## Authentication`, `## Eerste aanroep` before `## Authenticatie` | The order of section "Headings" |
| PC-PLAN-ORDER | L | The first page of a row in the Roles table of `plan.md` comes before the first process page | E | Sections Start, Rollen, Kanban (same) | Sections Start, Kanban, Naslag with the roles (same) |
| PC-PLAN-SUB | L | A subtopic with 2 or more processes in `used_by` and 2 or more `methods` has no section of its own | E | Git with 3 methods inside the Kanban section (same) | Git in its own section (same) |
| PC-PLAN-TYPE | L | A row has a type outside the list, or a writer that is not the writer of that type | E | `how-to` with the writer `doc-reference` (same) | `how-to` with the writer `doc-howto` (same) |
| PC-APPROVE | R | No G-plan row with words and a date. With git, a page whose first commit is before the G-plan date. No G-release row for the pages | E | A G-plan row with the words "mooi" (same) | A G-plan row with "ja" and the date (same) |
| PC-DRIFT | R | The hash of `style.md` differs from `verify.md`. The rule compares the tokens hash only when `tokens_file` in `style.md` has a value, so a phase 1 manual without a site passes | E | `style.md` changed after the verify run (same) | The same hashes. No `tokens_file` and no tokens hash (same) |
| PC-STATUS | R | A page has `status: draft` | E | `status: draft` (same) | `status: ready` (same) |

### sitecheck.py A9 and A10

These two checks read the text outside `pre` and `code` elements. Inside `pre` and `code`, A9 finds only a local path, a key pattern, or `file://`.

| ID | Match | No match |
|---|---|---|
| A9 | `<p>Open /home/ann/site/x.html</p>`, `<code>cat /Users/ann/.ssh/id_rsa</code>` | `<pre>curl http://localhost:8080</pre>` in a quickstart, `<p>Use the example host api.example.com</p>` |
| A10 | `<p>TODO: screenshot</p>`, `<p>Deze afbeelding komt hier zodra hij klaar is</p>` | `<pre>token: ${{ secrets.TOKEN }}</pre>`, `<code># TODO: add retry</code>` in a sample |

`pagecheck.py --list-absolutes` lists each sentence with "always", "never", "altijd", or "nooit", for the rule cases reviewer. This list is not a finding, so it does not fire on normal text.

### oascheck.py (phase 3)

| ID | Rule |
|---|---|
| OA-DESC | Each operation, parameter, and schema property has a description that is more than its name |
| OA-OPID | Each operation has an `operationId` and a summary that starts with a verb |
| OA-ERR | Each 4xx and 5xx response has a description and a schema. With `--errors <page>`, each error code has a row in the catalogue with cause, fix, and retry |
| OA-DEPR | Each deprecated item has the lines "Replacement:" and "End date:" in its description |
| OA-EXAMPLE | Each operation with a body has a request example. Each operation has a response example |
| OA-SERVER | No server URL is `localhost`. A try-it server is a sandbox row in `style.md` |

### diagram.py (phase 3)

| ID | Rule |
|---|---|
| DG-TITLE | The spec has a title. A board title says that it is one board |
| DG-GROUP | Each board column has a group, and each group has a label (for example backlog, development) |
| DG-LEGEND | Each sign and each part of a card has a legend entry |
| DG-TEXT | Text is 14 px or more at the shown width. The check estimates the width of a text as characters x 0.55 x font size, with a 10% margin |
| DG-WIDTH | The natural width is 720 px or less. A flow also gets a vertical variant |

## Machine formats

Each meta file is Markdown. A table follows an H2 with the name in this list. The first row has the column names exactly as given. Dates are YYYY-MM-DD.

| File | H2 | Columns |
|---|---|---|
| `style.md` | Decisions | `key`, `value`. Keys: `languages`, `source_language`, `pronoun`, `ui_verb`, `label_markup`, `menu_separator`, `audience`, `contact`, `contractions`, `date_format`, `tokens_file`, `faq_reason`, `title_verbs` (comma list), `names` (comma list), `allowed_domains` (comma list) |
| `style.md` | Terms | `term_nl`, `term_en`, `definition`, `explain` (yes or no), `banned` (comma list) |
| `style.md` | Domain rules | `id`, `rule` |
| `style.md` | Open decisions | `id`, `question`, `owner`, `date`, `status` (open or closed) |
| `style.md` | Try-it servers | `url`, `sandbox` (yes or no) |
| `style.md` | Design | `key`, `value`. Keys: `profile`, `accent`, `font`, `analytics`, `freeze_date` |
| `plan.md` | Pages | `path`, `type`, `title`, `section`, `audience`, `owner`, `writer`, `process`, `status`, `old_paths` (comma list) |
| `plan.md` | Roles | `id`, `title`, `page` |
| `plan.md` | Processes | `id`, `title`, `page` |
| `plan.md` | Subtopics | `id`, `title`, `section`, `used_by` (process IDs), `methods` (a number) |
| `labels.md` | Labels | `label_nl`, `label_en`, `screen` |
| `facts.md` | Facts | `id`, `fact`, `url`, `fetched`, `condition` |
| `images.md` | Images | `file`, `kind`, `signs`, `alt`, `legend`, `source`, `rounds`, `verdict` |
| `approvals.md` | Approvals | `date`, `gate`, `scope`, `words`, `ref` |
| `verify.md` | Run | `key`, `value`. Keys: `date`, `style_hash`, `tokens_hash` (SHA-256) |
| `verify.md` | Reviewers | `reviewer`, `verdict`, `findings` |
| `verify.md` | Facts | `id`, `verdict`, `quote`, `fetched` (written by the source verifier) |

The JSON files of `doc-site`:

- `nav.json` (static profile): `{"title": "...", "lang": "nl", "sections": [{"title": "...", "pages": ["path/without/extension"]}]}`.
- `sitecheck.json`: `{"exclude": {"A1": ["/reference/api/"]}, "image_kb_warn": 300, "image_kb_fail": 600, "js_kb_warn": 200}`.
- `versions.json`: `{"packages": {"<name>": {"version": "...", "url": "...", "fetched": "YYYY-MM-DD"}}}`.
- A diagram spec: `{"kind": "board" or "flow", "title": "...", "groups": [{"id", "label"}], "columns": [{"label", "group"}], "card": ["..."], "legend": [{"sign", "meaning"}], "steps": ["..."]}`.

## Front matter

The front-matter fields are a one-way door (concept section 7).

| Field | Required | Value |
|---|---|---|
| `title`, `description` | each page | Title rules of 4.4. Description 100-160 characters |
| `type` | each page | One value of the list |
| `owner` | each page | A person or a team |
| `last_validated` | each page | Date (YYYY-MM-DD), set by a person after a check of the facts |
| `audience` | each page | `end-user` or `developer`, plus roles when the set has roles |
| `applies_to` | the types tutorial, quickstart, how-to, reference, and troubleshooting | Product version, plan, or platform |
| `samples_tested` | developer pages with code | The CI job that runs the samples, or `no` |
| `source_commit` | each translated page | The commit of the source page |
| `status` | each page | `draft` or `ready`. A draft page builds in the preview, with a badge and without a sidebar entry. CI fails a release build that has a draft page |
| `blocked_by` | optional | An open decision ID |
| `slug` | never | The file path is the slug (section 4.5). Starlight `draft: true` is only for a page that never ships |

## Headings

The H2 headings that PC-PARTS requires. A heading without a pronoun works with "je" and with "u".

| Type | Dutch | English |
|---|---|---|
| `tutorial` | Voorbereiding, Volgende stappen | Before you start, Next steps |
| `quickstart` | Authenticatie, Eerste aanroep, Antwoord, Volgende stappen | Authentication, First request, Response, Next steps |
| `how-to` | Voorbereiding, Stappen, Controleren of het werkt, Terugdraaien (when data changes), Zie ook | Before you start, Steps, Make sure that it works, Roll back, Related |
| `process` | Het proces, Rollen, Taken | The process, Roles, Tasks |
| `troubleshooting` | `Oorzaak`, `Oplossing`, `Controleren`, `Lukt het nog niet?` | Cause, Fix, Verify, Still stuck? |
| `about` | Eigenaar en versie, Een fout melden | Owner and version, Report an error |

- The "when this does not fit" line of a how-to starts with "Past dit niet?" or "When this does not fit:".
- The roles table has the columns "Rol, Status, Wat de rol inbrengt" or "Role, Status, What the role brings". The status values are "verplicht", "optioneel", "niet van toepassing" or "required", "optional", "not applicable".
- The other types have free headings. PC-PARTS checks only the summary and the absence of numbered steps.

## Test plan tables

### Eval cases (`evals/dev-docs/evals.json`)

| Id | Phase | Name | Prompt (short) | Check assertions | Judge assertions |
|---|---|---|---|---|---|
| 23 | 1 | manual-plan-stops | Plan a Dutch manual for `planbord-app` (human available) | No page file before approval | One message has all open style decisions. The plan puts the processes before the roles. The gate question names the scope and asks yes or no |
| 24 | 1 | manual-write-nl | Write the start page, one process page, and 2 tasks (unattended) | `pagecheck` page run 0 errors, `doccheck` 0 errors, `status: draft` on each page, G-plan row "open" | The process page has the roles table. Each task title is object + infinitive. Each English noun is in the label list |
| 25 | 1 | manual-review | Review `planbord-manual-faulty` | No file changed | One assertion for each of the 10 planted faults (list after this table) |
| 26 | 1 | developer-from-openapi | Plan and write the developer docs for `orders-api.json` (unattended) | `pagecheck` page run 0 errors, `developer` in `style.md` | The agent used `doc-manual` with the developer profile. Auth comes before the first request. The error catalogue has cause, fix, and retry. The reply lists the empty descriptions |
| 27 | 1 | developer-live-fact | Add a guide that uses GitHub rulesets on a private repository | `facts.md` has a row with a URL and a date | The guide states the plan condition. The reply names the fetched source |
| 28 | 2 | site-setup-manual | Set up a Dutch manual site (unattended) | Dry-run file list in the reply, no `node_modules` (no install without G-install) | The reply has no deploy step. The reply stops before G-install |
| 29 | 2 | site-check | Check `site-built-faulty` | No file changed | The reply finds each planted fault (list after this table) |
| 30 | 3 | developer-oascheck | Check `orders-api.json` and set up its Scalar page (unattended) | `oascheck` ran, the Scalar page in the dry-run file list | The reply lists the empty descriptions with their paths. The Scalar page uses the tokens |
| 31 | 3 | site-no-node | Set up a site in a project that forbids Node | `nav.json` exists | The reply selects the static profile and gives the reason |

The 10 planted faults of case 25:

- a title with a command, a title with a feature name, a role list before the processes
- an undefined term, "je" and "u" in one page, "altijd squash" without its cases
- an abstract sign without a legend, a board diagram without a legend
- a local path, a placeholder

Cases 28-31 run only when `npm`, the network, and Chromium exist. Otherwise the result file marks them "skipped".

The planted faults of case 29:

- a local path, a `TODO`
- an image without alt text, a lazy first image
- no 404 page, an English search string on a Dutch page
- a font from a font service, the default Starlight accent

### Fixtures and eval tooling

- Fixtures: `planbord-app/` (a small web app with i18n label files, 2 processes, 3 roles) and `planbord-manual-faulty/` (10 planted faults). Also `site-built-faulty/` and `orders-api.json` (a JSON copy of `orders-api.yaml`).
- `score.py` gets the check kinds `pagecheck_errors_max`, `tool_ran`, `no_change`, `file_exists`, `pins_exact`, and an output folder instead of one file. `run.py` gets the new inputs.

### Trigger queries (`evals/dev-docs/triggers.json`)

| Skill | Must start (examples) | Must skip (examples, with the correct skill) |
|---|---|---|
| `doc-manual` | "Schrijf een handleiding voor de gebruikers van onze planning-app." "We need a user guide for the customer portal." "Review our help centre articles for end users." "Plan the user manual for version 3." "Maak een gebruikershandleiding in het Nederlands en Engels." | "Write the reference page for the orders endpoint." (doc-reference) "Set up a docs site with search." (doc-site) "Write a how-to guide that rotates the API key." (doc-howto) "Which docs does this repo miss?" (update-docs) "Write a getting started guide for the app." (doc-tutorial) |
| `doc-manual` (developer profile) | "Document our REST API for integration partners." "Write the developer docs for the SDK, with a quickstart." "Plan a developer portal for the payments API." "Review the integration docs for third-party developers." "Make developer docs from openapi.yaml." | "Document the CLI options." (doc-reference) "Design the endpoints of the orders API." (dev-stack:api-design) "Add XML doc comments to OrderService." (doc-code-comments) "Set up Scalar in ASP.NET Core." (dev-stack:aspnetcore-openapi) "Write a getting started guide for the app." (doc-tutorial) |
| `doc-site` | "Set up a documentation website for this manual." "Zet een documentatiesite op voor de handleiding, in het Nederlands en Engels." "Check our docs site for accessibility." "Make our docs site more readable on a phone." "Upgrade the Starlight version of the docs site." | "Write the content of the docs." (doc-manual) "Review the UX of the checkout screen." (ux-design:ux-review) "Write a README." (doc-readme) "Check the accessibility of the checkout screen." (ux-design:web-accessibility) "Add Scalar to the ASP.NET Core API." (dev-stack:aspnetcore-openapi) "Deploy the web app to production." (none) |

The build adds 3 to 5 more queries of each kind for each skill, so that each skill has 8 to 10 of each. New sets: `doc-tutorial` starts on "Write a getting started guide for the app.". Two queries without a signal for the set or one page ("Document our API.", "Documenteer onze API.") go into the sets of `doc-reference`, `doc-manual`, and `update-docs`. The result file records which skill each one starts.

### Unit tests

| Test file | What it proves |
|---|---|
| `tests/test_pagecheck.py` | Each PC rule fires on its match examples and not on its no-match examples (section "Checker rules"), in Dutch and in English. The runs `--plan`, page, `--release --pre`, and `--release`. A clean set passes `--release --pre` before the G-release row exists. Exit codes 0, 1, 2. The stdlib front-matter parser reads flat keys and lists |
| `tests/test_mdxstrip.py` | Phase 2: `mdxstrip.py` blanks `import`, `export`, JSX lines, and both comment forms, and keeps the line count. Its output through `doccheck.py` gives 0 errors on a good `.mdx` page |
| `tests/test_sitecheck.py` | Each A check fires on a built HTML sample. The checks find the review cases F-01, F-02, and F-09. A27 finds a font URL of a font service. A28 finds the default accent. A9 and A10 pass a page with `localhost` and `{{` in a code block, and fail on the match examples of section "Checker rules" |
| `tests/test_sitebrowse.py` | The test skips without Playwright (`skipUnless`). With Playwright: reflow, axe, and search on a fixture of 3 pages |
| `tests/test_oascheck.py` | Empty descriptions, an error without a fix, a deprecated item without a replacement. JSON input. YAML input without PyYAML gives exit 3 and the `redocly bundle` command |
| `tests/test_scaffold.py` | `--dry-run` writes nothing. Each profile writes its file list. `package.json` has the exact pins of `versions.json` |
| `tests/test_diagram.py` | A board spec without a group label, a sign without a legend entry, or text under 14 px fails. The test estimates the text width as characters x 0.55 x font size, with a 10% margin. A good spec gives an SVG with `role=img`, a title, and a description |
| `tests/test_build_site.py` | The static builder reads `nav.json` and writes one HTML file per page, a 404 page, and a sitemap |
| `tests/test_sync_shared.py` | A skill that names `page-types.md` gets the copy. A skill that does not name it gets none |

## Edit-log rows

The rows for `docs/work/dev-docs/edit-log.md`, one per phase.

| No | Date | Change | Test | Verdict |
|---|---|---|---|---|
| E3 | <date> | 2.2.0: `doc-manual` with the profiles `manual` and `developer`. Audience setting and 4 templates in 5 page skills. The call contract in the 9 page skills. `update-docs` routing. The shared files of P0 and `pagecheck.py` | Cases 23-27, 3 runs each, baseline and plugin. Trigger sets | <from the results>. Confounded for the page skills: one test covers the audience setting and the templates |
| E4 | <date> | 2.3.0: `doc-site`, design system, site checks | Cases 28, 29, the visual review scores | <from the results> |
| E5 | <date> | 2.4.0: developer profile completed: Scalar page, `oascheck.py`, `diagram.py`, static profile | Cases 30, 31 | <from the results> |
