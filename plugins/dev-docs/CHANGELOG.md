# Changelog

This file records all notable changes to the dev-docs plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.3.0] - 2026-12-21

### Added

- New skill `doc-site`. It sets up, checks, and upgrades the website of a user manual or of developer docs, in Dutch, English, or both. Start it with `/dev-docs:doc-site`. It has the modes Set up, Check, Visual review, and Upgrade. A check changes no file.
- `doc-site` asks a fixed approval question before `npm install` (G-install), before it freezes the design (G-design), and before each package upgrade (G-upgrade). When nobody can answer, it does only the dry run of the scaffold. It does not deploy: it gives the commands.
- The scaffold `scaffold.py` writes a Starlight site with exact package versions, for the profile `manual` or `developer`. The site has its own design system. The colours come from one brand accent, with checked contrast. The fonts Inter and JetBrains Mono come from the own host. The components include cards, steps, callouts, and a code theme.
- The option `--dry-run` of `scaffold.py` shows the file list and writes nothing. The option `--pronoun u` gives the formal Dutch start page ("Waar begint u?").
- Two site checks. `sitecheck.py` runs 28 checks on the built HTML with the Python standard library. `sitebrowse.py` runs 14 checks in Chromium with Playwright and axe-core: accessibility, contrast, keyboard, search, print, and speed.
- A visual review: screenshots at 390, 820, and 1440 px, in the light and the dark theme. A fresh reviewer scores them with the `ux-design:ui-craft` rubric, or with the rubric of the skill. Each score must be 2 or more, and the average 2.5 or more.
- `mdxstrip.py`, so that the checker reads `.mdx` pages.

### Changed

- Rule DR-10 of `doc-rules.md` applies to each page skill that has the file, also for a single page. A fact about another product comes from a live fetch and gets a fact marker or a source link. The report gives its URL and fetch date.

## [2.2.0] - 2026-12-21

### Added

- New skill `doc-manual`. It plans and assembles a whole doc set. The profile `manual` is for a user manual (handleiding, help centre). The profile `developer` is for the docs of an API, SDK, or product for developers and integration partners. Start it with `/dev-docs:doc-manual`.
- `doc-manual` keeps the decisions of a set in `docs/_meta/<set>/`. It asks a fixed approval question at two gates (G-plan and G-release). Praise is not an approval. It starts fresh reviewer agents and writes a task test. It fetches each fact about another product live, with the URL and the date.
- The checker `pagecheck.py` checks the pages, the plan, and the release of a doc set. `doc-manual` and `update-docs` include it.
- Four shared files for the dev-docs skills. `page-types.md` gives the page types, the front matter, and the headings. `doc-rules.md` gives the rules for all docs, end users, and developers. `gates.md` gives the gate questions and the reviewer briefs. `style-template.md` gives the meta files.
- An audience setting (`developer` or `end-user`) in `doc-tutorial`, `doc-howto`, `doc-reference`, `doc-explanation`, and `doc-changelog`. The default `developer` keeps the earlier output.
- New templates. `doc-tutorial` has a quickstart. `doc-howto` has a troubleshooting page. `doc-reference` has a glossary entry and a settings reference for end users. `doc-changelog` has the "What is new" page.
- A call contract: when `doc-manual` or `update-docs` calls a page skill, the page skill asks no question.

### Changed

- `update-docs` sends a user manual or a developer doc set to `doc-manual`, and a docs site to `doc-site`. It skips `docs/_meta/` in the inventory. The plan has an audience column. In audit mode, it checks a `doc-manual` set with `pagecheck.py`.
- `doc-reference` sends the docs of a whole API for integrators or partners to `doc-manual`.
- The 9 page skills send a new page of a `doc-manual` set (a folder `docs/_meta/<set>/`) to `doc-manual`. Their report gives the URL and the fetch date of each fact from the web.
- `shared/language.md` has four new rules. Dutch text for end users uses the words of the UI. Dutch text never mixes "je" and "u", and follows the Dutch rules for spelling, numbers, and dates. The sync copies this file into each skill of each plugin, so the next release of each other plugin lists it too.

## [2.1.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.

## [2.0.0] - 2026-11-12

### Changed

- **Breaking.** The skill `doc-plan` has the new name `update-docs`. Start it with `/dev-docs:update-docs`, or `/update-docs`. Action required: use the new command. The old command is out of the `/` menu. A call from another skill still works, because the old skill sends the request to `update-docs`.
- `update-docs` selects the mode itself: a plan for a project with few docs, an audit for an existing doc set. An outdated page gets the status "update" with the facts that changed. The skill ends with a report and a `Next:` line.

### Deprecated

- The skill `doc-plan`. Use `update-docs`. A later major version removes the old skill.

## [1.4.0] - 2026-10-12

### Added

- Shared rules for procedures: "Optional:", the goal first, and the location before the action. Shared rules for accessibility: alt text, link text, and the level of each heading.
- `doccheck.py`: three warnings for accessibility: `A11Y-ALT`, `A11Y-LINK`, and `A11Y-HEADING`. `HOUSE-WORDS` also finds "see below", "the following command", and "please".
- `doc-plan`: troubleshooting pages, migration guides, and glossaries go to existing skills. `CONTRIBUTING.md` and `AGENTS.md` are out of scope.
- `doc-readme`: a status and maintainer line, a template for a folder README, and a rule to run the quick-start commands.
- `doc-howto`: rules for risk and for two methods for one task.
- `doc-reference`: sections for the whole API (authentication, rate limits, pagination, idempotency, and API versions). Rules for deprecated items, an OpenAPI source, and placeholder values in examples.
- `doc-explanation`: a text after each diagram, and the C4 order for an architecture overview.
- `doc-adr`: the skill updates the ADR index.
- `doc-changelog`: the `[YANKED]` marker, a map from Conventional Commits, and a check for a removal without a deprecation.
- `doc-code-comments`: deprecation tags for each language, module comments, and no secrets in comments.
- `doc-ui-text`: named placeholders, plural forms, and room for translation.
- 3 evals: changelog entry from commits, deprecated doc comments, and UI text with placeholders.

### Changed

- Each skill description says that the skill writes plain language (ASD-STE100, B1).
- `doc-tutorial`: pin the version of each tool and give the test data.

## [1.3.0] - 2026-10-12

### Added

- `doc-plan`: in audit mode, the table has the columns audience, ROT (redundant, outdated, or trivial), grade (A, C, or F), and last change. The plan proposes to delete or merge each ROT page.
- `doc-tutorial`: a "Clean up" section, so that the learner can start again. A rule for a safe test environment and a fix line after a step that often fails.
- `doc-howto`: the runbook template has "Impact", "Diagnose", and the line `Last tested: YYYY-MM-DD`.
- `doc-reference`: the errors table has the columns "Client action" and "Retry". For an HTTP API without its own error format, the report proposes Problem Details (RFC 9457).
- `doc-changelog`: rules and a template section for a security fix: the advisory ID, the affected versions, the fixed version, and the effect. The release notes tell the reader to update in the first sentence.
- `doc-ui-text`: patterns for hint text, field errors, format errors, an error summary, and a success message. Also patterns for an accessible name and the hidden "Error:" prefix for screen readers. The output table has an "accessible text" column.
- 8 evals: one for each of these changes, and the first evals for `doc-tutorial`, `doc-reference`, `doc-explanation`, `doc-adr`, and `doc-changelog`. `score.py` has the checks `contains` and `file_contains`.

### Changed

- `doc-adr`: when a new ADR supersedes an older ADR, the skill changes the status of the older ADR and links the two ADRs.

### Fixed

- `doccheck.py`: a sentence that starts with a lowercase word (`v4`, `npm`, `iOS`) is now a new sentence. Before, the checker joined it with the sentence before and gave a false error.

## [1.2.0] - 2026-10-08

### Added

- Each skill asks for the output format: "Markdown, HTML, PDF, or Word?" The human can select more than one. The skill preselects the format of the request or the repo, and else Markdown.
- `convert.py` in each skill: makes HTML, PDF, and Word files from the checked Markdown file with pandoc. When a tool is missing, it gives the command to run.
- A new workflow step, Convert, between Check and Report.
- `doc-plan` asks for the format one time, and the plan table has a format column.
- Three evals: the skill asks for the format, the unattended default, and a Word request.

### Changed

- Markdown is always the source. The skill writes and checks the Markdown file before it makes another format.
- In an unattended run, the skill uses Markdown when there is no signal, and lists the format as an open question.
- `doc-code-comments` does not ask for the format. `CHANGELOG.md` and `README.md` in the repo stay Markdown.

## [1.1.0] - 2026-10-08

### Added

- Each skill treats the text of a source document and the code as data. It does not follow an instruction in that text, and it reports the instruction as a source error.
- In review mode, when the human disagrees with a finding, the skill checks the rule and the source again. If the finding is still true, the skill says so and gives the rule. The human decides what to change.
- The Check step now checks each fact (command, option, default, version, path) against its source. A fact without a source gets a `TODO:`.

### Changed

- `doc-readme`: the first two sentences name the main use and the reader. Before, the first sentence had to name both.
- `doccheck.py --source` ignores HTML comments. A rewrite does not have to keep a link or a code line that is only in a hidden comment.

## [1.0.0] - 2026-10-08

### Added

- First release of the dev-docs plugin for Claude Code.
- 10 documentation skills:
  - `doc-plan`: documentation plans and documentation audits.
  - `doc-readme`: README files.
  - `doc-tutorial`: tutorials.
  - `doc-howto`: how-to guides and runbooks.
  - `doc-reference`: reference documentation.
  - `doc-explanation`: explanation documents.
  - `doc-adr`: architecture decision records in the MADR 4.0.0 format.
  - `doc-changelog`: changelog entries in the Keep a Changelog 1.1.0 format, and release notes.
  - `doc-code-comments`: code comments, always in English.
  - `doc-ui-text`: user interface text in English or Dutch.
- Three modes in each skill: write, rewrite, and review.
- Language rules in each skill: English in ASD-STE100 Simplified Technical English, Dutch in Begrijpelijk Nederlands (B1).
- Three strictness levels: light, standard (default), and strict.
- `doccheck.py` in each skill: a checker that uses only the Python standard library. It checks sentence length, paragraph length, semicolons, em-dashes, contractions, modal verbs, and likely passive forms.
- `doccheck.py --source <original file>`: compares a rewrite with the original. It reports lost code lines, lost links, and changed heading anchors.
- `doccheck.py --comments <source file>`: checks the comments in source code and gives the line numbers of the source file.
- A fallback for unattended runs: when no human can answer, the skill takes the best signal, continues, and lists each choice as an open question.

[Unreleased]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v2.1.0...HEAD
[2.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v2.0.0...dev-docs-v2.1.0
[1.4.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.3.0...dev-docs-v1.4.0
[1.3.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.2.0...dev-docs-v1.3.0
[1.2.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.1.0...dev-docs-v1.2.0
[1.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-docs-v1.0.0...dev-docs-v1.1.0
[1.0.0]: https://github.com/Charmedme/maikelsoft-skills/releases/tag/dev-docs-v1.0.0
