#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -d .venv ] && [ -z "${VIRTUAL_ENV:-}" ]; then
  source .venv/bin/activate
fi
python -m uvicorn web_app.api:app --host 127.0.0.1 --port "${PERFIL_WEB_PORT:-8000}"
