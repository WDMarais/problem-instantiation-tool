#!/usr/bin/env bash
# Run a heavy command (the full suite, the seed sweep) under the machine-wide heavy
# lock (tools/dev/heavylock.py: heavy.lock in git's common directory, shared by
# every worktree and taken by finish.py too). A second heavy run waits rather than
# running alongside (7.8 GB of RAM).
#
#   tools/dev/heavy.sh uv run pytest -q
#   tools/dev/heavy.sh uv run python -m worksheets.sweep_seeds paper sheet worksheet
#
# Every run's output (stdout and stderr) also goes to var/heavy/<time>.log (the
# newest 20 are kept), with
# var/heavy/latest.log pointing at the newest, so a long run's progress can be read
# (`tail -f var/heavy/latest.log`) even when the caller pipes it through `tail`.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p var/heavy
log="var/heavy/$(date +%Y%m%d-%H%M%S)-$$.log"
ln -sfn "$(basename "$log")" var/heavy/latest.log
# keep the newest 20 logs, counting this one (names sort by time)
shopt -s nullglob
old=(var/heavy/2*.log)
if (( ${#old[@]} > 19 )); then
  rm -- "${old[@]:0:${#old[@]}-19}"
fi
echo "heavy: output also in $PWD/$log" >&2
uv run python tools/dev/heavylock.py run -- "$@" 2>&1 | tee -a "$log"
