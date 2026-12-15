---
name: release-plugin
description: Plugin release in a Claude Code plugin marketplace repository. Use when the user wants one or more plugins released or published, their versions raised, or the release pull request opened, or wants the release tags made after the merge. Runs the CI checks locally first. Not for a new skill that must go into a plugin first (dev-build:build-skill). Writes in plain language, ASD-STE100 for English and B1 for Dutch.
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/release.py *), Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/cirun.py *)
---

# Release a plugin

This skill takes one or more plugins from a finished branch to one open pull request with green CI. It runs the CI checks on this computer before the push, so CI does not fail after the push. It stops at the pull request. A person merges. After the merge, it makes the tags only when the human says so.

- Use it for: a new version of one or more plugins in a marketplace repository (`.claude-plugin/marketplace.json` plus `plugins/<plugin>/`).
- Not for: writing the skill itself (use `build-skill`), or a changelog without a release (use `doc-changelog`).

The scripts are in `${CLAUDE_SKILL_DIR}/scripts/`. Each script uses only the Python standard library. Run them from the repository root.

## Steps

1. **Start from the latest main.** Run `git fetch origin --tags` and rebase the branch on `origin/main`. The checks must see the code after the merge. Read the release rules of the repository: the release section of `CLAUDE.md` or `CONTRIBUTING.md`. Where they differ from this skill, the rules of the repository win. Done when `git merge-base --is-ancestor origin/main HEAD` exits 0.
2. **Read the status.** Run `python3 ${CLAUDE_SKILL_DIR}/scripts/release.py status`. Without a folder, it takes each plugin that changed since `origin/main` (changes under `evals/` do not count). Give the folders when the human names the plugins. Fix each `PROBLEM` line. When `[Unreleased]` of a plugin is empty, write its entries from the `Commit` lines. Read `references/changelog.md` for the entry rules. Done when the status shows 0 problems and a proposed version for each plugin.
3. **Ask for the versions.** Send one message to the human: for each plugin, the proposed version, the reason, and the `[Unreleased]` entries. Wait for the answer. The version decides what the users get, so the human decides it. Done when the human confirms a version for each plugin.
4. **Write the versions.** Run `release.py apply <plugin dir> <version> [<plugin dir> <version> ...]`. It changes `plugin.json`, the changelog, and the version cell of the README plugin table. The changelog gets a heading with the date of today and compare links in the tag form of the repository. It also changes the marketplace entry when that entry has a version. Done when it prints a `CHANGED` line for each file.
5. **Run CI locally.** Run `python3 ${CLAUDE_SKILL_DIR}/scripts/cirun.py`. It runs each `run:` step of the pull request workflows. Fix each `FAIL` that comes from the branch, then run it again. Use the fix that the step output gives. For example, run the sync script of the repository for stale copies. Sometimes a step fails because this computer does not have a tool, for example `claude: command not found` or a browser. That is not a fault of the branch. Run `cirun.py` again with `--skip "<step name>"` for that step, and write it in the report as "not run locally". Sometimes a `FAIL` says that the files changed during the run. That is not a fault of the branch. Wait until nobody edits the files, then run `cirun.py` again. Done when you fixed each other `FAIL`.
6. **Commit and push.** Use the commit style of `git log`. Push with `git push -u origin <branch>`. Done when the push shows the branch on the remote.
7. **Open the pull request.** Write the check and test results to a notes file. Run `release.py pr <plugin dir> ... --notes-file <file>`. The body lists each plugin with its version and its changelog section. The script tries `gh pr create` first and `gh api` second. A connector or a token can refuse one of them (for example with a 403 error). Done when it prints `PR <url>`, or when it prints `NOT MADE` (see "When a step fails").
8. **Wait for CI.** Run `gh pr checks <number> --watch`. When a check fails, fix it, push, and wait again. Done when all checks pass.
9. **Report.** Give each plugin with its version, the link to the pull request, and the result of each check. Say what happens after the merge (step 10). Merge only when the human says so in this conversation, because a merge publishes the versions to all users.
10. **After the merge, only when the human says so.** Check out `main` and run `git pull --ff-only`. Run `release.py tag <plugin dir> ...`. For each plugin without a tag for its current version, it makes an annotated tag at HEAD of `main`. It refuses another branch or changes to tracked files. Untracked files do not stop it. Run it again with `--push` when the human wants the tags on the remote. Done when it prints `TAGGED` or `EXISTS` for each plugin, and `PUSHED` after `--push`.

Optional: when the session belongs to a claude.ai project, write the test results of the release to the project.

## When no human is there

- Take the proposed version of each plugin in step 3. Say in the report that the human did not confirm it.
- Stop after step 9. Do not merge, and do not make a tag.

## When a step fails

- `push` gives 403: the session has no push permission for the repository. Tell the human which permission is missing.
- `release.py pr` prints `NOT MADE`: the pull request does not exist. Give the human the compare step that it printed: the base, the head branch, and the file with the body. Stop after step 9.
- A CI check fails only on GitHub: compare the job log with the local output of `cirun.py`. A step that uses a `${{ }}` expression other than a matrix value runs only on GitHub, so `cirun.py` skips it.
- The version check of CI fails: a changed plugin has no higher version. Every file in a plugin folder reaches the user, also a README fix. Only files under `evals/` need no version. Read `references/ci.md` when the repository has no version check, and offer it to the human.

## Language

Write the changelog entries, the pull request text, and the report with the rules in `references/language.md`. Use English unless the human asks for Dutch.
