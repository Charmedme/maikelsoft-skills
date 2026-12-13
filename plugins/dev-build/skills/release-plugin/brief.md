# Brief: release-plugin

Status: approved (G1, 2026-10-13). Changed decisions Q4, Q5, and Q18 approved by the human on 2026-12-13.

## Need
Maikel releases plugins of the maikelsoft-skills marketplace from claude.ai and Claude Code sessions. Each release today has the same faults. The PR tool gives 403. The session cannot push a tag, so no tag exists. CI fails on `doccheck.py` after the push.

## Workflow
1. Sync the shared files and run the unit tests. Input: the branch. Goes wrong when: a plugin-scoped shared file is new.
2. Run all CI checks locally: `doccheck.py --level standard` on each Markdown file, `sync_shared.py --check`, `claude plugin validate`. Goes wrong when: the session skips this step, and CI fails after the push.
3. For each plugin of the release, propose the version bump from `[Unreleased]`. Removed or breaking is major, Added is minor, only Fixed is patch. The human confirms.
4. Update `plugin.json`, `CHANGELOG.md` (new section, ISO date, compare links), the README table, and `marketplace.json`.
5. Commit on a branch, push, and open one PR for all plugins of the release. Use `gh pr create`, and `gh api` when it fails. Goes wrong when: the session uses the MCP PR tool (403).
6. Wait for green CI. Merge only when the human says so.
7. Optional: write the results to the claude.ai project.
8. After the merge, and only when the human says so: `release.py tag <plugin dir...> [--push]` on `main`. Old text: ~~after the merge, a CI job on `main` makes the tag with `claude plugin tag --push`~~.

## Output
A PR with green CI, and a short report: each plugin with its version, the checks, the PR link.

## Triggers
- Must start: "release dev-build", "publish this plugin", "bump the version and open the PR".
- Must not start: "write the changelog entry" (doc-changelog), "build a new skill" (build-skill).

## Success criteria
- All local checks show 0 errors before the push.
- The version in `plugin.json` and the newest changelog heading are equal.
- ~~The changelog compare links use `<plugin>--v<version>`.~~ The changelog compare links use the tag form of the repository.
- ~~The PR is open, made with `gh api`, and no merge happened without the human.~~ The PR is open, and no merge happened without the human.
- The bump type follows the `[Unreleased]` entries, and the human confirmed it.
- The PR body and the report list each plugin with its version.
- No tag exists without the word of the human.

## Limits
- No merge without the human, because a merge publishes to all users.
- ~~No tag from the skill, because the CI job makes it.~~ A tag only after the merge, on `main`, when the human says so. A push of tags only with `--push`.

## Language and runtime
Output in English (ASD-STE100). Dutch (B1) when the human asks. Claude Code and claude.ai sessions with a shell.

## Repo changes in the same release
- ~~CI job: tag each plugin whose `<plugin>--v<version>` tag does not exist (also the 4 current releases).~~ No tag workflow (Q5, 2026-12-13).
- CI check: a changed plugin folder without a new version fails.
- ~~Tag format `<plugin>--v<version>` in CONTRIBUTING, publish.md, and all changelog links.~~ No change: this repository keeps the form `<plugin>-v<version>` (Q4, 2026-12-13).

## Decisions
| No | Decision | Who |
|----|----------|-----|
| Q1 | A skill in dev-build | human |
| Q2 | Walkthrough as above, plus the optional project upload | human |
| Q3 | Faults: PR 403, tag blocked, CI fails after push, no tag | human |
| Q4 | ~~Tag format `<plugin>--v<version>`~~ | ~~human~~ |
| Q4 (new) | The tag form follows the existing tags of the repository: `<plugin>-v<version>` (this repository) or `<plugin>--v<version>` (the form of `claude plugin tag`). `release.py` detects the form from the git tags. With no tags, it uses the `--v` form. The changelog compare links use the same form. | human, 2026-12-13 |
| Q5 | ~~A CI job makes the tags~~ | ~~human~~ |
| Q5 (new) | No tag workflow. After the merge, the human can ask for the tags. Then `release.py tag <plugin dir...> [--push]` makes an annotated tag at HEAD of `main` for each plugin without a tag for its version. It checks the branch and a clean working tree. It pushes only with `--push`. `references/ci.md` keeps only the version check. | human, 2026-12-13 |
| Q6 | Proposed bump plus a CI check on the version | human |
| Q6b | A docs-only change in a plugin (for example a README fix) needs a new version. Each file in the plugin folder except `evals/` reaches the user. | agent, 2026-12-13 (the recommendation of the human) |
| Q7 | Stop at an open PR with green CI | human |
| Q14 | English STE, Dutch B1 on request | human |
| Q18 (new) | One release can hold several plugins in one PR. `status` and `apply` take one or more plugin folders. The report and the PR body list each plugin with its version. | human, 2026-12-13 |
| Q19 | The PR: `gh pr create` first, `gh api` when it fails. Merge only on the explicit word of the human. | human, 2026-12-13 |
