#!/usr/bin/env bash
# VoicePilot AI – one-command start on macOS / Linux. Node.js is not needed (UI is pre-built).
set -e
cd "$(dirname "$0")/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  ./.venv/bin/pip install --upgrade pip
  ./.venv/bin/pip install -r requirements.txt
fi
[ -f .env ] || cp .env.example .env
echo "Desktop: http://localhost:8000   Phone (same Wi-Fi): http://$(hostname -I 2>/dev/null | awk '{print $1}'):8000"
exec ./.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
