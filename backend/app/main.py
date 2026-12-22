"""TrueList FastAPI application.

Product routes follow the frozen API contract. GET /health remains for
local and deploy checks. When a built SPA is present, FastAPI also serves
it so Lambda can expose one Function URL.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


def spa_root() -> Path | None:
    """Return the built SPA directory when it is packaged or built locally."""
    here = Path(__file__).resolve()
    candidates = (
        here.parent.parent / "static",
        here.parents[2] / "frontend" / "dist",
    )
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate
    return None


app = FastAPI(title="TrueList", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


_SPA_ROOT = spa_root()
if _SPA_ROOT is not None:
    _ASSETS = _SPA_ROOT / "assets"
    if _ASSETS.is_dir():
        app.mount("/assets", StaticFiles(directory=_ASSETS), name="spa-assets")

    @app.get("/")
    def spa_index() -> FileResponse:
        return FileResponse(_SPA_ROOT / "index.html")

    @app.get("/{file_path:path}")
    def spa_file(file_path: str) -> FileResponse:
        root = _SPA_ROOT.resolve()
        candidate = (root / file_path).resolve()
        if candidate.is_file() and root in candidate.parents:
            return FileResponse(candidate)
        if file_path.startswith("api/") or file_path == "health":
            raise HTTPException(status_code=404, detail="Not found")
        return FileResponse(_SPA_ROOT / "index.html")
