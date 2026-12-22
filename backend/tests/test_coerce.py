"""Coercion coverage: currency, units, separators, casing, whitespace, dates, ZIP."""

from __future__ import annotations

from app.contracts.enums import DateParseOutcome, ZipClass
from tests.helpers import coerce_records, raw_record


def test_money_currency_separators_and_trailing_decimals() -> None:
    result = coerce_records(raw_record(list_price=" $1,250.00 "))
    record = result.records[0]
    assert record.working_values["list_price"] == 1250.0
    assert any(issue.field == "list_price" and issue.error_type == "coercion" for issue in record.issues)
    assert any(event.field == "list_price" for event in result.audit_events)


def test_area_units_and_thousands_separators() -> None:
    result = coerce_records(raw_record(sqft="1,850 sq ft"))
    assert result.records[0].working_values["sqft"] == 1850.0


def test_whitespace_and_source_casing() -> None:
    result = coerce_records(
        raw_record(address="  100   Example   Street  ", source="  county_records ")
    )
    record = result.records[0]
    assert record.working_values["address"] == "100 Example Street"
    assert record.working_values["source"] == "County Records"
    assert record.source_normalized == "County Records"


def test_enum_labels_normalize_by_case_spacing_and_punctuation() -> None:
    result = coerce_records(raw_record(property_type="single-family", status="ACTIVE"))
    record = result.records[0]
    assert record.working_values["property_type"] == "Single Family"
    assert record.working_values["status"] == "Active"


def test_iso_date_is_unambiguous() -> None:
    result = coerce_records(raw_record(listed_date="2021-04-09"))
    record = result.records[0]
    assert record.working_values["listed_date"] == "2021-04-09"
    assert record.date_outcomes["listed_date"] == DateParseOutcome.PARSED


def test_forced_dmy_when_day_component_exceeds_twelve() -> None:
    result = coerce_records(raw_record(listed_date="17/05/2021"))
    record = result.records[0]
    assert record.working_values["listed_date"] == "2021-05-17"
    assert record.date_outcomes["listed_date"] == DateParseOutcome.FORCED_DMY


def test_forced_mdy_when_day_component_exceeds_twelve() -> None:
    result = coerce_records(raw_record(listed_date="05/17/2021"))
    record = result.records[0]
    assert record.working_values["listed_date"] == "2021-05-17"
    assert record.date_outcomes["listed_date"] == DateParseOutcome.FORCED_MDY


def test_ambiguous_date_is_not_guessed() -> None:
    result = coerce_records(raw_record(listed_date="05/06/2021"))
    record = result.records[0]
    assert record.working_values["listed_date"] == "05/06/2021"
    assert record.date_outcomes["listed_date"] == DateParseOutcome.AMBIGUOUS


def test_impossible_date_stays_unresolved() -> None:
    result = coerce_records(raw_record(listed_date="2021-02-30"))
    record = result.records[0]
    assert record.date_outcomes["listed_date"] == DateParseOutcome.IMPOSSIBLE


def test_zip_five_digit_and_zip_plus_four() -> None:
    five = coerce_records(raw_record(zip="60000")).records[0]
    plus4 = coerce_records(raw_record(zip="60000-1234")).records[0]
    assert five.working_values["zip"] == "60000"
    assert five.zip_class == ZipClass.FIVE_DIGIT
    assert plus4.working_values["zip"] == "60000"
    assert plus4.zip_class == ZipClass.ZIP_PLUS_4
    assert plus4.original_values["zip"] == "60000-1234"


def test_missing_zip_is_classified_missing() -> None:
    record = coerce_records(raw_record(zip="  ")).records[0]
    assert record.working_values["zip"] is None
    assert record.zip_class == ZipClass.MISSING


def test_truncated_and_wrong_length_zip_classes() -> None:
    truncated = coerce_records(raw_record(zip="600")).records[0]
    wrong = coerce_records(raw_record(zip="600001")).records[0]
    assert truncated.zip_class == ZipClass.TRUNCATED
    assert wrong.zip_class == ZipClass.WRONG_LENGTH


def test_inbound_ids_are_stored_and_not_used_as_record_key() -> None:
    record = coerce_records(raw_record(id="PROP-9", record_id="ROW-9")).records[0]
    assert record.inbound_id == "PROP-9"
    assert record.inbound_record_id == "ROW-9"
    assert record.record_key == "row-1"
