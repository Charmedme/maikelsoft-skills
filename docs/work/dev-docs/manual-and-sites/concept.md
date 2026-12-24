# Concept: manuals, developer docs, and docs sites in dev-docs

Status: concept, version 5, approved by the owner on 2026-12-21 with one change: two new skills, not three (section 1.2). Date: 2026-12-21. Plugin: dev-docs 2.1.0. Owner decision Q1: the new skills go into dev-docs, not into a new plugin. The owner said "do not ask me questions", so each other decision has the recommended answer of the concept lead.

Inputs: research A (writing), research B (sites), owner lessons 1-15, the review and verify reports of the Dutch manual, and `build_site.py` of the earlier run. Copies of the lessons, the reviews, and `build_site.py` are in `sources/` next to this file, as `.txt` files so that the CI doccheck skips them. The raw copies of research A and B are not in the repository. "A §5.4" means section 5.4 of research A, and "B §7.4" means section 7.4 of research B.

This file gives the decisions. [The design file](design.md) gives the design system, the visual review, and the site checks. [The grill file](grill.md) gives the self-grill, the change log of the reviews, the checker rules, the formats, the headings, and the test plan.

## 1. The skill set

### 1.1 The goal in five jobs

The owner named six jobs. Jobs 3 and 4 ("a user-manual site" and "a documentation site") are one job here, because both use `doc-site` with a profile. A third site type, internal project docs for engineers, is out of scope: `update-docs` covers it.

| Job | Skill | Phase |
|---|---|---|
| 1. Write documentation | The 9 page skills and `update-docs`, with an audience setting, 4 new templates, and the routing | 1 |
| 2. Write a user manual (handleiding) | `doc-manual` (new) | 1 |
| 3. Set up a manual site or a docs site | `doc-site` (new), profile `manual` or `developer` | 2 |
| 4. Write technical docs (API, SDK, integration) | `doc-manual`, profile `developer` | 1 (oascheck in 3) |
| 5. Set up a technical docs site | `doc-site`, profile `developer` with the Scalar page | 3 |

The phases are three releases (section 9). The manual comes first, because it is the open need of the owner. The site comes second. Phase 3 completes the developer profile (the Scalar page, `oascheck.py`, `diagram.py`), because these parts need the site.

### 1.2 The split decision: two new skills

**Owner decision (2026-12-21):** "Ga door, maak twee skills: doc-manual en doc-site". This approves the concept with that change. It is a one-way door, because users type the skill names as commands.

**Coordinator decision (2026-12-21), so that no capability gets lost:** `doc-manual` plans and assembles a doc set with two profiles. The profile `manual` is for end users. The profile `developer` is for API, SDK, and integration docs: quickstart, authentication, guides, the API reference from OpenAPI, errors and limits, SDKs, changelog, and migration. The developer profile has its own reference file (`developer-pages.md`, earlier `devportal-pages.md`) and, from phase 3, `oascheck.py`. `doc-site` keeps both site profiles and the Scalar page. The existing page skills write the pages.

Reasons:

- The two profiles share the frame: the meta files, the steps, the gates, and the reviewers. Only the page list, the rules section, and some checks differ. A profile loads only its own reference file, so a run does not carry both rule sets.
- The site work (scaffold, build, CI, browser checks) is a different job from writing. It has other tools, other risks, and another reviewer (B §9). One site skill serves both readers, because the two site types share about 80% of the set-up (B §5.1).
- The page skills already have the templates. A new skill that copies them makes two sources for one rule (P3 Duplicate).

Options:

| Option | Result |
|---|---|
| Two skills: `doc-manual` with two profiles and `doc-site` | **Chosen** (owner). The planner need of developer docs (quickstart, auth page, error catalogue, OpenAPI check, sample tests) is met by the developer profile of `doc-manual` |
| Three skills: `doc-manual`, `doc-devportal`, `doc-site` (concept version 1-4) | Rejected by the owner. Its content moved into the developer profile |
| One skill `doc-manual` for all jobs, also the site | Rejected. Writing and site set-up have different tools and side effects |
| Four skills: a separate site skill for each profile | Rejected. The two site profiles share the scaffold, the checks, and the design |
| A new plugin `doc-sites` | Rejected by owner decision Q1 |
| Extend `update-docs` with a manual and a developer mode | Rejected. `update-docs` triggers on "document this project", and a manual has other gates (task test, image review) |

### 1.3 Trigger descriptions

Each description starts with the document type (CONTRIBUTING.md). Each has a "Not for" part that names the nearest skills. The boundary with `doc-reference`: one endpoint, one CLI, or one configuration file goes to `doc-reference`. A set of pages for people who use or integrate with the product goes to `doc-manual`. One getting-started page goes to `doc-tutorial`.

```text
doc-manual: "User manual or developer documentation set. Plans and assembles the whole set. Profile manual: a handleiding or help centre by process and task, for end users. Profile developer: the docs for people who integrate with an API, SDK, or product (quickstart, authentication, guides, API reference from OpenAPI, errors, SDKs, changelog). Runs the term, image, fact, and task checks. Use when the user wants such a set planned, written, rewritten, or reviewed. Not for one endpoint, CLI, or configuration file (doc-reference), one tutorial or getting-started page (doc-tutorial), the API contract (dev-stack:api-design), or the website (doc-site). Writes in plain language: ASD-STE100 for English, B1 for Dutch."
doc-site: "Documentation website (documentatiesite, site voor de handleiding) for a user manual or for developer docs. Sets up, checks, or upgrades the site: design, search, two languages, the API reference page, and the checks. Use when the user wants a docs site or help site set up, checked for design, readability, or accessibility, or upgraded. Not for the text of the pages (doc-manual), or the screens of an application (ux-design:ux-review, ux-design:web-accessibility). Writes the site text in plain language."
```

These are frontmatter texts for the model, so they are in a code block. `skillcheck.py` checks them in the build. Two existing descriptions get one "Not for" line. `update-docs` gets "Not for a user manual or a developer doc set (doc-manual)". `doc-reference` gets "Not for the whole developer doc set (doc-manual)".

Open overlap: "Check our docs site for accessibility" also fits `ux-design:web-accessibility`. `doc-site` owns a query about a docs site. A change to the ux-design description needs its own release, so the report of phase 2 lists it, and the trigger run tests it.

### 1.4 Changes to the existing skills

| Skill | Change | Why |
|---|---|---|
| `shared/workflow.md` (the block in the 9 page skills) | Step 1: when `doc-manual` or `update-docs` calls the page skill, it takes the call contract (below) and asks no question | One source for the decisions of a doc set (lessons 11, 14) |
| `doc-tutorial` | Audience setting. Template 1: quickstart (auth first, one request, the response, 2-3 next steps, about 600 words) | A §2.4 item 2: a quickstart is not a tutorial and not a how-to |
| `doc-howto` | Audience setting. Template 2: troubleshooting page. The summary box. A "When this does not fit" line | A §10 Q32, A §12 item 4 |
| `doc-reference` | Audience setting. Template 3: glossary entry. Template 4: settings reference for end users. Deprecation fields | A §3.2, A §4.5 |
| `doc-explanation` | Audience setting. The "how it works" form for end users: the whole first, one map page, then the parts | A §4.1 (progressive disclosure) |
| `doc-changelog` | Audience setting. The page of changes in the words of the user, with no commit terms | B §5.3 |
| `update-docs` | Step 3 routes a manual or a developer doc set to `doc-manual`, and a site to `doc-site`. The classify table gets the new page types. The inventory skips `docs/_meta/` | Routing of job 1 |
| `doc-readme`, `doc-adr`, `doc-code-comments`, `doc-ui-text` | Only the shared workflow block changes, with the sync | Not in the scope of the jobs |

**The call contract.** `doc-manual` calls a page skill the same way as `update-docs` does. It passes the language, the audience (`end-user` or `developer`), and "je" or "u". It also passes the format Markdown, the file path, the page type, and the path of the style file. The page skill then asks no question and does not convert. It writes the page, runs doccheck, and returns the checker line.

The audience setting has two values: `developer` (the default, the current behaviour) and `end-user`. The value selects a section of `doc-rules.md`.

### 1.5 New shared files and their place

A file that more than one dev-docs skill uses goes into `plugins/dev-docs/shared/`. The sync copies it only into a skill whose `SKILL.md` names the file in full. A file that one skill uses stays in the folder of that skill.

| File | Place | Named by | Phase | Content |
|---|---|---|---|---|
| `page-types.md` | `plugins/dev-docs/shared/` | the 2 new skills, `update-docs`, 5 page skills | 1 | Type list, front-matter fields, required headings, title and slug rules |
| `doc-rules.md` | `plugins/dev-docs/shared/` | the same 9 skills | 1 | The rules of A §5.4 that are not in `language.md`, in three sections: all docs, end-user, developer |
| `set-workflow.md` | `doc-manual/references/` | `doc-manual` | 1 | The frame of section 2.1: meta files, modes, steps, unattended run |
| `gates.md` | `plugins/dev-docs/shared/` | the 2 new skills | 1 | The fixed gate questions and the reviewer briefs (sections 2.6, 2.7) |
| `style-template.md` | `plugins/dev-docs/shared/` | the 2 new skills | 1 | The templates of the meta files, with their machine formats |
| `pagecheck.py`, `pagecheck_rules.py` | `plugins/dev-docs/shared/` | the 2 new skills, `update-docs` | 1 | The page and set checks (section 2.4), in two files under 500 lines each |
| `mdxstrip.py` | `plugins/dev-docs/shared/` | the 2 new skills | 2 | Blanks the MDX-only lines for doccheck, under 100 lines |
| `sitecheck.py`, `sitecheck_rules.py`, `sitebrowse.py` | `doc-site/scripts/` | `doc-site` | 2 | The site checks (design file) |
| `scaffold.py`, `assets/` | `doc-site/` | `doc-site` | 2 | The scaffold writer with `--dry-run`, the templates, `versions.json` |
| `oascheck.py` | `doc-manual/scripts/` | `doc-manual` | 3 | The OpenAPI checks |
| `diagram.py` | `doc-manual/scripts/` | `doc-manual` | 3 | Renders a board or flow spec (JSON) to SVG, and checks it |
| `build_site.py`, `site_theme.py` | `doc-site/scripts/` | `doc-site` | 3 | The stdlib fallback builder (static profile) |

Each new `.py` file gets `tests/test_<name>.py`. The template pages in `assets/` pass doccheck, because the CI checks each `.md` file outside `references/`. A `SKILL.md` stays under 20,000 bytes (`tests/test_skill_size.py`), so the frame, the gates, and the reviewer briefs live in the shared files.

## 2. The new skills

### 2.1 The frame of doc-manual (`set-workflow.md`)

Both profiles of `doc-manual` share one frame in `references/set-workflow.md`. Only one skill uses it, so it stays in the folder of that skill. The profile reference files (`manual-pages.md`, `developer-pages.md`) give only their own parts.

**Folders.** The meta files of a set are in `docs/_meta/<set>/`, with `<set>` = `manual` or `developer`. This folder is outside each site content folder, so no site build reads it. The meta files pass doccheck. The pages go into the content folder of the site when `doc-site` made one (`docs-site/src/content/docs/`), else into `docs/manual/` or `docs/developer/`.

**The meta files** are the one source of the decisions of the set (lesson 11). The grill file gives their columns.

| File | Content |
|---|---|
| `style.md` | Style decisions, terms, domain rules, open decisions, allowed domains (section 5.2) |
| `plan.md` | The pages (with `old_paths`), the processes, and the cross-cutting subtopics with the processes that use them |
| `labels.md` | Manual only: each UI label as the product shows it, per language, with its screen |
| `facts.md` | One row per fact about another product, host, or API, with URL, fetch date, and condition |
| `images.md` | One row per image: kind, signs with meaning, alt text, legend, source, review rounds, verdict |
| `approvals.md` | One row per gate: date, gate, scope, the words of the human, commit or preview URL |
| `verify.md` | The last verify run: date, the hashes of `style.md` and the tokens file, and the verdict of each reviewer. The source verifier adds the quote and the fetch date of each fact |

**Modes.** The skill selects Plan or Rewrite from the repository, as `update-docs` does. Review starts only when the human asks for a review.

| Mode | Steps |
|---|---|
| Plan (a new set) | 1 to 10 |
| Rewrite (an existing set) | 1 to 10. Step 2 also reads each page. Step 7 runs doccheck with `--source`, so that no fact, link, or anchor gets lost |
| Review | 1, 2, 7, 8, and a report. No file changes and no gates |

**Workflow.**

1. **Read.** Read `references/language.md`, `doc-rules.md`, `page-types.md`, `set-workflow.md`, `gates.md`, and the meta folder when it exists. Done when you know which decisions of `style-template.md` are open.
2. **Collect the facts.** Read the UI labels (from the i18n resource files, else from the screens). Read the routes, the OpenAPI file, the code, the existing docs, and the processes. Fetch each fact about another product live (section 2.5). Done when each fact has a source, a row in `facts.md`, or a `TODO:` on a page with `blocked_by`.
3. **Ask once.** Put each open decision of the style template in one message, each with the recommended answer. Done when `style.md` has an answer for each decision, or one named row for each open decision (lesson 14).
4. **Plan.** Make the information architecture (section 4) and `plan.md`. Run `pagecheck.py --plan`. Done when the check shows 0 errors.
5. **Gate G-plan.** Show the plan and ask the fixed question (section 2.6). Stop. Done when `approvals.md` has the answer.
6. **Write.** Call the page skill of each page with the call contract (section 1.4). `doc-manual` writes only the start, process, about, and landing pages. Each page gets `status: draft`. Done when each row of `plan.md` has its file.
7. **Check.** Run `doccheck.py` and `pagecheck.py` (the page rules) on each page. Fix and run again. Done when both show 0 errors.
8. **Verify.** Start the fresh reviewers of section 2.7, 2 at a time. Each writes its verdict in `verify.md`. Done when each reviewer has a verdict, and you fixed or listed each finding.
9. **Gate G-release.** Run `pagecheck.py --release --pre` until it shows 0 errors. Ask the fixed question with the paths of the pages and the preview URL of `doc-site` when one exists. After yes, write the G-release row, set `status: ready`, and run `pagecheck.py --release`. Done when the release run shows 0 errors, or the human gave the changes.
10. **Report.** Give the files, the checker lines, the reviewer verdicts, the open decisions, and the line `Next: set up or update the site with doc-site.`

**Unattended run.** When nobody can answer, step 3 takes the recommended answers and writes them as open rows. Step 5 writes the G-plan row with the verdict "open", and the skill continues. The pages stay `status: draft`, so the preview shows them and the release build refuses them. The skill stops before step 9. It never writes an approval that the human did not give.

**Tools.** The `allowed-tools` of `doc-manual` are `Skill` (the page skills), `Agent` (the reviewers), and `WebFetch` (the facts). They also list `doccheck.py`, `pagecheck.py`, `mdxstrip.py`, and in phase 3 `oascheck.py` and `diagram.py`. The Playwright command for screenshots is not in the list, so the person approves each run. The skill starts from a normal request, because they change only Markdown and SVG files in the repository.

### 2.2 doc-manual, profile manual

Phase 1. Purpose: a user manual that a person who uses the product can read and use, in Dutch, in English, or in both. It plans by process and task, not by product structure.

| Part | Content |
|---|---|
| Inputs | `labels.md`, the processes and their roles, the audiences and their top tasks (10 or fewer), the product version, the contact route, the style decisions |
| Pages it writes itself | Start page (`index.md` in phase 1, `index.mdx` with cards from phase 2), process pages (with the roles table), "About this manual" |
| Pages from page skills | Tutorial (doc-tutorial). Tasks and troubleshooting (doc-howto). Settings, statuses, and glossary (doc-reference). How it works (doc-explanation). The page of changes (doc-changelog) |
| Images | Screenshots: Playwright on the running product in a fixed demo state, cropped to the part of the step. Diagrams: SVG files that the agent writes from the template in `image-rules.md`, by the diagram rules of the design file. From phase 3, `diagram.py` makes them from a spec. Not Mermaid: grill G40 gives the reason. No generated pictures, except one decorative picture on the start page. 2 review rounds at most (`references/image-rules.md`) |
| Task test | A question set per audience from the top tasks. First a fresh agent as a proxy. Then the skill writes the plan for a test with real readers (`references/task-test.md`), because an agent cannot replace a reader (A §10 Q13) |
| References | `manual-pages.md`, `image-rules.md`, `task-test.md`, `set-workflow.md`, and the shared `gates.md` |

`doc-manual` does not change UI labels. A label that is not clear goes into the report as a product finding for `doc-ui-text`.

### 2.3 doc-manual, profile developer

Phase 1, with `oascheck.py` in phase 3. Purpose: a developer doc set that takes a developer to a first working call. Then the set gives each fact of the API, the SDK, or the integration.

| Part | Content |
|---|---|
| Inputs | The OpenAPI file (3.1 or 3.2). The SDK source and its doc comments. The auth method and the error model (RFC 9457 when used). The limits, the webhook events, the versions, the deprecation policy, and the changelog |
| Pages it writes itself | The landing page only (the profile `manual` writes the start, process, and about pages) |
| Pages from page skills | Quickstart (doc-tutorial, template 1). Authentication, guides, and migration (doc-howto). Errors, limits, pagination, idempotency, and versions (doc-reference). Concepts (doc-explanation). SDK reference (doc-code-comments, in the source). Changelog (doc-changelog) |
| Generated pages | The API reference comes from the OpenAPI file. The skill writes missing description texts in the OpenAPI file. It does not change the contract (paths, schemas, status codes) |
| `oascheck.py` (phase 3) | Until phase 3, the reviewers check the descriptions. Then the script reads OpenAPI as JSON. For YAML, it uses PyYAML when installed. Else it exits 3 and prints the command `npx --yes @redocly/cli@<pin> bundle <file> --ext json`. Rules in the grill file |
| Code samples | Each sample has an intro sentence and the expected output. The front matter field `samples_tested` names the CI job that runs the samples, or `no` |
| References | `developer-pages.md` (the required pages and the quickstart rules, earlier `devportal-pages.md`), `set-workflow.md`, and the shared `gates.md` |

### 2.4 pagecheck.py

One stdlib script in two files, with two profiles (`--profile end-user|developer`) and three runs:

- `--plan` (step 4): the plan rules on `plan.md`.
- The page run (step 7): the page, word, and set rules. The run accepts a `TODO:` on a page with `blocked_by`.
- `--release --pre` (step 9, before the question): all rules, plus drift, G-plan, and the fact quotes of the verifier.
- `--release` (step 9, after yes): also the G-release row and no `status: draft`.

Exit codes: 0 pass, 1 errors, 2 bad usage or a missing file. The grill file gives each of the 29 rules with its data source and its severity. Each rule has a match and a no-match example in Dutch and in English. Each rule uses only the standard library: patterns, word lists from `style.md`, and the meta tables. No rule needs a word-class tagger. A rule that a script cannot decide without false alarms is a reviewer question (section 2.7).

### 2.5 Facts from the live source (lesson 12)

A fact about a host, an API, a plan, a price, or a version of another product comes from a live fetch. The skill writes a row in `facts.md` with the URL and the date. In the page, a marker follows the sentence on the same line: `<!-- fact:F12 -->` in a `.md` page, `{/* fact:F12 */}` in an `.mdx` page. The built HTML does not show the marker. A feature that depends on a plan gets a condition in the text: "On GitHub Team and higher, ...". The marker syntax is a one-way door (section 7).

### 2.6 Gates for the human (lesson 10)

Each gate asks one fixed question that names the scope. The skill records the answer in `approvals.md`. Praise ("mooi", "great") is not an answer. The skill asks the question again.

| Gate | Skill | Question (Dutch form, English form) |
|---|---|---|
| G-plan | doc-manual | "Keur je het plan goed: de <n> pagina's in `plan.md` en de keuzes in `style.md`? Antwoord ja of nee, of geef de wijzigingen." / "Do you approve the plan: the <n> pages in `plan.md` and the decisions in `style.md`? Answer yes or no, or give the changes." |
| G-design | doc-site | "Keur je het ontwerp van de preview goed: de screenshots op 390, 820 en 1440 px, licht en donker, met de scores? Na ja ligt het ontwerp vast." / "Do you approve the design of the preview: the screenshots at 390, 820, and 1440 px, light and dark, with the scores? After yes, the design is frozen." |
| G-install | doc-site | "Mag ik `npm install` draaien in <folder>? Het installeert <n> pakketten met vaste versies." / "Can I run `npm install` in <folder>? It installs <n> packages with exact versions." |
| G-upgrade | doc-site | "Mag ik <package> van <old> naar <new> zetten? De release notes staan in het rapport." / "Can I upgrade <package> from <old> to <new>? The release notes are in the report." |
| G-release | doc-manual | "Keur je de inhoud van <scope> op <preview of commit> goed voor release? Antwoord ja of nee." / "Do you approve the content of <scope> on <preview URL or commit> for release? Answer yes or no." |


### 2.7 Fresh reviewers with a fixed question

A fresh reviewer is a sub-agent that did not write the text. It gets only the input that the table names, so that it reads as a new reader. The skill runs at most 2 reviewers at the same time (owner budget). The briefs are in `gates.md`.

There are 8 reviewers. Four test the reader view: blind symbols (lesson 1), jargon (lesson 2), parallel form (lesson 4), and the task test proxy (lesson 3). Four test the rules: rule cases (lesson 8), the source verifier (lesson 13), domain rules (lesson 15), and the procedure check. The grill file ("Reviewers") gives the input and the fixed question of each.

### 2.8 doc-site

Phase 2. Purpose: a docs website that is beautiful, calm, readable, fast, and accessible. It serves a manual or developer docs, in one or two languages. Beauty is a requirement: the design file gives the design system, and the visual review scores it.

| Mode | Steps |
|---|---|
| Set up | 1 to 8 |
| Check | 1, 6, and the report. No file changes, no install |
| Upgrade | 1, 3, G-upgrade, the upgrade, 6, 7, 8 |

1. **Read.** Read `references/site-rules.md` (the design file), `references/profiles.md`, `references/site-checks.md`, and `gates.md`. Read `docs/_meta/<set>/style.md` when it exists. Done when you know the open profile questions.
2. **Ask once.** Ask in one message for the profile, the languages, and the source language. Also ask: public or internal, the versions, brand colour and font, analytics (default none), and who approves. Done when `style.md` has the answers.
3. **Check the pins live.** Fetch the current version of each package in `assets/versions.json` from the registry. Record the URL and the date. Keep the pin unless the human approves an upgrade. Done when each pin has a fetch date of today.
4. **Brand.** If the session has the skill `ux-design:brand-rules`, use it to write or check `DESIGN.md` and the DTCG `tokens.json`. Map the tokens to `tokens.css`. Else write `tokens.css` and `tokens.json` from the defaults of the design file. Done when `tokens.css` overrides the accent, the fonts, and the radius.
5. **Scaffold.** Run `scaffold.py --profile <p> --lang <l> --out <folder> --dry-run` and show the file list. Ask G-install. Then run it without `--dry-run` and run `npm install`. Done when the build command exits 0.
6. **Check.** Run `sitecheck.py` on the build folder and `sitebrowse.py` on the preview. Fix and run again. Done when both show 0 errors.
7. **Visual review.** Make the screenshot set at 390, 820, and 1440 px, light and dark. A fresh reviewer scores it with the rubric of the design file. It uses the `ux-design:ui-craft` mockup rubric if the session has that skill, else the built-in rubric. Fix each score of 1, at most 2 loops. Then ask G-design with the screenshots and the scores. After yes, `verify.md` gets the hash of the tokens file (lesson 11). Done when `approvals.md` has the answer.
8. **Report.** Give the files, the check lines, the screenshots, and the scores. Give the commands to build, preview, and deploy, and the open points. Do not deploy. A deploy is a step for a person (W18).

**Start and side effects.** `doc-site` starts from a normal request, because the Check mode only reads. Each step that installs or changes packages (`npm install`, an upgrade) waits for G-install or G-upgrade (W17). An unattended run does the dry run only. `allowed-tools`: `scaffold.py`, `sitecheck.py`, `sitebrowse.py`, `doccheck.py`, `pagecheck.py`, `npm run build`, `npm run preview`, `WebFetch`. `npm install` is not in the list, so Claude Code asks the person each time.

The `SKILL.md` of `doc-site` names `pagecheck.py`, `pagecheck_rules.py`, and `gates.md`, so that the sync copies them. The scaffold copies the two pagecheck files and `doccheck.py` into the site, because the CI of the site runs all three.

## 3. Site profiles

### 3.1 One base, three profiles

| Profile | Generator | Phase | When |
|---|---|---|---|
| `manual` | Starlight on Astro, pinned | 2 | Default for a user manual |
| `developer` | Starlight, pinned. Phase 3 adds the Scalar page | 2 and 3 | Default for developer docs |
| `static` | `build_site.py` (Python stdlib) with Pagefind | 3 | Only when the project forbids Node, with one language and fewer than about 60 pages |

Review 2 and the concept lead checked these pins live on 2026-12-21. 
- Site: `@astrojs/starlight` 0.43.3, `astro` 7.5.2, `pagefind` 1.6.0, `starlight-links-validator` 0.27.2, `starlight-llms-txt` 0.12.0.
- API page: `@scalar/api-reference` 1.89.0, `@scalar/astro` 0.4.51, `starlight-openapi` 0.27.2 with its peer `@astrojs/markdown-satteri` 0.5.0.
- Fonts and icons: `@fontsource-variable/inter` 5.3.2, `@fontsource-variable/jetbrains-mono` 5.3.1, `@lucide/astro` 1.94.0.
- Checks: axe-core 4.14.1, lychee 0.24.2.

 Step 3 of `doc-site` adds the Playwright and Lighthouse pins after a live fetch. The pins live in `assets/versions.json`, not in the skill text (W13).

Fixes that the scaffold applies to Starlight (B §1 item 3, B §13 P3):

- The 5 Pagefind result keys in `src/content/i18n/nl.json`. The build checks the key names against the installed Starlight version, because a wrong key fails without an error.
- `starlight-links-validator` in the plugins, because Starlight does not check links by default.
- A content schema (`docsSchema` with `extend`) that requires the front-matter fields, so that the build fails without them.
- A `Head` override that writes `type`, `status`, and `last_validated` as `<meta>` tags for `sitecheck.py`. A `status: draft` page gets a badge and no sidebar entry.
- A `Search` override with an accessible name that contains the visible label (WCAG 2.5.3, the one axe finding).
- `lastUpdated` with the full Git history in CI (`fetch-depth: 0`). A shallow clone gives a wrong "last updated" date.
- Self-hosted fonts and no request to another host (check A27).

**The Scalar page (phase 3).** The page uses `@scalar/astro` inside `StarlightPage`, so it keeps the header, the sidebar, the language switch, and the theme. The design file maps the Scalar variables to the tokens and syncs the dark mode with `data-theme`. `proxyUrl` is empty or the own host. The fallback is `starlight-openapi`, when the reference must be in the site search.

Only A1 and A15 exclude the Scalar route. axe (B1), contrast (B4), and the keyboard (B5) run on it. Its JS budget in `sitecheck.json` is the size that phase 3 measures, plus 10%. A try-it server must be a sandbox row in `style.md`.

The static profile reads `nav.json`. `scaffold.py` writes it from `plan.md`. Pagefind indexes the output through its Python package, and step 3 checks that the package exists.

### 3.2 Where the profiles differ

| Aspect | manual | developer |
|---|---|---|
| Body text | 18 px, line height 1.7 | 16 px, line height 1.7 |
| Line length | 60-75 characters (`max-width: 68ch`, about 680 px at 18 px) | up to 85 characters |
| Text column | 680 px | 720 px |
| Start page | "Waar begin je?" cards per task or role, in the first screen at 390 px | Quickstart card first, then guides, API reference, SDKs, changelog |
| Page actions | Check date, "Klopt er iets niet?" link | Last updated, edit link, copy page as Markdown |
| Extra parts | Glossary, print CSS, PDF on request | Code tabs (synced), Scalar page, `llms.txt`, Markdown twins, versions only when two majors are live |
### 3.3 Design system

The design file holds the design system. It has the visual target (4 measured sites) and the font decision (Inter Variable and JetBrains Mono Variable, self-hosted). It has the type and spacing scales and the colour roles for light and dark with their contrast ratios. It has the specs of the sidebar, cards, callouts, code blocks, tables, and diagrams. It also holds the landing page, the start page for each audience, the illustration rule, the Scalar theme, and the visual review rubric. `doc-site` gets it as `references/site-rules.md`.

A brand can change the colour values and the font. It cannot change the roles, the scales, or the components.

### 3.4 The scaffold

The design file (section "Scaffold") gives the file tree of the Starlight scaffold and the CI workflows. `docs.yml` runs doccheck, pagecheck, the build, sitecheck, sitebrowse, and the preview, with `permissions: contents: read` and each action pinned to a commit SHA.

### 3.5 Site checks

The design file has the tables with the limits, from B §7.4.

`sitecheck.py` (stdlib, on the built HTML) runs 28 checks: A1-A24 of B §7.4 and 4 new checks. A25: no fact marker in the text. A26: no English theme string on a Dutch page. A27: no request to another host. A28: the tokens override the Starlight defaults. `sitebrowse.py` (Playwright and axe-core) runs B1-B14 on the preview, and gives exit code 3 when Playwright is missing.

## 4. Information architecture and titles

### 4.1 Manual: section order

The order follows the process first, then the tasks (lesson 3). The skill leaves out a section without content.

| No | Dutch | English | Content |
|---|---|---|---|
| 1 | Start | Start here | Start page: "Waar begin je?" cards per audience, one line about the product |
| 2 | Zo werkt het | How it works | One map page (the whole first), then the parts |
| 3 | Aan de slag | Get started | One tutorial, one path, to the first result |
| 4 | <Proces> (one per process) | <Process> | One page per process with its roles table, then the tasks of that process |
| 5 | Taken | Tasks | Tasks that no process owns, or that more processes share. For a product without processes, all tasks, grouped by goal |
| 6 | Beheer | Administration | Only when the product has administrators |
| 7 | Naslag | Reference | Settings, statuses, Begrippen (Glossary) |
| 8 | Problemen oplossen | Troubleshooting | One page per symptom |
| 9 | Wat is er nieuw | What is new | Changes in the words of the user |
| 10 | Over deze handleiding | About this manual | Owner, check date, version, how to report an error |

"Aan de slag" and "Taken" replace "Leren door te doen" and "Zo doe je het" of the earlier manual. Reason: they are the common labels of Dutch help sites, and they have no pronoun, so they work with "je" and with "u".

A cross-cutting subtopic that two or more processes use, with more than one method, gets its own section after the processes (lesson 7). Example: Git, with one page per method and a visual for each.

### 4.2 Developer docs: section order

| No | English | Dutch | Content |
|---|---|---|---|
| 1 | Get started | Aan de slag | Quickstart, authentication |
| 2 | Concepts | Concepten | How the API works, the object model |
| 3 | Guides | Handleidingen | Integration tasks by goal, webhooks |
| 4 | API reference | API-naslag | Generated from the OpenAPI file, one group per tag |
| 5 | SDKs | SDK's | One group per language: install, configure, examples |
| 6 | Errors and limits | Fouten en limieten | Error catalogue, rate limits, pagination, idempotency |
| 7 | Changelog | Wijzigingen | One entry per version. The entry marks each breaking change |
| 8 | Migration guides | Migratiehandleidingen | One per major version |
| 9 | Support | Ondersteuning | Contact, status page |

### 4.3 Page types and their required parts

The type list is a closed list. `pagecheck.py` fails on another value. The grill file gives the exact Dutch and English headings of each part.

| Type | Writer | Required parts, in order |
|---|---|---|
| `start` | doc-manual | Summary line, cards (6 or fewer), a link to the help route |
| `tutorial` | doc-tutorial | Summary box, before you start, step groups with a result line each, next steps |
| `quickstart` | doc-tutorial | Summary box, authentication, one request, the response, next steps (2-3) |
| `how-to` | doc-howto | Summary box, before you start, steps, make sure that it works, roll back when data changes, "when this does not fit" line, related |
| `process` | doc-manual | Summary box, the process in one diagram with a legend, the roles table, the tasks of the process as links |
| `explanation` | doc-explanation | Summary line, the whole first, the parts, a decision table when a choice exists |
| `reference` | doc-reference | One intro sentence, entries in one fixed format |
| `glossary` | doc-reference | Entries: term, one-sentence definition, the term in the other language, a link |
| `troubleshooting` | doc-howto | Symptom title, applies to, cause, fix, verify, still stuck |
| `whats-new` | doc-changelog | Dated entries, newest first, in user words |
| `changelog` | doc-changelog | Keep a Changelog form. Each breaking change has a mark |
| `api-reference` | generated | Comes from the OpenAPI file. Not written by hand |
| `about` | doc-manual | Owner, check date, product version, how to report an error. No local paths. Also the Support page of developer docs |
| `faq` | doc-howto | Restricted: only with a reason row in `style.md`. Each answer links to the page that owns the topic |

SDK pages use `how-to` (install, configure) and `reference`.

The front-matter fields are in the grill file, section "Front matter". Each page has `title`, `description`, `type`, `owner`, `last_validated`, `audience`, and `status` (`draft` or `ready`). A draft page builds in the preview with a badge. CI fails a release build that has a draft page. Starlight `draft: true` is only for a page that never ships.

The summary box is a callout directly under the H1, before any picture. Its form is `:::note[In het kort]` with the lines `**Doel:**`, `**Voor wie:**`, `**Wanneer:**`, `**Vooraf nodig:**`. English: "In short", Goal, For, When, Needs. These labels have no pronoun. The static builder renders the same callout syntax.

In phase 1 each page is `.md`, and the start page is a list of links. In phase 2 the start page becomes `index.mdx` with cards. `doccheck.py` does not change, because it has 661 lines already. A new shared script `mdxstrip.py` blanks the `import`, `export`, and JSX lines and the comments, and keeps the line numbers. Its output goes to `doccheck.py` through stdin.

### 4.4 Title rules

- A task title is a verb and an object. English uses the bare infinitive: "Create an invoice". Dutch puts the object first and the infinitive last: "Een factuur maken".
- A concept title is a noun phrase: "Statussen van een item". Never "Overview" or "Inleiding" alone.
- A troubleshooting title is the symptom in the words of the user, or the exact error text: "Je kunt niet inloggen", "Error: 401 Unauthorized".
- No command, no code, and no product feature name in a title (lesson 6). Example: "De wizard /setup doorlopen" becomes "Een project instellen".
- Sentence case. In Dutch, only the first word and proper nouns get a capital.
- Fewer than 70 characters. A navigation label has 30 characters or fewer.
- A child title does not repeat the parent title.
- Siblings in one navigation group use one form: all tasks, or all nouns.

### 4.5 Slugs and redirects

The file path is the slug: lower case, ASCII, words joined by `-`, in the source language (`taken/een-project-instellen`). A translated page has the same path under `en/` or `nl/`, so Starlight and check A23 find the pair. A renamed page keeps its old path in the `old_paths` column of `plan.md`, and the scaffold writes a redirect for it. Check A7 fails on an old path without a redirect.

## 5. Language

### 5.1 Changes to shared/language.md

The sync copies `language.md` into each skill of each plugin. So it gets only gap 1 (it corrects an existing line) and the gaps 5, 6, and 11, which each writing skill needs. The other gaps of A §5.4 go into `doc-rules.md` of dev-docs.

| Gap (A §5.4) | Where | The rule |
|---|---|---|
| 1 Audience | `language.md`, Dutch section | "Keep the English technical nouns" applies to developer readers. For end users, use the words of the product UI. Example: the UI says "Dashboard", so the manual says "dashboard". The UI says "Overzicht", so the manual does not say "dashboard" |
| 5 je or u | `language.md` | Never mix "je" and "u" in one document. A step in the imperative needs no pronoun |
| 6 Dutch spelling | `language.md` | woordenlijst.org is the authority. Compounds are one word. English verb forms: "geüpdatet", "gedownload" |
| 11 Numbers and dates | `language.md` | Decimal comma in Dutch text. Dates: YYYY-MM-DD in metadata, "20 december 2026" in Dutch text |
| 2, 3, 4, 7, 8, 9 | `doc-rules.md`, all docs | UI labels, titles (with a pointer to `page-types.md`), terms, timeless text, images, tables |
| 10, 13, 14, 17 | `doc-rules.md`, all docs | Paragraph length for end users, example data, code samples, absolute rules (lesson 8) |
| 12, 15, 16, 18, 19, 20 | `doc-rules.md`, all docs | Inclusive words, ISO 24495-1, the reader test, translation, the STE citation, no contractions |

### 5.2 The style file of a project (`docs/_meta/<set>/style.md`)

The template is `style-template.md`. The skill asks each open decision one time, in one message, with the recommended answer. The grill file gives the columns and the defaults. The main defaults:

- **Source language.** Dutch for a Dutch market, English for developer docs.
- **"je" or "u".** "je" for SaaS and developer docs, "u" for public sector, finance, and formal B2B.
- **UI verb.** English "select". Dutch "kies" for a list choice, "klik op" for a desktop-only product, "tik op" for mobile.
- **UI labels.** Bold, as on screen, with no element word ("Select **Save**"). Menu path "**Instellingen > Account**".
- **Tables in the file.** Terms (lesson 2). Domain rules (lesson 15), for example "D1: a hotfix restores existing function and adds nothing new". Open decisions, one row each (lesson 14). The design decisions of `doc-site`.

### 5.3 Write NL and EN, do not translate word for word

- One source language per page set, written in that language. The other language is a rewrite for its readers, with the same terms table and the same examples.
- The translation keeps each identifier, error code, code sample, and UI label as the product shows it in that language. Each translated page has `source_commit`, so that a check finds a page that is behind its source.
- Each language follows its own rules: the Dutch title form (object + infinitive), the Dutch label of the Dutch UI, the Dutch number form.
- A missing page falls back to the source language with a notice. A language goes live only with the full set of the start page, the tutorial, and the top tasks.
- Machine translation is a draft. A person who reads the language reviews it.

## 6. Owner lessons: rule and check

The grill file maps each of the 15 lessons to a rule and a check (section "Lessons"). Seven lessons have a script check only (6, 7, 9, 10, 11, 12, 14). Six have a script and a reviewer (1, 2, 3, 4, 5, 13). Two have a reviewer only (8, 15), because a script cannot decide them without false alarms.

## 7. Self-grill (summary)

The grill file has 49 questions. 41 are own questions, and 4 of them come from the open points of research A. 8 are the open points O1-O8 of research B.

The one-way doors are hard to change after the release:

- the split into 2 skills and their names (owner decision, grill G41)
- the front-matter fields and the type list
- the meta folder `docs/_meta/<set>/`
- the slug rule (section 4.5)
- the Dutch and English heading strings that PC-PARTS requires
- the fact marker syntax
- the change to `language.md`
- Starlight as the default

## 8. Test plan

The method of CONTRIBUTING.md: 3 runs for each variant (baseline and plugin), binary assertions, `score.py` for `check`, one grader agent per run for `judge`. At most 2 agents run at the same time. Eval cases 23-31 follow the phases. Phase 1 has 23-27, phase 2 has 28 and 29, and phase 3 has 30 and 31.

The grill file ("Test plan tables") has the cases, the fixtures, the eval tooling, the trigger queries, and the unit tests.

## 9. Build plan

### 9.1 Packages by phase

Two builders at most work at the same time. A package starts when each package that it depends on is complete. Each package ends with `python3 scripts/sync_shared.py`, `python3 -m unittest discover -s tests`, doccheck on each changed Markdown file, and `claude plugin validate --strict ./plugins/dev-docs`. A package that changes `shared/` also runs `claude plugin validate .` for the whole marketplace.

| Pkg | Phase | Files | Size | Depends on | Pair |
|---|---|---|---|---|---|
| P0 | 1 | `shared/language.md`, `shared/workflow.md`, and in `plugins/dev-docs/shared/`: `page-types.md`, `doc-rules.md`, `set-workflow.md`, `gates.md`, `style-template.md` | medium | none | alone |
| P1 | 1 | `pagecheck.py`, `pagecheck_rules.py`, `tests/test_pagecheck.py` | large | P0 | with P2 |
| P2 | 1 | The 5 page skills and `update-docs` (section 1.4) | medium | P0 | with P1 |
| P3 | 1 | `doc-manual`: `SKILL.md`, `set-workflow.md`, `manual-pages.md`, `developer-pages.md`, `image-rules.md`, `task-test.md`, its README row | large | P0, P1 | with P4 |
| P4 | 1 | Fixtures, cases 23-27, `score.py` and `run.py` changes, trigger sets | medium | P3 draft | with P3 |
| P5 | 2 | `mdxstrip.py` in `plugins/dev-docs/shared/` and its tests, `sitecheck.py`, `sitecheck_rules.py`, `sitebrowse.py`, tests | large | phase 1 | with P6 |
| P6 | 2 | `scaffold.py`, `assets/` (Starlight profiles, tokens, fonts, components), `tests/test_scaffold.py` | large | phase 1 | with P5 |
| P7 | 2 | `doc-site`: `SKILL.md`, `site-rules.md` (from the design file), `profiles.md`, `site-checks.md`, its README row. Cases 28, 29 | medium | P5, P6 | alone |
| P8 | 3 | `doc-manual/scripts/oascheck.py`, `tests/test_oascheck.py`, the Scalar page in `assets/` and its theme. Case 30 | large | phase 2 | with P9 |
| P9 | 3 | `doc-manual/scripts/diagram.py` and its tests | large | phase 2 | with P8 |
| P10 | 3 | Static profile: `build_site.py`, `site_theme.py` (from `sources/build_site.py.txt`), `nav.json`, tests. Case 31 | large | P8 | alone |

"Its README row": `tests/test_readme_commands.py` needs each skill in the "Commands" section of `plugins/dev-docs/README.md`. Each phase ends with its eval runs, the results file, and the edit-log row. Then the CHANGELOG entry, the version in `plugin.json` and in the root README, and the owner approval of the results. A whole-manual PDF is not in a phase. It waits for a request of the owner (grill G26).

### 9.2 Versions

| Phase | Version | Reason |
|---|---|---|
| 1 | 2.2.0 | `doc-manual` with the writing rules of both profiles, the shared rules, the audience setting, 4 templates, the routing. No command leaves the menu, and the default audience keeps the current behaviour |
| 2 | 2.3.0 | `doc-site` with the Starlight profiles, the design system, the site checks, `mdxstrip.py` for `.mdx` |
| 3 | 2.4.0 | The developer profile completed: the Scalar page, `oascheck.py`, `diagram.py`, the static profile |

Each is a minor version: each adds a skill or options, and none removes or renames a command. The new copy of `language.md` goes into the skills of the other plugins with the sync. Their next release lists it in their changelog.

The edit-log rows of the three phases are in the grill file ("Edit-log rows").
