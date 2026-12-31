#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v npm >/dev/null || { echo "Install Node.js 22 with npm first."; exit 1; }
if [[ ! -x .venv/bin/python ]]; then
  if command -v uv >/dev/null; then
    uv venv --seed --python "${PYTHON:-3.12}" .venv
  else
    "${PYTHON:-python3}" -c 'import sys; assert sys.version_info >= (3,10), "Set PYTHON to Python 3.10+"'
    "${PYTHON:-python3}" -m venv .venv
  fi
fi
.venv/bin/python -m pip install -r requirements.txt
npm ci --ignore-scripts --no-audit --no-fund
.venv/bin/python -B scripts/doctor.py
