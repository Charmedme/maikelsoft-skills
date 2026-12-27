# Changelog

This file records all notable changes to the dev-build plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.4.4] - 2026-12-27

### Fixed

- `agentcheck.py` gets the YAML check of `skillcheck.py` 1.4.3, as rule AG-YAML. It gives an error for an inner quote without an escape, a quote that is not closed, and an unknown escape. It gives a warning for a plain value with `: ` or ` #`. Before, the checker found no such error, and the runtime skipped the agent.

## [1.4.3] - 2026-12-26

### Fixed

- `skillcheck.py` gave no finding for a frontmatter value that YAML cannot read. An example is a double-quoted description with an inner `"` that has no backslash. Claude Code then does not load the skill. The new rule SK-YAML gives an error for an inner quote without an escape, a quote that is not closed, and an unknown escape.
- SK-YAML gives a warning for a plain value with `: ` or ` #`. Claude Code reads such a value, but a strict YAML parser refuses it or cuts it.
- The length check of SK-DESC reads the escapes first. Before, the check counted each backslash as a character.

## [1.4.2] - 2026-12-21

### Changed

- The copy of `references/language.md` in each skill follows `shared/language.md` of dev-docs 2.2.0. Dutch text for end users uses the words of the product UI. New rules for Dutch spelling (woordenlijst.org, compounds), the decimal comma, dates, and one form of "je" or "u" in a document.

## [1.4.1] - 2026-12-16

### Fixed

- `build-skill` started for no review of a skill folder ("Review the skill in <folder>"). The agent then did the review itself, and no finding had a rule ID. The description now names each review of a skill folder.
- `build-skill` and `build-agent`, Review mode: each finding starts with its rule ID, or with the code that the checker gives.
- `build-skill`, Improve mode: keep each fact and each check of the old skill. Merge repeated rules, or move them to `references/`. Delete a fact only when the human agrees.
- `build-skill`: a new skill that writes text for people gets a copy of `references/language.md`.
- `build-agent`: round 1 of the grill asks for the runtime (Claude Code, Agent SDK, Managed Agents, or OpenClaw). When the request names it, the agent says which runtime it takes and why.

## [1.4.0] - 2026-12-15

### Added

- `build-skill`: new writing rules W19 to W23. Bundle the code that the agent writes each time. Plan and check before a large change. Give a default and not a menu. Keep a "Gotchas" section. Give exact names for MCP tools and paths.
- `build-skill`: W15 now lists what a script for an agent must do.
- `build-skill` and `build-agent`: the trigger test and the call test use about 20 queries with near-misses. 60% go in a train set and 40% in a validation set. A change to a description stays only when the validation set does not get worse.
- `build-skill` and `build-agent`: the grader gets the input files that it needs to check a fact. A control run with an empty output must fail each assertion. The results table shows pass^3 next to the pass rate.
- `evals/trigger.py --split train|validation`, and a "split" key for each query. The result table shows each set.
- `cirun.py` fails a run when a file of the repository changes during the run. A test can then read half an edit and fail only once.
- A test that keeps each `SKILL.md` under 500 lines and under 20,000 bytes (`tests/test_skill_size.py`).

### Changed

- `build-skill`: `anatomy.md` has the facts of the current Claude Code docs. The listing cuts the description at 1,536 chars. After a compaction, all skills share 25,000 tokens. Claude Code does not read a skill again, so write standing rules. It also has the reserved name `synced`, the rule of no `--` in a name, and the 64 KB limit of the frontmatter. It says how long an `allowed-tools` grant lasts.
- `build-skill`: a description names each situation where the skill helps. It gets narrower only when a near-miss query starts it. Before, the rule was "keep it lean".
- `build-skill` starts also for a change to an existing SKILL.md, for example "make this skill shorter". `build-agent` starts also when Claude does not call a subagent.
- `build-agent`: `claude-code.md` has the fields `omitClaudeMd`, `autoCompactWindow`, `initialPrompt`, and `experimental`. It also has the limit of 32 preloaded skills and what a subagent gets at start. It explains the files that do not load and the scan of the final message.

### Fixed

- `build-agent` A3 said that a subagent knows nothing. A Claude Code subagent gets the CLAUDE.md files and the git status. A3 now also asks for the goal and the limits of the whole work in the prompt.
- `build-agent` A12 and `claude-code.md`: a `tools` list does not stop Bash from changing files, and `memory` adds Read, Write, and Edit. A pattern in `disallowedTools` removes the whole tool.
- `build-agent` A18: Claude Code allows at least 20 agents at once, not exactly 20.

## [1.3.4] - 2026-12-13

### Added

- `cirun.py --skip TEXT` skips each step whose label has the text. Use it for a step that needs a tool that this computer does not have. Step 5 of `release-plugin` says to use it and to write the step in the report as "not run locally".

## [1.3.3] - 2026-12-13

### Fixed

- `build-skill` now starts when a new skill must go into a plugin. Before, "Package my new skill pdf-merge into a new plugin" started no skill (0 of 3 runs).
- `release-plugin` no longer starts for a new skill that must go into a plugin first. Its description sends that task to `build-skill`.

## [1.3.2] - 2026-12-13

### Fixed

- `plugin-audit` now starts for "audit" with the name of a plugin. Before, "audit dev-docs" started `dev-docs:update-docs` in most runs, because the plugin name has the word "docs" in it.

## [1.3.1] - 2026-12-13

### Fixed

- `release.py tag` now ignores untracked files. Before, a file that is not in git stopped the tag, but that file is not in the tag.

## [1.3.0] - 2026-12-13

### Added

- The skill `plugin-audit`. It audits a whole plugin and writes `docs/audits/<plugin>-<date>.md`. The report has the checker results, the eval results, and one gap table for each skill. Each gap has a priority and a source. A gap without a source never gets the priority High. The skill changes no other file.
- The skill `release-plugin`. It releases one or more plugins in one pull request. You confirm each version that it proposes from the `[Unreleased]` entries. It writes the release files and runs the CI steps locally before the push. It does not merge, and it makes the tags after the merge when you say so. The tag form follows the existing tags of the repository.
- `release.py bump-check`: a CI step that fails a pull request when a changed plugin has no higher version.

### Changed

- The release steps in `build-skill` (`references/publish.md`) now send you to `release-plugin`.

## [1.2.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.

## [1.1.1] - 2026-10-29

### Changed

- `build-skill` and `build-agent` have the new copies of the shared language checker (`doccheck.py`) and the language rules (`language.md`) from dev-docs 1.3.0 and 1.4.0. The copies in 1.1.0 were older.
- The checker has three new accessibility warnings: `A11Y-ALT`, `A11Y-LINK`, and `A11Y-HEADING`. `HOUSE-WORDS` also finds "see below", "the following command", and "please". A sentence that starts with a lowercase word (`v4`, `npm`) is now a new sentence.
- The language rules have the new sections "Procedures" and "Accessibility".

## [1.1.0] - 2026-10-12

### Added

- A grill phase at the start of `build-skill` and `build-agent`. The skill interviews the human in rounds. Each question has a recommended answer. Round 1 asks three things: is a skill or an agent the right form, which steps the human does today, and what goes wrong today.
- A brief: the record of the decisions. For a skill, it is `brief.md` in the skill folder. For an agent, it is `docs/work/<agent-name>/brief.md`. The test assertions come from the success criteria in the brief.
- Gate G1: the human approves a summary of the brief in its own message. The skill writes no skill or agent file before G1.
- `shared/grill.md`, synced only into the dev-build skills. `sync_shared.py` now supports shared files for one plugin.
- An eval with a simulated human and hidden facts (`evals/dev-build/humans/monday-mail.md`), and the results of three rounds.

### Changed

- Improve mode starts from one bad run, not from all topics.
- The gate question is part of round 1. It is no longer a separate step.
- In a run without a human, the brief records each choice as "recommended, not confirmed", with the status "not approved".

## [1.0.0] - 2026-10-10

### Added

- First release of the dev-build plugin for Claude Code.
- The skill `build-skill`. It creates, improves, or reviews an agent skill in four steps: research, concept, test, and build. It has a gate that checks if a skill is the right form, and a test method with a results table.
- The skill `build-agent`. It creates, improves, or reviews an agent. It starts from a role spec and renders it for Claude Code, the Agent SDK, Managed Agents, or OpenClaw.
- `skillcheck.py`: a checker for a skill folder. It checks the name, the description, the length, the links, the references, the frontmatter fields, and the style.
- `agentcheck.py`: a checker for an agent file or an OpenClaw workspace.
- Rules with IDs (W, P, and A rules) so that a review can cite them.
- The shared language rules: English in ASD-STE100 Simplified Technical English, and Dutch in Begrijpelijk Nederlands (B1).
- An eval set for both skills, and the results of the test rounds against a plain agent.

[Unreleased]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.4.1...HEAD
[1.4.1]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.4.0...dev-build-v1.4.1
[1.4.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.3.4...dev-build-v1.4.0
[1.3.4]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.3.3...dev-build-v1.3.4
[1.3.3]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.3.2...dev-build-v1.3.3
[1.3.2]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.3.1...dev-build-v1.3.2
[1.3.1]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.3.0...dev-build-v1.3.1
[1.3.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.2.0...dev-build-v1.3.0
[1.2.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.1.1...dev-build-v1.2.0
[1.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/dev-build-v1.0.0...dev-build-v1.1.0
[1.0.0]: https://github.com/Charmedme/maikelsoft-skills/releases/tag/dev-build-v1.0.0
