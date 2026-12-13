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
