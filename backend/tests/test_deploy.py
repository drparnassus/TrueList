"""Lambda packaging and one-URL SPA serving checks."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import spa_root


def test_health_still_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_spa_is_served_when_built(client: TestClient) -> None:
    root = spa_root()
    if root is None:
        pytest.skip("SPA build is not present")

    index = client.get("/")
    assert index.status_code == 200
    assert "text/html" in index.headers["content-type"]
    assert 'id="root"' in index.text

    favicon = client.get("/favicon.svg")
    assert favicon.status_code == 200

    asset = next((root / "assets").glob("*"), None)
    assert asset is not None
    asset_response = client.get(f"/assets/{asset.name}")
    assert asset_response.status_code == 200


def test_lambda_handler_serves_health(client: TestClient) -> None:
    from app.lambda_handler import handler

    event = {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": "/health",
        "rawQueryString": "",
        "headers": {"host": "example.lambda-url.us-east-1.on.aws"},
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "example",
            "domainName": "example.lambda-url.us-east-1.on.aws",
            "domainPrefix": "example",
            "http": {
                "method": "GET",
                "path": "/health",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "pytest",
            },
            "requestId": "test-request",
            "routeKey": "$default",
            "stage": "$default",
            "time": "22/Dec/2026:00:00:00 +0000",
            "timeEpoch": 1797897600,
        },
        "isBase64Encoded": False,
    }
    result = handler(event, None)
    assert result["statusCode"] == 200
    assert '"status": "ok"' in result["body"] or '"status":"ok"' in result["body"]
