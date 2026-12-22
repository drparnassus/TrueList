"""TrueList FastAPI application.

Product routes are added by later agents. This scaffold exposes GET /health
for local and deploy checks.
"""

from fastapi import FastAPI

app = FastAPI(title="TrueList")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
