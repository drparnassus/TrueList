"""Rule-pack validation: missing, invalid, and suspicious stay distinct."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import date
from typing import Any

from app.contracts.enums import (
    AuditActor,
    DateParseOutcome,
    Disposition,
    EntityType,
    ErrorType,
    FieldType,
    ReviewItemKind,
    RuleAction,
    ZipClass,
)
from app.contracts.field_catalog import FieldSpec
from app.contracts.rule_pack import RuleDefinition, RulePack
from app.contracts.types import (
    AuditEventDraft,
    Issue,
    ReviewItemDraft,
    ValidateResult,
    WorkingRecord,
)

_NUMERIC_TYPES = {FieldType.INTEGER, FieldType.DECIMAL, FieldType.MONEY, FieldType.AREA}


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _current_year(rule_pack: RulePack) -> int:
    if rule_pack.current_year_override is not None:
        return rule_pack.current_year_override
    return date.today().year


def _field_map(catalog: Sequence[FieldSpec]) -> dict[str, FieldSpec]:
    return {spec.name: spec for spec in catalog}


def _review_kind(rule: RuleDefinition) -> ReviewItemKind:
    check = str(rule.parameters.get("check", ""))
    if check == "required":
        return ReviewItemKind.MISSING_REQUIRED
    if check == "date_ambiguity":
        return ReviewItemKind.AMBIGUOUS_DATE
    if rule.error_type == ErrorType.SUSPICIOUS:
        return ReviewItemKind.SUSPICIOUS_VALUE
    return ReviewItemKind.INVALID_VALUE


def _issue_for(
    rule: RuleDefinition,
    field: str | None,
    message: str,
    record: WorkingRecord,
    details: dict[str, Any] | None = None,
) -> Issue:
    original = None if field is None else record.original_values.get(field)
    working = None if field is None else record.working_values.get(field)
    return Issue(
        error_type=rule.error_type,
        field=field,
        rule_id=rule.id,
        action=rule.action,
        severity=rule.severity,
        message=message,
        original_value=original,
        working_value=working,
        details=details or {},
    )


def _parsed_ok(spec: FieldSpec, record: WorkingRecord) -> bool:
    value = record.working_values.get(spec.name)
    if _is_missing(value):
        return False
    if spec.field_type in _NUMERIC_TYPES:
        return _as_number(value) is not None
    if spec.field_type == FieldType.DATE:
        outcome = record.date_outcomes.get(spec.name)
        return outcome in {
            DateParseOutcome.PARSED,
            DateParseOutcome.FORCED_MDY,
            DateParseOutcome.FORCED_DMY,
        }
    if spec.field_type == FieldType.ZIP:
        return record.zip_class in {ZipClass.FIVE_DIGIT, ZipClass.ZIP_PLUS_4}
    if spec.field_type == FieldType.STATE:
        return isinstance(value, str) and len(value) == 2 and value.isalpha()
    return True


class RuleValidateStage:
    """Attach issues and dispositions from the active rule pack."""

    def validate(
        self,
        records: Sequence[WorkingRecord],
        catalog: Sequence[FieldSpec],
        rule_pack: RulePack,
    ) -> ValidateResult:
        working = [record.model_copy(deep=True) for record in records]
        specs = _field_map(catalog)
        issues: list[Issue] = []
        review_item_drafts: list[ReviewItemDraft] = []
        audit_events: list[AuditEventDraft] = []

        for rule in rule_pack.enabled_rules():
            check = str(rule.parameters.get("check", ""))
            if check == "city_majority":
                batch_issues, batch_reviews, batch_audits = self._city_majority(
                    working, rule
                )
            elif check == "outlier":
                batch_issues, batch_reviews, batch_audits = self._outliers(
                    working, rule, rule_pack, specs
                )
            elif check == "price_per_sqft_peers":
                batch_issues, batch_reviews, batch_audits = self._price_per_sqft_peers(
                    working, rule, rule_pack
                )
            elif check == "cross_field_ratio":
                batch_issues, batch_reviews, batch_audits = self._cross_field_ratio(
                    working, rule
                )
            else:
                batch_issues, batch_reviews, batch_audits = self._per_record_rule(
                    working, rule, specs, rule_pack
                )
            issues.extend(batch_issues)
            review_item_drafts.extend(batch_reviews)
            audit_events.extend(batch_audits)

        for record in working:
            record.disposition = self._disposition(record)

        return ValidateResult(
            records=working,
            issues=issues,
            review_item_drafts=review_item_drafts,
            audit_events=audit_events,
        )

    def _attach(
        self,
        record: WorkingRecord,
        rule: RuleDefinition,
        issue: Issue,
        reviews: list[ReviewItemDraft],
    ) -> None:
        record.issues.append(issue)
        if rule.action == RuleAction.REVIEW:
            reviews.append(
                ReviewItemDraft(
                    kind=_review_kind(rule),
                    record_key=record.record_key,
                    field=issue.field,
                    current_value=issue.working_value,
                    proposed_value=None,
                    payload={"rule_id": rule.id, "error_type": rule.error_type.value},
                    reason=issue.message,
                )
            )

    def _per_record_rule(
        self,
        records: list[WorkingRecord],
        rule: RuleDefinition,
        specs: dict[str, FieldSpec],
        rule_pack: RulePack,
    ) -> tuple[list[Issue], list[ReviewItemDraft], list[AuditEventDraft]]:
        issues: list[Issue] = []
        reviews: list[ReviewItemDraft] = []
        check = str(rule.parameters.get("check", ""))
        for record in records:
            for field_name in rule.fields:
                spec = specs.get(field_name)
                if spec is None:
                    continue
                issue = self._evaluate_field(record, spec, rule, check, rule_pack)
                if issue is None:
                    continue
                self._attach(record, rule, issue, reviews)
                issues.append(issue)
        return issues, reviews, []

    def _evaluate_field(
        self,
        record: WorkingRecord,
        spec: FieldSpec,
        rule: RuleDefinition,
        check: str,
        rule_pack: RulePack,
    ) -> Issue | None:
        value = record.working_values.get(spec.name)
        original = record.original_values.get(spec.name)
        present = not _is_missing(original) or not _is_missing(value)

        if check == "required":
            if _is_missing(value):
                return _issue_for(rule, spec.name, f"{spec.name} is required and missing.", record)
            return None

        if check == "missing_important":
            if _is_missing(value) and _is_missing(original):
                return _issue_for(
                    rule, spec.name, f"{spec.name} is important and missing.", record
                )
            return None

        if not present:
            return None

        if check == "parseable":
            if not _parsed_ok(spec, record):
                return _issue_for(
                    rule, spec.name, f"{spec.name} could not be parsed.", record
                )
            return None

        if check == "state_code":
            if not isinstance(value, str) or len(value) != 2 or not value.isalpha():
                return _issue_for(
                    rule, spec.name, "State must be a 2-letter code.", record
                )
            return None

        if check == "zip_pattern":
            if record.zip_class == ZipClass.UNPARSABLE:
                return _issue_for(rule, spec.name, "ZIP contains unexpected characters.", record)
            return None

        if check == "zip_truncated":
            if record.zip_class == ZipClass.TRUNCATED:
                return _issue_for(
                    rule, spec.name, "ZIP looks truncated.", record
                )
            return None

        if check == "zip_wrong_length":
            if record.zip_class == ZipClass.WRONG_LENGTH:
                return _issue_for(
                    rule, spec.name, "ZIP length is not 5 or 9 digits.", record
                )
            return None

        if check == "enum_known":
            allowed = (
                rule_pack.property_type_values
                if spec.name == "property_type"
                else rule_pack.status_values
            )
            if isinstance(value, str) and value not in allowed:
                return _issue_for(
                    rule, spec.name, f"{spec.name} is not a known label.", record
                )
            return None

        if check == "calendar_date":
            outcome = record.date_outcomes.get(spec.name)
            if outcome in {DateParseOutcome.IMPOSSIBLE, DateParseOutcome.UNPARSABLE}:
                return _issue_for(
                    rule, spec.name, f"{spec.name} is not a valid calendar date.", record
                )
            return None

        if check == "date_ambiguity":
            if record.date_outcomes.get(spec.name) == DateParseOutcome.AMBIGUOUS:
                return _issue_for(
                    rule,
                    spec.name,
                    f"{spec.name} is ambiguous and needs a decision.",
                    record,
                )
            return None

        number = _as_number(value)
        if check == "positive":
            if number is not None and number <= 0:
                return _issue_for(
                    rule, spec.name, f"{spec.name} must be greater than zero.", record
                )
            return None

        if check == "non_negative":
            if number is not None and number < 0:
                return _issue_for(
                    rule, spec.name, f"{spec.name} cannot be negative.", record
                )
            return None

        if check in {"money_bounds", "area_bounds"}:
            if number is None:
                return None
            minimum = rule.parameters.get("min")
            maximum = rule.parameters.get("max")
            if minimum is not None and number < float(minimum):
                return _issue_for(
                    rule,
                    spec.name,
                    f"{spec.name} is outside the configured bounds.",
                    record,
                    {"min": minimum, "max": maximum, "value": number},
                )
            if maximum is not None and number > float(maximum):
                return _issue_for(
                    rule,
                    spec.name,
                    f"{spec.name} is outside the configured bounds.",
                    record,
                    {"min": minimum, "max": maximum, "value": number},
                )
            return None

        if check == "year_built_bounds":
            if number is None:
                return None
            min_year = int(rule.parameters.get("min_year", 1700))
            max_year = _current_year(rule_pack) + int(rule.parameters.get("max_year_offset", 1))
            year = int(number)
            if year < min_year or year > max_year:
                return _issue_for(
                    rule,
                    spec.name,
                    "year_built is outside the configured bounds.",
                    record,
                    {"min_year": min_year, "max_year": max_year, "value": year},
                )
            return None

        return None

    def _city_majority(
        self,
        records: list[WorkingRecord],
        rule: RuleDefinition,
    ) -> tuple[list[Issue], list[ReviewItemDraft], list[AuditEventDraft]]:
        groups: dict[tuple[str, str], list[WorkingRecord]] = defaultdict(list)
        for record in records:
            state = record.working_values.get("state")
            zip_code = record.working_values.get("zip")
            city = record.working_values.get("city")
            if _is_missing(state) or _is_missing(zip_code) or _is_missing(city):
                continue
            if record.zip_class not in {ZipClass.FIVE_DIGIT, ZipClass.ZIP_PLUS_4, None}:
                continue
            groups[(str(state), str(zip_code)[:5])].append(record)

        issues: list[Issue] = []
        reviews: list[ReviewItemDraft] = []
        audits: list[AuditEventDraft] = []
        for members in groups.values():
            spellings = [
                str(member.working_values.get("city"))
                for member in members
                if not _is_missing(member.working_values.get("city"))
            ]
            if len(set(spellings)) <= 1:
                continue
            counts = Counter(spellings)
            top_spelling, top_count = counts.most_common(1)[0]
            majority = top_count > len(spellings) / 2
            for member in members:
                current = member.working_values.get("city")
                if majority and current != top_spelling:
                    old = current
                    member.working_values["city"] = top_spelling
                    audits.append(
                        AuditEventDraft(
                            actor=AuditActor.PIPELINE,
                            actor_detail="validate",
                            entity_type=EntityType.RECORD,
                            entity_key=member.record_key,
                            field="city",
                            old_value=old,
                            new_value=top_spelling,
                            reason="City spelling matched the state+ZIP majority.",
                            rule_id=rule.id,
                        )
                    )
                    issue = _issue_for(
                        rule,
                        "city",
                        "City spelling was aligned to the state+ZIP majority.",
                        member,
                        {"majority": top_spelling},
                    )
                    # Auto-applied majority is a coerce-like correction, still recorded.
                    issue = issue.model_copy(
                        update={
                            "error_type": ErrorType.COERCION,
                            "action": RuleAction.COERCE,
                        }
                    )
                    member.issues.append(issue)
                    issues.append(issue)
                elif not majority:
                    issue = _issue_for(
                        rule,
                        "city",
                        "City spelling disagrees inside the state+ZIP group.",
                        member,
                    )
                    self._attach(member, rule, issue, reviews)
                    issues.append(issue)
        return issues, reviews, audits

    def _numeric_points(
        self,
        records: Sequence[WorkingRecord],
        field_name: str,
    ) -> list[tuple[WorkingRecord, float]]:
        points: list[tuple[WorkingRecord, float]] = []
        for record in records:
            number = _as_number(record.working_values.get(field_name))
            if number is not None:
                points.append((record, number))
        return points

    def _outlier_indexes(self, values: Sequence[float], rule_pack: RulePack) -> set[int]:
        config = rule_pack.outlier
        if len(values) < config.min_sample_size:
            return set()
        flagged: set[int] = set()
        if config.method == "mad":
            median = statistics.median(values)
            deviations = [abs(value - median) for value in values]
            mad = statistics.median(deviations)
            if mad == 0:
                flagged = {index for index, value in enumerate(values) if value != median}
            else:
                for index, value in enumerate(values):
                    score = 0.6745 * (value - median) / mad
                    if abs(score) > config.mad_threshold:
                        flagged.add(index)
        else:
            q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
            iqr = q3 - q1
            lower = q1 - config.iqr_multiplier * iqr
            upper = q3 + config.iqr_multiplier * iqr
            flagged = {
                index
                for index, value in enumerate(values)
                if value < lower or value > upper
            }
        return flagged

    def _outliers(
        self,
        records: list[WorkingRecord],
        rule: RuleDefinition,
        rule_pack: RulePack,
        specs: dict[str, FieldSpec],
    ) -> tuple[list[Issue], list[ReviewItemDraft], list[AuditEventDraft]]:
        issues: list[Issue] = []
        reviews: list[ReviewItemDraft] = []
        peer_fields = rule_pack.outlier.peer_group_fields

        for field_name in rule.fields:
            if field_name not in specs:
                continue
            import_points = self._numeric_points(records, field_name)
            flagged_keys: set[str] = set()

            import_values = [value for _, value in import_points]
            for index in self._outlier_indexes(import_values, rule_pack):
                flagged_keys.add(import_points[index][0].record_key)

            groups: dict[tuple[Any, ...], list[tuple[WorkingRecord, float]]] = defaultdict(list)
            for record, value in import_points:
                key = tuple(record.working_values.get(name) for name in peer_fields)
                if any(_is_missing(part) for part in key):
                    continue
                groups[key].append((record, value))
            for members in groups.values():
                values = [value for _, value in members]
                for index in self._outlier_indexes(values, rule_pack):
                    flagged_keys.add(members[index][0].record_key)

            already = {
                (issue.field, issue.rule_id, record.record_key)
                for record in records
                for issue in record.issues
            }
            for record, value in import_points:
                if record.record_key not in flagged_keys:
                    continue
                if (field_name, rule.id, record.record_key) in already:
                    continue
                issue = _issue_for(
                    rule,
                    field_name,
                    f"{field_name} is a statistical outlier for this import.",
                    record,
                    {"value": value, "method": rule_pack.outlier.method},
                )
                self._attach(record, rule, issue, reviews)
                issues.append(issue)
        return issues, reviews, []

    def _cross_field_ratio(
        self,
        records: list[WorkingRecord],
        rule: RuleDefinition,
    ) -> tuple[list[Issue], list[ReviewItemDraft], list[AuditEventDraft]]:
        numerator_field = str(rule.parameters.get("numerator"))
        denominator_field = str(rule.parameters.get("denominator"))
        min_ratio = float(rule.parameters.get("min_ratio", 0))
        max_ratio = float(rule.parameters.get("max_ratio", 0))
        issues: list[Issue] = []
        reviews: list[ReviewItemDraft] = []
        for record in records:
            numerator = _as_number(record.working_values.get(numerator_field))
            denominator = _as_number(record.working_values.get(denominator_field))
            if numerator is None or denominator is None or denominator == 0:
                continue
            ratio = numerator / denominator
            if ratio < min_ratio or ratio > max_ratio:
                issue = _issue_for(
                    rule,
                    numerator_field,
                    f"{numerator_field} is far from {denominator_field}.",
                    record,
                    {"ratio": ratio, "min_ratio": min_ratio, "max_ratio": max_ratio},
                )
                self._attach(record, rule, issue, reviews)
                issues.append(issue)
        return issues, reviews, []

    def _price_per_sqft_peers(
        self,
        records: list[WorkingRecord],
        rule: RuleDefinition,
        rule_pack: RulePack,
    ) -> tuple[list[Issue], list[ReviewItemDraft], list[AuditEventDraft]]:
        min_ratio = float(rule.parameters.get("min_ratio", 0))
        max_ratio = float(rule.parameters.get("max_ratio", 0))
        peer_fields = rule_pack.outlier.peer_group_fields
        groups: dict[tuple[Any, ...], list[tuple[WorkingRecord, float]]] = defaultdict(list)
        import_points: list[tuple[WorkingRecord, float]] = []

        for record in records:
            price = _as_number(record.working_values.get("list_price"))
            sqft = _as_number(record.working_values.get("sqft"))
            if price is None or sqft is None or sqft <= 0:
                continue
            ratio = price / sqft
            import_points.append((record, ratio))
            key = tuple(record.working_values.get(name) for name in peer_fields)
            if any(_is_missing(part) for part in key):
                continue
            groups[key].append((record, ratio))

        issues: list[Issue] = []
        reviews: list[ReviewItemDraft] = []
        flagged: set[str] = set()

        def mark_against(points: list[tuple[WorkingRecord, float]]) -> None:
            if len(points) < rule_pack.outlier.min_sample_size:
                return
            median = statistics.median(value for _, value in points)
            if median == 0:
                return
            for record, value in points:
                relative = value / median
                if relative < min_ratio or relative > max_ratio:
                    flagged.add(record.record_key)

        mark_against(import_points)
        for members in groups.values():
            mark_against(members)

        for record, value in import_points:
            if record.record_key not in flagged:
                continue
            issue = _issue_for(
                rule,
                "list_price",
                "Price per square foot is far from peers.",
                record,
                {"price_per_sqft": value},
            )
            self._attach(record, rule, issue, reviews)
            issues.append(issue)
        return issues, reviews, []

    def _disposition(self, record: WorkingRecord) -> Disposition:
        actions = {issue.action for issue in record.issues}
        if RuleAction.REVIEW in actions:
            return Disposition.PENDING_REVIEW
        if RuleAction.FLAG in actions:
            return Disposition.FLAGGED
        return Disposition.WORKING
