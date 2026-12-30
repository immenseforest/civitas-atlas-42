#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
uv sync --frozen --system-certs
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -m pytest -q "$@"

