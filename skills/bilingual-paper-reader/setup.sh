#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v npm >/dev/null || { echo "Install Node.js 22 with npm first."; exit 1; }
deps=(-r requirements.txt)
case "${1:-}" in
  --test) deps+=(reportlab) ;;
  "") ;;
  *) echo "Usage: bash setup.sh [--test]" >&2; exit 2 ;;
esac
if command -v uv >/dev/null && [[ "${USE_UV:-1}" != 0 ]]; then
  [[ -x .venv/bin/python ]] || uv venv --python "${PYTHON:-3.12}" .venv
  uv pip install --python .venv/bin/python "${deps[@]}"
else
  if [[ ! -x .venv/bin/python ]]; then
    "${PYTHON:-python3}" -c 'import sys; assert sys.version_info >= (3,10), "Set PYTHON to Python 3.10+"'
    "${PYTHON:-python3}" -m venv .venv
  fi
  .venv/bin/python -m pip --version >/dev/null 2>&1 || .venv/bin/python -m ensurepip
  .venv/bin/python -m pip install "${deps[@]}"
fi
npm ci --ignore-scripts --no-audit --no-fund
.venv/bin/python -B scripts/doctor.py
