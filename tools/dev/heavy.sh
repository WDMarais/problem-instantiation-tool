#!/usr/bin/env bash
# Run a heavy command (the full suite, the seed sweep) under the machine-wide heavy
# lock: heavy.lock in git's common directory, shared by every worktree and taken
# by finish.py too. A second heavy run waits rather than running alongside
# (7.8 GB of RAM).
#
#   tools/dev/heavy.sh uv run pytest -q
#   tools/dev/heavy.sh uv run python -m worksheets.sweep_seeds paper sheet
set -euo pipefail
cd "$(dirname "$0")/../.."
lock="$(git rev-parse --path-format=absolute --git-common-dir)/heavy.lock"
if ! flock -n "$lock" true; then
  echo "waiting for another session's heavy run ..." >&2
fi
exec flock "$lock" "$@"
