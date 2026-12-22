"""Scaffold check: the health route is up before product routes exist."""

from fastapi.testclient import TestClient

from app.db import configure_engine, init_db
from app.main import app


def test_health_returns_ok(tmp_path, monkeypatch) -> None:
    url = f"sqlite:///{(tmp_path / 'health.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    configure_engine(url)
    init_db()
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
