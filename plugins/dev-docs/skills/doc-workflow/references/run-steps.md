# Run steps

This file gives the parts that `doc-workflow` needs to run its rows. These are the workflow call, the state file `run.md`, the resume rules, the reasons of the order, and the report.

## Contents

- The workflow call
- The calls of a run
- The site options at G-plan
- run.md
- Resume
- A second language
- Why this order
- The report

## The workflow call

Call `doc-manual` or `doc-site` with the `Skill` tool and this text. Fill in the parts in angle brackets. The skill then does only the steps of the call and stops.

```text
Workflow call from doc-workflow. Run file: docs/_meta/<set>/run.md.
Skill: <doc-manual or doc-site>. Rows: <first> to <last>. Steps: <the steps of the rows>.
Request: <the request of run.md>. Set: <manual or developer>. Mode: <the mode>.
Human: <can answer, or nobody: follow your rules for that case>.
Content folder: <content>. Start page source: docs/<set>/index.md. Site folder: <site folder>.
Findings to fix: <none, or one line for each finding: file, check ID, text>.
Stop after: <the last step, or the gate question>.
Return: the evidence of each step (checker lines and file paths), the open gate,
and each finding for the other skill. No final report and no Next line.
```

- Give the first request of the run in the words of the human, from `request` in `run.md`. A later request such as "continue" names no profile.
- The mode is `Plan` or `Rewrite` for `doc-manual`, from `mode` in `run.md`, and `Set up` for `doc-site`. Without it, `doc-manual` reads the pages of this run as existing pages, and selects Rewrite.
- `<content>` is `docs/<set>` until the site exists. From row 7 it is `<site folder>/src/content/docs`. In the static profile it stays `docs/<set>`.
- A skill that does not know the workflow call is older than this skill. Then stop, and tell the human to update the plugin.
- A test or a demo of an unreleased version runs the plugin from the checkout: `claude --plugin-dir <checkout>/plugins/dev-docs`. Then the `Skill` tool calls the skills of the checkout. Do not read a `SKILL.md` from the checkout instead of the call, because the run then has no workflow call. A sub-agent of a running session cannot start with `--plugin-dir`. Then read each `SKILL.md` from the checkout, and follow it as the call. Write "skills read from the checkout" in `run.md` (demo of run 1, S1).

## The calls of a run

A run without a return has 6 calls. Use one call for the rows that follow each other in one skill, up to the gate.

| Call | Skill | Rows | Steps in the call | Stop after |
|---|---|---|---|---|
| 1 | `doc-manual` | 2 to 4 | 1 to 5 | The G-plan question |
| 2 | `doc-site` | 5 and 6 | 1 to 5 | The first build. The G-install question is inside step 5 |
| 3 | `doc-manual` | 7 to 9 | 6 to 8 | The verify run |
| 4 | `doc-site` | 10 and 11 | `scaffold.py --meta-only`, the preview build, then 6 and 7, then the preview | The G-design question |
| 5 | `doc-manual` | 12 | 9, and the parts 1 to 6 of its report | The release run of `pagecheck` |
| 6 | `doc-site` | 13 | 3 for the Pins table, `npm run build`, then 6 with `--release`, and the parts of its report | The check of the release build |

- A gate question ends the turn. In the same session, the answer of the human goes to the skill that asked. The skill writes the answer and continues its step, so do not call it again for the answer.
- In a new session, call the skill for the step of the `waiting` gate. The skill asks its question again, because a yes counts only for the question that it asked last. For G-install, this is step 5 with a new dry run.
- Call 4 keeps the preview build after the G-design answer. The release build is call 6.
- Call 4 starts with `scaffold.py --meta-only`, which reads the tracks of `plan.md` again. The site then shows the step label of each track page.
- Call 4 gives these three lines to the reviewers of the visual review, in the brief of each reviewer:

```text
The header has no sign-up item, no promotion strip, and no product badge.
No fixed box (a banner, a consent box, a chat input) covers the text.
At 390 px, the first screen shows the H1, the lead, and the start of the text.
```

- Call 1 gives the table of "The site options at G-plan" in the workflow call. `doc-manual` shows it in the G-plan message, so that the owner answers each option with the plan.
- Call 4 returns the preview: the URL of `npm run preview`, or the path of `dist/` in the static profile. Call 5 gives it to the G-release question. Without a preview, give the commit.
- In the static profile, call 2 has the steps 1 to 4. Call 4 starts with `build_site.py --drafts`, and call 6 builds without `--drafts`.
- A return is a call for one row, with the findings in "Findings to fix".
- In a developer set with an OpenAPI file, call 1 checks the file, and call 2 gives it to the scaffold. No call changes the file.

## The site options at G-plan

Some patterns help one kind of set only. The owner switches each option at G-plan, in the same answer as the plan. Fill in the default of each row from the plan and the profile, and give the reason. Write each answer in `style.md` or `plan.md`, in the key of the row.

| Option | Key | Default | Reason |
|---|---|---|---|
| A sentence and a count for each child page on the overview of a section | None: `doc-site` reads the descriptions | On when the plan has 4 sections or more | The reader sees what is in a group before the click |
| A track: "Stap 2 van 3" above the title, and one numbered group in the sidebar | `track` in `plan.md` | On for 3 tutorials or more in a row in one section | The reader knows where they are in the lesson, and how many pages come next |
| Versions: a banner on an old build with a link to the newest, and "Sinds versie" labels | `live_versions`, `latest_url` | `1`: off | A reader of an old version knows that a newer one exists |
| Code tabs for each language of the SDKs | `sdk_languages` | The SDK languages for developer docs with SDK pages, else empty | A developer reads the sample in their own language |
| "Copy as Markdown" on each page, and a plain-text index of the site | `markdown_actions` | `yes` for developer docs, `no` for a manual | The AI tool of the reader gets the page as text |
| A "Was this page helpful" vote | `feedback_endpoint` | `none`: the report link stays | The site sends no request to another host. A vote needs an endpoint on the host of the site |

A small manual (12 pages or fewer) and a large section (25 pages or more) are no question: `doc-site` follows the plan. Write the answers in `approvals.md` with the G-plan row.

## run.md

The state file is `docs/_meta/<set>/run.md`. It is a meta file, so it passes doccheck. No checker of a skill reads it. Write it from this template, with the same headings and columns.

```markdown
# Run of the manual docs

This file gives the state of the docs run of doc-workflow. A new session continues at the first open row.

## Run

| key | value |
|---|---|
| set | manual |
| request | Maak een handleiding met een site voor Planbord. |
| mode | plan |
| languages | nl |
| site_folder | docs-site |
| site_profile | starlight |
| content | docs-site/src/content/docs |
| start_page | docs/manual/index.md |
| human | can answer |
| started | 2026-12-22 |

## Rows

| no | work | skill | state | date | evidence |
|---|---|---|---|---|---|
| 1 | Select the set | doc-workflow | done | 2026-12-22 | This file |
| 2 | Facts and one question round | doc-manual | done | 2026-12-22 | style.md: 17 decisions, 2 open decisions |
| 3 | Plan | doc-manual | done | 2026-12-22 | pagecheck: 0 errors, 0 warnings, run=plan |
| 4 | Gate G-plan | doc-manual | done | 2026-12-22 | approvals.md: G-plan, ja |
| 5 | Site questions and dry run | doc-site | done | 2026-12-22 | Dry run: 69 files, 9 packages |
| 6 | Gate G-install and install | doc-site | waiting | 2026-12-22 | The G-install question is asked |
| 7 | Images and pages | doc-manual | open | | |
| 8 | Page checks | doc-manual | open | | |
| 9 | Text reviewers | doc-manual | open | | |
| 10 | Site checks | doc-site | open | | |
| 11 | Visual review and gate G-design | doc-site | open | | |
| 12 | Gate G-release | doc-manual | open | | |
| 13 | Release build | doc-site | open | | |
| 14 | Report | doc-workflow | open | | |

## Returns

| date | found_in | finding | owner | back_to | state |
|---|---|---|---|---|---|
| 2026-12-22 | 10 | A7 taken/een-item-maken.md: a link to a page that does not exist | doc-manual | 8 | fixed |
```

- `state` is `open`, `done`, `waiting`, or `skipped`. An `open` row is work that the skills can do now. A `waiting` row needs the human first: a gate without a yes, or a stop of `SKILL.md`. After a yes, a gate row is `open` until its other done-when parts are true.
- `request` has the first request in the words of the human. `mode` is `plan`, or `rewrite` when pages of the set were there before row 1.
- `evidence` is the summary line of the checker, the row of `approvals.md`, or the reason of `skipped`. Row 11 also keeps the scores and the screenshot folder for the report. Do not write a sentence of your own about the quality.
- `site_profile` is `starlight` or `static`. Leave it empty until row 5 knows it.
- `human` is `can answer` or `nobody`.
- A return sets its `back_to` row and the row that found the finding to `open`. Each other row keeps its state, unless the table of `SKILL.md` names it.
- `state` of a Returns row is `open`, `fixed`, or `listed` (in the report, with the reason to keep it).

## Resume

A run stops at a gate, at the end of a session, or after an error. Continue in this order:

1. Read `run.md`. Write `human` again from the new request: a human who asks to continue can answer.
2. Check the last `done` row again with the file or the command of the table below. A file can change between two sessions.
3. Check each gate row that is `done`: `approvals.md` must have its row with a yes. Set the row to `waiting` when the row is missing or has the words `open`.
4. Find the first row that is not `done` or `skipped`, and call its skill with the workflow call. For a `waiting` gate, the skill asks its question again.
5. After a late yes, the later rows that are `done` keep their state. Changes at a late G-plan are a return to row 3.

A meta folder without `run.md` comes from a run of `doc-manual` or `doc-site` alone. Make `run.md`, and set a row to `done` only when the files show this:

| Row | The files show |
|---|---|
| 2 | `style.md` has a value for each key of its Decisions table that the set uses |
| 3 | `plan.md` exists, and the plan run of `pagecheck.py` shows 0 errors |
| 4 | `approvals.md` has a G-plan row with a yes |
| 5 | The Design table of `style.md` has `accent`, `font`, and `design` |
| 6 | `approvals.md` has a G-install row with a yes, and the site folder has `node_modules/`. In the static profile, the row is `skipped` |
| 7 | Each row of `plan.md` has its file in the content folder, and the start page has its source `docs/<set>/index.md` |
| 8 | The page run of `pagecheck.py` shows 0 errors |
| 9 | `verify.md` has a verdict for each selected reviewer, and `style_hash` is the hash of `style.md` |
| 11 | `approvals.md` has a G-design row with a yes, and `freeze_date` in `style.md` has a date |
| 12 | `approvals.md` has a G-release row with a yes, and each page has `status: ready` |

Rows 10 and 13 have no file to show their state. Run them again: they change no page.

Such a set can have its pages in `docs/<set>/`. For a new site, call 2 of `doc-site` gives the `git mv` commands of the pages. Run them after row 6, and write the new folder in `content`. The source of the start page stays where it is.

## A second language

A run with one language in `languages` skips this part. With more languages, each language of `languages` is complete before G-release: each source page has a translation that passed its review (DR-34). A smaller scope comes only from the owner at G-plan (`translate` in `plan.md`).

The source language goes first through rows 7 to 9. The translation starts only after row 9 passes for the source pages. Row 9 then has the procedure check and the parallel form of this run, not of an earlier run. Else the translation review finds the faults of the source, and the translator must translate the changed text again. Microsoft gives the same order: approve and freeze the terms, translate the UI strings, then translate the docs.

1. Do row 7 again for each other language. `doc-manual` writes a translated page for each source page in the scope, with `source_commit` and the labels of that language. Start with the start page, the tutorial, and the top tasks, then do the other pages.
2. Row 8 again: the page run shows no PC-TRANS-MISSING, PC-TRANS-LINK, PC-TRANS-STALE, or PC-TRANS-SOURCE.
3. Do row 9 again for each translated page: the translation review of `gates.md` and a jargon test in that language. Fix the findings. Then run the reviewers again on the changed pages with new agents, up to 3 runs in all. A fail after run 3 keeps row 12 `waiting`: G-release needs a passed review of each language. In run 3, the English review failed 3 runs. Each run found faults of the Dutch source and fixed headings, and the writer could not change them.
4. A reviewer of the translation can find a fault of structure, for example two actions in one step. When the source page has the same fault, it is a source finding: it does not fail the translation. Fix the source page first (row 8 for the source), then translate it again. The translation keeps the structure of its source (D14 of run 2).
5. Do row 10 once for all languages. A23 checks the pairs and `hreflang`. A36 checks the search index of each language. A37 checks that the menu and the breadcrumb have the titles of the translated pages.

In `run.md`, the row `languages` gives the source first. Add one note for each other language: `started`, `reviewed`, or `live`. A language that is `started` at row 12 keeps G-release `waiting`.

## Why this order

Use these reasons for a case that the rows do not name.

- G-plan comes before the site. The scaffold makes the navigation and the redirects from `plan.md`, so a plan that changes later costs a new site set-up.
- The site comes before the pages. The pages go into the content folder of the site, and `diagram.py` takes the colours of the site tokens.
- G-install comes before the pages for the same reason, and because the install is a cost that the human approves.
- The text checks and the reviewers come before the site checks. The site check then reads stable text, so most of its findings are site findings.
- G-design comes before G-release. The human approves the content on the preview with the final design. The freeze also writes `tokens_hash`, which the release run of `pagecheck.py` compares.
- The release build comes last. It refuses a draft page, and a page is `ready` only after G-release.

## The report

Row 14 gives one report, in the language of the request. Use these parts, in this order:

1. The Rows table of `run.md`, with the state of each row.
2. The gates: G-plan, G-install, G-design, and G-release, each with the words of the human or `open`.
3. The content: the parts 1 to 6 of the report of `doc-manual` (call 5). They start with the files and their checker lines, and end with the product findings.
4. The site: the parts of the report of `doc-site` (call 6). They include the Pins table, the scores, and the commands to build, to preview, and to deploy.
5. The Returns table of `run.md`. Give each row with the state `listed` its reason.
6. The open points, and each contract problem with both check IDs.
7. One `Next:` line. For a finished run: `Next: review the changes, commit them, and deploy the site with the commands of part 4.` For a run that waits: `Next: answer <gate>, then ask to continue the docs run.`

A run that stops before call 5 or call 6 has no report parts of that skill yet. Then give the evidence of the rows that are `done`, and say which parts are missing. Row 14 stays `open` until rows 1 to 13 are `done` or `skipped`. Do not deploy: the deploy is a step for a person.
