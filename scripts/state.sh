#!/usr/bin/env bash
# Keep pipeline state on an orphan branch holding exactly one commit, so hourly updates never
# bloat the repository. Usage: scripts/state.sh pull | push
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
case "${1:-}" in
  pull)
    mkdir -p state
    if [ -n "$(git ls-remote --heads origin state)" ]; then
      git fetch --quiet --depth 1 origin state
      git archive FETCH_HEAD | tar -x -C state
      echo "state restored"
    else
      echo "no state branch yet: starting fresh"
    fi ;;
  push)
    [ -f state/ledger.db ] || { echo "nothing to publish" >&2; exit 1; }
    index="$(mktemp -u)"
    export GIT_INDEX_FILE="$index"
    git --work-tree=state add --force --all .
    tree="$(git write-tree)"
    rm -f "$index"
    unset GIT_INDEX_FILE
    commit="$(git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
      commit-tree "$tree" -m "State at $(date -u +%FT%TZ)")"
    git push --quiet --force origin "$commit:refs/heads/state"
    echo "state published" ;;
  *) echo "usage: $0 pull|push" >&2; exit 2 ;;
esac
