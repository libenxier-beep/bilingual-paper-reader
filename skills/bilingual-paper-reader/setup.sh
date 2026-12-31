#!/usr/bin/env bash
# Compatibility entry for existing macOS/Linux instructions.
set -eu
cd "$(dirname "$0")"
if [[ -x .venv/bin/python ]]; then exec .venv/bin/python -B scripts/setup.py "$@"; fi
if [[ -n "${PYTHON:-}" ]]; then exec "$PYTHON" -B scripts/setup.py "$@"; fi
if command -v uv >/dev/null && [[ "${USE_UV:-1}" != 0 ]]; then
  exec uv run --no-project --python 3.12 python -B scripts/setup.py "$@"
fi
exec python3 -B scripts/setup.py "$@"
