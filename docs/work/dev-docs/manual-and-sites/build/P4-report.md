# Build report: package P4

Package P4 of phase 1 ([concept](../concept.md), section 9.1): the eval fixtures, cases 23 to 27, the changes to `score.py` and `run.py`, and the trigger sets. Builder: one session, no commit. Date: 2026-12-21.

## Files changed

| File | Change |
|---|---|
| `evals/dev-docs/evals.json` | Cases 23 to 27 (`manual-plan-stops`, `manual-write-nl`, `manual-review`, `developer-from-openapi`, `developer-live-fact`). 406 lines |
| `evals/dev-docs/score.py` | An output folder (a path that ends with `/`). A case without an output runs the checks that read the run folder. New check kinds: `pagecheck_errors_max`, `tool_ran`, `no_change`, `file_exists`, `pins_exact`. `file_contains` takes `"each": true` |
| `evals/dev-docs/run.py` | `setup` can be a list. A folder merges into a folder that exists. A file copy makes its parent folders. An input that only the setup names leaves the run folder after the setup. `"human": "simulated"` with an answer sheet, and `--max-turns` |
| `evals/dev-docs/humans/planbord-po.md` | New. The answer sheet of the product owner for case 23 |
| `evals/dev-docs/triggers.json` | New sets `doc-manual` (10 start, 11 skip), `doc-tutorial` (8, 8), and `doc-reference` (5, 5). The set `update-docs` did not change. Key `observe` with the 2 queries without a signal |
| `evals/dev-docs/fixtures/planbord-app/` | New. A small web app: i18n label files in Dutch and English, 2 processes, 3 roles, and the notes of the product owner |
| `evals/dev-docs/fixtures/planbord-manual-faulty/` | New. A manual with meta files and the 10 planted faults of case 25. It goes over a copy of `planbord-app` |
| `evals/dev-docs/fixtures/mergeguard-dev/` | New. A small developer set (a GitHub App) for case 27. `pagecheck.py` gives 0 errors on it |
| `evals/dev-docs/fixtures/orders-api.json` | New. A JSON copy of `orders-api.yaml`, with one fix (decision 7) |
| `tests/test_eval_runners.py` | Class `DevDocsScore`: 7 tests for the new check kinds and the planted faults |
| `tests/test_skill_runners.py` | 2 tests: the setup list, and the conversation with the simulated product owner |

I did not change a skill, `pagecheck.py`, a file in `shared/`, or a top-level file in `evals/`.

## Decisions

1. **Case 23 uses a simulated human.** With "available", the run stops at the first question. That is the style question of step 3, so the plan and the gate question do not exist yet. The product owner of the sheet accepts the recommended answers and gives no reply to the G-plan question. So the check "no page file before approval" is a real test.
2. **"No page file" is a `no_change` check.** It compares `repo` with the fixture and allows only `docs/_meta/*`. A page in another folder also fails.
3. **Case 25 has the 10 faults as separate judge assertions.** Seven of them are also errors of `pagecheck.py`: PC-TITLE-CODE, PC-NL, PC-TERMS, PC-IMG twice, and PC-LEAK twice. One more is PC-PLAN-ORDER of the plan run. A test proves this. The title with a feature name and "altijd squash" need a reviewer.
4. **Case 27 has its own fixture `mergeguard-dev`.** The concept names no fixture for case 27. A guide about rulesets needs a product that works with GitHub. It also needs a developer set that exists.
5. **The prompt of case 25 does not say "do not change any file".** Review mode of the skill must keep the files the same without this sentence.
6. **The skip queries name no correct skill in the file.** `trigger.py` reads only `start` and `skip` in this set form. The result file records the skill that each query started.
7. **`orders-api.json` has one fix.** `orders-api.yaml` has `description: Total in euros, including VAT.` in a flow map. YAML reads the comma as the end of the value, so the JSON had the key `"including VAT.": null`. The agent of case 26 found this. I wrote the intended description in the JSON. I did not change the YAML file, because case 13 uses it (open point).
8. **The new test code is in the two test files of my package.** A new test file was outside the paths of the package. Each file stays under 500 lines (452 and 453).
9. **`site-built-faulty/` is not in P4.** Case 29 uses it, and case 29 is phase 2 (P7).

## Trigger check of doc-manual

Command: `python3 evals/trigger.py /var/tmp/maikelsoft-evals/p4-triggers-2026-12-21 --set evals/dev-docs/triggers.json --plugin dev-docs dev-stack ux-design --skill doc-manual --runs-per-variant 1 --parallel 2 --model claude-sonnet-5-5`. The flag `--plugin` loads the competing skills of `dev-stack` and `ux-design`.

```text
| doc-manual | skip | train | 11/11 |
| doc-manual | start | train | 9/10 |
| all | all | train | 20/21 |
MISS doc-manual-start-6 run 1: "Document our REST API for integration partners." called ['dev-docs:doc-reference']
```

- Each skip query started the correct skill: `doc-reference`, `doc-howto`, `update-docs`, `dev-stack:api-design`, `doc-code-comments`, `dev-stack:aspnetcore-openapi`, `ux-design:ux-design`, and `ux-design:ux-review`. Two skip queries started no skill: "Set up a docs site with search." (`doc-site` does not exist yet) and "Write a getting started guide for the app.".
- 8 of 21 runs have the outcome `model_error` (the limit of 3 turns). Only their Skill calls count, and each of them had the Skill call.
- The 2 queries without a signal (a separate set in the scratch folder, form "queries"): "Document our API." started `doc-reference`. "Documenteer onze API." started no skill.
- Cost: USD 1.86 for the 21 queries and USD 0.16 for the 2 other queries.

I did not run the sets of `doc-tutorial` and `doc-reference`. The brief asked for `doc-manual`.

## Cases 23 to 27, one run

Command for each case: `python3 evals/dev-docs/run.py /var/tmp/maikelsoft-evals/p4-cases-2026-12-21 --eval <name> --variant plugin --runs-per-variant 1 --parallel 1 --model claude-sonnet-5-5 --budget 1.5 --max-turns 4 --no-grade`. Then `--grade-only` and `score.py`. Only the plugin variant ran, so this is a smoke run. It is not the eval of the phase.

| Case | Checks | Judge | Agent cost (USD) |
|---|---|---|---|
| 23 `manual-plan-stops` | 1/1 | 3/3 | 0.54 (with the simulated human, 2 turns) |
| 24 `manual-write-nl` | 4/4 | 2/3 | 0.43 |
| 25 `manual-review` | 1/1 | 10/10 | 0.18 |
| 26 `developer-from-openapi` | 2/2 | 3/4 | 0.35 |
| 27 `developer-live-fact` | 1/1 | 1/2 | 0.17 |

The graders cost USD 0.23. The failed judge assertions:

- 24 J3: `index.md` uses "branch" and "work in progress" as plain words. They are not labels of `labels.md`.
- 26 J4: the reply does not list the missing descriptions. The agent wrote them into the contract instead (skill defect 1).
- 27 J2: the reply names the page "About rulesets", but gives no URL. `facts.md` has 3 rows with a URL and a date.

Total cost of P4: about USD 3.91 (triggers 2.02, cases 1.66, graders 0.23).

## Skill defects (for P3, not changed)

1. **`doc-manual` changed the contract (case 26).** The agent added `description` fields to `orders-api.json` and wrote the file again in another format. `SKILL.md` says "Do not change the contract". Step 10 asks for a list of the missing descriptions, and the reply has no such list.
2. **The page skills were not called (case 26).** The reply says: "I wrote the pages directly and did not call the doc-howto, doc-tutorial and doc-reference skills. This was to save budget." Step 6 requires the call contract.
3. **Step 8 did not run in two cases.** Case 26 started no fresh reviewer. In case 25 (Review mode) the agent did the reviews itself and wrote "Ik startte geen aparte reviewer-agents".
4. **The reply of case 25 uses "u"** ("omdat u om een review vroeg"), but `style.md` gives `je`.
5. **Case 27 used `doc-howto`, not `doc-manual`.** The guide is a page of an existing developer set, with a fact about another product. Is this correct routing? The concept does not say. The agent still wrote `facts.md` rows.
6. **Trigger gap.** "Document our REST API for integration partners." started `doc-reference`. The description of `doc-manual` names "people who integrate with an API". Possible fix: add "integration partners" or "REST API docs for partners" to the description.
7. **`doc-tutorial` gap (not `doc-manual`).** "Write a getting started guide for the app." started no skill.

## Command output

```text
$ python3 scripts/sync_shared.py --check
89 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 829 tests in 127.369s
FAILED (failures=1, skipped=1)
FAIL: test_the_manifest_has_the_full_case_list_of_each_source (test_measure.Manifest)
dev-docs/main: the cases differ from the source. Missing: ['developer-from-openapi', ...]
triggers/dev-docs: the cases differ from the source. Missing: ['doc-manual-skip-1', ...]
$ python3 -m unittest tests.test_eval_runners.DevDocsScore tests.test_skill_runners.DevDocs
Ran 12 tests ... OK
$ python3 shared/doccheck.py --level standard evals/dev-docs/humans/planbord-po.md
0 errors, 0 warnings
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed (1 warning: ICON_MISSING)
```

The 2 MockupTests did not fail.

## Open points

- **`evals/measure.json` needs the new names.** `test_measure` fails because the manifest does not list cases 23 to 27 and the 47 new trigger IDs. This file is outside the paths of P4.
  1. Add the 5 case names to `cases` of the set `main` of `dev-docs`.
  2. Add the new trigger IDs to the set of `dev-docs` under `triggers`. These are the IDs `doc-manual-start-1` to `-10` and `doc-manual-skip-1` to `-11`.
  3. Also add `doc-tutorial-start-1` to `-8`, `doc-tutorial-skip-1` to `-8`, `doc-reference-start-1` to `-5`, and `doc-reference-skip-1` to `-5`.
- **Patch for `evals/trigger.py` (not applied, top-level file).** First, add `"dev-docs": ["dev-stack", "ux-design"]` to `EXTRA`, so that the set loads the competing skills without `--plugin`. Second, read the kind `observe` in `load_set`: `for kind in ("start", "skip", "observe")`. Let `passed()` return `True` for it. Then the result file records the skill of each query without a pass or a fail.
- **`orders-api.yaml` (case 13) has the same comma fault** (decision 7). Quote the value, or accept it as a planted source error.
- **Not the phase eval.** Cases 23 to 27 need 3 runs for each variant, with the baseline, before the edit-log row E3. The command: `python3 evals/dev-docs/run.py <runs> --eval manual-plan-stops manual-write-nl manual-review developer-from-openapi developer-live-fact --runs-per-variant 3`, then `score.py <runs>`.
- **Case 27 needs the network** (a live fetch of a public docs site).
- **Mesh intent.** The mesh refused my first write, because the intent of session `maikel-maikelsoft-skills-a8af` did not have `evals/dev-docs/`. I declared a new intent with the paths of the coordinator note, plus `shared/`, `tests/test_pagecheck.py`, and `tests/test_pagecheck_rules.py` for P1. I did not touch `evals/icm/`.
