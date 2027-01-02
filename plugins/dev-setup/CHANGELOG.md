# Changelog

This file records all notable changes to the dev-setup plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `/setup` asks for the code workflow: small tasks straight to the trunk, or pull requests. It also asks if CI must run on each push, and if a push deploys. It writes the section `## Code workflow`.
- `/setup` proposes which files no test reads, and which tests belong to files outside each project. `checks.py` of dev-flow reads these lines.

## [1.1.1] - 2026-12-21

### Changed

- The copy of `references/language.md` in each skill follows `shared/language.md` of dev-docs 2.2.0. Dutch text for end users uses the words of the product UI. New rules for Dutch spelling (woordenlijst.org, compounds), the decimal comma, dates, and one form of "je" or "u" in a document.

## [1.1.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.

## [1.0.0] - 2026-11-05

### Added

- `/setup` asks your role (product owner or analyst, designer, developer, tech lead, or all) and keeps it for all your projects or for one repository. Each worktree and each clone of the repository gets the same role.
- `/setup` asks only the facts of the project that the repository does not show. It writes `.claude/rules/delivery.md`, `REVIEW.md`, a pull request template, and a CI check for GitHub Actions or Azure Pipelines. It shows the list first and writes after your approval. It never overwrites a file.
- `/setup route` shows the steps of your route and changes only the steps that you name.
- `/setup starter` makes the Claude Code basics of a project. It makes a short `CLAUDE.md`, `.claude/settings.json`, `.claude/rules/`, and the folders `skills/`, `agents/`, and `hooks/`. It adds a `.claude/README.md` with a short instruction for each part, and two `.gitignore` lines.
- A session-start hook gives each session your role line. In a cloud session, the role comes from the environment variable `DELIVERY_ROLE`.
