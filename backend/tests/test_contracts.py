"""Contract freeze checks. Later agents should be able to rely on these shapes."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect

from app.contracts.api import API_ROUTES, EXPORT_CSV_COLUMNS, ImportReport, RulePackResponse
from app.contracts.enums import ErrorType, MergeRole, RuleAction
from app.contracts.field_catalog import (
    ESTIMATE_FIELDS,
    FIELD_CATALOG,
    QUALITY_FIELDS,
    REQUIRED_HEADERS,
    V1_FIELD_NAMES,
    get_field,
    normalize_header,
)
from app.contracts.models import STORED_TABLES, Base, RulePackRow
from app.contracts.pipeline import (
    STAGE_ORDER,
    CoerceStage,
    ImportStage,
    MatchStage,
    MatcherStrategy,
    MergePolicy,
    MergeStage,
    ValidateStage,
)
from app.contracts.rule_pack import (
    DEFAULT_ESTIMATE_PRECEDENCE,
    DEFAULT_IDENTITY_PHYSICAL_PRECEDENCE,
    DEFAULT_LISTING_PRECEDENCE,
    OutlierConfig,
    RuleDefinition,
    RulePack,
    SourcePrecedence,
)
from app.contracts.types import ProblemTypeCounts, QualityCounts, WorkingRecord


def _minimal_pack(**overrides: object) -> RulePack:
    payload = {
        "id": "default",
        "name": "Default residential",
        "version": "1.0.0",
        "rules": (
            RuleDefinition(
                id="money_bounds_list_price",
                fields=("list_price",),
                severity="error",
                action=RuleAction.FLAG,
                error_type=ErrorType.SUSPICIOUS,
                parameters={"min": 1, "max": 10_000_000},
                description="Residential list-price bounds from the pack, not from a fixture.",
            ),
        ),
        "source_precedence": SourcePrecedence(
            identity_and_physical=DEFAULT_IDENTITY_PHYSICAL_PRECEDENCE,
            listing=DEFAULT_LISTING_PRECEDENCE,
            estimate=DEFAULT_ESTIMATE_PRECEDENCE,
        ),
        "outlier": OutlierConfig(method="mad", min_sample_size=8),
    }
    payload.update(overrides)
    return RulePack.model_validate(payload)


def test_catalog_names_are_unique_and_headers_normalize() -> None:
    assert len(V1_FIELD_NAMES) == len(set(V1_FIELD_NAMES))
    assert normalize_header(" List_Price ") == "list_price"
    assert get_field("ZIP").name == "zip"
    assert set(REQUIRED_HEADERS) <= set(V1_FIELD_NAMES)


def test_required_headers_are_identity_and_listing_minimum() -> None:
    assert REQUIRED_HEADERS == ("address", "city", "state", "zip", "list_price", "source")
    assert "record_id" not in REQUIRED_HEADERS
    assert "listed_date" not in REQUIRED_HEADERS
    assert "id" not in REQUIRED_HEADERS


def test_inbound_id_is_not_identity_and_estimates_are_labeled() -> None:
    inbound = get_field("id")
    assert inbound.merge_role == MergeRole.NONE
    assert inbound.counts_toward_quality is False
    assert set(ESTIMATE_FIELDS) == {
        "arv_estimate",
        "repair_estimate",
        "rent_estimate_monthly",
    }
    for name in ESTIMATE_FIELDS:
        spec = get_field(name)
        assert spec.estimate is True
        assert spec.merge_role == MergeRole.ESTIMATE
    assert "record_id" not in QUALITY_FIELDS
    assert "id" not in QUALITY_FIELDS


def test_every_catalog_field_declares_type_role_and_rules() -> None:
    for spec in FIELD_CATALOG:
        assert spec.field_type
        assert spec.merge_role
        assert spec.normalizers
        assert spec.validators
        assert spec.description


def test_rule_pack_rejects_trusting_inbound_id_and_unknown_fields() -> None:
    pack = _minimal_pack()
    assert pack.matcher.trust_inbound_property_id is False

    with pytest.raises(ValidationError):
        _minimal_pack(matcher={"trust_inbound_property_id": True})

    with pytest.raises(ValidationError):
        RuleDefinition(
            id="bad",
            fields=("not_a_field",),
            severity="error",
            action="flag",
            error_type="invalid",
        )


def test_changing_a_threshold_is_a_pack_change() -> None:
    original = _minimal_pack()
    changed = _minimal_pack(
        rules=(
            RuleDefinition(
                id="money_bounds_list_price",
                fields=("list_price",),
                severity="error",
                action=RuleAction.FLAG,
                error_type=ErrorType.SUSPICIOUS,
                parameters={"min": 1, "max": 50},
                description="Tighter bound",
            ),
        )
    )
    assert original.rule_by_id("money_bounds_list_price").parameters["max"] != (
        changed.rule_by_id("money_bounds_list_price").parameters["max"]
    )


def test_default_source_precedence_matches_design() -> None:
    assert DEFAULT_IDENTITY_PHYSICAL_PRECEDENCE[0] == "County Records"
    assert DEFAULT_LISTING_PRECEDENCE[0] == "Partner Feed"
    assert DEFAULT_ESTIMATE_PRECEDENCE == DEFAULT_LISTING_PRECEDENCE


def test_stored_tables_match_design_objects() -> None:
    table_names = set(Base.metadata.tables)
    assert set(STORED_TABLES) == table_names
    mapper = inspect(RulePackRow)
    assert "payload" in mapper.columns
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    assert set(inspect(engine).get_table_names()) == set(STORED_TABLES)


def test_api_routes_and_export_columns_are_frozen() -> None:
    assert ("POST", "/api/imports") in API_ROUTES
    assert ("GET", "/api/exports/properties.csv") in API_ROUTES
    assert ("GET", "/api/rules") in API_ROUTES
    assert "arv_estimate" in EXPORT_CSV_COLUMNS
    assert RulePackResponse.model_fields["read_only"].default is True


def test_quality_score_shape_and_working_record() -> None:
    counts = ProblemTypeCounts.model_validate({"schema": 1, "missing": 2})
    quality = QualityCounts(
        expected_fields=10,
        present_valid_not_in_review=8,
        score=80,
        counts_before=counts,
        counts_after=ProblemTypeCounts(),
    )
    report = ImportReport(
        rows_arrived=3,
        blank_rows_skipped=1,
        coerced_count=2,
        flagged_count=1,
        review_open_count=1,
        trusted_count=1,
        rejected_count=0,
        counts_before=counts,
        counts_after=ProblemTypeCounts(),
        quality=quality,
    )
    assert report.quality.score == 80
    record = WorkingRecord(
        raw_row_number=1,
        record_key="r1",
        original_values={"address": " 1 Main "},
        working_values={"address": "1 Main"},
    )
    assert record.disposition == "working"


def test_pipeline_stage_order_and_protocols_exist() -> None:
    assert STAGE_ORDER == ("stage", "coerce", "validate", "match", "merge")
    for protocol in (
        ImportStage,
        CoerceStage,
        ValidateStage,
        MatcherStrategy,
        MatchStage,
        MergePolicy,
        MergeStage,
    ):
        assert getattr(protocol, "_is_protocol", False)
