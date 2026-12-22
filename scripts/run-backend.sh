#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"

python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
