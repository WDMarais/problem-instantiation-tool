#!/usr/bin/env bash
# (Re)start this checkout's local demo server with drafts shown, and wait until
# it answers /healthz. It stops only its own server (var/server.pid), then takes
# the first free port in 8790–8799 (tools/dev/devport.py) and records it in
# var/server.port. Log: var/uvicorn.log.
#
#   tools/dev/server.sh          restart
#   tools/dev/server.sh stop     stop only
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p var

if [[ -f var/server.pid ]]; then
  pid=$(cat var/server.pid)
  if kill -0 "$pid" 2>/dev/null; then
    kill "$pid"
    for _ in $(seq 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.25; done
    if kill -0 "$pid" 2>/dev/null; then echo "server $pid did not stop" >&2; exit 1; fi
  fi
  rm -f var/server.pid var/server.port
fi
[[ "${1:-}" == "stop" ]] && { echo "stopped"; exit 0; }

PORT=$(uv run python tools/dev/devport.py free)
PIT_DRAFTS=1 PIT_GENERATION_TIMEOUT=10 nohup uv run uvicorn demo.app:app \
  --port "$PORT" > var/uvicorn.log 2>&1 &
echo $! > var/server.pid
echo "$PORT" > var/server.port
for _ in $(seq 120); do
  if curl -sf "localhost:$PORT/healthz" > /dev/null; then echo "up on :$PORT"; exit 0; fi
  sleep 0.5
done
echo "server did not come up; see var/uvicorn.log" >&2
exit 1
