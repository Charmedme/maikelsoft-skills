# Development of this repository

## Edit the shared files at the source

Each skill folder holds copies of the shared files, because a skill must work alone after install. `scripts/sync_shared.py` makes the copies (its docstring has the full mapping):

- Each skill gets `shared/language.md` as `references/language.md`, and `shared/doccheck.py` and `shared/convert.py` in `scripts/`.
- The dev-build skills also get `shared/grill.md`.
- Each file of the list `NAMED_COPIES` in `sync_shared.py` goes only into a skill whose `SKILL.md` names the file. Examples are `po-questions.md`, `cycle.md`, `review-rules.md`, `specsync.py`, and `speclock.py`.
- `plugins/<plugin>/shared/*` goes only into a skill of that plugin whose `SKILL.md` names the file. A `.py` file goes into `scripts/`, other files into `references/`.
- `shared/workflow.md` replaces the text between the `<!-- BEGIN shared/workflow.md -->` and `<!-- END shared/workflow.md -->` lines of a `SKILL.md`.

Change the file in `shared/` or `plugins/<plugin>/shared/`, then run `python3 scripts/sync_shared.py`. The sync overwrites each copy, so a change in a copy gets lost. A script that only one skill uses stays in the `scripts/` folder of that skill (for example `plugins/dev-flow/skills/build/scripts/workcheck.py`).

## Commands

```sh
python3 -m unittest discover -s tests                 # all tests
python3 -m unittest tests.test_workcheck              # one test file
python3 -m unittest tests.test_workcheck.SomeClass.test_name   # one test
python3 scripts/sync_shared.py --check                # exit 1 when a copy is stale (CI runs this)
claude plugin validate --strict ./plugins/<plugin>
claude plugin validate .
```

The `MockupTests` in `tests/test_uxcheck.py` need a Playwright Chromium browser. Without one, these 2 tests fail with a launch error.

## Tests

The tests in `tests/` import each checker from its source location with `sys.path.insert`. For doccheck, this is `shared/`. For a single-skill script, it is the `scripts/` folder of the skill. Give a new checker a test file of the same name (`test_<checker>.py`).

`tests/test_stack_rules.py` checks each `plugins/*/skills/*/rules.json`. Each rule needs `match` and `nomatch` example lines. The pattern must match each `match` line and no `nomatch` line. `shared/stackcheck.py` runs these rules (kinds `regex`, `require`, `package`, `detect`).

## Release a change to a plugin

1. Increase `version` in `plugins/<plugin>/.claude-plugin/plugin.json`. Users get an update only when this number changes.
2. Add an entry to `plugins/<plugin>/CHANGELOG.md` (Keep a Changelog 1.1.0).
3. Update the version in the plugin table of `README.md`.
4. After the merge to `main`, add the tag `<plugin>-v<version>`.

A new plugin also needs an entry in `.claude-plugin/marketplace.json` and in the table of `README.md`.

## Evals and records

The eval set of a plugin is `evals/<plugin>/evals.json`. It uses 3 runs for each variant and binary assertions. `score.py` scores the `check` assertions, and one grader agent for each run scores the `judge` assertions. Only dev-stack has a script for the divergence check (`evals/dev-stack/divergence.py`). Record each change to a skill in `docs/work/<plugin>/edit-log.md` with its test and a verdict. Design notes and earlier results are in `docs/work/`, and ADRs are in `docs/decisions/`.
