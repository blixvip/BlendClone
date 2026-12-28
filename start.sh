#!/usr/bin/env bash
# macOS/Linux launcher. Mirrors start.ps1: create .venv, start the server once, open the browser.
set -eu
cd "$(dirname "$0")"

PORT=4331
URL="http://127.0.0.1:$PORT"
HEALTH="$URL/api/health"
PY=".venv/bin/python"
DEPS_STAMP=".venv/.deps-installed"

if ! command -v curl >/dev/null 2>&1; then
    echo "curl is required to check whether BlendClone is already running." >&2
    exit 1
fi

health_app() {
    # Prints the "app" field of /api/health, or nothing if the port does not answer.
    curl -s --max-time 2 "$HEALTH" | sed -n 's/.*"app" *: *"\([^"]*\)".*/\1/p' || true
}

open_browser() {
    if command -v open >/dev/null 2>&1; then
        open "$URL" >/dev/null 2>&1 || true
    elif command -v xdg-open >/dev/null 2>&1; then
        xdg-open "$URL" >/dev/null 2>&1 || true
    else
        echo "Open $URL in your browser."
    fi
}

if [ ! -x "$PY" ]; then
    python3.12 -m venv .venv || { echo "Install Python 3.12 (python3.12), then try again." >&2; exit 1; }
fi

# The stamp is written only after a successful install, so a failed install is retried on the next run.
if [ ! -f "$DEPS_STAMP" ] || [ requirements.lock.txt -nt "$DEPS_STAMP" ]; then
    "$PY" -m pip install -r requirements.lock.txt || { echo "Dependency installation failed." >&2; exit 1; }
    touch "$DEPS_STAMP"
fi

existing="$(health_app)"
if [ -n "$existing" ]; then
    if [ "$existing" != "blendremake" ]; then
        echo "Port $PORT belongs to another application." >&2
        exit 1
    fi
    open_browser
    exit 0
fi

mkdir -p logs
nohup "$PY" -m uvicorn app.server:app --host 127.0.0.1 --port "$PORT" \
    >logs/server.log 2>logs/server-error.log &

for _ in $(seq 1 30); do
    sleep 0.5
    if [ "$(health_app)" = "blendremake" ]; then
        open_browser
        exit 0
    fi
done

echo "BlendClone did not start. Check logs/server-error.log." >&2
exit 1
