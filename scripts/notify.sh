#!/usr/bin/env bash
# Tell the team: open one issue per title, or comment on the open one. GitHub emails watchers.
# Usage: notify.sh "title" "message"
set -euo pipefail
title="$1"
body="$2

Run: ${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}"
number="$(gh issue list --state open --limit 200 --json number,title | jq -r --arg t "$title" 'map(select(.title == $t))[0].number // empty')"
if [ -n "$number" ]; then gh issue comment "$number" --body "$body"; else gh issue create --title "$title" --body "$body"; fi
