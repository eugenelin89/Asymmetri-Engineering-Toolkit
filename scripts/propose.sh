#!/usr/bin/env bash
# Called only after local static validation. No automatic merge.
set -euo pipefail
[[ "$CANDIDATE" =~ ^[0-9a-f]{40}$ ]]
branch="updates/pocock-$CANDIDATE"
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git add -f -A -- .agents/skills third_party/mattpocock skills.lock.json
git commit -m "Update Pocock skills to $CANDIDATE"
gh auth setup-git
if git ls-remote --exit-code --heads origin "$branch" >/dev/null; then
  git fetch --depth=1 origin "refs/heads/$branch"
  git diff --quiet HEAD FETCH_HEAD -- .agents/skills third_party/mattpocock skills.lock.json || {
    echo 'Candidate branch differs. Review manually.' >&2
    exit 1
  }
else
  git push origin "HEAD:refs/heads/$branch"
fi
url="https://github.com/$GITHUB_REPOSITORY/compare/main...$branch?expand=1"
echo "Review candidate: $url" >> "$GITHUB_STEP_SUMMARY"
existing=$(gh pr list --state all --head "$branch" --base main --json url --jq '.[0].url // empty')
if [[ -n "$existing" ]]; then
  echo "Already proposed: $existing" >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi
if ! gh pr create --head "$branch" --base main --title "Review Pocock update ${CANDIDATE:0:12}" --body-file "$RUNNER_TEMP/report.md"; then
  echo "::error::Could not open PR. Check Actions PR permission or open $url"
  exit 1
fi
