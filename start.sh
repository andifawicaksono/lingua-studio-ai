#!/usr/bin/env bash
# start.sh — Starts backend (FastAPI) and frontend (Next.js) together.
# Press Ctrl+C to stop both.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
    echo ""
    echo "Stopping servers..."
    [[ -n "$BACKEND_PID" ]]  && kill "$BACKEND_PID"  2>/dev/null || true
    [[ -n "$FRONTEND_PID" ]] && kill "$FRONTEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID"  2>/dev/null || true
    wait "$FRONTEND_PID" 2>/dev/null || true
    echo "Done."
    exit 0
}

trap cleanup SIGINT SIGTERM

# ── Backend ──────────────────────────────────────────────────────────────────

echo "Starting FastAPI backend on http://localhost:8000 ..."

if [[ -d "$BACKEND_DIR/.venv" ]]; then
    PYTHON="$BACKEND_DIR/.venv/bin/python"
else
    PYTHON="python"
fi

(
    cd "$BACKEND_DIR"
    "$PYTHON" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
) &
BACKEND_PID=$!

# ── Frontend ─────────────────────────────────────────────────────────────────

echo "Starting Next.js frontend on http://localhost:3000 ..."

(
    cd "$FRONTEND_DIR"
    npm run dev
) &
FRONTEND_PID=$!

# ── Ready ─────────────────────────────────────────────────────────────────────

echo ""
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:3000"
echo "  API docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop."
echo ""

wait "$BACKEND_PID" "$FRONTEND_PID"
