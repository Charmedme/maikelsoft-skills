# Changelog entries and the version

Read this file when `[Unreleased]` is empty or when you must check the proposed version.

## Contents

- Entries
- Version rules
- Tags and links

## Entries

The changelog follows Keep a Changelog 1.1.0. Each entry is for the user of the plugin, not for the developer.

1. Read the `Commit` lines of `release.py status`. They are the commits since the last tag that touch the plugin folder. When the plugin has no tag, the script shows the last 30 commits. Then start from the commit of the newest changelog version.
2. Put each change that a user sees in one section: Added, Changed, Deprecated, Removed, Fixed, or Security.
3. Leave out changes that the user does not see: tests, evals, CI, and refactoring without a change in behavior.
4. Write one sentence for each entry. Name the skill or the file. Say what the user can do now.

Good: "`release-plugin` runs the CI checks locally before the push."
Bad: "Refactored release flow."

## Version rules

`release.py status` proposes the version from the sections. The rules come from Semantic Versioning 2.0.0:

| Sections in `[Unreleased]` | Change |
|----------------------------|--------|
| Removed, or an entry with "BREAKING" or "Action required" | major (minor in a 0.y.z version) |
| Added, Changed, or Deprecated | minor |
| Only Fixed or Security | patch |

A change to a skill text that changes its output is "Changed". A rename of a skill is "Removed" plus "Added", because a user who calls the old name gets nothing.

Users get the new version only when `version` in `plugin.json` changes. So each release raises it, also for one small fix. Each file in the plugin folder reaches the user, also the README of the plugin. So a README fix also needs a new version (a patch, with a "Fixed" entry). Only the files under `evals/` need no version.

## Tags and links

- The tag form follows the existing tags of the repository: `<plugin>-v<version>` (for example `dev-build-v1.2.0`) or `<plugin>--v<version>` (the form of `claude plugin tag`). The script takes the form that most tags use. With no tags, it uses the `--v` form.
- `release.py status` shows the form, and reports a changelog link in the other form as a problem.
- The compare link of `[Unreleased]` starts at the newest tag. The link of a version compares the tag of the version before it with its own tag. `release.py apply` writes these links. A changelog without links gets no links.
