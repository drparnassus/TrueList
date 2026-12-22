"""API persistence: import isolation, review actions, export, and refresh."""

from __future__ import annotations

import csv
import io

from fastapi.testclient import TestClient

from app.contracts.api import API_ROUTES, EXPORT_CSV_COLUMNS
from app.contracts.field_catalog import REQUIRED_HEADERS
from app.db import configure_engine
from app.main import app
from tests.helpers import clean_row, csv_bytes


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
    response = _upload(client, csv_bytes([clean_row()]))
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
    first = _upload(client, csv_bytes([clean_row()]))
    assert first.status_code == 200
    before = client.get("/api/properties").json()
    assert before["page"]["total"] == 1
    property_id = before["items"][0]["id"]

    bad_headers = [name for name in REQUIRED_HEADERS if name != "address"]
    failed = _upload(
        client,
        csv_bytes([{"city": "Lakeside", "state": "IL", "zip": "60000", "list_price": "1", "source": "County Records"}], headers=bad_headers),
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
    response = _upload(client, csv_bytes([clean_row(address="")]))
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
    uploaded = _upload(client, csv_bytes([clean_row()]))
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
    uploaded = _upload(client, csv_bytes([clean_row(address="90 Cedar Court")]))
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


def test_field_conflict_approve_keeps_canonical_values(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes(
            [
                clean_row(
                    address="18 Cedar St.",
                    list_price="240000",
                    listed_date="2020-05-17",
                    source="County Records",
                ),
                clean_row(
                    address="18 cedar street",
                    list_price="265000",
                    listed_date="2020-06-01",
                    source="Partner Feed",
                ),
            ]
        ),
    )
    assert response.status_code == 200
    items = client.get("/api/review-items", params={"status": "open", "kind": "field_conflict"}).json()["items"]
    assert items
    property_id = items[0]["property_id"]
    before = client.get(f"/api/properties/{property_id}").json()
    assert before["trusted"] is False
    assert before["address"]
    assert before["list_price"] == 265000.0
    approved = client.post(
        f"/api/review-items/{items[0]['id']}/approve",
        json={"reason": "Accepted the proposed listing values."},
    )
    assert approved.status_code == 200
    after = client.get(f"/api/properties/{property_id}").json()
    assert after["trusted"] is True
    assert after["address"]
    assert after["list_price"] == 265000.0
    export = client.get("/api/exports/properties.csv")
    rows = list(csv.DictReader(io.StringIO(export.text)))
    exported = next(row for row in rows if row["id"] == property_id)
    assert exported["address"]
    assert exported["list_price"]


def test_ambiguous_date_approve_requires_an_edit(client: TestClient) -> None:
    response = _upload(client, csv_bytes([clean_row(listed_date="03-04-2020")]))
    assert response.status_code == 200
    items = client.get("/api/review-items", params={"status": "open", "kind": "ambiguous_date"}).json()["items"]
    assert items
    blocked = client.post(
        f"/api/review-items/{items[0]['id']}/approve",
        json={"reason": "Looks fine."},
    )
    assert blocked.status_code == 400
    edited = client.post(
        f"/api/review-items/{items[0]['id']}/edit",
        json={"values": {"listed_date": "2020-04-03"}, "reason": "Confirmed the listing date."},
    )
    assert edited.status_code == 200
    property_id = edited.json()["property_id"] or items[0]["property_id"]
    detail = client.get(f"/api/properties/{property_id}").json()
    assert detail["listed_date"] == "2020-04-03"


def test_ambiguous_date_approve_ignores_a_sibling_iso_date(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes(
            [
                clean_row(address="18 Cedar Street", listed_date="2020-04-03", source="County Records"),
                clean_row(address="18 Cedar Street", listed_date="03-04-2020", source="Partner Feed"),
            ]
        ),
    )
    assert response.status_code == 200
    items = client.get("/api/review-items", params={"status": "open", "kind": "ambiguous_date"}).json()["items"]
    assert items
    property_id = items[0]["property_id"]
    assert property_id
    detail = client.get(f"/api/properties/{property_id}").json()
    assert detail["listed_date"] == "2020-04-03"
    blocked = client.post(
        f"/api/review-items/{items[0]['id']}/approve",
        json={"reason": "Looks fine."},
    )
    assert blocked.status_code == 400
    edited = client.post(
        f"/api/review-items/{items[0]['id']}/edit",
        json={"values": {"listed_date": "2020-04-03"}, "reason": "Confirmed the listing date."},
    )
    assert edited.status_code == 200


def test_report_after_counts_drop_resolved_coercion(client: TestClient) -> None:
    response = _upload(client, csv_bytes([clean_row(list_price="$250,000")]))
    assert response.status_code == 200
    report = client.get(f"/api/imports/{response.json()['id']}").json()["report"]
    assert report["counts_before"]["coercion"] >= 1
    assert report["counts_after"]["coercion"] == 0


def test_review_edit_keeps_sibling_zip_and_date_state(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes(
            [
                clean_row(address="10 Oak Street", listed_date="03-04-2020", zip="60000"),
                clean_row(address="22 Pine Street", listed_date="2020-05-17", zip="1234"),
            ]
        ),
    )
    assert response.status_code == 200
    date_items = client.get("/api/review-items", params={"status": "open", "kind": "ambiguous_date"}).json()["items"]
    assert date_items
    properties = client.get("/api/properties", params={"limit": 50}).json()["items"]
    zip_property_id = next(item["id"] for item in properties if item["address"] == "22 Pine Street")
    edited = client.post(
        f"/api/review-items/{date_items[0]['id']}/edit",
        json={"values": {"listed_date": "2020-04-03"}, "reason": "Confirmed the listing date."},
    )
    assert edited.status_code == 200
    zip_property = client.get(f"/api/properties/{zip_property_id}").json()
    cluster = zip_property["cluster"]
    assert cluster is not None
    zip_issues = [
        issue
        for member in cluster["members"]
        for issue in member["issues"]
        if issue["field"] == "zip"
    ]
    assert zip_issues
    date_property = client.get(f"/api/properties/{edited.json()['property_id']}").json()
    date_cluster = date_property["cluster"]
    assert date_cluster is not None
    assert all(member["disposition"] != "working" or member["working_values"].get("listed_date") == "2020-04-03" for member in date_cluster["members"])


def test_review_edit_leaves_other_open_items_pending(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes(
            [
                clean_row(address="10 Oak Street", listed_date="03-04-2020"),
                clean_row(address="22 Pine Street", listed_date="04-05-2020"),
            ]
        ),
    )
    assert response.status_code == 200
    items = client.get("/api/review-items", params={"status": "open", "kind": "ambiguous_date"}).json()["items"]
    assert len(items) == 2
    edited = client.post(
        f"/api/review-items/{items[0]['id']}/edit",
        json={"values": {"listed_date": "2020-04-03"}, "reason": "Confirmed the listing date."},
    )
    assert edited.status_code == 200
    remaining = client.get("/api/review-items", params={"status": "open", "kind": "ambiguous_date"}).json()["items"]
    assert len(remaining) == 1
    leftover = client.get(f"/api/properties/{remaining[0]['property_id']}").json()
    assert leftover["trusted"] is False
    assert any(member["disposition"] == "pending_review" for member in leftover["cluster"]["members"])
    leftover_issues = [
        issue
        for member in leftover["cluster"]["members"]
        for issue in member["issues"]
        if issue["field"] == "listed_date"
    ]
    assert leftover_issues


def test_review_edit_keeps_identity_issues_on_clustered_rows(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes(
            [
                clean_row(address="18 Cedar Street", listed_date="03-04-2020", source="County Records"),
                clean_row(address="18 Cedar Street", listed_date="2020-05-17", source="Partner Feed"),
            ]
        ),
    )
    assert response.status_code == 200
    items = client.get("/api/review-items", params={"status": "open", "kind": "ambiguous_date"}).json()["items"]
    assert items
    edited = client.post(
        f"/api/review-items/{items[0]['id']}/edit",
        json={"values": {"listed_date": "2020-04-03"}, "reason": "Confirmed the listing date."},
    )
    assert edited.status_code == 200
    property_id = edited.json()["property_id"] or items[0]["property_id"]
    detail = client.get(f"/api/properties/{property_id}").json()
    identity_issues = [
        issue
        for member in detail["cluster"]["members"]
        for issue in member["issues"]
        if issue["error_type"] == "identity"
    ]
    assert identity_issues


def test_import_list_uses_live_open_review_count(client: TestClient) -> None:
    uploaded = _upload(client, csv_bytes([clean_row(listed_date="03-04-2020")]))
    assert uploaded.status_code == 200
    listed = client.get("/api/imports").json()["items"][0]
    assert listed["review_open_count"] >= 1
    items = client.get("/api/review-items", params={"status": "open"}).json()["items"]
    edited = client.post(
        f"/api/review-items/{items[0]['id']}/edit",
        json={"values": {"listed_date": "2020-04-03"}, "reason": "Confirmed the listing date."},
    )
    assert edited.status_code == 200
    listed_after = client.get("/api/imports").json()["items"][0]
    detail = client.get(f"/api/imports/{uploaded.json()['id']}").json()
    assert listed_after["review_open_count"] == detail["report"]["review_open_count"]
    assert listed_after["review_open_count"] < listed["review_open_count"]


def test_later_import_closes_stale_reviews_for_rewritten_properties(client: TestClient) -> None:
    first = _upload(
        client,
        csv_bytes([clean_row(address="44 Maple Street", listed_date="03-04-2020")]),
    )
    assert first.status_code == 200
    open_before = client.get("/api/review-items", params={"status": "open"}).json()["items"]
    assert open_before
    second = _upload(
        client,
        csv_bytes([clean_row(address="44 Maple Street", listed_date="2020-04-03")]),
    )
    assert second.status_code == 200
    open_after = client.get("/api/review-items", params={"status": "open"}).json()["items"]
    stale_ids = {item["id"] for item in open_before}
    assert not any(item["id"] in stale_ids for item in open_after)


def test_cluster_detail_is_available_after_duplicate_import(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes(
            [
                clean_row(address="12 Pine St.", source="County Records"),
                clean_row(address="12 pine street", source="Partner Feed"),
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


def _assert_held_out_of_export(client: TestClient, address: str, field: str) -> None:
    items = client.get(
        "/api/review-items",
        params={"status": "open", "kind": "suspicious_value"},
    ).json()["items"]
    assert any(item["field"] == field for item in items)
    properties = client.get("/api/properties", params={"limit": 50}).json()["items"]
    held = next(item for item in properties if item["address"] == address)
    assert held["trusted"] is False
    export = client.get("/api/exports/properties.csv")
    rows = list(csv.DictReader(io.StringIO(export.text)))
    assert not any(row["id"] == held["id"] for row in rows)


def test_money_bound_goes_to_review_and_stays_out_of_export(client: TestClient) -> None:
    response = _upload(client, csv_bytes([clean_row(address="31 Oak Street", list_price="5000")]))
    assert response.status_code == 200
    _assert_held_out_of_export(client, "31 Oak Street", "list_price")


def test_area_bound_goes_to_review_and_stays_out_of_export(client: TestClient) -> None:
    response = _upload(client, csv_bytes([clean_row(address="32 Oak Street", sqft="50")]))
    assert response.status_code == 200
    _assert_held_out_of_export(client, "32 Oak Street", "sqft")


def test_ratio_check_goes_to_review_and_stays_out_of_export(client: TestClient) -> None:
    response = _upload(
        client,
        csv_bytes([clean_row(address="33 Oak Street", list_price="250000", arv_estimate="20000")]),
    )
    assert response.status_code == 200
    _assert_held_out_of_export(client, "33 Oak Street", "list_price")


def test_truncated_zip_goes_to_review_and_stays_out_of_export(client: TestClient) -> None:
    response = _upload(client, csv_bytes([clean_row(address="22 Pine Street", zip="1234")]))
    assert response.status_code == 200
    items = client.get(
        "/api/review-items",
        params={"status": "open", "kind": "suspicious_value"},
    ).json()["items"]
    zip_items = [item for item in items if item["field"] == "zip"]
    assert zip_items
    properties = client.get("/api/properties", params={"limit": 50}).json()["items"]
    zip_property = next(item for item in properties if item["address"] == "22 Pine Street")
    assert zip_property["trusted"] is False
    export = client.get("/api/exports/properties.csv")
    rows = list(csv.DictReader(io.StringIO(export.text)))
    assert not any(row["id"] == zip_property["id"] for row in rows)
