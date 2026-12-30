#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null 2>&1; then
    uv sync --frozen --no-dev --system-certs
  else
    echo 'Install uv and Python 3.12, or create .venv and install requirements.txt.' >&2
    exit 1
  fi
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
exec .venv/bin/python -m uvicorn atlas.app:app --host 127.0.0.1 --port "${PORT:-8765}" --no-access-log --no-proxy-headers

