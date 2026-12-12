#!/usr/bin/env bash
# Sync of the local mirror = the Hopsworks fallback store.
#
# The mirror is a folder (./mirror) that is the git branch `data-mirror`.
# It holds the newest observations, the log tables, the agent state and the
# drift files, as small CSV/JSON files. It is a separate branch on purpose:
# an hourly commit on `main` would redeploy the dashboard every hour.
#
#   scripts/mirror_sync.sh pull   # before the Python code runs
#   scripts/mirror_sync.sh push   # after it (also when it failed)
#
# Needs GITHUB_TOKEN (contents: write) and GITHUB_REPOSITORY. Every problem
# is only a warning: the mirror is a safety copy and must never fail a run.
set -u

BRANCH="data-mirror"
DIR="mirror"
URL="${MIRROR_REMOTE_URL:-https://x-access-token:${GITHUB_TOKEN:-}@github.com/${GITHUB_REPOSITORY:-none}.git}"

attributes() {
  # Append-only CSV files: when two runs add rows at the same time, git
  # keeps the rows of both sides (no conflict). $1 = folder of the mirror.
  printf '*.csv merge=union\n*.log merge=union\n' > "${1:-$DIR}/.gitattributes"
}

pull() {
  rm -rf "$DIR"
  if [ -z "${MIRROR_REMOTE_URL:-}" ] && { [ -z "${GITHUB_TOKEN:-}" ] || [ -z "${GITHUB_REPOSITORY:-}" ]; }; then
    echo "::warning::No GITHUB_TOKEN/GITHUB_REPOSITORY, the mirror is local only"
    mkdir -p "$DIR"; return 0
  fi
  if git ls-remote --exit-code --heads "$URL" "$BRANCH" >/dev/null 2>&1; then
    git clone --quiet --depth 50 --branch "$BRANCH" "$URL" "$DIR" \
      || { echo "::warning::mirror clone failed, starting empty"; mkdir -p "$DIR"; }
  else
    echo "Branch $BRANCH does not exist yet, it is created by the first push"
    mkdir -p "$DIR"
    (cd "$DIR" && git init -q -b "$BRANCH" && git remote add origin "$URL")
  fi
  mkdir -p "$DIR"; attributes
  echo "Mirror ready: $(find "$DIR" -type f -not -path '*/.git/*' | wc -l) files"
}

push() {
  [ -d "$DIR/.git" ] || { echo "No mirror repository, nothing to push"; return 0; }
  attributes "$DIR"
  cd "$DIR" || return 0
  git config user.name "agentweather-bot"
  git config user.email "agentweather-bot@users.noreply.github.com"
  git add -A
  if git diff --cached --quiet; then echo "Mirror unchanged"; return 0; fi
  git commit -q -m "mirror ${GITHUB_WORKFLOW:-local} $(date -u +%Y-%m-%dT%H:%MZ)"
  for attempt in 1 2 3 4; do
    if git push -q origin "HEAD:${BRANCH}" 2>/dev/null; then
      echo "Mirror pushed"; return 0
    fi
    # Another workflow pushed first: merge its rows (union for CSV, our
    # side for single files such as agent_state.json) and try again
    git pull -q --no-rebase --no-edit -X ours origin "$BRANCH" 2>/dev/null || true
    sleep $((attempt * 3))
  done
  echo "::warning::Mirror push failed, the data of this run stays in the job artifacts"
  return 0
}

case "${1:-}" in
  pull) pull ;;
  push) push ;;
  *) echo "usage: $0 pull|push"; exit 2 ;;
esac
exit 0
