# dev-docs

dev-docs is a Claude Code plugin for developers who write documentation. It writes, rewrites, and reviews each common type of developer document in clear, controlled language.

English output follows ASD-STE100 Simplified Technical English. Dutch output follows Begrijpelijk Nederlands (taalniveau B1), with the STE rules for sentences and procedures. Each skill includes a checker that counts the rules that a script can count.

Status: version 2.4.0. New: `doc-workflow` makes a user manual or developer docs together with their website in one run. Version 2.3.0 added `doc-site` for the website, and version 2.2.0 added `doc-manual` for the content.

## Install

You need Claude Code and Python 3.12 or later. For HTML, PDF, or Word output, you also need pandoc. For a docs site (`doc-site`), you also need Node.js 22.12 or later and npm. Its browser checks need Playwright for Python with Chromium.

```sh
claude plugin marketplace add Charmedme/maikelsoft-skills
claude plugin install dev-docs@maikelsoft-skills
```

Do you also use the skills `engineering:documentation`, `engineering:architecture`, or `design:ux-copy`? Disable them. They compete with dev-docs for the same requests, and their language rules are different.

## Quick start

1. Open Claude Code in a repository.
2. Ask for a document in your own words:

   ```
   Write a README for this project.
   ```

3. Claude selects `doc-readme`, collects the facts from the code, and writes the file. Then it runs the checker and gives a report:

   ```
   README.md: 0 errors, 0 warnings | 44 sentences, avg 9.5 words, max 24 | lang=en level=standard
   ```

   The report also lists the open questions, the `TODO:` items, and the errors that it found in the source.

## Commands

Claude Code starts a skill by itself when your request matches its trigger. You can also start a skill with its command. Text after the command goes to the skill, for example `/dev-docs:doc-readme Rewrite the README`. The short name works too, for example `/update-docs`, when no other installed plugin has a skill with the same name.

| Command | What it does | Starts by itself when you ask for |
|---------|--------------|-----------------------------------|
| `/dev-docs:update-docs` | Checks and updates the whole doc set of a project: a plan or an audit, your approval, then each document from the correct skill. | A project documented, or which docs are missing or out of date |
| `/dev-docs:doc-workflow` | Runs a manual or developer docs together with their site in one order: `doc-manual` for the content, then `doc-site` for the site. You approve the plan, the install, the design, and the release. A stopped run continues from `run.md`. | A manual, a help centre, or developer docs together with a site, or a stopped docs run continued |
| `/dev-docs:doc-manual` | Plans and assembles a user manual (profile `manual`) or a developer doc set (profile `developer`). You approve the work at two gates. | A user manual, a help centre, or the docs for developers who integrate with an API or SDK |
| `/dev-docs:doc-site` | Sets up, checks, or upgrades the website of a manual or developer docs, with site checks and a design review. You approve the install, the design, and each upgrade. | A docs site or help site set up, checked for design, readability, or accessibility, or upgraded |
| `/dev-docs:doc-readme` | Writes, rewrites, or reviews a README. | A README, or what a project needs on its front page |
| `/dev-docs:doc-tutorial` | Writes a lesson for a new user. | A tutorial, a getting-started page, or an onboarding lesson |
| `/dev-docs:doc-howto` | Writes the steps of one task, or a runbook. | Steps to install, configure, deploy, migrate, or recover |
| `/dev-docs:doc-reference` | Writes reference docs for an API, a CLI, or configuration. | Endpoint docs, CLI options, configuration keys, or error codes |
| `/dev-docs:doc-explanation` | Writes the why and the how-it-works of a system. | An architecture overview, design background, or trade-offs |
| `/dev-docs:doc-adr` | Writes an architecture decision record in MADR 4.0.0. | A technical decision recorded or compared |
| `/dev-docs:doc-changelog` | Writes CHANGELOG entries and release notes. | A changelog update, release notes, or the changes of a version |
| `/dev-docs:doc-code-comments` | Writes code comments and API doc comments. | Comments or doc comments in source code |
| `/dev-docs:doc-ui-text` | Writes UI text in English or Dutch. | Buttons, labels, error messages, dialogs, empty states, or tooltips |

## Usage

### Skills

| Skill | Document type | Example request |
|-------|---------------|-----------------|
| `update-docs` | Check and update of the whole doc set | Document this project. Which docs are missing or out of date? |
| `doc-workflow` | Manual or developer docs together with their site, in one run | Maak een handleiding met een site voor onze planning-app. |
| `doc-manual` | User manual or developer doc set | Schrijf een handleiding voor de gebruikers van onze planning-app. |
| `doc-site` | Documentation website (Starlight) | Zet een documentatiesite op voor de handleiding, in het Nederlands en Engels. |
| `doc-readme` | README | Write a README for this repo. |
| `doc-tutorial` | Tutorial (a lesson for a new user) | Write a getting-started tutorial. |
| `doc-howto` | How-to guide or runbook | Write the steps to rotate the API key. |
| `doc-reference` | Reference (API, CLI, configuration) | Document all CLI options and exit codes. |
| `doc-explanation` | Explanation (how and why) | Explain how the cache works. |
| `doc-adr` | Architecture decision record (MADR 4.0.0) | Record the decision to use Postgres. |
| `doc-changelog` | Changelog entry and release notes | Write the release notes for 2.3.0. |
| `doc-code-comments` | Code comments and doc comments | Review the comments in `Parser.cs`. |
| `doc-ui-text` | UI text (buttons, errors, dialogs) | Schrijf de foutmelding voor een volle schijf. |

`update-docs` makes a plan, or an audit of the existing docs, and waits for your approval. Then it uses the other skills, and it writes the README last. The docs of one change are a job of the build: dev-flow `/build` updates them before its final gate.

Three skills share the work on a manual or developer docs with a site:

| Skill | Owns | Does not do |
|-------|------|-------------|
| `doc-manual` | The content: the plan, the page text (through the page skills), the labels, the images as content, and the page checks | The site |
| `doc-site` | The set-up of the site: the scaffold, the design, the navigation, the search, the build, and the site checks | The page text |
| `doc-workflow` | The order: it calls `doc-manual` and `doc-site` in a fixed order, holds the gates, and sends each finding to its owner | Content work and site work |

The file `doc-contract.md` is the one interface between `doc-manual` and `doc-site`. Use `doc-workflow` when you want the content and the site in one request. Use `doc-manual` for the content only, and `doc-site` for a site only. The workflow keeps its state in `docs/_meta/<set>/run.md`, so a stopped run continues at the right step.

### Modes

Each skill has three modes:

- **Write**: make a new document.
- **Rewrite**: improve a document. The skill keeps each fact, code line, link, and heading anchor.
- **Review**: report the findings. The skill changes nothing. When you disagree with a finding, the skill checks the rule again and tells you if the finding is still true. You decide what to change.

### Language and strictness

The skill uses the language that you state. In a rewrite, it keeps the language of the source. Code comments are always English. For Dutch text, the skill uses "je" or "u" as you say. When there is no signal, it asks.

| Level | Request word | What the skill applies |
|-------|--------------|------------------------|
| standard | (default) | All sentence, structure, and word rules |
| strict | "strict", "ASD-STE100 compliant" | Also a check of each word against the STE dictionary |
| light | "light", "quick" | Only the sentence rules and the structure rules |

### Output formats

Each skill asks one question: "Markdown, HTML, PDF, or Word?" You can select more than one. The skill preselects the format of your request or your repo, and else Markdown.

Markdown is always the source. The skill writes and checks the Markdown file first. Then it makes the other formats with `scripts/convert.py`. The converter uses [pandoc](https://pandoc.org/). For PDF, it also needs a PDF engine (typst, wkhtmltopdf, weasyprint, xelatex, or pdflatex). When a tool is missing, the skill gives you the command to run.

Some outputs have a fixed format:

- `doc-code-comments` writes in the source file. It does not ask.
- `CHANGELOG.md` and `README.md` in the repo are always Markdown. You can get another format as an extra file.
- `update-docs` asks one time for all documents.

When nobody can answer (an unattended run), the skill uses the best signal, or Markdown. It lists the format as an open question in the report.

### Checker

Each skill has the checker `scripts/doccheck.py`. It uses only the Python standard library. You can also run it yourself:

```sh
python3 doccheck.py --level standard docs/how-to/deploy.md
python3 doccheck.py --source old/deploy.md docs/how-to/deploy.md   # rewrite: what did it lose?
python3 doccheck.py --comments src/Parser.cs                        # comments in code
python3 doccheck.py --format json README.md
```

The exit code is 1 when there is one or more errors.

## Reference

### Checker rules

The STE numbers refer to ASD-STE100 Issue 9. The labels are our own words.

| Rule ID | Severity | Finding |
|---------|----------|---------|
| `STE-5.1` | error | A procedural sentence (a numbered step) has more than 20 words. |
| `STE-6.3` | error | A descriptive sentence has more than 25 words. |
| `B1-LEN` | error | A Dutch sentence has more than 20 words. |
| `STE-6.6` | error | A paragraph has more than 6 sentences. |
| `STE-8.1` | error | The text has a semicolon. |
| `HOUSE-DASH` | error | The text has an em-dash, or a dash that makes a pause. |
| `STE-4.2` | error | The text has a contraction ("don't"). |
| `STE-1.1` | warning (error in strict) | The text has a modal verb that STE does not approve ("should", "may"). |
| `STE-3.6` | warning | The sentence is possibly passive. |
| `STE-3.5` | warning | An -ing word follows a comma. |
| `B1-PASSIVE` | warning | The Dutch sentence is possibly passive. |
| `HOUSE-WORDS` | warning | The text has a filler word, a formal word, or a vague reference ("just", "utilize", "teneinde", "see below"). |
| `A11Y-ALT` | warning | An image has no alternative text. |
| `A11Y-LINK` | warning | A link text does not say where the link goes ("here", "read more"). |
| `A11Y-HEADING` | warning | A heading skips a level (for example `###` after `#`). |
| `KEEP-CODE` | error | A rewrite lost or changed a code line of the source. |
| `KEEP-LINK` | error | A rewrite lost a link target of the source. |
| `KEEP-ANCHOR` | warning | A rewrite changed a heading anchor. |

Inline code, a link, a URL, and a short quoted label (4 words or fewer) count as one word.

## Limits

- No tool can guarantee compliance with ASD-STE100. In strict mode, the word check uses the knowledge of the model.
- The passive checks are heuristics. They can give false warnings.
- The checker does not read a line that starts with `<` (HTML), or text in code blocks and Mermaid diagrams.
- `--comments` reads the comments that start a line, block comments, and Python docstrings. It does not read a comment at the end of a line of code.
- The checker reads only the Markdown source. It does not read the HTML, PDF, or Word files.
- The converter does not install pandoc or a PDF engine.

## Documentation

- [Changelog](CHANGELOG.md)
- [ADR 0001: a Python checker instead of Vale](../../docs/decisions/0001-python-checker-instead-of-vale.md)
- The ASD-STE100 standard is a free download at [asd-ste100.org](https://www.asd-ste100.org/).

## License

MIT. Refer to the [LICENSE](../../LICENSE) file.
