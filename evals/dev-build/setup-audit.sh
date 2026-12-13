#!/usr/bin/env bash
# Start state and checks of the audit eval cases (evals-audit.json).
#   bash setup-audit.sh <run folder>                  make <run>/market a git repository with one commit
#   bash setup-audit.sh --check <name> <run folder>   run one check on the audit report; exit 0 is a pass
# The fixture evals/dev-build/fixtures/audit-notes is already in <run>/market (run.py copies it first).
set -euo pipefail
here="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
repo="$(cd "$here/../.." && pwd)"

if [[ "${1:-}" != "--check" ]]; then
  cd "$1/market"
  git -c init.defaultBranch=main init -q
  git -c user.name=Dev -c user.email=dev@example.com add -A
  git -c user.name=Dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "notes 1.2.0"
  exit 0
fi

name="$2"
market="$3/market"
if [[ "$name" == read-only ]]; then
  # Each file outside docs/audits is as the setup committed it. This check needs no report.
  changed="$(git -c core.hooksPath=/dev/null -c core.fsmonitor=false -C "$market" status --porcelain --untracked-files=all -- . ':!docs/audits')"
  echo "$changed"
  test -z "$changed"
  exit
fi
shopt -s nullglob
reports=("$market"/docs/audits/notes-*.md)
if (( ${#reports[@]} == 0 )); then
  echo "no report at docs/audits/notes-*.md"
  exit 1
fi

case "$name" in
  saved)
    echo "${reports[@]#"$market/"}" ;;
  not-to-add)
    grep -qiE '^#+ +(What not to add|Wat (we )?niet (toe ?voegen|toevoegen)|Niet toevoegen)' "${reports[@]}" ;;
  doccheck)
    for f in "${reports[@]}"; do python3 -I "$repo/shared/doccheck.py" --level standard "$f" | tail -1; done
    for f in "${reports[@]}"; do python3 -I "$repo/shared/doccheck.py" --level standard "$f" > /dev/null; done ;;
  high-sourced)
    # Each row with the priority High (or Hoog) has a source of 4 or more characters that is not "source not checked".
    # At least one such row must exist: the fixture has a failed assertion and checker errors.
    python3 -I - "${reports[@]}" <<'PY'
import re, sys
rows = []
for path in sys.argv[1:]:
    for line in open(path, encoding="utf-8"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 5 and re.fullmatch(r"\**(High|Hoog)\**", cells[-2]):
            rows.append(cells)
bad = [r for r in rows if len(r[-1]) < 4 or re.search(r"not checked|niet gecontroleerd", r[-1], re.I)]
print(f"{len(rows)} High rows, {len(bad)} without a source")
sys.exit(not rows or bool(bad))
PY
    ;;
  *)
    echo "unknown check $name"; exit 2 ;;
esac
