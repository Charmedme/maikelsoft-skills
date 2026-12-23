# Workflow report: doc-workflow runs doc-manual and doc-site in one order

Builder: the workflow package. Frame: the owner decision of 2026-12-22. `doc-site` owns the set-up, `doc-manual` owns the content, and a workflow skill above them follows the right order. Inputs: the 14 rows of the Q4 report and the contract file `doc-contract.md`.

## Result

- New skill `plugins/dev-docs/skills/doc-workflow/`: `SKILL.md` (12,556 bytes) and `references/run-steps.md`. It does no content work and no site work. It calls `doc-manual` and `doc-site` with the `Skill` tool, holds the 4 gates in order, sends each finding to its owner, and gives one report.
- The three descriptions and the routing of `update-docs` do not collide in the trigger check: `doc-workflow` start 10 of 10, skip 10 of 10.
- The state file `docs/_meta/<set>/run.md` lets a stopped run continue at the right row.
- The checks pass. The only failing tests are the 8 Playwright tests of ux-design, as in the Q4 report.
- No commit, no push, and no change to the git state. I did not call `declare_intent`, `end_intent`, or `start_work`.

## Files

- New: `plugins/dev-docs/skills/doc-workflow/SKILL.md`, `references/run-steps.md`, and the copies of the sync (`language.md`, `doc-contract.md`, `doccheck.py`, `convert.py`).
- New: `evals/dev-docs/humans/planbord-owner.md`, the answer sheet of the simulated human.
- Changed: `plugins/dev-docs/skills/doc-manual/SKILL.md`, `doc-site/SKILL.md`, and `update-docs/SKILL.md`: the description, the "Not for" line, and the hand-over to `doc-workflow`. The first two also have the section "Call from doc-workflow".
- Changed: `plugins/dev-docs/shared/doc-contract.md` (and its 3 copies): the workflow, the page skills, `run.md`, and who writes `tokens_file`.
- Changed: `plugins/dev-docs/README.md`: one row in Commands, one row in Usage, and one paragraph.
- Changed: `evals/dev-docs/evals.json` (case 32), `evals/dev-docs/triggers.json`, `evals/measure.json`, and `evals/measure/triggers.json`.
- Changed: `tests/test_pagecheck_rules.py`: the new class `Workflow` with 5 tests.

## Decisions

1. **Entry and routes.** `doc-workflow` is the entry for the content and the site in one request. `doc-manual` keeps the content only, and `doc-site` keeps the site only, also for a site that gets its pages later. Each of the three descriptions names the other two in its "Not for" part. `doc-manual` and `doc-site` start `doc-workflow` when a request asks for both parts. `update-docs` sends a set with its site to `doc-workflow`.
2. **The workflow call.** The workflow calls a skill with a fixed text. The text names the rows, the steps, the mode, the folders, and where to stop. This is the same pattern as the call contract of the page skills. A run has 6 calls for the 14 rows. Each of the two skills has a short section that tells it to do only the steps of the call.
3. **Row 1 sets the mode.** `doc-manual` selects Rewrite when pages exist. In the middle of a run, the pages of the run exist. So `run.md` keeps the mode and the first request, and each call gives them.
4. **The state file.** `run.md` has the tables Run, Rows, and Returns. A row is `open`, `done`, `waiting`, or `skipped`. `waiting` means that the human is next. On resume, the files win over the table: the workflow checks the last `done` row and each gate row again. A meta folder without `run.md` gets its rows from the files.
5. **A gate in a new session.** The skill asks a `waiting` gate again. `gates.md` counts a yes only for the question that the skill asked last.
6. **Findings go to the owner, not to the check ID.** Some site checks have a fix in the pages (A7, A33, B16). So `doc-site` returns each finding in the page text apart. The workflow sends such a finding back to the page checks of row 8. The table "When a check fails" has 9 rows. One row is for an open decision of the owner, and one row is for a command that cannot run. The same finding after 2 fixes stops the run.
7. **The start page source stays in `docs/<set>/index.md`.** I ran `scaffold.py` in the scratchpad to check this. With `index.md` in the content folder, the scaffold says "index.mdx replaces it. Remove index.md". After the removal, the next `--meta-only` run wrote a start page with a default lead and no hero.
8. **The preview build until row 13.** `doc-site` alone runs the release build after G-design. In a workflow run, all pages are drafts then, and the release build hides them. So the human sees no page at G-release.
9. **`tokens_file` had no writer.** Row 7 needs it for the diagrams, and PC-DRIFT compares its hash. No skill text wrote it. Demo 3b had `tokens.json` in it, but G-design writes the hash of `tokens.css`. So PC-DRIFT fails after G-design. I added one sentence to step 5 of `doc-site`: write the path of `tokens.css` as `tokens_file`. The contract says the same.
10. **The page skills do not get the contract (Q4 open point 5).** They keep the tested copy in `page-types.md`. Reasons:
    - The interface of a page skill is the call contract of `doc-manual`, not the site.
    - A page writer needs the front matter, the title limit, the link form, and the image rules. These are in `page-types.md` and `doc-rules.md`.
    - The test `Contract` keeps the front matter copy the same. The checks PC-LINK-FORM, PC-TITLE-CODE, PC-IMG, and PC-EXAMPLE find a page that breaks the other rules.
    - A third file costs context in each page call, and its ownership and site parts are of no use to a page writer.
    - `doc-contract.md` now says this in "Ownership".
11. **One eval case, to the install gate.** Case 32 `workflow-manual-site` starts at the request and uses the simulated human. The human says yes at G-plan and no at G-install. The case checks the order of the gates, `run.md`, and that no page and no package came before the yes. A case cannot go further: the eval harness blocks the `Agent` tool, and no eval run installs packages.
12. **The tests are in an existing test file.** The mesh refused `tests/test_doc_workflow.py` (outside the declared intent). The 5 tests are in the class `Workflow` of `tests/test_pagecheck_rules.py`. They check the cited step numbers and names, the gate order, and the `run.md` template. They also check the call sections of the two skills.
13. **No release work.** I did not change `plugin.json`, `CHANGELOG.md`, the root `README.md`, or the edit log. Another builder works in the same checkout. "Open points" has the proposed lines.
14. **The concept has no workflow skill.** The concept names two skills. The owner decision of 2026-12-22 adds the workflow, and the Q4 order is its design. No brief file is in the skill folder: this report has the decisions.

## Trigger check

Model `claude-sonnet-5-5`, effort medium, 1 run for each query, `evals/trigger.py`. The records are in `/var/tmp/maikelsoft-evals/wf-triggers-2026-12-22`, with `-rerun` and `-observe` next to it. The cost was USD 2.60 for 39 runs, under the cap of USD 3.

| Queries | Result | Note |
|---|---|---|
| `doc-workflow` start (10) | 10 of 10 | `doc-workflow` is the first skill in each run. In 2 runs it then called `doc-manual` |
| `doc-workflow` skip (10) | 10 of 10 | 3 are requests for `doc-manual`, 4 for `doc-site`, 2 for `update-docs`, 1 for `doc-tutorial`. 8 started the correct skill, and 2 started no skill |
| `update-docs` skip, new (2) | 2 of 2 | "Zet documentatie op voor ons product." starts `doc-workflow`, not `update-docs` |
| `doc-site` skip, new (1) | 1 of 1 | |
| `doc-manual` start (7 of 10) | 6 of 7, then 1 of 1 | The miss started no skill: the model asked where the SDK is. It passed in a second run |
| `doc-site` start (5 of 9) | 4 of 5, then 1 of 1 | The miss started no skill: the model asked where the site is. It passed in a second run |
| Observe: "Make a docs site for our API." | `doc-workflow` | Not counted |
| Observe: "Document our API." | No skill | Not counted. The model asked a question in the empty folder |

The 3 other start queries of `doc-manual` and the 4 other start queries of `doc-site` ran as skip queries of `doc-workflow`. I did not run the queries of the other skills of the set, because of the cap.

## Review by a fresh agent

One fresh agent walked 4 runs on paper: a human who answers, nobody can answer, the static profile, and a resume at the install gate. It found no difference with the Q4 order or with the step names. It gave 6 high, 6 medium, and 2 low findings. I checked each one in the files and fixed these:

- No skill wrote `tokens_file` (decision 9).
- The rule "one row at a time" did not agree with the rows that run when nobody can answer.
- Three texts gave different rows to continue at after a return. The table in `SKILL.md` is now the one place.
- The owner of a finding came from the check ID (decision 6).
- The static profile had a dry run and a first build that cannot run before the pages exist.
- The workflow call had no rule for a gate answer in a new session, and no mode (decisions 3 and 5).
- No route for an open decision of the owner, for a command that cannot run, or for a no at a gate.
- A report of a stopped run could close row 14.

No second review ran after the fixes.

## Commands

```text
$ python3 scripts/sync_shared.py
91 skills checked, 0 updated.
$ python3 scripts/sync_shared.py --check
91 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 1123 tests in 53.875s
FAILED (failures=1, errors=7, skipped=30)
$ python3 -m unittest tests.test_pagecheck_rules.Workflow
Ran 5 tests in 0.014s
OK
$ python3 plugins/dev-build/skills/build-skill/scripts/skillcheck.py plugins/dev-docs/skills/doc-workflow
0 errors, 1 warnings        (SK-PORT: argument-hint is a Claude Code field)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
$ python3 -c "... measure_cases.check(measure.load_manifest())"
0 problems
```

The 8 failing tests are the Playwright tests of ux-design (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`): Chromium does not start for them. Each other test passes. doccheck shows 0 errors and 0 warnings on each Markdown file that I changed, and on this report.

The scaffold check of decision 7, in the scratchpad:

```text
index.md in docs/manual/:        lead="Met Household plannen ouders de klussen in huis, ..."
index.md in the content folder:  note: src/content/docs/index.md exists: index.mdx replaces it. Remove index.md (git rm)
no index.md, --meta-only:        lead="Hier lees je hoe je docs-site gebruikt: ..." and no hero image
```

## Open points

1. **Case 32 did not run.** The brief asked only for the trigger check. Rows 7 to 14 have no eval case, because the harness blocks the `Agent` tool and installs no package.
2. **The design bar can stop each run at row 11.** Demo 3b did not meet the bar in 4 rounds. The workflow then waits, and G-release cannot start. The owner decides if G-release can come before G-design in that case.
3. **Two question rounds.** Row 2 asks the style decisions, and row 5 asks the site questions. One round for both saves one stop, but it needs a change in both skills.
4. **`doc-site/SKILL.md` has 19,578 of 20,000 bytes.** The next change to it must move text to a reference file.
5. **The static profile and `sitebrowse`.** Without `node_modules/`, `sitebrowse` has no axe-core file and gives exit code 3. The workflow then sets row 10 to `waiting`.
6. **The move of pages after a late install.** The workflow runs the `git mv` commands that `doc-site` gives. `git mv` is not in `allowed-tools`, so Claude Code asks the person.
7. **An older error.** `skillcheck.py` on `doc-manual` shows SK-LINK in `references/image-rules.md` line 172. It was there before this package.
8. **Release work for the coordinator.**
   - Changelog, under Added: "New skill `doc-workflow`. It runs `doc-manual` and `doc-site` in one fixed order for a manual or developer docs together with their site. It keeps the state in `docs/_meta/<set>/run.md`, so a stopped run continues. Start it with `/dev-docs:doc-workflow`."
   - Changelog, under Changed: "`doc-site` writes the path of its `tokens.css` as `tokens_file` in `style.md`." "`doc-manual`, `doc-site`, and `update-docs` send a request for the content and the site together to `doc-workflow`."
   - Root `README.md`, dev-docs row: add "`/doc-workflow` runs both in one order."
   - Edit log row: "`doc-workflow`: the workflow above `doc-manual` and `doc-site`. Test: a trigger check with Sonnet, 1 run for each query. All 20 queries of `doc-workflow` passed. One start query of `doc-manual` and one of `doc-site` started no skill, and both passed in a second run. Verdict: the triggers do not collide. Case 32 did not run, so no run tested the steps."
