#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
# 默认 8765，避免与 Codex 等占用 8000 的服务冲突；可 export TTO_API_PORT=9000 覆盖
PORT="${TTO_API_PORT:-8765}"
echo "API → http://127.0.0.1:${PORT}"
uvicorn api.main:app --reload --host 127.0.0.1 --port "$PORT"
