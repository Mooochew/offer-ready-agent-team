#!/usr/bin/env bash
# Thin wrapper: scripts/smoke_web.py does the work (so it also runs from PowerShell).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -x .venv/Scripts/python ] || [ -x .venv/Scripts/python.exe ]; then
  PY=.venv/Scripts/python
else
  PY=.venv/bin/python
fi
exec "$PY" scripts/smoke_web.py "$@"
