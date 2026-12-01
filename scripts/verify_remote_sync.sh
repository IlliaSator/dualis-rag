#!/usr/bin/env bash
# Verify that the local HEAD equals the remote branch head.
# Usage: scripts/verify_remote_sync.sh <branch>
set -euo pipefail

BRANCH="${1:-$(git branch --show-current)}"
LOCAL="$(git rev-parse HEAD)"
REMOTE="$(git ls-remote --heads origin "$BRANCH" | awk '{print $1}')"

if [ "$LOCAL" = "$REMOTE" ]; then
  echo "PUSH_OK $LOCAL $BRANCH"
  exit 0
fi

echo "PUSH_MISMATCH local=$LOCAL remote=$REMOTE branch=$BRANCH" >&2
exit 12