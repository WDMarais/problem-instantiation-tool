#!/usr/bin/env bash
# (Re)start the local demo server on :8790 with drafts shown, and wait until it
# answers /healthz. Log: var/uvicorn.log.
#
#   tools/dev/server.sh          restart
#   tools/dev/server.sh stop     stop only
set -euo pipefail
cd "$(dirname "$0")/../.."
PORT=8790

pid=$(ss -ltnp | grep ":$PORT " | grep -o 'pid=[0-9]*' | cut -d= -f2 | head -1 || true)
if [[ -n "$pid" ]]; then
  kill "$pid"
  for _ in $(seq 40); do ss -ltn | grep -q ":$PORT " || break; sleep 0.25; done
  if ss -ltn | grep -q ":$PORT "; then echo "port $PORT still busy" >&2; exit 1; fi
fi
[[ "${1:-}" == "stop" ]] && { echo "stopped"; exit 0; }

mkdir -p var
PIT_DRAFTS=1 PIT_GENERATION_TIMEOUT=10 nohup uv run uvicorn demo.app:app \
  --port "$PORT" > var/uvicorn.log 2>&1 &
for _ in $(seq 120); do
  if curl -sf "localhost:$PORT/healthz" > /dev/null; then echo "up on :$PORT"; exit 0; fi
  sleep 0.5
done
echo "server did not come up; see var/uvicorn.log" >&2
exit 1
