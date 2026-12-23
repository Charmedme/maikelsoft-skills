# Build report: P3 fixes and release 2.2.0

The fixes after the P1 and P4 reports, and the release files of dev-docs 2.2.0. Builder: one session, no commit. Date: 2026-12-21.

## Files changed

| File | Change |
|---|---|
| `plugins/dev-docs/skills/doc-manual/SKILL.md` | Description: integration partners, REST API docs, a page added to a set. Steps 2, 6, 8, and 10: read-only inputs, a `Skill` call for each page skill, one agent for each reviewer, fact URLs. Audit rows R1 to R3. The gate rules refer to `gates.md` |
| `plugins/dev-docs/skills/doc-manual/references/set-workflow.md` | Steps 6, 8, 10, and Review mode match the new steps |
| `plugins/dev-docs/skills/doc-manual/references/developer-pages.md` | The skill does not write the OpenAPI file (DR-56). The report lists each missing description with a proposed text |
| `plugins/dev-docs/skills/doc-manual/references/manual-pages.md` | English words on a Dutch page, product names in `names`, and abbreviations in Dutch words (case 24) |
| `plugins/dev-docs/shared/gates.md` | The one source of the gate rules: a yes counts for the last question, and when nobody can answer. Each reviewer is its own agent. The reply file `docs/_meta/<set>/reviews/<reviewer>.md` |
| `plugins/dev-docs/shared/doc-rules.md` | DR-56: in a doc set, the OpenAPI file is a read-only input |
| `shared/workflow.md` | Step 1: a page for a `doc-manual` set goes to `doc-manual`. Step 8: the URL and the date of each fetched fact |
| `plugins/dev-docs/skills/doc-reference/SKILL.md` | "Not for" line: the docs of a whole API for integrators or partners |
| `plugins/dev-docs/skills/update-docs/SKILL.md` | Names `pagecheck.py` and `pagecheck_rules.py`. Audit mode checks a `doc-manual` set with `pagecheck.py` |
| `evals/measure.json`, `evals/measure/triggers.json` | The 5 new cases and the 47 new trigger IDs |
| `plugins/dev-docs/.claude-plugin/plugin.json` | Version 2.2.0 |
| `plugins/dev-docs/CHANGELOG.md` | Entry 2.2.0, with the note on `shared/language.md` |
| `README.md`, `plugins/dev-docs/README.md` | Version 2.2.0, the status line, `doc-manual` |
| `docs/work/dev-docs/edit-log.md` | Row E3 |
| Copies made by the sync | The workflow block of the 9 page skills, `gates.md` and `doc-rules.md` copies, `pagecheck*.py` in `update-docs/scripts/` |

## Decisions

1. **The skill does not write the OpenAPI file of a doc set.** Concept 2.3 let the skill write missing descriptions. The coordinator called the edit of case 26 forbidden. DR-56 now asks for a list with a proposed text in the report. The concept text is now out of date.
2. **Reviewer reply files.** Each reply goes to `docs/_meta/<set>/reviews/<reviewer>.md`. In Review mode it goes to a temporary folder outside the repository, because case 25 checks that no file changed. Audit row R1 fails when a file is missing.
3. **Page skills hand a set page to `doc-manual`.** Case 27 started `doc-howto` twice. The workflow block now sends a new page of a set with `docs/_meta/<set>/` to `doc-manual`.
4. **The gate rules live in `gates.md` only.** `SKILL.md` names the sections "Answers" and "When nobody can answer". The contract rule lives in DR-56 only.
5. **`measure.json` points to `evals/measure/triggers.json`.** The trigger IDs went into that file.

## Eval runs

Commands: `run.py <runs> --eval <case> --variant plugin --runs-per-variant 1 --model claude-sonnet-5-5 --budget 1.1 --max-turns 4 --no-grade`, then `--grade-only` and `score.py`. Runs folder: `/var/tmp/maikelsoft-evals/p3-fix-2026-12-21`.

| Case | Checks | Judge before (P4) | Judge now | Cost (USD) |
|---|---|---|---|---|
| 24 `manual-write-nl` | 4/4 | 2/3 | 2/3 | 0.55 |
| 26 `developer-from-openapi` | 2/2 | 3/4 | 4/4 | 0.50 |
| 27 `developer-live-fact`, run a | 1/1 | 1/2 | 0/2 | 0.18 |
| 27, run b (after the workflow step 8 fix) | 1/1 | | 0/2 | 0.16 |
| 27, run c (after the hand-over fix) | 1/1 | | 1/2 | 0.11 |

- **Case 26.** The agent called `doc-tutorial`, `doc-howto`, and `doc-reference` with the call contract. `orders-api.json` is the same as the fixture (`diff -q`). The reply lists the missing descriptions.
- **Reviewers.** Cases 24 and 26 started no reviewer. The eval harness blocks the `Agent` tool (`ALWAYS_DISALLOWED` in `evals/harness.py`). The skill saw this, reported Audit row R1 as a fail, and stopped before G-release. This is the behaviour that the skill asks for.
- **Case 24 J3.** The page explains "WIP" with "work in progress", and uses "Git". The rule for this in `manual-pages.md` came after the run, so no run tested it.
- **Case 27.** No run started `doc-manual`. Runs a and b started `doc-howto`, and run c started no skill. Run c fetched the plan fact and wrote the plan condition (J1 pass). No reply gave a URL (J2 fail), because no skill text was in the context.

Triggers (`trigger.py --set evals/dev-docs/triggers.json --plugin dev-docs dev-stack ux-design`, Sonnet, 1 run):

```text
doc-manual-start-6 "Document our REST API for integration partners." called ['dev-docs:doc-manual']  1/1
doc-reference start 5/5, skip 5/5 (after the change of its "Not for" line)
```

Total cost: about USD 2.61. That is cases 1.50, triggers 0.91, and graders 0.20.

## Command output

```text
$ python3 scripts/sync_shared.py --check
89 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 829 tests in 135.926s
OK (skipped=1)
$ python3 shared/doccheck.py --level standard <each changed .md file, 13 files>
0 errors, 0 warnings on each file
$ skillcheck.py doc-manual; skillcheck.py update-docs
0 errors, 1 warnings (SK-PORT argument-hint, in each)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
$ claude plugin validate .
✔ Validation passed
```

## Open points

- **The phase eval did not run.** Cases 23 to 27 need 3 runs for each variant, with the baseline. Row E3 says "smoke runs only".
- **Reviewers in the eval harness.** `evals/harness.py` blocks `Agent`. A case cannot test step 8 until the plugin variant of dev-docs allows `Agent` (`allow_tools`). That is a top-level eval file, so I did not change it.
- **Case 27 routing.** Each run started `doc-howto` or no skill. The hand-over in the workflow block works only when a page skill starts. A trigger query for "add a guide to the developer docs" can measure this.
- **Concept text.** Section 2.3 (descriptions in the OpenAPI file) and section 2.6 (gate rules) differ from the skill now.
- **Release.** The tag `dev-docs-v2.2.0` comes after the merge. The other plugins get the new `language.md` copy, so their next release lists it.
- **Mesh.** I declared a new intent for session `maikel-maikelsoft-skills-a8af`, because the earlier intent did not cover `evals/measure/`.
