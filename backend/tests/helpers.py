"""Generated fixtures for pipeline tests. Values are synthetic, not seed rows."""

from __future__ import annotations

from app.contracts.field_catalog import FIELD_CATALOG, V1_FIELD_NAMES
from app.contracts.types import RawRecordDraft
from app.pipeline.coerce import CatalogCoerceStage
from app.pipeline.validate import RuleValidateStage
from app.rules.loader import load_default_rule_pack


def raw_values(**overrides: str | None) -> dict[str, str | None]:
    values: dict[str, str | None] = {name: None for name in V1_FIELD_NAMES}
    values.update(
        {
            "address": "100 Example Street",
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
            "arv_estimate": "270000",
            "repair_estimate": "15000",
            "rent_estimate_monthly": "1800",
            "days_listed": "12",
            "status": "Active",
            "source": "County Records",
            "listed_date": "2020-05-17",
        }
    )
    values.update(overrides)
    return values


def raw_record(row_number: int = 1, **overrides: str | None) -> RawRecordDraft:
    return RawRecordDraft(row_number=row_number, raw_values=raw_values(**overrides))


def coerce_records(*records: RawRecordDraft, pack=None):
    rule_pack = pack or load_default_rule_pack()
    return CatalogCoerceStage().coerce(records, FIELD_CATALOG, rule_pack)


def validate_records(records, pack=None):
    rule_pack = pack or load_default_rule_pack()
    return RuleValidateStage().validate(records, FIELD_CATALOG, rule_pack)


def coerce_and_validate(*records: RawRecordDraft, pack=None):
    coerced = coerce_records(*records, pack=pack)
    validated = validate_records(coerced.records, pack=pack)
    return coerced, validated
