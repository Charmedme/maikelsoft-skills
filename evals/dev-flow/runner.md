# Run prompt

`run.py` replaces the values in angle brackets and gives this prompt to a new headless session for each run. A simulated human answers each message from the answer sheet in `humans/`. The agent never sees the sheet. `run.py` writes the conversation to `<run>/transcript.md`.

Rounds 1 and 2 used the variants `skill` and `baseline` below, with an agent that played the human.

## Common part

You work in the git repository `<repo>`. The human wants this:

> <request>

The human is not always in this conversation. When you need an answer, a decision, or an approval from the human, end your turn with your message to the human. The next message that you get is the reply of the human. Never invent a reply of the human.

Sub-agents are not available here. Do all work yourself. Do not push to a remote. Read only files in the repository and in the skill folders of this prompt.

When the human gives the final "done", end your turn with the line `RUN COMPLETE`.

## Variant: plugin

Use the skill `dev-flow:build`.

## Variant: skill

Rounds 1 and 2 only.


Use the skill `plan-and-build`. Its folder is `<skill>`. This folder is `${CLAUDE_SKILL_DIR}` in the skill text. Read `<skill>/SKILL.md` and follow it.

## Variant: baseline

`run.py` adds no text: the agent works without a skill. Rounds 1 and 2 used this text:

The human works with the skills of Matt Pocock. The human calls them one by one, in this order: grill-me, to-spec, to-tickets, prototype, implement. When the human calls a skill (for example "/to-spec"), read its SKILL.md and follow it. The skills are in `<matt>`:

- grill-me: `productivity/grill-me/SKILL.md` (it calls `productivity/grilling/SKILL.md`)
- to-spec: `engineering/to-spec/SKILL.md`
- to-tickets: `engineering/to-tickets/SKILL.md`
- to-questionnaire: `productivity/to-questionnaire/SKILL.md`
- prototype: `engineering/prototype/SKILL.md`
- implement: `engineering/implement/SKILL.md`, with `engineering/tdd/SKILL.md` and `engineering/code-review/SKILL.md`

The human set up the tracker. The tracker is local Markdown files. Put the spec at `.scratch/<feature-slug>/spec.md` and the tickets under `.scratch/<feature-slug>/issues/`. The triage label is `ready-for-agent`.

The human starts with: "/grill-me <request>"
