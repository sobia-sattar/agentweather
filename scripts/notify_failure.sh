#!/usr/bin/env bash
# Open one issue per failing workflow, or add a comment to the open one. GitHub emails watchers.
set -euo pipefail
title="Pipeline failure: ${GITHUB_WORKFLOW}"
body="Run ${GITHUB_RUN_NUMBER} failed. Logs: ${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}"
number="$(gh issue list --state open --search "in:title \"$title\"" --json number --jq '.[0].number // empty')"
if [ -n "$number" ]; then gh issue comment "$number" --body "$body"; else gh issue create --title "$title" --body "$body"; fi
