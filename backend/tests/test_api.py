"""API persistence: import isolation, review actions, export, and refresh."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.contracts.api import API_ROUTES, EXPORT_CSV_COLUMNS
from app.contracts.field_catalog import REQUIRED_HEADERS
from app.db import configure_engine, init_db
from app.main import app


def _csv_bytes(rows: list[dict[str, str]], headers: list[str] | None = None) -> bytes:
    fieldnames = headers or [
        "address",
        "city",
        "state",
        "zip",
        "property_type",
        "beds",
        "baths",
        "sqft",
        "year_built",
        "lot_sqft",
        "list_price",
        "status",
        "source",
        "listed_date",
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def _clean_row(**overrides: str) -> dict[str, str]:
    row = {
        "address": "18 Willow Avenue",
        "city": "Lakeside",
        "state": "IL",
        "zip": "60000",
        "property_type": "Single Family",
        "beds": "3",
        "baths": "2",
        "sqft": "1600",
        "year_built": "1998",
        "lot_sqft": "7000",
        "list_price": "250000",
        "status": "Active",
        "source": "County Records",
        "listed_date": "2020-05-17",
    }
    row.update(overrides)
    return row


@pytest.fixture
def client(tmp_path, monkeypatch) -> Iterator[TestClient]:
    db_path = tmp_path / "api.db"
    url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    configure_engine(url)
    init_db()
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, content: bytes, filename: str = "listings.csv"):
    return client.post(
        "/api/imports",
        files={"file": (filename, content, "text/csv")},
    )


def test_product_routes_are_registered() -> None:
    paths = app.openapi()["paths"]
    for method, path in API_ROUTES:
        assert path in paths
        assert method.lower() in paths[path]


def test_upload_stages_file_and_returns_report(client: TestClient) -> None:
    response = _upload(client, _csv_bytes([_clean_row()]))
    assert response.status_code == 200
    created = response.json()
    assert created["status"] == "completed"
    detail = client.get(f"/api/imports/{created['id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["report"] is not None
    assert body["report"]["rows_arrived"] == 1
    assert body["report"]["trusted_count"] >= 1
    assert body["report"]["quality"]["score"] >= 0
    assert body["report"]["quality_by_source"]
    listed = client.get("/api/imports")
    assert listed.status_code == 200
    assert listed.json()["page"]["total"] == 1


def test_bad_headers_leave_canonical_rows_unchanged(client: TestClient) -> None:
    first = _upload(client, _csv_bytes([_clean_row()]))
    assert first.status_code == 200
    before = client.get("/api/properties").json()
    assert before["page"]["total"] == 1
    property_id = before["items"][0]["id"]

    bad_headers = [name for name in REQUIRED_HEADERS if name != "address"]
    failed = _upload(
        client,
        _csv_bytes([{"city": "Lakeside", "state": "IL", "zip": "60000", "list_price": "1", "source": "County Records"}], headers=bad_headers),
        filename="bad.csv",
    )
    assert failed.status_code == 400
    after = client.get("/api/properties").json()
    assert after["page"]["total"] == 1
    assert after["items"][0]["id"] == property_id
    history = client.get("/api/imports").json()
    assert history["page"]["total"] == 2
    failed_imports = [item for item in history["items"] if item["status"] == "failed_schema"]
    assert len(failed_imports) == 1


def test_review_actions_persist(client: TestClient) -> None:
    response = _upload(client, _csv_bytes([_clean_row(address="")]))
    assert response.status_code == 200
    items = client.get("/api/review-items", params={"status": "open"}).json()["items"]
    assert items
    item_id = items[0]["id"]
    edited = client.post(
        f"/api/review-items/{item_id}/edit",
        json={"values": {"address": "44 Maple Street"}, "reason": "Filled the missing street."},
    )
    assert edited.status_code == 200
    assert edited.json()["item"]["status"] == "edited"

    again = client.get("/api/review-items", params={"status": "edited"}).json()["items"]
    assert any(item["id"] == item_id for item in again)

    remaining = client.get("/api/review-items", params={"status": "open"}).json()["items"]
    if remaining:
        approved = client.post(f"/api/review-items/{remaining[0]['id']}/approve", json={"reason": "Looks usable."})
        assert approved.status_code == 200
        assert approved.json()["item"]["status"] == "approved"


def test_export_returns_trusted_csv(client: TestClient) -> None:
    uploaded = _upload(client, _csv_bytes([_clean_row()]))
    assert uploaded.status_code == 200
    export = client.get("/api/exports/properties.csv")
    assert export.status_code == 200
    assert "text/csv" in export.headers["content-type"]
    reader = csv.DictReader(io.StringIO(export.text))
    assert reader.fieldnames == list(EXPORT_CSV_COLUMNS)
    rows = list(reader)
    assert len(rows) == 1
    assert rows[0]["address"]
    assert rows[0]["city"]


def test_persistence_survives_new_session(client: TestClient, tmp_path, monkeypatch) -> None:
    uploaded = _upload(client, _csv_bytes([_clean_row(address="90 Cedar Court")]))
    assert uploaded.status_code == 200
    import_id = uploaded.json()["id"]
    properties = client.get("/api/properties").json()["items"]
    assert properties
    property_id = properties[0]["id"]

    db_path = tmp_path / "api.db"
    url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    configure_engine(url)
    with TestClient(app) as refreshed:
        detail = refreshed.get(f"/api/imports/{import_id}")
        assert detail.status_code == 200
        prop = refreshed.get(f"/api/properties/{property_id}")
        assert prop.status_code == 200
        assert prop.json()["audit_timeline"]


def test_rules_are_read_only(client: TestClient) -> None:
    response = client.get("/api/rules")
    assert response.status_code == 200
    body = response.json()
    assert body["read_only"] is True
    assert body["pack"]["rules"]


def test_cluster_detail_is_available_after_duplicate_import(client: TestClient) -> None:
    response = _upload(
        client,
        _csv_bytes(
            [
                _clean_row(address="12 Pine St.", source="County Records"),
                _clean_row(address="12 pine street", source="Partner Feed"),
            ]
        ),
    )
    assert response.status_code == 200
    properties = client.get("/api/properties").json()["items"]
    assert properties
    detail = client.get(f"/api/properties/{properties[0]['id']}").json()
    assert detail["cluster_id"]
    cluster = client.get(f"/api/clusters/{detail['cluster_id']}")
    assert cluster.status_code == 200
    assert len(cluster.json()["members"]) == 2
