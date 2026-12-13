# Version check in CI

Read this file when the repository has no version check. Show the human the change and add it only when the human agrees.

The check fails a pull request that changes a plugin folder without a higher version in `plugin.json`. Changes under `plugins/<plugin>/evals/` need no version, because they do not reach the user. Each other file needs one, also a README fix.

## The job

Add this job to the workflow that runs on `pull_request`. Use the action versions of the other jobs in that workflow.

```yaml
  version:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false

      - name: Each changed plugin has a higher version
        run: python3 plugins/dev-build/skills/release-plugin/scripts/release.py bump-check
```

Change the path of `release.py` when the skill is in a different folder. Copy `release.py` and `release_files.py` into the repository when the skill is not in it.

## How the check works

- `fetch-depth: 0` gives the job the history and the branch `origin/<base>`.
- In a pull request, GitHub sets `GITHUB_BASE_REF`. `bump-check` then compares `origin/$GITHUB_BASE_REF` with `HEAD`. On this computer, it compares the default branch with `HEAD`. So `cirun.py` runs the same step before the push.
- The step uses no `${{ }}` expression, so `cirun.py` does not skip it.
- The output has one line for each changed plugin: `OK <plugin>: <old> -> <new>` or `ERROR <plugin>: ...`. The job fails when one line is `ERROR`.
- To check an old merge, give both ends: `bump-check --base <merge>^1 --head <merge>`.
