# Audit checks and report rows

Read this file before you write the gap rows (step 4) and before the research (step 6).

## Contents

- Checks for each skill
- Priority
- Row form
- Sources for the research

## Checks for each skill

Apply these checks to each skill. Each "no" is a gap. They come from the skill authoring guidance of Anthropic and from the four-step method of the repository.

- The description says what the skill does and when to use it, in the third person, with a "Use when" trigger.
- `SKILL.md` has steps with a "done when" line, and it is short. Detail is in `references/`.
- References are one level deep. Each link says when to read the file.
- No text depends on a date or a version that will change.
- A script handles its own errors. Each constant has a comment.
- The skill has an eval with a baseline, 3 runs for each variant, and at least 3 cases.
- The eval ran on the current model.
- The skill tells the output language rules: ASD-STE100 for English, B1 for Dutch.
- The always-on token cost is in proportion to the use. A long description costs tokens in each session.

Each checker error and each item below full marks in an eval source is a gap too. Give the checker line or the eval result as its source.

## Priority

| Priority (Dutch) | Use when |
|------------------|----------|
| High (Hoog) | The skill gives wrong or incomplete output today, and a source shows it. The source is a failed assertion, a checker error, or a standard that you opened. |
| Medium (Middel) | A clear improvement with a small change. |
| Low (Laag) | Useful, but only when there is time. |
| Question for you (Vraag voor jou) | The human must decide, or the finding has no source yet. |

In each priority, put the item with the most effect for the least work first.

## Row form

Each row has 5 cells: ID, gap, change, priority, source. The ID has a letter for the section and a number (A1 for "For all skills", then one letter for each skill, for example W1 and S1). The human answers with the IDs.

```markdown
| # | Gap | Change | Priority | Source |
|---|-----|--------|----------|--------|
| W1 | The description has no "Use when" trigger. | Add one "Use when" sentence with the words of real requests. | High | skillcheck `SK-TRIG`, `skills/note-write/SKILL.md:1` |
| W2 | The assertion "title at the top" passes 1 of 3 runs. | Move the title rule to the first step, with the reason. | High | `evals/notes/results-2026-09-01.md` |
| W3 | Current practice puts the decisions first. | No change: the skill does this. | Low | source not checked |
```

Write a cell without a line break and without a pipe character. Put a file path, a rule ID, and a command in backticks.

## Sources for the research

Use two sources for each skill:

1. **A standard or an official guide** for the subject of the skill. Examples: Keep a Changelog for changelogs, WCAG for accessibility, the Claude Code docs for plugins.
2. **A practice source.** For example a style guide of a large organization, a known template project, or a similar tool.

Prefer the primary source. Give the link that you opened in the Source cell. Do not cite from memory: a source that you could not open is "source not checked".
