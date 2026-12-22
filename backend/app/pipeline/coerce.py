"""Format-only coercion driven by the field catalog and rule pack aliases."""

from __future__ import annotations

import re
from calendar import monthrange
from collections.abc import Sequence
from datetime import date
from typing import Any

from app.contracts.enums import (
    AuditActor,
    DateParseOutcome,
    EntityType,
    ErrorType,
    FieldType,
    RuleAction,
    RuleSeverity,
    ZipClass,
)
from app.contracts.field_catalog import FieldSpec
from app.contracts.rule_pack import RulePack
from app.contracts.types import (
    AuditEventDraft,
    CoerceResult,
    FieldLineage,
    Issue,
    RawRecordDraft,
    WorkingRecord,
)

_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_MONEY_CLEAN = re.compile(r"[^\d.\-()]")
_AREA_UNIT = re.compile(
    r"(sq\.?\s*ft\.?|sqft|square\s*feet|ft\s*2|ft\^2)\s*$",
    re.IGNORECASE,
)
_YEAR_FIRST = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$")
_DAY_MONTH = re.compile(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$")
_ZIP_ALLOWED = re.compile(r"^[\d\s-]+$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _as_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text


def trim(value: str) -> str:
    return value.strip()


def collapse_whitespace(value: str) -> str:
    return _WHITESPACE.sub(" ", value).strip()


def title_case(value: str) -> str:
    return " ".join(part[:1].upper() + part[1:].lower() if part else "" for part in value.split(" "))


def slugify(value: str) -> str:
    folded = collapse_whitespace(value).lower()
    return _NON_ALNUM.sub("_", folded).strip("_")


def enum_key(value: str) -> str:
    folded = collapse_whitespace(value).lower()
    return _NON_ALNUM.sub(" ", folded).strip()


def parse_money(value: str) -> float | None:
    text = collapse_whitespace(value)
    if not text:
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1].strip()
    cleaned = _MONEY_CLEAN.sub("", text.replace(",", ""))
    if cleaned in {"", "-", ".", "-."}:
        return None
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return -number if negative else number


def parse_number(value: str) -> float | None:
    text = collapse_whitespace(value)
    if not text:
        return None
    text = _AREA_UNIT.sub("", text).strip()
    text = text.replace(",", "")
    try:
        return float(text)
    except ValueError:
        return None


def parse_integer(value: str) -> int | None:
    number = parse_number(value)
    if number is None:
        return None
    if not float(number).is_integer():
        return None
    return int(number)


def _valid_calendar(year: int, month: int, day: int) -> bool:
    if month < 1 or month > 12 or day < 1:
        return False
    try:
        return day <= monthrange(year, month)[1]
    except ValueError:
        return False


def parse_date(value: str) -> tuple[str | None, DateParseOutcome]:
    text = collapse_whitespace(value)
    if not text:
        return None, DateParseOutcome.MISSING

    year_first = _YEAR_FIRST.match(text)
    if year_first:
        year, month, day = (int(part) for part in year_first.groups())
        if _valid_calendar(year, month, day):
            return date(year, month, day).isoformat(), DateParseOutcome.PARSED
        return text, DateParseOutcome.IMPOSSIBLE

    day_month = _DAY_MONTH.match(text)
    if not day_month:
        return text, DateParseOutcome.UNPARSABLE

    first, second, year = (int(part) for part in day_month.groups())
    first_as_month = _valid_calendar(year, first, second)
    second_as_month = _valid_calendar(year, second, first)

    if first > 12 and second > 12:
        return text, DateParseOutcome.IMPOSSIBLE
    if first > 12:
        if second_as_month:
            return date(year, second, first).isoformat(), DateParseOutcome.FORCED_DMY
        return text, DateParseOutcome.IMPOSSIBLE
    if second > 12:
        if first_as_month:
            return date(year, first, second).isoformat(), DateParseOutcome.FORCED_MDY
        return text, DateParseOutcome.IMPOSSIBLE
    if first_as_month and second_as_month:
        if first == second:
            return date(year, first, second).isoformat(), DateParseOutcome.PARSED
        return text, DateParseOutcome.AMBIGUOUS
    if first_as_month:
        return date(year, first, second).isoformat(), DateParseOutcome.FORCED_MDY
    if second_as_month:
        return date(year, second, first).isoformat(), DateParseOutcome.FORCED_DMY
    return text, DateParseOutcome.IMPOSSIBLE


def classify_zip(value: str) -> tuple[str | None, ZipClass]:
    text = collapse_whitespace(value)
    if not text:
        return None, ZipClass.MISSING
    if not _ZIP_ALLOWED.match(text):
        return text, ZipClass.UNPARSABLE
    digits = re.sub(r"\D", "", text)
    if digits == "":
        return text, ZipClass.UNPARSABLE
    if len(digits) == 5:
        return digits, ZipClass.FIVE_DIGIT
    if len(digits) == 9:
        return digits[:5], ZipClass.ZIP_PLUS_4
    if len(digits) < 5:
        return digits, ZipClass.TRUNCATED
    return digits, ZipClass.WRONG_LENGTH


def _canonical_enum(value: str, allowed: Sequence[str], aliases: dict[str, str]) -> str:
    key = enum_key(value)
    alias_hit = aliases.get(key) or aliases.get(slugify(value))
    if alias_hit:
        return alias_hit
    for label in allowed:
        if enum_key(label) == key:
            return label
    return collapse_whitespace(value)


def _canonical_source(value: str, pack: RulePack) -> str:
    slug = slugify(value)
    if slug in pack.source_aliases:
        return pack.source_aliases[slug]
    spaced = enum_key(value)
    if spaced in pack.source_aliases:
        return pack.source_aliases[spaced]
    for label in pack.canonical_sources:
        if slugify(label) == slug or enum_key(label) == spaced:
            return label
    cleaned = title_case(collapse_whitespace(value))
    return cleaned


def _canonical_city(value: str, pack: RulePack) -> str:
    titled = title_case(collapse_whitespace(value))
    alias = pack.city_aliases.get(enum_key(titled)) or pack.city_aliases.get(titled.lower())
    if alias:
        return alias
    alias = pack.city_aliases.get(enum_key(value)) or pack.city_aliases.get(value.strip().lower())
    return alias or titled


class CatalogCoerceStage:
    """Apply catalog normalizers and emit an audit event for every auto-change."""

    def coerce(
        self,
        raw_records: Sequence[RawRecordDraft],
        catalog: Sequence[FieldSpec],
        rule_pack: RulePack,
    ) -> CoerceResult:
        records: list[WorkingRecord] = []
        issues: list[Issue] = []
        audit_events: list[AuditEventDraft] = []

        for raw in raw_records:
            if raw.is_blank:
                continue
            record, record_issues, record_events = self._coerce_record(raw, catalog, rule_pack)
            records.append(record)
            issues.extend(record_issues)
            audit_events.extend(record_events)

        return CoerceResult(records=records, issues=issues, audit_events=audit_events)

    def _coerce_record(
        self,
        raw: RawRecordDraft,
        catalog: Sequence[FieldSpec],
        rule_pack: RulePack,
    ) -> tuple[WorkingRecord, list[Issue], list[AuditEventDraft]]:
        original_values: dict[str, Any] = {}
        working_values: dict[str, Any] = {}
        lineage: list[FieldLineage] = []
        issues: list[Issue] = []
        audit_events: list[AuditEventDraft] = []
        date_outcomes: dict[str, DateParseOutcome] = {}
        zip_class: ZipClass | None = None
        record_key = f"row-{raw.row_number}"

        for spec in catalog:
            original = raw.raw_values.get(spec.name)
            original_values[spec.name] = original
            working, outcome, field_zip_class = self._coerce_field(spec, original, rule_pack)
            working_values[spec.name] = working
            if outcome is not None:
                date_outcomes[spec.name] = outcome
            if field_zip_class is not None:
                zip_class = field_zip_class

            coerced = (not _is_missing(original)) and original != working

            lineage.append(
                FieldLineage(
                    field=spec.name,
                    original_value=original,
                    working_value=working,
                    coerced=coerced,
                )
            )
            if coerced:
                issues.append(
                    Issue(
                        error_type=ErrorType.COERCION,
                        field=spec.name,
                        action=RuleAction.COERCE,
                        severity=RuleSeverity.INFO,
                        message=f"Coerced {spec.name} from the incoming format.",
                        original_value=original,
                        working_value=working,
                    )
                )
                audit_events.append(
                    AuditEventDraft(
                        actor=AuditActor.PIPELINE,
                        actor_detail="coerce",
                        entity_type=EntityType.RECORD,
                        entity_key=record_key,
                        field=spec.name,
                        old_value=original,
                        new_value=working,
                        reason="Format-only coercion",
                    )
                )

        inbound_id = working_values.get("id")
        inbound_record_id = working_values.get("record_id")
        source_normalized = working_values.get("source")
        if isinstance(source_normalized, str):
            source_value: str | None = source_normalized
        else:
            source_value = None

        record = WorkingRecord(
            raw_row_number=raw.row_number,
            record_key=record_key,
            original_values=original_values,
            working_values=working_values,
            extra_columns=dict(raw.extra_columns),
            issues=list(issues),
            source_normalized=source_value,
            zip_class=zip_class,
            date_outcomes=date_outcomes,
            lineage=lineage,
            inbound_id=None if _is_missing(inbound_id) else str(inbound_id),
            inbound_record_id=None if _is_missing(inbound_record_id) else str(inbound_record_id),
        )
        return record, issues, audit_events

    def _coerce_field(
        self,
        spec: FieldSpec,
        original: Any,
        rule_pack: RulePack,
    ) -> tuple[Any, DateParseOutcome | None, ZipClass | None]:
        if _is_missing(original):
            if spec.field_type == FieldType.DATE:
                return None, DateParseOutcome.MISSING, None
            if spec.field_type == FieldType.ZIP:
                return None, None, ZipClass.MISSING
            return None, None, None

        text = _as_text(original) or ""
        value: Any = text
        date_outcome: DateParseOutcome | None = None
        zip_class: ZipClass | None = None

        for normalizer in spec.normalizers:
            if _is_missing(value) and normalizer != "date_parse":
                break
            if normalizer == "trim" and isinstance(value, str):
                value = trim(value)
            elif normalizer == "collapse_whitespace" and isinstance(value, str):
                value = collapse_whitespace(value)
            elif normalizer == "address_tokens" and isinstance(value, str):
                value = collapse_whitespace(value)
            elif normalizer == "title_case" and isinstance(value, str):
                value = title_case(value)
            elif normalizer == "alias_map" and isinstance(value, str):
                if spec.field_type == FieldType.SOURCE:
                    value = _canonical_source(value, rule_pack)
                elif spec.name == "city":
                    value = _canonical_city(value, rule_pack)
            elif normalizer == "state_normalize" and isinstance(value, str):
                value = collapse_whitespace(value).upper()
            elif normalizer == "zip_normalize" and isinstance(value, str):
                value, zip_class = classify_zip(value)
            elif normalizer == "enum_normalize" and isinstance(value, str):
                allowed = (
                    rule_pack.property_type_values
                    if spec.name == "property_type"
                    else rule_pack.status_values
                    if spec.name == "status"
                    else ()
                )
                aliases = rule_pack.enum_aliases.get(spec.name, {})
                value = _canonical_enum(value, allowed, aliases)
            elif normalizer == "source_slug" and isinstance(value, str):
                value = slugify(value)
            elif normalizer == "number_parse" and isinstance(value, str):
                parsed = parse_number(value)
                value = parsed if parsed is not None else collapse_whitespace(value)
            elif normalizer == "integer_parse" and isinstance(value, str):
                parsed_int = parse_integer(value)
                value = parsed_int if parsed_int is not None else collapse_whitespace(value)
            elif normalizer == "money_parse" and isinstance(value, str):
                parsed_money = parse_money(value)
                value = parsed_money if parsed_money is not None else collapse_whitespace(value)
            elif normalizer == "date_parse" and isinstance(value, str):
                parsed_date, date_outcome = parse_date(value)
                value = parsed_date

        if spec.field_type == FieldType.ZIP and zip_class is None and isinstance(value, str):
            value, zip_class = classify_zip(value)
        if spec.field_type == FieldType.DATE and date_outcome is None and isinstance(value, str):
            if _ISO_DATE.match(value):
                date_outcome = DateParseOutcome.PARSED
            else:
                _, date_outcome = parse_date(value)

        if isinstance(value, str) and value.strip() == "":
            value = None
        return value, date_outcome, zip_class
