#!/usr/bin/env bash
set -euo pipefail
ref=refs/heads/umair-cards-update
parent=()
if [[ -n "$(git ls-remote --heads origin "$ref")" ]]; then
  git fetch --no-tags --depth=1 origin "$ref"
  parent=(-p "$(git rev-parse FETCH_HEAD)")
fi
export GIT_INDEX_FILE="$RUNNER_TEMP/riverside-index"
git read-tree --empty
git add -f -- cards/
tree=$(git write-tree)
if [[ ${#parent[@]} -gt 0 && "$tree" == "$(git rev-parse 'FETCH_HEAD^{tree}')" ]]; then
  echo 'All widgets are current.'
  exit 0
fi
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
rev=$(git commit-tree "$tree" "${parent[@]}" -m 'Update Riverside profile graphics')
git push origin "$rev:$ref"
