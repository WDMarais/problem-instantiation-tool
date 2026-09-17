#!/usr/bin/env bash
# One command from the dev machine: push main, then update the box over `ssh pit`.
# Attended by design: `ssh -t` so box.py's sudo steps can prompt, and no deploy
# happens without someone at the keyboard.
#   bash deploy/deploy.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "$HERE/box.env"
: "${PIT_AWS_PROFILE:?set PIT_AWS_PROFILE in box.env}"

if ! aws sts get-caller-identity --profile "$PIT_AWS_PROFILE" >/dev/null 2>&1; then
  echo "AWS SSO session for '$PIT_AWS_PROFILE' is missing or expired." >&2
  echo "  run:  aws sso login --profile $PIT_AWS_PROFILE" >&2
  exit 1
fi
if [[ "$(git -C "$HERE" rev-parse --abbrev-ref HEAD)" != main ]]; then
  echo "Not on main: the box tracks main, so deploy from there." >&2
  exit 1
fi
if [[ -n "$(git -C "$HERE" status --porcelain)" ]]; then
  echo "Uncommitted changes: the box only gets what is pushed. Commit first." >&2
  exit 1
fi

git -C "$HERE" push origin main
ssh -t pit 'python3 ~/problem-instantiation-tool/deploy/box.py update'
