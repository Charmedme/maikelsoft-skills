# dev-build edit log

Each change to a skill of dev-build, with its test and a verdict. Earlier changes are in the CHANGELOG and in the results files of `evals/dev-build/`.

## E1 (2026-12-13): plugin-audit, new skill

- **Change**: the skill `plugin-audit`, built from the brief of 2026-10-13 (G1) on the current main. `auditfacts.py --report` writes the report skeleton at step 1, so a run that stops early still leaves a report. `auditfacts.py --check` checks the finished report.
- **Test**: `evals-audit.json`, 3 cases, 3 runs for each variant. Results in `evals/dev-build/results-2026-12-13.md`.
- **Verdict**: keep. All check and judge assertions pass for the plugin variant. The baseline fails the report checks and audit-short.

## E2 (2026-12-13): plugin-audit, research step and final check

- **Change**: `auditfacts.py --check --final` fails a report without a research row (a link or "source not checked"). Step 6 says to do the research also in a cheap run, and allows "source not checked" only without a web tool. Step 7 says that nothing changes before the human selects the IDs.
- **Test**: audit-short, plugin variant, 3 runs after each change. J4 (research) went from 0/3 to 3/3, and J3 (final reply) from 1/3 to 3/3. Then all 3 cases again: 27/27 checks and 18/18 judges.
- **Verdict**: keep.

## E3 (2026-12-13): release-plugin, new skill

- **Change**: the skill `release-plugin`, built from the brief of 2026-10-13 (G1), with the decisions of 2026-12-13. One release can hold several plugins. The tag form follows the tags of the repository. No tag workflow: `release.py tag` makes the tags after the merge when the human says so. `release.py bump-check` is a new CI job in this repository.
- **Test**: `evals-release.json`, 3 cases, 3 runs for each variant. Results in `evals/dev-build/results-2026-12-13.md`. The skill also made the version 1.3.0 of this release (`release.py status` and `apply`).
- **Verdict**: keep. All checks pass for the plugin variant. The judges show the largest gain in two places. The agent asks the human to confirm the versions. The report says what to do when the script could not open the pull request.

## E4 (2026-12-13): build-skill, release steps

- **Change**: the release steps in `references/publish.md` now send the agent to `release-plugin`.
- **Test**: no eval. The text change removes a copy of the release steps.
- **Verdict**: keep.

## E5 (2026-12-13): release-plugin, tag with untracked files

- **Change**: `release.py tag` checks only the tracked files. At the tag of 1.3.0, an untracked folder in the checkout stopped the tag. An untracked file is not in the tag, so it must not stop it. Step 10 of `SKILL.md` says this.
- **Test**: `tests/test_release.py`. The tag test has an untracked file and passes. The refusal test changes a tracked file and still gets the refusal.
- **Verdict**: keep.

## E6 (2026-12-13): plugin-audit, trigger for "audit" with a plugin name

- **Change**: the description of `plugin-audit` says that "audit" with the name of a plugin starts it, with the examples "audit dev-flow" and "audit test-stack".
- **Test**: a trigger set of 4 audit queries and 2 doc-set queries for `update-docs`.
- **Result**: before the change, plugin-audit 7/12 ("audit dev-docs" 0/3, "audit test-stack" 1/3). A first version named "docs" in the description. It got plugin-audit 20/20, but "Check our docs folder and update the pages that are stale" fell from 5/5 to 0/5 for `update-docs`. The final version has no "docs" in it: plugin-audit 20/20 and update-docs 10/10. The full set of `evals.json` (29 queries, 3 runs): plugin-audit 18/18, release-plugin 15/15, update-docs 6/6, none 9/9. Results in `evals/dev-build/results-2026-12-13.md`.
- **Verdict**: keep.

## E7 (2026-12-13): trigger set, work folder, and the plugin step

- **Change**: the trigger runs start in a copy of `evals/dev-build/fixtures/trigger-repo`, a small repository with docs and a skill. Before, the work folder was empty. Then a query about "this SKILL.md", "this workflow", or "the app" made the agent look for the files first and stop. The queries q03, q04, and q10 now hold the text that they talk about. The description of `build-skill` says "published in a plugin". The description of `release-plugin` sends a new skill to `build-skill`.
- **Test**: before the change, build-skill 15/24 and doc-howto 0/3. The same misses came with the old text of `plugin-audit`, so E6 did not cause them. Probe "Package my new skill pdf-merge into a new plugin": 0/5 before, 5/5 after. Release queries: 15/15 before and after. A longer description of `build-skill` ("also a short one") did not help, so it is not in the skill.
- **Result**: the full set (30 queries, 3 runs) with the work folder gave 88/90. Only "Review this skill: plugins/dev-docs/skills/doc-readme" got 1/3. In the 2 misses, the agent reviewed the short skill itself without `build-skill`.
- **Verdict**: keep.

## E8 (2026-12-13): release-plugin, cirun --skip

- **Change**: `cirun.py --skip TEXT` skips a step whose label has the text. Step 5 tells the agent to use it for a step that fails only because a tool is missing on this computer.
- **Test**: `tests/test_cirun.py`. The run test skips the failing step with `--skip` and gets exit 0 and "SKIP ... --skip".
- **Verdict**: keep.
