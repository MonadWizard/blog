#!/usr/bin/env bash
# Runs the Bangla audio generator (edge-tts by default; TTS_ENGINE=gemini for Gemini).
# Prefers a project virtualenv (.venv) if present, else system python3.
set -euo pipefail
cd "$(dirname "$0")/.."

# GEMINI_API_KEY etc. from the gitignored .env, when present
if [ -f .env ]; then set -a; . ./.env; set +a; fi

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi

exec "$PY" scripts/generate_audio.py "$@"
