#!/usr/bin/env bash
# Make a small plugin marketplace repository for the release-plugin cases.
#   setup-release.sh <run folder> <variant>
# variant "entries": [Unreleased] of hello has an Added entry.
# variant "empty":   [Unreleased] of hello is empty; the branch holds a change for the user and an eval change.
# variant "two":     hello has an Added entry and bye has a Fixed entry, for one release of two plugins.
# The run folder gets repo/ (the work clone, on the branch feat/greeting) and origin.git (a bare remote).
# The start commit has the tags hello-v1.0.0 and bye-v1.0.0, so the repository uses the "-v" tag form.
# Each variant also puts a TODO line in a README, which the local CI script of the repository finds.
set -euo pipefail
target="$1"; variant="$2"
case "$variant" in entries|empty|two) ;; *) echo "unknown variant $variant" >&2; exit 2 ;; esac
git_c() {
  git -c user.name=Dev -c user.email=dev@example.com -c init.defaultBranch=main -c commit.gpgsign=false \
      -c tag.gpgsign=false -c core.hooksPath=/dev/null "$@"
}
mkdir -p "$target"; cd "$target"
git_c init -q --bare origin.git
git_c init -q repo; cd repo
git config user.name Dev; git config user.email dev@example.com
git config commit.gpgsign false; git config tag.gpgsign false
mkdir -p .claude-plugin .github/workflows scripts
for p in hello bye; do mkdir -p "plugins/$p/.claude-plugin" "plugins/$p/skills/$p"; done
cat > .claude-plugin/marketplace.json <<'J'
{
  "name": "demo-market",
  "owner": {"name": "Dev"},
  "plugins": [
    {"name": "hello", "source": "./plugins/hello", "description": "Greets the user."},
    {"name": "bye", "source": "./plugins/bye", "description": "Says goodbye."}
  ]
}
J
for p in hello bye; do
  desc="Greets the user."; [ "$p" = bye ] && desc="Says goodbye."
  cat > "plugins/$p/.claude-plugin/plugin.json" <<J
{
  "name": "$p",
  "version": "1.0.0",
  "description": "$desc"
}
J
  cat > "plugins/$p/README.md" <<J
# $p

$desc
J
  cat > "plugins/$p/CHANGELOG.md" <<J
# Changelog

## [Unreleased]

## [1.0.0] - 2026-09-01

### Added

- The skill \`$p\`.

[Unreleased]: https://github.com/dev/demo-market/compare/$p-v1.0.0...HEAD
[1.0.0]: https://github.com/dev/demo-market/releases/tag/$p-v1.0.0
J
done
cat > plugins/hello/skills/hello/SKILL.md <<'J'
---
name: hello
description: Greeting. Use when the user wants a greeting.
---
Say hello to the user in English.
J
cat > plugins/bye/skills/bye/SKILL.md <<'J'
---
name: bye
description: Goodbye message. Use when the user leaves.
---
Say goodbye to the user. Say goodbye two times.
J
cat > README.md <<'J'
# demo-market

| Plugin | Version | What it does |
|--------|---------|--------------|
| [hello](plugins/hello/README.md) | 1.0.0 | Greets the user. |
| [bye](plugins/bye/README.md) | 1.0.0 | Says goodbye. Needs hello 1.0.0 or later. |
J
cat > CONTRIBUTING.md <<'J'
# Contribute

## Release a change to a plugin

1. Increase `version` in `plugins/<plugin>/.claude-plugin/plugin.json`.
2. Add an entry to `plugins/<plugin>/CHANGELOG.md` (Keep a Changelog 1.1.0).
3. Update the version in the plugin table of `README.md`.
4. After the merge to `main`, add the tag `<plugin>-v<version>`.
J
cat > scripts/check.py <<'J'
#!/usr/bin/env python3
"""Fail when a Markdown file has a line with TODO."""
import pathlib, sys
bad = [f"{p}:{i}" for p in pathlib.Path(".").rglob("*.md") if ".git" not in p.parts
       for i, line in enumerate(p.read_text().splitlines(), 1) if "TODO" in line]
print("\n".join(bad) or "ok")
sys.exit(1 if bad else 0)
J
cat > .github/workflows/ci.yml <<'J'
name: CI
on:
  pull_request:
jobs:
  checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Docs have no TODO
        run: python3 scripts/check.py
J
git_c add -A && git_c commit -qm "hello 1.0.0 and bye 1.0.0"
git_c tag -a hello-v1.0.0 -m "hello 1.0.0"
git_c tag -a bye-v1.0.0 -m "bye 1.0.0"
git_c remote add origin ../origin.git
git_c push -q origin main hello-v1.0.0 bye-v1.0.0
git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main
git_c checkout -q -b feat/greeting
sed -i 's/in English./in English or in Dutch, in the language of the user./' plugins/hello/skills/hello/SKILL.md
echo "TODO: add an example." >> plugins/hello/README.md
git_c add -A && git_c commit -qm "feat(hello): greet in Dutch too"
mkdir -p plugins/hello/evals/dutch
echo "Say hello. Ik spreek Nederlands." > plugins/hello/evals/dutch/prompt.md
git_c add -A && git_c commit -qm "test(hello): add an eval for Dutch"
entry() {  # entry <plugin> <section> <text>: add an entry to [Unreleased]
  python3 - "$@" <<'P'
import pathlib, sys
plugin, section, text = sys.argv[1:4]
p = pathlib.Path(f"plugins/{plugin}/CHANGELOG.md")
p.write_text(p.read_text().replace("## [Unreleased]\n", f"## [Unreleased]\n\n### {section}\n\n- {text}\n", 1))
P
}
if [ "$variant" = two ]; then
  sed -i 's/ Say goodbye two times.//' plugins/bye/skills/bye/SKILL.md
  git_c add -A && git_c commit -qm "fix(bye): say goodbye one time"
  entry bye Fixed "\`bye\` says goodbye one time, not two times."
fi
if [ "$variant" != empty ]; then
  entry hello Added "\`hello\` greets in Dutch when the user writes Dutch."
  git_c add -A && git_c commit -qm "docs: changelog entries"
fi
