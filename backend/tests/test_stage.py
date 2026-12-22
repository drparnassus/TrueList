"""Schema and file-error staging checks."""

from __future__ import annotations

from app.contracts.field_catalog import FIELD_CATALOG
from app.pipeline.stage import CsvImportStage


def _csv(text: str) -> bytes:
    return text.encode("utf-8")


def test_empty_file_is_rejected() -> None:
    result = CsvImportStage().stage(b"", "empty.csv", FIELD_CATALOG)
    assert result.rejected is True
    assert result.raw_records == []
    assert result.file_issues[0].error_type == "schema"


def test_missing_required_headers_reject_import() -> None:
    payload = _csv("address,city,state\n100 Example Street,Lakeside,IL\n")
    result = CsvImportStage().stage(payload, "missing.csv", FIELD_CATALOG)
    assert result.rejected is True
    assert "zip" in result.missing_required_headers
    assert "list_price" in result.missing_required_headers
    assert "source" in result.missing_required_headers
    assert result.raw_records == []


def test_duplicate_headers_reject_import() -> None:
    payload = _csv(
        "address,city,state,zip,list_price,source,Address\n"
        "100 Example Street,Lakeside,IL,60000,250000,County Records,dup\n"
    )
    result = CsvImportStage().stage(payload, "dup.csv", FIELD_CATALOG)
    assert result.rejected is True
    assert "address" in result.duplicate_headers


def test_extra_columns_are_retained_and_blank_rows_skipped() -> None:
    payload = _csv(
        "address,city,state,zip,list_price,source,notes\n"
        "100 Example Street,Lakeside,IL,60000,250000,County Records,keep-me\n"
        ",,,,,,\n"
        "200 Sample Avenue,Lakeside,IL,60000,255000,Partner Feed,\n"
    )
    result = CsvImportStage().stage(payload, "ok.csv", FIELD_CATALOG)
    assert result.rejected is False
    assert result.extra_headers == ("notes",)
    assert result.blank_rows_skipped == 1
    assert len(result.raw_records) == 2
    assert result.raw_records[0].extra_columns["notes"] == "keep-me"
    assert result.raw_records[0].raw_values["address"] == "100 Example Street"


def test_optional_headers_may_be_omitted() -> None:
    payload = _csv(
        "Address, City, State, ZIP, List_Price, Source\n"
        "100 Example Street,Lakeside,il,60000,250000,County Records\n"
    )
    result = CsvImportStage().stage(payload, "minimal.csv", FIELD_CATALOG)
    assert result.rejected is False
    assert result.raw_records[0].raw_values["beds"] is None
    assert result.raw_records[0].raw_values["state"] == "il"
