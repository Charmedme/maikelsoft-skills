# Publish a skill

Publish only after the human approves the test results.

## Contents

- Put the skill in a plugin
- Release steps
- Install check

## Put the skill in a plugin

A plugin is a folder that holds skills and agents, plus a manifest.

```
plugins/<plugin>/
  .claude-plugin/plugin.json
  README.md
  CHANGELOG.md
  skills/<skill>/SKILL.md
```

`plugin.json` has `name`, `displayName`, `version`, `description`, `author`, `license`, and `keywords`. A marketplace file (`.claude-plugin/marketplace.json`) lists each plugin with `name`, `source`, `description`, `category`, and `tags`.

## Release steps

Use the skill `release-plugin` of this plugin for the release. It raises the version and writes the changelog and the README table. It runs the CI checks locally, opens the pull request, and makes the tags after the merge.

Before the release, add a new plugin to `marketplace.json` and to the README table of the repository. `release-plugin` changes only the entries that exist.

Do not push to the main branch or tag without the human's approval.

## Install check

After the release, install the plugin in a clean session. Ask for a task that must trigger the skill. Check that it triggers and that the output is right.
