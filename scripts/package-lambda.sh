#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$ROOT/build/lambda"
ZIP="$ROOT/build/lambda.zip"

if [[ "$(uname -s)" != Linux ]]; then
  echo "Build the Lambda zip on Linux, GitHub Actions, or Docker." >&2
  exit 1
fi

cd "$ROOT/frontend"
npm ci
npm run build

rm -rf "$BUILD" "$ZIP"
mkdir -p "$BUILD/static"

python -m pip install -r "$ROOT/backend/requirements.txt" -t "$BUILD"
cp -R "$ROOT/backend/app" "$BUILD/app"
cp -R "$ROOT/frontend/dist/." "$BUILD/static/"

find "$BUILD" -type d -name "__pycache__" -prune -exec rm -rf {} +
find "$BUILD" -type f -name "*.pyc" -delete

python - "$BUILD" "$ZIP" <<'PY'
import sys
import zipfile
from pathlib import Path

build = Path(sys.argv[1])
zip_path = Path(sys.argv[2])
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
    for path in build.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(build).as_posix())
print(f"Wrote {zip_path}")
PY
