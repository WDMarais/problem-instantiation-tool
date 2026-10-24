#!/usr/bin/env bash
# Count KaTeX render errors on a paper over a few seeds, from this checkout's
# server (tools/dev/server.sh).
# Exits non-zero if any page has one.
#
#   tools/dev/katex_check.sh 2026_mj_p2            seeds 1 3 4 77 4242
#   tools/dev/katex_check.sh 2026_mj_p1 5 6 7
set -euo pipefail
paper=${1:?usage: katex_check.sh PAPER_ID [SEED ...]}
shift
seeds=("$@")
[[ $# -eq 0 ]] && seeds=(1 3 4 77 4242)
cd "$(dirname "$0")/../.."
port=$(uv run python tools/dev/devport.py current)
bad=0
for s in "${seeds[@]}"; do
  n=$(curl -sf "localhost:$port/paper/$paper?seed=$s" | grep -c katex-error || true)
  echo "seed $s: $n"
  (( n > 0 )) && bad=1
done
exit $bad
