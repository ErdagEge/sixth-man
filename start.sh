#!/usr/bin/env bash
# Starts the Sixth Man backend and frontend together, then opens the app.
# Press Ctrl+C to stop both.
#   NO_BROWSER=1 ./start.sh   starts everything without opening a browser tab.

set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"

fail() { echo "ERROR: $*" >&2; exit 1; }

command -v uv  >/dev/null || fail "uv is not installed. Install it with: brew install uv"
command -v npm >/dev/null || fail "Node.js/npm is not installed. Install it from https://nodejs.org"

# First run: create .env from the template (values can stay empty until phase 3).
if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

# Read ports from .env (fall back to defaults).
BACKEND_PORT="$(grep -E '^BACKEND_PORT=' .env | cut -d= -f2 || true)"
FRONTEND_PORT="$(grep -E '^FRONTEND_PORT=' .env | cut -d= -f2 || true)"
export BACKEND_PORT="${BACKEND_PORT:-8000}"
export FRONTEND_PORT="${FRONTEND_PORT:-5173}"

for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
  if lsof -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    fail "Port $port is already in use. Is the app already running in another window? Stop it, or change the port in .env."
  fi
done

echo "Installing/updating dependencies (fast when nothing changed)..."
(cd backend && uv sync --quiet) || fail "Backend dependency install failed (see above)."
(cd frontend && npm install --silent --no-fund --no-audit) || fail "Frontend dependency install failed (see above)."

pids=()
cleanup() {
  echo
  echo "Stopping..."
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

(cd backend && exec uv run uvicorn app.main:app --reload --host 127.0.0.1 --port "$BACKEND_PORT") &
pids+=($!)
(cd frontend && exec npm run dev --silent) &
pids+=($!)

URL="http://localhost:$FRONTEND_PORT"
echo "Waiting for the app to start..."
started=0
for _ in $(seq 1 60); do
  if curl -fsS "$URL" >/dev/null 2>&1 && curl -fsS "http://127.0.0.1:$BACKEND_PORT/api/health" >/dev/null 2>&1; then
    started=1
    echo
    echo "Sixth Man is running at $URL  (press Ctrl+C to stop)"
    [[ "${NO_BROWSER:-}" == "1" ]] || open "$URL"
    break
  fi
  sleep 0.5
done
if [[ "$started" == "0" ]]; then
  echo "WARNING: the app did not answer within 30 seconds. Check the messages above for errors."
fi

wait
