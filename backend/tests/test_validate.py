"""Missing vs invalid vs suspicious, outliers, and pack-driven thresholds."""

from __future__ import annotations

from app.contracts.enums import Disposition, ErrorType
from app.contracts.rule_pack import RulePack
from app.rules.loader import load_default_rule_pack
from tests.helpers import coerce_and_validate, coerce_records, raw_record, validate_records


def _issue_types(record, field: str) -> set[str]:
    return {issue.error_type for issue in record.issues if issue.field == field}


def test_missing_required_is_missing_not_invalid() -> None:
    _, validated = coerce_and_validate(raw_record(address="   "))
    record = validated.records[0]
    assert ErrorType.MISSING in _issue_types(record, "address")
    assert ErrorType.INVALID not in _issue_types(record, "address")
    assert record.disposition == Disposition.PENDING_REVIEW
    assert any(item.kind == "missing_required" for item in validated.review_item_drafts)


def test_unparsable_price_is_invalid_not_missing() -> None:
    _, validated = coerce_and_validate(raw_record(list_price="not-a-price"))
    record = validated.records[0]
    assert ErrorType.INVALID in _issue_types(record, "list_price")
    assert ErrorType.MISSING not in _issue_types(record, "list_price")
    assert record.disposition == Disposition.PENDING_REVIEW


def test_missing_zip_is_missing_not_invalid() -> None:
    _, validated = coerce_and_validate(raw_record(zip=None))
    record = validated.records[0]
    assert ErrorType.MISSING in _issue_types(record, "zip")
    assert ErrorType.INVALID not in _issue_types(record, "zip")
    assert ErrorType.SUSPICIOUS not in _issue_types(record, "zip")


def test_truncated_zip_is_suspicious_wrong_length_is_invalid() -> None:
    _, truncated = coerce_and_validate(raw_record(zip="600"))
    _, wrong = coerce_and_validate(raw_record(zip="600001"))
    truncated_record = truncated.records[0]
    assert ErrorType.SUSPICIOUS in _issue_types(truncated_record, "zip")
    assert ErrorType.INVALID not in _issue_types(truncated_record, "zip")
    assert truncated_record.disposition == Disposition.PENDING_REVIEW
    assert any(
        item.kind == "suspicious_value" and item.field == "zip"
        for item in truncated.review_item_drafts
    )
    assert ErrorType.INVALID in _issue_types(wrong.records[0], "zip")


def test_ambiguous_date_goes_to_review() -> None:
    _, validated = coerce_and_validate(raw_record(listed_date="04/05/2021"))
    record = validated.records[0]
    assert record.disposition == Disposition.PENDING_REVIEW
    assert any(item.kind == "ambiguous_date" for item in validated.review_item_drafts)


def test_impossible_date_is_invalid() -> None:
    _, validated = coerce_and_validate(raw_record(listed_date="2021-02-30"))
    assert ErrorType.INVALID in _issue_types(validated.records[0], "listed_date")


def test_generated_tiny_price_in_normal_cohort_goes_to_review() -> None:
    cohort = [
        raw_record(row_number=index, list_price=str(240000 + index * 1500), sqft=str(1500 + index * 10))
        for index in range(1, 12)
    ]
    # Stay inside money bounds so the review comes from the outlier rule, not a bound.
    tiny_price = "12000"
    cohort.append(raw_record(row_number=12, list_price=tiny_price, sqft="1600"))
    coerced = coerce_records(*cohort)
    validated = validate_records(coerced.records)
    outlier = validated.records[-1]
    outlier_issues = [
        issue
        for issue in outlier.issues
        if issue.rule_id == "outlier_numeric" and issue.field == "list_price"
    ]
    bound_issues = [
        issue
        for issue in outlier.issues
        if issue.rule_id == "money_bounds_list_price"
    ]
    assert outlier_issues
    assert outlier_issues[0].action == "review"
    assert bound_issues == []
    assert outlier.working_values["list_price"] == float(tiny_price)
    assert outlier.disposition == Disposition.PENDING_REVIEW
    assert any(
        item.kind == "suspicious_value" and item.field == "list_price"
        for item in validated.review_item_drafts
    )


def test_changing_a_threshold_changes_the_outcome() -> None:
    pack = load_default_rule_pack()
    price = "18000"
    _, baseline = coerce_and_validate(raw_record(list_price=price), pack=pack)
    baseline_flags = [
        issue
        for issue in baseline.records[0].issues
        if issue.rule_id == "money_bounds_list_price"
    ]
    assert baseline_flags == []

    payload = pack.model_dump()
    for rule in payload["rules"]:
        if rule["id"] == "money_bounds_list_price":
            rule["parameters"]["min"] = 25000
    tighter = RulePack.model_validate(payload)
    _, changed = coerce_and_validate(raw_record(list_price=price), pack=tighter)
    changed_flags = [
        issue
        for issue in changed.records[0].issues
        if issue.rule_id == "money_bounds_list_price"
    ]
    assert changed_flags
    assert changed_flags[0].details["min"] == 25000
    assert changed_flags[0].action == "review"
    assert changed.records[0].disposition == Disposition.PENDING_REVIEW


def test_year_built_bounds_use_pack_current_year() -> None:
    pack = load_default_rule_pack()
    payload = pack.model_dump()
    payload["current_year_override"] = 2020
    frozen = RulePack.model_validate(payload)
    _, validated = coerce_and_validate(raw_record(year_built="2024"), pack=frozen)
    assert ErrorType.INVALID in _issue_types(validated.records[0], "year_built")


def test_unknown_enum_is_invalid_after_normalize() -> None:
    _, validated = coerce_and_validate(raw_record(property_type="Castle"))
    assert ErrorType.INVALID in _issue_types(validated.records[0], "property_type")


def test_city_majority_spelling_by_state_and_zip() -> None:
    records = [
        raw_record(row_number=1, city="Lakeside"),
        raw_record(row_number=2, city="Lakeside"),
        raw_record(row_number=3, city="Lake Side"),
    ]
    coerced = coerce_records(*records)
    validated = validate_records(coerced.records)
    assert validated.records[2].working_values["city"] == "Lakeside"
    assert any(event.field == "city" for event in validated.audit_events)


def _review_issues(record, rule_id: str, field: str):
    return [
        issue
        for issue in record.issues
        if issue.rule_id == rule_id and issue.field == field
    ]


def test_money_and_area_bounds_go_to_review() -> None:
    _, priced = coerce_and_validate(raw_record(list_price="5000"))
    price_record = priced.records[0]
    price_issues = _review_issues(price_record, "money_bounds_list_price", "list_price")
    assert price_issues
    assert price_issues[0].action == "review"
    assert price_record.disposition == Disposition.PENDING_REVIEW
    assert any(
        item.kind == "suspicious_value" and item.field == "list_price"
        for item in priced.review_item_drafts
    )

    _, area = coerce_and_validate(raw_record(sqft="50"))
    area_record = area.records[0]
    area_issues = _review_issues(area_record, "area_bounds_sqft", "sqft")
    assert area_issues
    assert area_issues[0].action == "review"
    assert area_record.disposition == Disposition.PENDING_REVIEW
    assert any(
        item.kind == "suspicious_value" and item.field == "sqft"
        for item in area.review_item_drafts
    )

    _, lot = coerce_and_validate(raw_record(lot_sqft="50"))
    lot_issues = _review_issues(lot.records[0], "area_bounds_lot_sqft", "lot_sqft")
    assert lot_issues
    assert lot_issues[0].action == "review"


def test_ratio_checks_go_to_review() -> None:
    _, arv = coerce_and_validate(raw_record(list_price="250000", arv_estimate="20000"))
    arv_record = arv.records[0]
    arv_issues = _review_issues(arv_record, "ratio_list_price_arv", "list_price")
    assert arv_issues
    assert arv_issues[0].action == "review"
    assert arv_record.disposition == Disposition.PENDING_REVIEW

    cohort = [
        raw_record(
            row_number=index,
            list_price=str(240000 + index * 1000),
            sqft="1600",
        )
        for index in range(1, 12)
    ]
    cohort.append(raw_record(row_number=12, list_price="250000", sqft="200"))
    coerced = coerce_records(*cohort)
    validated = validate_records(coerced.records)
    ratio_record = validated.records[-1]
    ratio_issues = _review_issues(ratio_record, "ratio_price_per_sqft", "list_price")
    assert ratio_issues
    assert ratio_issues[0].action == "review"
    assert ratio_record.disposition == Disposition.PENDING_REVIEW
    assert any(
        item.kind == "suspicious_value" and item.field == "list_price"
        for item in validated.review_item_drafts
    )


def test_clean_generated_row_stays_working() -> None:
    _, validated = coerce_and_validate(raw_record())
    record = validated.records[0]
    blocking = [
        issue
        for issue in record.issues
        if issue.error_type in {ErrorType.MISSING, ErrorType.INVALID, ErrorType.SUSPICIOUS}
    ]
    assert blocking == []
    assert record.disposition == Disposition.WORKING
