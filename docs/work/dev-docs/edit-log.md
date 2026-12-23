# Edit log: dev-docs

Earlier versions have their results in `evals/dev-docs/`. This log starts with version 2.0.0.

| No | Date | Change | Test | Verdict |
|----|------|--------|------|---------|
| E1 | 2026-11-12 | Version 2.0.0. `doc-plan` becomes `update-docs` (the command `/update-docs`), and `doc-plan` forwards to it. The skill selects plan or audit mode itself, gives an outdated page the status "update", and ends with a `Next:` line. Decisions: `update-docs.md`. | Unit tests `tests/test_v7_ux_docs_names.py`. No eval run | Not tested in the delivery suite yet. Plan step 9 tests it |
| E2 | 2026-11-17 | Plan v7 step 9: a trigger check of `update-docs`. | `evals/dev-docs/triggers.json`: 5 start and 5 skip queries, 1 run each, Sonnet. Start 4 of 5: the query "Update the documentation of this project after the last release" starts no skill. Skip 5 of 5 | The skill triggers as designed. Keep the description |
| E3 | 2026-12-21 | Version 2.2.0: `doc-manual` with the profiles `manual` and `developer`. Audience setting and 4 templates in 5 page skills. The call contract and the hand-over to `doc-manual` in the 9 page skills. `update-docs` routing. The shared files of P0 and `pagecheck.py` | Smoke runs only, plugin variant, Sonnet, 1 run each: cases 23-27 (P4), then cases 24, 26, and 27 again after the fixes. Checks 7/7. Judge: case 24 2/3, case 26 4/4, case 27 1/2. Triggers: `doc-manual` 20/21, then the missed query 1/1. `doc-reference` 10/10 | Not the phase eval (3 runs, baseline and plugin). The harness blocks the `Agent` tool, so no reviewer ran. Case 27 does not start `doc-manual`. Confounded for the page skills: one test covers the audience setting and the templates |
