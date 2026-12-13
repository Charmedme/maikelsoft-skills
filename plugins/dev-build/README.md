# dev-build

dev-build is a Claude Code plugin for people who write agent skills and agents. It has four skills. `build-skill` makes a skill. `build-agent` makes an agent. `plugin-audit` finds what can be better in a plugin. `release-plugin` releases one or more plugins of a marketplace.

Each skill starts with a grill: an interview in rounds about your need, your workflow today, and what goes wrong. The decisions go into a brief. You approve the brief before the skill builds anything. Then the skill tests and builds.

English output follows ASD-STE100 Simplified Technical English. Dutch output follows Begrijpelijk Nederlands (taalniveau B1).

## Install

You need Claude Code and Python 3.12 or later.

```sh
claude plugin marketplace add Charmedme/maikelsoft-skills
claude plugin install dev-build@maikelsoft-skills
```

## Quick start

1. Open Claude Code.
2. Ask for a skill or an agent in your own words:

   ```
   Make a skill that checks supplier invoices for missing fields.
   ```

   ```
   Make a subagent that reviews pull requests for security problems.
   ```

3. The skill asks its questions in rounds. Each question has a recommended answer, so you can answer "ok". Round 1 asks if a skill or an agent is the right form. It also asks which steps you do today, and what goes wrong today.
4. Answer until no question is open. Then approve the summary of the brief (gate G1). The skill builds the files and runs its checkers.

## Commands

Claude Code starts a skill by itself when your request matches its trigger. You can also start a skill with its command. Text after the command goes to the skill, for example `/dev-build:build-skill Improve the doc-readme skill`.

| Command | What it does | Starts by itself when you ask for |
|---------|--------------|-----------------------------------|
| `/dev-build:build-skill` | Makes, improves, reviews, tests, or publishes a skill. It grills you first. | A new or better skill, or why a skill does not start or works badly |
| `/dev-build:build-agent` | Makes, improves, or reviews an agent: a subagent, an Agent SDK agent, a Managed Agent, or an OpenClaw agent. | An agent with its own role, tools, or model |
| `/dev-build:plugin-audit` | Audits a plugin against its checkers, its eval results, and current practice. Writes one report with a ranked gap list. Changes no other file. | What can be better in a plugin, a gap analysis, or a check before the next release |
| `/dev-build:release-plugin` | Releases one or more plugins in one pull request: versions, changelog, README table, local CI run, and the tags after the merge. Does not merge. | A plugin release, a version bump, the release pull request, or the release tags |

## Skills

| Skill | Use it for |
|-------|------------|
| `build-skill` | A new skill, a change to a skill, or a review of a skill. Includes a gate (is a skill the right form?), a test method, and the steps to publish in a plugin. |
| `build-agent` | A new agent, a change to an agent, or a review of an agent. Starts from a role spec that does not depend on the runtime. Renders it for Claude Code, the Agent SDK, Managed Agents, or OpenClaw. |
| `plugin-audit` | An audit of a whole plugin. It writes `docs/audits/<plugin>-<date>.md` with one gap table for each skill. Each gap has a priority and a source. You select the items, then `build-skill` makes the changes. |
| `release-plugin` | A release of one or more plugins. It proposes each version from the `[Unreleased]` entries and asks you to confirm it. It runs the CI steps locally before the push and opens one pull request. After the merge, it makes the tags when you say so. |

`build-skill` and `build-agent` have three modes: Create, Improve, and Review. Review changes nothing. Each finding cites a rule ID.

## Checkers

| Script | What it checks |
|--------|----------------|
| `skillcheck.py` | A skill folder: the name, the description, the length, the links, the references, the frontmatter fields, and the style. |
| `agentcheck.py` | An agent file or folder: the frontmatter fields and values, the tools, the model, the prompt, and the OpenClaw workspace limits. |
| `doccheck.py` | The instruction text, against ASD-STE100 or Begrijpelijk Nederlands. |
| `auditfacts.py` | The facts of a plugin audit: the checkers, `claude plugin validate`, the token cost, and the eval results. It also writes the report skeleton and checks the finished report. |
| `release.py` | The release files of a plugin: the status, the new version, the version check for CI, the pull request, and the tags. |
| `cirun.py` | Runs the `run:` steps of the pull request workflows on your computer. |

Run them on your own files:

```sh
python3 plugins/dev-build/skills/build-skill/scripts/skillcheck.py <skill folder>
python3 plugins/dev-build/skills/build-agent/scripts/agentcheck.py <file or folder> --runtime claude-code
```

## Test results

Method and results are in `evals/dev-build/`. In short:

- The skills make the agent stop and ask before it builds (3 of 3 runs, against 0 of 3 for a plain agent).
- The review mode cites rule IDs (3 of 3 runs, against 0 of 3).
- For `improve`, a plain agent did as well on the checks. The value is the checker and the rules.
- `plugin-audit` saves a checked report with a source for each gap, and it uses the eval results. A plain agent finds most gaps too, but saves no report and misses the eval results (`results-2026-12-13.md`).
- `release-plugin` asks for the versions before it writes them and pushes the branch. It says what to do when the script could not open the pull request. A plain agent did these less often.
- Nobody ran an agent that the skills built on real work. The Managed Agents and OpenClaw parts have static checks only.

## Limits

- Agent files work in Claude Code. They do not work in the claude.ai chat.
- The OpenClaw reference does not cover the `tools`, `sandbox`, and `bindings` keys. Read the OpenClaw docs before you write them.
- Managed Agents is in beta. Check the docs for changes.
