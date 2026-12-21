# Build report: package P3

Package P3 of phase 1 ([concept](../concept.md), section 9.1): the new skill `doc-manual`. Builder: one session, no commit. Date: 2026-12-21.

## Files changed

| File | Change |
|---|---|
| `plugins/dev-docs/skills/doc-manual/SKILL.md` | New. 125 lines, 11,897 bytes. Profiles, modes, Inputs, and steps 1 to 10. Checkpoints (G-plan, G-release) and the pagecheck commands. An Audit table with the 15 lessons, and Gotchas |
| `plugins/dev-docs/skills/doc-manual/references/set-workflow.md` | New. 148 lines. Folders, meta files, the call contract, the detail of each step, Review mode, the unattended run, changes after a gate |
| `plugins/dev-docs/skills/doc-manual/references/manual-pages.md` | New. 125 lines. Section order, writers, the start, process, and about pages, subtopics, decision tables, UI labels |
| `plugins/dev-docs/skills/doc-manual/references/developer-pages.md` | New. 129 lines. The section order, the writers, the landing page, quickstart, authentication, guides, API reference from OpenAPI, errors and limits, webhooks, SDKs, changelog and migration, support |
| `plugins/dev-docs/skills/doc-manual/references/image-rules.md` | New. 113 lines. Kinds of image, the Playwright screenshot commands, diagram rules, board diagrams, an SVG template, review rounds |
| `plugins/dev-docs/skills/doc-manual/references/task-test.md` | New. 55 lines. The question set, the proxy run, the plan for real readers |
| `plugins/dev-docs/README.md` | One row in "Commands" and one row in "Usage" |
| `plugins/dev-docs/shared/page-types.md` | A "Contents" section (the P0 item) |
| `plugins/dev-docs/shared/style-template.md` | A "Contents" section. Not in the brief: see decision 8 |
| Copies made by the sync | `references/` and `scripts/` of `doc-manual`: `language.md`, `doc-rules.md`, `page-types.md`, `gates.md`, `style-template.md`, `doccheck.py`, `convert.py`, `pagecheck.py`, `pagecheck_rules.py` |

No P1 file changed. No other skill changed.

## Decisions

1. **The concept is the brief.** The owner approved the concept, so I did not write a `brief.md` and did not grill. The concept lists no `brief.md` in P3.
2. **The profile names differ from the script.** The skill profile `manual` maps to `pagecheck.py --profile end-user`. The table "Profiles" and a Gotcha say so.
3. **The Audit runs before G-release.** The Audit table maps each lesson to its rule and check. A failed row blocks G-release, so the skill shows the Audit with the G-release question. In an unattended run and in Review mode, the Audit goes into the report. A fresh reviewer found my first version after G-release.
4. **The gate rules stay with the gates.** A yes counts only for the last question and its scope. "Nobody can answer" means: the task says so, or a schedule or a headless run started the skill. A quiet human in the conversation can still answer.
5. **The source verifier also runs on unmarked facts.** PC-FACT finds only marked facts. So the verifier also runs when a page names a product of `names` in `style.md`. Then it lists each sentence about another product without a marker (lesson 13).
6. **New meta file `task-test.md`.** The concept gives no place for the question set. It goes into `docs/_meta/<set>/task-test.md`. `pagecheck.py` does not read it.
7. **`doc-manual` writes the Support page of developer docs.** Concept 2.3 says "the landing page only", but section 4.3 gives the type `about` (also the Support page) to `doc-manual`. I followed 4.3.
8. **`style-template.md` got a "Contents" section.** Without it, `skillcheck.py` gives SK-TOC in `doc-manual` (235 lines). It is the same fix as the P0 item of `page-types.md`, and it changes no table.
9. **`mdxstrip.py` is not in `allowed-tools`.** Concept 2.1 lists it, but it comes in phase 2 (P5) and does not exist. A name in `SKILL.md` makes `skillcheck.py` fail (SK-SCRIPT). Add it in P5 or P7.
10. **Phase 3 scripts are conditions, not dates.** "When this skill has `scripts/oascheck.py`, run it" (W13).
11. **I checked the screenshot command live.** `npx playwright screenshot --help` of Playwright 1.62.1 on 2026-12-21 gave the options `--viewport-size`, `--lang`, `--color-scheme`, `--load-storage`, and `--wait-for-selector`. The page playwright.dev/docs/test-cli does not list the command. A crop to one element needs `locator.screenshot()` in a script (the fallback).
12. **The SVG template has its own colour block.** An SVG in an `img` element cannot read the CSS variables of the page. The template sets the variables in the SVG, with a dark block for `prefers-color-scheme`. `doc-site` maps them to the tokens.

Two fresh reviewers read the result (concept coverage, and the W and P rules with the shared files). Both gave verdict fail. I fixed each blocking finding. These were the Audit order, two done-when tests (step 6 and Review mode), and the name of the quickstart template. I also fixed 8 minor findings. The open ones are in "Open points".

## Command output

```text
$ python3 scripts/sync_shared.py --check
89 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 817 tests in 132.048s
OK (skipped=1)
$ python3 shared/doccheck.py --level standard <each changed file>
doc-manual/SKILL.md: 0 errors, 0 warnings
references/set-workflow.md: 0 errors, 0 warnings
references/manual-pages.md: 0 errors, 0 warnings
references/developer-pages.md: 0 errors, 0 warnings
references/image-rules.md: 0 errors, 0 warnings
references/task-test.md: 0 errors, 0 warnings
plugins/dev-docs/README.md: 0 errors, 0 warnings
shared/page-types.md: 0 errors, 0 warnings
shared/style-template.md: 0 errors, 0 warnings
$ python3 plugins/dev-build/skills/build-skill/scripts/skillcheck.py plugins/dev-docs/skills/doc-manual
SKILL.md:1: warning SK-PORT 'argument-hint' is a Claude Code field.
0 errors, 1 warnings
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed
$ claude plugin validate .
Validation passed
```

The SK-PORT warning stays: `update-docs` has the same field, and the skill runs in Claude Code. The full test run was before the last text fixes. After them, `test_skill_size` and `test_readme_commands` ran again: OK. The 2 MockupTests did not fail.

## Open points

- **Not tested.** No eval ran. P4 has the cases 23 to 27 and the trigger queries. Do not say that the skill works before those runs.
- **Duplicate rules (P3).** A reviewer found rules in two places. Examples are the gate rules (`SKILL.md` and `gates.md`) and "do not change the contract" (also DR-56). I kept the short forms in `SKILL.md` because the gate is the highest risk. Cut them after the evals if no run needs them.
- **Hash command.** Step 8 computes `style_hash` with `python3 -c`. It is not in `allowed-tools`, so the person approves it.
- **Concept text.** Section 2.3 says "the landing page only" (decision 7). Section 2.1 lists `mdxstrip.py` in phase 1 (decision 9).
- **Release.** The version, the CHANGELOG entry, the root README, and the edit-log row of phase 1 wait for the end of the phase.
