#!/usr/bin/env bash
# 启动 FastAPI 服务
set -euo pipefail

cd "$(dirname "$0")/.."

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-1}"

if [ "${APP_ENV:-development}" = "production" ]; then
    echo "[prod] launching uvicorn with ${WORKERS} workers"
    exec uv run uvicorn app.main:app --host "${HOST}" --port "${PORT}" --workers "${WORKERS}"
else
    echo "[dev] launching uvicorn with reload"
    exec uv run uvicorn app.main:app --host "${HOST}" --port "${PORT}" --reload
fi
