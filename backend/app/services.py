"""Import orchestration, persistence, review actions, quality, and export.

Cleaning, matching, and merge stay in the pipeline and rule pack. This
module stages a file, calls those stages, and writes stored objects.
Failed imports never touch canonical properties.
"""

from __future__ import annotations

import csv
import hashlib
import io
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.contracts.api import (
    EXPORT_CSV_COLUMNS,
    AuditEventOut,
    ClusterCandidateOut,
    ClusterDetail,
    ClusterMemberOut,
    ImportCreateResponse,
    ImportDetail,
    ImportReport,
    ImportSummary,
    IssueOut,
    PageMeta,
    PropertyDetail,
    PropertySummary,
    ReviewActionResponse,
    ReviewItemDetail,
    ReviewItemSummary,
    RulePackResponse,
)
from app.contracts.enums import (
    AuditActor,
    ClusterStatus,
    Disposition,
    EntityType,
    ErrorType,
    ImportStatus,
    ReviewItemKind,
    ReviewItemStatus,
    ZipClass,
)
from app.contracts.field_catalog import FIELD_CATALOG, QUALITY_FIELDS, V1_FIELD_NAMES
from app.contracts.models import (
    AuditEventRow,
    ImportRow,
    MatchCandidateRow,
    MatchClusterRow,
    PropertyRow,
    RawRecordRow,
    RecordRow,
    ReviewItemRow,
    RulePackRow,
    RuleRow,
    QualitySnapshotRow,
)
from app.contracts.rule_pack import RulePack
from app.contracts.types import (
    AuditEventDraft,
    MatchClusterDraft,
    ProblemTypeCounts,
    QualityCounts,
    Issue,
    RawRecordDraft,
    ReviewItemDraft,
    SourceQuality,
    WorkingRecord,
)
from app.pipeline.address import normalize_address
from app.pipeline.clusters import cluster_status_for
from app.pipeline.coerce import CatalogCoerceStage, is_missing
from app.pipeline.match import AddressMatcherV1, AddressMatchStage
from app.pipeline.merge import ClusterMergeStage, FieldAwareMergePolicy
from app.pipeline.stage import CsvImportStage
from app.pipeline.validate import RuleValidateStage
from app.rules.loader import load_default_rule_pack

_PROPERTY_COLUMNS = tuple(
    name for name in V1_FIELD_NAMES if name not in {"id", "record_id"}
)
_UNUSABLE = {ErrorType.MISSING, ErrorType.INVALID}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _as_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, Decimal):
        return int(value)
    return None


def _as_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def ensure_rule_pack(session: Session) -> tuple[RulePack, RulePackRow]:
    """Load the default pack and persist it as the active stored pack."""
    rule_pack = load_default_rule_pack()
    row = session.scalar(
        select(RulePackRow).where(
            RulePackRow.pack_key == rule_pack.id,
            RulePackRow.version == rule_pack.version,
        )
    )
    if row is None:
        row = RulePackRow(
            pack_key=rule_pack.id,
            name=rule_pack.name,
            version=rule_pack.version,
            is_active=True,
            payload=rule_pack.model_dump(mode="json"),
        )
        session.add(row)
        session.flush()
        for rule in rule_pack.rules:
            session.add(
                RuleRow(
                    rule_pack_id=row.id,
                    rule_key=rule.id,
                    fields=list(rule.fields),
                    severity=rule.severity.value,
                    action=rule.action.value,
                    error_type=rule.error_type.value,
                    parameters=dict(rule.parameters),
                    enabled=rule.enabled,
                    description=rule.description,
                )
            )
        session.flush()
    elif not row.is_active:
        row.is_active = True
        session.flush()
    return rule_pack, row


def _issue_dicts(record: WorkingRecord) -> list[dict[str, Any]]:
    return [issue.model_dump(mode="json") for issue in record.issues]


def _count_issues(issues: list[Issue]) -> ProblemTypeCounts:
    counts = ProblemTypeCounts()
    mapping = {
        ErrorType.SCHEMA: "schema_errors",
        ErrorType.COERCION: "coercion",
        ErrorType.MISSING: "missing",
        ErrorType.INVALID: "invalid",
        ErrorType.SUSPICIOUS: "suspicious",
        ErrorType.IDENTITY: "identity",
    }
    for issue in issues:
        field_name = mapping[issue.error_type]
        setattr(counts, field_name, getattr(counts, field_name) + 1)
    return counts


def _field_ok(record: WorkingRecord, field: str) -> bool:
    if is_missing(record.working_values.get(field)):
        return False
    for issue in record.issues:
        if issue.field == field and issue.error_type in _UNUSABLE:
            return False
    if record.disposition == Disposition.PENDING_REVIEW:
        return False
    return True


def _quality_for(records: list[WorkingRecord], counts_before: ProblemTypeCounts, counts_after: ProblemTypeCounts) -> QualityCounts:
    expected = 0
    present = 0
    for record in records:
        if record.disposition == Disposition.MERGED_LOSER:
            continue
        expected += len(QUALITY_FIELDS)
        for field in QUALITY_FIELDS:
            if _field_ok(record, field):
                present += 1
    score = 0.0 if expected == 0 else round(100.0 * present / expected, 2)
    return QualityCounts(
        expected_fields=expected,
        present_valid_not_in_review=present,
        score=score,
        counts_before=counts_before,
        counts_after=counts_after,
    )


def _quality_by_source(
    records: list[WorkingRecord],
    counts_before: ProblemTypeCounts,
    counts_after: ProblemTypeCounts,
) -> list[SourceQuality]:
    grouped: dict[str, list[WorkingRecord]] = {}
    for record in records:
        source = record.source_normalized or _as_text(record.working_values.get("source")) or "unknown"
        grouped.setdefault(source, []).append(record)
    results: list[SourceQuality] = []
    for source, members in sorted(grouped.items()):
        results.append(
            SourceQuality(
                source=source,
                record_count=len(members),
                quality=_quality_for(members, counts_before, counts_after),
            )
        )
    return results


def _add_audit_row(
    session: Session,
    *,
    actor: str,
    actor_detail: str,
    entity_type: str,
    entity_id: UUID,
    reason: str,
    import_id: UUID,
    field: str | None = None,
    old_value: Any = None,
    new_value: Any = None,
    rule_id: str | None = None,
) -> None:
    session.add(
        AuditEventRow(
            actor=actor,
            actor_detail=actor_detail,
            entity_type=entity_type,
            entity_id=entity_id,
            field=field,
            old_value=_jsonable(old_value),
            new_value=_jsonable(new_value),
            reason=reason,
            rule_id=rule_id,
            import_id=import_id,
        )
    )


def _write_audit(
    session: Session,
    draft: AuditEventDraft,
    import_id: UUID,
    entity_ids: dict[tuple[str, str], UUID],
) -> None:
    entity_id = entity_ids.get((draft.entity_type.value, draft.entity_key))
    if entity_id is None:
        entity_id = import_id
    _add_audit_row(
        session,
        actor=draft.actor.value,
        actor_detail=draft.actor_detail,
        entity_type=draft.entity_type.value,
        entity_id=entity_id,
        field=draft.field,
        old_value=draft.old_value,
        new_value=draft.new_value,
        reason=draft.reason,
        rule_id=draft.rule_id,
        import_id=import_id,
    )


def _reviewer_audit(
    session: Session,
    *,
    import_id: UUID,
    entity_type: EntityType,
    entity_id: UUID,
    actor_detail: str,
    reason: str,
    field: str | None = None,
    old_value: Any = None,
    new_value: Any = None,
) -> None:
    _add_audit_row(
        session,
        actor=AuditActor.REVIEWER.value,
        actor_detail=actor_detail,
        entity_type=entity_type.value,
        entity_id=entity_id,
        field=field,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        import_id=import_id,
    )


def _property_identity(address: Any, state: Any, pack: RulePack) -> tuple[str, str] | None:
    normalized = normalize_address(_as_text(address), pack.matcher.street_suffix_aliases)
    state_code = _as_text(state)
    if normalized is None or state_code is None or len(state_code) != 2:
        return None
    return normalized, state_code.upper()


def _find_existing_property(session: Session, address: Any, state: Any, pack: RulePack) -> PropertyRow | None:
    identity = _property_identity(address, state, pack)
    if identity is None:
        return None
    for row in session.scalars(select(PropertyRow)).all():
        existing = _property_identity(row.address, row.state, pack)
        if existing == identity:
            return row
    return None


def _values_differ(left: dict[str, Any], right: PropertyRow) -> bool:
    for column in _PROPERTY_COLUMNS:
        incoming = left.get(column)
        current = getattr(right, column)
        if isinstance(current, Decimal):
            current = float(current)
        if is_missing(incoming) and is_missing(current):
            continue
        if isinstance(incoming, (int, float)) and isinstance(current, (int, float)):
            if float(incoming) != float(current):
                return True
            continue
        if incoming != current:
            return True
    return False


def _apply_values_to_property(row: PropertyRow, values: dict[str, Any]) -> None:
    row.address = _as_text(values.get("address"))
    row.city = _as_text(values.get("city"))
    state = _as_text(values.get("state"))
    row.state = state.upper() if state else None
    row.zip = _as_text(values.get("zip"))
    row.property_type = _as_text(values.get("property_type"))
    row.beds = _as_float(values.get("beds"))
    row.baths = _as_float(values.get("baths"))
    row.sqft = _as_float(values.get("sqft"))
    row.year_built = _as_int(values.get("year_built"))
    row.lot_sqft = _as_float(values.get("lot_sqft"))
    row.list_price = _as_float(values.get("list_price"))
    row.arv_estimate = _as_float(values.get("arv_estimate"))
    row.repair_estimate = _as_float(values.get("repair_estimate"))
    row.rent_estimate_monthly = _as_float(values.get("rent_estimate_monthly"))
    row.days_listed = _as_int(values.get("days_listed"))
    row.status = _as_text(values.get("status"))
    row.source = _as_text(values.get("source"))
    row.listed_date = _as_text(values.get("listed_date"))


def _lineage_payload(decision_values: dict[str, Any], winning: dict[str, str], record_ids: dict[str, RecordRow]) -> dict[str, Any]:
    lineage: dict[str, Any] = {}
    for field, value in decision_values.items():
        winner_key = winning.get(field)
        winner = record_ids.get(winner_key) if winner_key else None
        lineage[field] = {
            "working_value": _jsonable(value),
            "winning_record_key": winner_key,
            "winning_record_id": str(winner.id) if winner is not None else None,
            "winning_source": winner.source_normalized if winner is not None else None,
        }
    return lineage


def _trusted_disposition(disposition: Disposition) -> bool:
    return disposition in {Disposition.TRUSTED, Disposition.FLAGGED}


def _add_match_candidate(
    session: Session,
    record_rows: dict[str, RecordRow],
    cluster_id: UUID,
    left_key: str,
    right_key: str,
    *,
    score: float,
    reason: str,
    strategy_id: str,
    blocking_key: str,
    decision: str,
) -> None:
    left = record_rows.get(left_key)
    right = record_rows.get(right_key)
    if left is None or right is None:
        return
    session.add(
        MatchCandidateRow(
            cluster_id=cluster_id,
            left_record_id=left.id,
            right_record_id=right.id,
            score=score,
            reason=reason,
            strategy_id=strategy_id,
            blocking_key=blocking_key,
            decision=decision,
        )
    )


def run_import(session: Session, filename: str, file_bytes: bytes) -> ImportCreateResponse:
    """Stage, clean, match, merge, and persist one CSV import."""
    pack, pack_row = ensure_rule_pack(session)
    staged = CsvImportStage().stage(file_bytes, filename, FIELD_CATALOG)
    import_row = ImportRow(
        filename=filename,
        content_sha256=hashlib.sha256(file_bytes).hexdigest(),
        status=ImportStatus.PROCESSING.value,
        rule_pack_id=pack_row.id,
        rule_pack_version=pack.version,
        extra_headers=list(staged.extra_headers),
        blank_rows_skipped=staged.blank_rows_skipped,
        summary_metrics={},
    )
    session.add(import_row)
    session.flush()

    if staged.rejected:
        message = staged.file_issues[0].message if staged.file_issues else "Import failed schema checks."
        import_row.status = ImportStatus.FAILED_SCHEMA.value
        import_row.error_message = message
        import_row.completed_at = utcnow()
        import_row.summary_metrics = {
            "file_issues": [issue.model_dump(mode="json") for issue in staged.file_issues]
        }
        session.commit()
        session.refresh(import_row)
        return ImportCreateResponse(
            id=import_row.id,
            filename=import_row.filename,
            status=ImportStatus(import_row.status),
            error_message=import_row.error_message,
        )

    raw_by_number: dict[int, RawRecordRow] = {}
    for raw in staged.raw_records:
        raw_row = RawRecordRow(
            import_id=import_row.id,
            row_number=raw.row_number,
            raw_values=dict(raw.raw_values),
            extra_columns=dict(raw.extra_columns),
            is_blank=raw.is_blank,
        )
        session.add(raw_row)
        raw_by_number[raw.row_number] = raw_row
    session.flush()

    coerced = CatalogCoerceStage().coerce(staged.raw_records, FIELD_CATALOG, pack)
    validated = RuleValidateStage().validate(coerced.records, FIELD_CATALOG, pack)
    matched = AddressMatchStage().match(validated.records, pack, [AddressMatcherV1()])
    merged = ClusterMergeStage().merge(
        matched.clusters,
        validated.records,
        pack,
        FieldAwareMergePolicy(),
    )

    record_rows: dict[str, RecordRow] = {}
    for working in merged.records:
        raw_row = raw_by_number[working.raw_row_number]
        record_row = RecordRow(
            import_id=import_row.id,
            raw_record_id=raw_row.id,
            record_key=working.record_key,
            original_values=dict(working.original_values),
            working_values=dict(working.working_values),
            extra_columns=dict(working.extra_columns),
            issues=_issue_dicts(working),
            disposition=working.disposition.value,
            source_normalized=working.source_normalized,
            zip_class=working.zip_class.value if working.zip_class else None,
        )
        session.add(record_row)
        record_rows[working.record_key] = record_row
    session.flush()

    match_by_key = {cluster.cluster_key: cluster for cluster in matched.clusters}
    cluster_rows: dict[str, MatchClusterRow] = {}
    member_keys_by_cluster: dict[str, list[str]] = {}
    for decision in merged.decisions:
        matched_cluster = match_by_key.get(decision.cluster_key)
        if matched_cluster is not None:
            member_keys = list(matched_cluster.member_record_keys)
            blocking_key = matched_cluster.blocking_key
        else:
            member_keys = []
            seen_keys: set[str] = set()
            for candidate in decision.field_candidates:
                if candidate.record_key not in seen_keys:
                    seen_keys.add(candidate.record_key)
                    member_keys.append(candidate.record_key)
            if not member_keys and decision.cluster_key.startswith("singleton:"):
                member_keys = [decision.cluster_key.removeprefix("singleton:")]
            blocking_key = decision.cluster_key
        member_keys_by_cluster[decision.cluster_key] = member_keys
        cluster_row = MatchClusterRow(
            import_id=import_row.id,
            cluster_key=decision.cluster_key,
            blocking_key=blocking_key,
            status=cluster_status_for(decision).value,
            member_record_ids=[str(record_rows[key].id) for key in member_keys if key in record_rows],
        )
        session.add(cluster_row)
        cluster_rows[decision.cluster_key] = cluster_row
    session.flush()

    for cluster in matched.clusters:
        cluster_row = cluster_rows.get(cluster.cluster_key)
        if cluster_row is None:
            continue
        for candidate in cluster.candidates:
            _add_match_candidate(
                session,
                record_rows,
                cluster_row.id,
                candidate.left_record_key,
                candidate.right_record_key,
                score=candidate.score,
                reason=candidate.reason,
                strategy_id=candidate.strategy_id,
                blocking_key=candidate.blocking_key,
                decision=candidate.decision.value,
            )

    for draft in matched.review_item_drafts:
        left_key = str(draft.payload.get("left_record_key", ""))
        right_key = str(draft.payload.get("right_record_key", ""))
        # Weak pairs are not auto-clustered; attach the candidate to the left singleton.
        cluster_row = cluster_rows.get(f"singleton:{left_key}")
        if cluster_row is None:
            continue
        _add_match_candidate(
            session,
            record_rows,
            cluster_row.id,
            left_key,
            right_key,
            score=float(draft.payload.get("score", 0)),
            reason=draft.reason,
            strategy_id=str(draft.payload.get("strategy_id", pack.matcher.strategy_id)),
            blocking_key=str(draft.payload.get("blocking_key", "")),
            decision="review",
        )

    entity_ids: dict[tuple[str, str], UUID] = {
        (EntityType.IMPORT.value, str(import_row.id)): import_row.id,
    }
    for key, row in record_rows.items():
        entity_ids[(EntityType.RECORD.value, key)] = row.id
    for key, row in cluster_rows.items():
        entity_ids[(EntityType.CLUSTER.value, key)] = row.id

    property_by_cluster: dict[str, PropertyRow] = {}
    review_drafts: list[tuple[ReviewItemDraft, UUID | None, UUID | None, UUID | None]] = []

    for decision in merged.decisions:
        cluster_row = cluster_rows[decision.cluster_key]
        member_keys = member_keys_by_cluster[decision.cluster_key]
        existing = _find_existing_property(
            session,
            decision.canonical_values.get("address"),
            decision.canonical_values.get("state"),
            pack,
        )
        incoming_trusted = _trusted_disposition(decision.disposition)
        property_row: PropertyRow
        if existing is not None and existing.last_review_edit_at is not None and _values_differ(
            decision.canonical_values, existing
        ):
            property_row = existing
            review_drafts.append(
                (
                    ReviewItemDraft(
                        kind=ReviewItemKind.IMPORT_CONFLICT,
                        cluster_key=decision.cluster_key,
                        current_value={column: _jsonable(getattr(existing, column)) for column in _PROPERTY_COLUMNS},
                        proposed_value={column: _jsonable(decision.canonical_values.get(column)) for column in _PROPERTY_COLUMNS},
                        payload={
                            "existing_property_id": str(existing.id),
                            "incoming_values": {
                                column: _jsonable(decision.canonical_values.get(column))
                                for column in _PROPERTY_COLUMNS
                            },
                        },
                        reason="A later import would overwrite a reviewer-edited canonical row.",
                    ),
                    None,
                    cluster_row.id,
                    existing.id,
                )
            )
            incoming_trusted = False
            cluster_row.status = ClusterStatus.PENDING_REVIEW.value
        elif existing is not None:
            property_row = existing
            _apply_values_to_property(property_row, decision.canonical_values)
            property_row.trusted = incoming_trusted
            property_row.cluster_id = cluster_row.id
            property_row.field_lineage = _lineage_payload(
                decision.canonical_values, decision.winning_record_keys, record_rows
            )
            property_row.last_import_id = import_row.id
            property_row.source = _as_text(decision.canonical_values.get("source"))
        else:
            property_row = PropertyRow(
                cluster_id=cluster_row.id,
                trusted=incoming_trusted,
                field_lineage=_lineage_payload(
                    decision.canonical_values, decision.winning_record_keys, record_rows
                ),
                last_import_id=import_row.id,
            )
            _apply_values_to_property(property_row, decision.canonical_values)
            session.add(property_row)
            session.flush()

        cluster_row.canonical_property_id = property_row.id
        property_by_cluster[decision.cluster_key] = property_row
        entity_ids[(EntityType.PROPERTY.value, decision.cluster_key)] = property_row.id
        for key in member_keys:
            record_rows[key].cluster_id = cluster_row.id
            record_rows[key].property_id = property_row.id
            if not incoming_trusted and record_rows[key].disposition not in {
                Disposition.MERGED_LOSER.value,
                Disposition.REJECTED.value,
            }:
                if decision.disposition == Disposition.PENDING_REVIEW:
                    record_rows[key].disposition = Disposition.PENDING_REVIEW.value

        for draft in decision.review_item_drafts:
            review_drafts.append((draft, None, cluster_row.id, property_row.id))

    session.flush()

    for draft in validated.review_item_drafts:
        record_row = record_rows.get(draft.record_key or "")
        review_drafts.append(
            (
                draft,
                record_row.id if record_row is not None else None,
                record_row.cluster_id if record_row is not None else None,
                record_row.property_id if record_row is not None else None,
            )
        )
    for draft in matched.review_item_drafts:
        record_row = record_rows.get(draft.record_key or "")
        payload = dict(draft.payload)
        left = record_rows.get(str(payload.get("left_record_key", "")))
        right = record_rows.get(str(payload.get("right_record_key", "")))
        if left is not None:
            payload["left_record_id"] = str(left.id)
        if right is not None:
            payload["right_record_id"] = str(right.id)
        draft = draft.model_copy(update={"payload": payload})
        review_drafts.append(
            (
                draft,
                record_row.id if record_row is not None else None,
                record_row.cluster_id if record_row is not None else None,
                record_row.property_id if record_row is not None else None,
            )
        )

    rewritten_property_ids = {row.id for row in property_by_cluster.values()}
    if rewritten_property_ids:
        stale_reviews = session.scalars(
            select(ReviewItemRow).where(
                ReviewItemRow.status == ReviewItemStatus.OPEN.value,
                ReviewItemRow.import_id != import_row.id,
                ReviewItemRow.property_id.in_(rewritten_property_ids),
            )
        ).all()
        for stale in stale_reviews:
            stale.status = ReviewItemStatus.REJECTED.value
            stale.resolved_at = utcnow()
            stale.resolved_by = AuditActor.SYSTEM.value
            stale.resolution = {
                "action": "supersede",
                "reason": "A later import replaced this review item.",
            }
            _add_audit_row(
                session,
                actor=AuditActor.SYSTEM.value,
                actor_detail="import",
                entity_type=EntityType.REVIEW_ITEM.value,
                entity_id=stale.id,
                reason="A later import replaced this review item.",
                import_id=import_row.id,
                new_value={"status": stale.status},
            )

    for property_row in session.scalars(select(PropertyRow).where(PropertyRow.trusted.is_(True))).all():
        if not _canonical_ready_for_trust(property_row):
            property_row.trusted = False

    open_review_count = 0
    for draft, record_id, cluster_id, property_id in review_drafts:
        session.add(
            ReviewItemRow(
                import_id=import_row.id,
                kind=draft.kind.value,
                status=ReviewItemStatus.OPEN.value,
                record_id=record_id,
                cluster_id=cluster_id,
                property_id=property_id,
                field=draft.field,
                current_value=_jsonable(draft.current_value),
                proposed_value=_jsonable(draft.proposed_value),
                payload=dict(draft.payload),
                reason=draft.reason,
            )
        )
        open_review_count += 1
    session.flush()

    for draft in (
        list(coerced.audit_events)
        + list(validated.audit_events)
        + list(matched.audit_events)
        + list(merged.audit_events)
    ):
        _write_audit(session, draft, import_row.id, entity_ids)

    before_issues = list(coerced.issues) + list(validated.issues)
    after_issues = [
        issue
        for record in merged.records
        for issue in record.issues
        if issue.error_type != ErrorType.COERCION
    ]
    counts_before = _count_issues(before_issues)
    counts_after = _count_issues(after_issues)
    quality = _quality_for(merged.records, counts_before, counts_after)
    quality_by_source = _quality_by_source(merged.records, counts_before, counts_after)

    trusted_count = sum(1 for row in property_by_cluster.values() if row.trusted)
    flagged_count = sum(1 for record in merged.records if record.disposition == Disposition.FLAGGED)
    rejected_count = sum(1 for record in merged.records if record.disposition == Disposition.REJECTED)
    coerced_count = sum(1 for record in coerced.records if any(item.coerced for item in record.lineage))

    report = ImportReport(
        rows_arrived=len(staged.raw_records) + staged.blank_rows_skipped,
        blank_rows_skipped=staged.blank_rows_skipped,
        extra_headers=list(staged.extra_headers),
        coerced_count=coerced_count,
        flagged_count=flagged_count,
        review_open_count=open_review_count,
        trusted_count=trusted_count,
        rejected_count=rejected_count,
        counts_before=counts_before,
        counts_after=counts_after,
        quality=quality,
        quality_by_source=quality_by_source,
    )
    import_row.row_count_arrived = report.rows_arrived
    import_row.status = ImportStatus.COMPLETED.value
    import_row.completed_at = utcnow()
    import_row.summary_metrics = report.model_dump(mode="json")

    session.add(
        QualitySnapshotRow(
            import_id=import_row.id,
            scope="import",
            source="",
            record_count=len(merged.records),
            expected_fields=quality.expected_fields,
            present_valid_not_in_review=quality.present_valid_not_in_review,
            score=quality.score,
            counts_before=counts_before.model_dump(mode="json", by_alias=True),
            counts_after=counts_after.model_dump(mode="json", by_alias=True),
        )
    )
    for source_quality in quality_by_source:
        session.add(
            QualitySnapshotRow(
                import_id=import_row.id,
                scope="source",
                source=source_quality.source,
                record_count=source_quality.record_count,
                expected_fields=source_quality.quality.expected_fields,
                present_valid_not_in_review=source_quality.quality.present_valid_not_in_review,
                score=source_quality.quality.score,
                counts_before=counts_before.model_dump(mode="json", by_alias=True),
                counts_after=counts_after.model_dump(mode="json", by_alias=True),
            )
        )

    session.commit()
    session.refresh(import_row)
    return ImportCreateResponse(
        id=import_row.id,
        filename=import_row.filename,
        status=ImportStatus(import_row.status),
        error_message=import_row.error_message,
    )


def _open_review_counts(session: Session, import_ids: list[UUID]) -> dict[UUID, int]:
    if not import_ids:
        return {}
    rows = session.execute(
        select(ReviewItemRow.import_id, func.count())
        .where(
            ReviewItemRow.import_id.in_(import_ids),
            ReviewItemRow.status == ReviewItemStatus.OPEN.value,
        )
        .group_by(ReviewItemRow.import_id)
    ).all()
    return {import_id: int(count) for import_id, count in rows}


def _import_summary(row: ImportRow, review_open_count: int | None = None) -> ImportSummary:
    metrics = row.summary_metrics or {}
    quality = metrics.get("quality") or {}
    snapshot_open = int(metrics.get("review_open_count") or 0)
    return ImportSummary(
        id=row.id,
        filename=row.filename,
        status=ImportStatus(row.status),
        rule_pack_version=row.rule_pack_version,
        created_at=row.created_at,
        completed_at=row.completed_at,
        rows_arrived=row.row_count_arrived,
        review_open_count=snapshot_open if review_open_count is None else review_open_count,
        quality_score=quality.get("score"),
    )


def list_imports(
    session: Session,
    *,
    status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[ImportSummary], PageMeta]:
    query: Select[tuple[ImportRow]] = select(ImportRow)
    count_query = select(func.count()).select_from(ImportRow)
    if status:
        query = query.where(ImportRow.status == status)
        count_query = count_query.where(ImportRow.status == status)
    total = int(session.scalar(count_query) or 0)
    rows = session.scalars(query.order_by(ImportRow.created_at.desc()).limit(limit).offset(offset)).all()
    open_counts = _open_review_counts(session, [row.id for row in rows])
    return (
        [_import_summary(row, open_counts.get(row.id, 0)) for row in rows],
        PageMeta(total=total, limit=limit, offset=offset),
    )


def get_import(session: Session, import_id: UUID) -> ImportDetail | None:
    row = session.get(ImportRow, import_id)
    if row is None:
        return None
    report = None
    if row.status == ImportStatus.COMPLETED.value and row.summary_metrics:
        report = ImportReport.model_validate(row.summary_metrics)
        open_count = session.scalar(
            select(func.count()).select_from(ReviewItemRow).where(
                ReviewItemRow.import_id == row.id,
                ReviewItemRow.status == ReviewItemStatus.OPEN.value,
            )
        )
        report = report.model_copy(update={"review_open_count": int(open_count or 0)})
    live_open = None if report is None else report.review_open_count
    summary = _import_summary(row, live_open)
    return ImportDetail(
        **summary.model_dump(),
        content_sha256=row.content_sha256,
        blank_rows_skipped=row.blank_rows_skipped,
        extra_headers=list(row.extra_headers or []),
        error_message=row.error_message,
        report=report,
    )


def _review_summary(row: ReviewItemRow) -> ReviewItemSummary:
    return ReviewItemSummary(
        id=row.id,
        import_id=row.import_id,
        kind=ReviewItemKind(row.kind),
        status=ReviewItemStatus(row.status),
        field=row.field,
        record_id=row.record_id,
        cluster_id=row.cluster_id,
        property_id=row.property_id,
        reason=row.reason,
        created_at=row.created_at,
    )


def list_review_items(
    session: Session,
    *,
    status: str | None,
    import_id: UUID | None,
    kind: str | None,
    limit: int,
    offset: int,
) -> tuple[list[ReviewItemSummary], PageMeta]:
    query = select(ReviewItemRow)
    count_query = select(func.count()).select_from(ReviewItemRow)
    if status:
        query = query.where(ReviewItemRow.status == status)
        count_query = count_query.where(ReviewItemRow.status == status)
    if import_id:
        query = query.where(ReviewItemRow.import_id == import_id)
        count_query = count_query.where(ReviewItemRow.import_id == import_id)
    if kind:
        query = query.where(ReviewItemRow.kind == kind)
        count_query = count_query.where(ReviewItemRow.kind == kind)
    total = int(session.scalar(count_query) or 0)
    rows = session.scalars(
        query.order_by(ReviewItemRow.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return [_review_summary(row) for row in rows], PageMeta(total=total, limit=limit, offset=offset)


def get_cluster(session: Session, cluster_id: UUID) -> ClusterDetail | None:
    cluster = session.get(MatchClusterRow, cluster_id)
    if cluster is None:
        return None
    members: list[ClusterMemberOut] = []
    field_candidates: dict[str, list[dict[str, Any]]] = {}
    for record_id in cluster.member_record_ids:
        record = session.get(RecordRow, UUID(record_id))
        if record is None:
            continue
        members.append(
            ClusterMemberOut(
                record_id=record.id,
                record_key=record.record_key,
                source=record.source_normalized,
                disposition=Disposition(record.disposition),
                working_values=dict(record.working_values),
                issues=[IssueOut.model_validate(issue) for issue in record.issues],
            )
        )
        for field in V1_FIELD_NAMES:
            field_candidates.setdefault(field, []).append(
                {
                    "record_id": str(record.id),
                    "record_key": record.record_key,
                    "source": record.source_normalized,
                    "value": record.working_values.get(field),
                }
            )
    candidates = []
    for candidate in session.scalars(
        select(MatchCandidateRow).where(MatchCandidateRow.cluster_id == cluster.id)
    ).all():
        candidates.append(
            ClusterCandidateOut(
                left_record_id=candidate.left_record_id,
                right_record_id=candidate.right_record_id,
                score=candidate.score,
                reason=candidate.reason,
                strategy_id=candidate.strategy_id,
                decision=candidate.decision,  # type: ignore[arg-type]
            )
        )
    return ClusterDetail(
        id=cluster.id,
        import_id=cluster.import_id,
        cluster_key=cluster.cluster_key,
        blocking_key=cluster.blocking_key,
        status=ClusterStatus(cluster.status),
        canonical_property_id=cluster.canonical_property_id,
        members=members,
        candidates=candidates,
        field_candidates=field_candidates,
    )


def get_review_item(session: Session, item_id: UUID) -> ReviewItemDetail | None:
    row = session.get(ReviewItemRow, item_id)
    if row is None:
        return None
    cluster = get_cluster(session, row.cluster_id) if row.cluster_id else None
    summary = _review_summary(row)
    return ReviewItemDetail(
        **summary.model_dump(),
        current_value=row.current_value,
        proposed_value=row.proposed_value,
        payload=dict(row.payload or {}),
        resolution=row.resolution,
        resolved_at=row.resolved_at,
        resolved_by=row.resolved_by,
        cluster=cluster,
    )


def _open_reviews_for(
    session: Session,
    *,
    record_id: UUID | None = None,
    cluster_id: UUID | None = None,
    property_id: UUID | None = None,
) -> list[ReviewItemRow]:
    query = select(ReviewItemRow).where(ReviewItemRow.status == ReviewItemStatus.OPEN.value)
    clauses = []
    if record_id is not None:
        clauses.append(ReviewItemRow.record_id == record_id)
    if cluster_id is not None:
        clauses.append(ReviewItemRow.cluster_id == cluster_id)
    if property_id is not None:
        clauses.append(ReviewItemRow.property_id == property_id)
    if not clauses:
        return []
    return list(session.scalars(query.where(or_(*clauses))).all())


def _canonical_ready_for_trust(property_row: PropertyRow) -> bool:
    """Trusted export requires the catalog's required identity and source values."""
    required = [spec.name for spec in FIELD_CATALOG if spec.required_value]
    return all(not is_missing(getattr(property_row, name, None)) for name in required)


def _ambiguous_date_unresolved(session: Session, item: ReviewItemRow) -> bool:
    """Approve stays blocked while this item's own date is still ambiguous."""
    if item.kind != ReviewItemKind.AMBIGUOUS_DATE.value:
        return False
    values: list[Any] = []
    if item.current_value is not None:
        values.append(item.current_value)
    if item.record_id:
        record = session.get(RecordRow, item.record_id)
        if record is not None:
            values.append(record.working_values.get(item.field or "listed_date"))
    if not values and item.property_id:
        property_row = session.get(PropertyRow, item.property_id)
        if property_row is not None:
            values.append(property_row.listed_date)
    if not values:
        return True
    return all(not _is_iso_date(value) for value in values)


def _is_iso_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _refresh_trust(session: Session, item: ReviewItemRow) -> None:
    remaining = _open_reviews_for(
        session,
        record_id=item.record_id,
        cluster_id=item.cluster_id,
        property_id=item.property_id,
    )
    remaining = [row for row in remaining if row.id != item.id]
    if remaining:
        return
    if item.property_id:
        property_row = session.get(PropertyRow, item.property_id)
        if property_row is not None and item.status != ReviewItemStatus.REJECTED.value:
            property_row.trusted = _canonical_ready_for_trust(property_row)
    if item.cluster_id:
        cluster = session.get(MatchClusterRow, item.cluster_id)
        if cluster is not None:
            cluster.status = ClusterStatus.RESOLVED.value
            for record_id in cluster.member_record_ids:
                record = session.get(RecordRow, UUID(record_id))
                if record is None:
                    continue
                if record.disposition == Disposition.PENDING_REVIEW.value:
                    record.disposition = (
                        Disposition.REJECTED.value
                        if item.status == ReviewItemStatus.REJECTED.value
                        else Disposition.TRUSTED.value
                    )
    elif item.record_id:
        record = session.get(RecordRow, item.record_id)
        if record is not None and record.disposition == Disposition.PENDING_REVIEW.value:
            record.disposition = (
                Disposition.REJECTED.value
                if item.status == ReviewItemStatus.REJECTED.value
                else Disposition.TRUSTED.value
            )


def _raw_values_from_working(record: RecordRow) -> dict[str, str | None]:
    values: dict[str, str | None] = {}
    for name in V1_FIELD_NAMES:
        value = record.working_values.get(name)
        values[name] = None if value is None else str(value)
    return values


def _identity_issues(record: RecordRow) -> list[Issue]:
    issues: list[Issue] = []
    for item in record.issues:
        if item.get("error_type") == ErrorType.IDENTITY.value:
            issues.append(Issue.model_validate(item))
    return issues


def _working_from_record(session: Session, record: RecordRow, pack: RulePack) -> WorkingRecord:
    raw = session.get(RawRecordRow, record.raw_record_id)
    row_number = raw.row_number if raw is not None else 1
    recovered = CatalogCoerceStage().coerce(
        [RawRecordDraft(row_number=row_number, raw_values=_raw_values_from_working(record))],
        FIELD_CATALOG,
        pack,
    )
    recovered_record = recovered.records[0] if recovered.records else None
    zip_class = None
    if record.zip_class:
        zip_class = ZipClass(record.zip_class)
    elif recovered_record is not None:
        zip_class = recovered_record.zip_class
    return WorkingRecord(
        raw_row_number=row_number,
        record_key=record.record_key,
        original_values=dict(record.original_values),
        working_values=dict(record.working_values),
        extra_columns=dict(record.extra_columns),
        issues=_identity_issues(record),
        disposition=Disposition(record.disposition),
        source_normalized=record.source_normalized,
        zip_class=zip_class,
        date_outcomes={} if recovered_record is None else dict(recovered_record.date_outcomes),
    )


def apply_review_action(
    session: Session,
    item_id: UUID,
    *,
    action: str,
    actor: str,
    reason: str | None,
    values: dict[str, Any] | None = None,
) -> ReviewActionResponse | None:
    item = session.get(ReviewItemRow, item_id)
    if item is None:
        return None
    if item.status != ReviewItemStatus.OPEN.value:
        raise ValueError("Review item is already resolved.")

    pack, _pack_row = ensure_rule_pack(session)
    if action == "approve" and _ambiguous_date_unresolved(session, item):
        raise ValueError("Edit the ambiguous date to a single calendar date before approving.")
    now = utcnow()
    item.resolved_at = now
    item.resolved_by = actor
    item.resolution = {"action": action, "reason": reason, "values": values}

    if action == "approve":
        item.status = ReviewItemStatus.APPROVED.value
        if item.kind == ReviewItemKind.WEAK_MATCH.value:
            _approve_weak_match(session, item, pack)
        elif item.kind == ReviewItemKind.IMPORT_CONFLICT.value and item.property_id:
            property_row = session.get(PropertyRow, item.property_id)
            incoming = (item.payload or {}).get("incoming_values") or item.proposed_value or {}
            if property_row is not None and isinstance(incoming, dict):
                old = {column: _jsonable(getattr(property_row, column)) for column in _PROPERTY_COLUMNS}
                _apply_values_to_property(property_row, incoming)
                property_row.last_import_id = item.import_id
                _reviewer_audit(
                    session,
                    import_id=item.import_id,
                    entity_type=EntityType.PROPERTY,
                    entity_id=property_row.id,
                    actor_detail=actor,
                    reason=reason or "Reviewer approved the later import values.",
                    old_value=old,
                    new_value=incoming,
                )
        _reviewer_audit(
            session,
            import_id=item.import_id,
            entity_type=EntityType.REVIEW_ITEM,
            entity_id=item.id,
            actor_detail=actor,
            reason=reason or "Reviewer approved the item.",
            new_value={"status": item.status},
        )
        _refresh_trust(session, item)
    elif action == "reject":
        item.status = ReviewItemStatus.REJECTED.value
        if item.kind == ReviewItemKind.WEAK_MATCH.value:
            pass
        elif item.property_id and item.kind != ReviewItemKind.IMPORT_CONFLICT.value:
            property_row = session.get(PropertyRow, item.property_id)
            if property_row is not None:
                property_row.trusted = False
        if item.record_id and item.kind != ReviewItemKind.WEAK_MATCH.value:
            record = session.get(RecordRow, item.record_id)
            if record is not None:
                record.disposition = Disposition.REJECTED.value
        _reviewer_audit(
            session,
            import_id=item.import_id,
            entity_type=EntityType.REVIEW_ITEM,
            entity_id=item.id,
            actor_detail=actor,
            reason=reason or "Reviewer rejected the item.",
            new_value={"status": item.status},
        )
        if item.kind == ReviewItemKind.WEAK_MATCH.value:
            _refresh_trust(session, item)
        elif item.cluster_id:
            cluster = session.get(MatchClusterRow, item.cluster_id)
            if cluster is not None:
                cluster.status = ClusterStatus.RESOLVED.value
    elif action == "edit":
        if not values:
            raise ValueError("Edit requires values.")
        item.status = ReviewItemStatus.EDITED.value
        _apply_edit(session, item, values, pack, actor, reason or "Reviewer edited values.")
        _refresh_trust(session, item)
    else:
        raise ValueError(f"Unknown review action: {action}")

    session.commit()
    detail = get_review_item(session, item.id)
    assert detail is not None
    return ReviewActionResponse(item=detail, property_id=item.property_id)


def _apply_edit(
    session: Session,
    item: ReviewItemRow,
    values: dict[str, Any],
    pack: RulePack,
    actor: str,
    reason: str,
) -> None:
    unknown = [name for name in values if name not in V1_FIELD_NAMES]
    if unknown:
        raise ValueError(f"Unknown catalog fields: {unknown}")

    records: list[RecordRow] = []
    if item.record_id:
        record = session.get(RecordRow, item.record_id)
        if record is not None:
            records.append(record)
    elif item.cluster_id:
        cluster = session.get(MatchClusterRow, item.cluster_id)
        if cluster is not None:
            for record_id in cluster.member_record_ids:
                record = session.get(RecordRow, UUID(record_id))
                if record is not None:
                    records.append(record)

    import_records = list(
        session.scalars(select(RecordRow).where(RecordRow.import_id == item.import_id)).all()
    )
    working_records = [_working_from_record(session, record, pack) for record in import_records]
    by_key = {record.record_key: record for record in working_records}

    for record in records:
        raw_values = {name: None if record.working_values.get(name) is None else str(record.working_values.get(name)) for name in V1_FIELD_NAMES}
        for field, value in values.items():
            raw_values[field] = None if value is None else str(value)
            old = record.working_values.get(field)
            _reviewer_audit(
                session,
                import_id=item.import_id,
                entity_type=EntityType.RECORD,
                entity_id=record.id,
                actor_detail=actor,
                reason=reason,
                field=field,
                old_value=old,
                new_value=value,
            )
        raw = session.get(RawRecordRow, record.raw_record_id)
        row_number = raw.row_number if raw is not None else 1
        coerced = CatalogCoerceStage().coerce(
            [RawRecordDraft(row_number=row_number, raw_values=raw_values)],
            FIELD_CATALOG,
            pack,
        )
        if coerced.records:
            updated = coerced.records[0]
            record.working_values = dict(updated.working_values)
            record.source_normalized = updated.source_normalized
            record.zip_class = updated.zip_class.value if updated.zip_class else None
            if record.record_key in by_key:
                by_key[record.record_key].working_values = dict(updated.working_values)
                by_key[record.record_key].source_normalized = updated.source_normalized
                by_key[record.record_key].zip_class = updated.zip_class
                by_key[record.record_key].date_outcomes = dict(updated.date_outcomes)

    validated = RuleValidateStage().validate(list(by_key.values()), FIELD_CATALOG, pack)
    validated_by_key = {record.record_key: record for record in validated.records}
    open_items = list(
        session.scalars(
            select(ReviewItemRow).where(
                ReviewItemRow.import_id == item.import_id,
                ReviewItemRow.status == ReviewItemStatus.OPEN.value,
            )
        ).all()
    )
    open_record_ids = {row.record_id for row in open_items if row.record_id is not None}
    open_cluster_ids = {row.cluster_id for row in open_items if row.cluster_id is not None}
    open_property_ids = {row.property_id for row in open_items if row.property_id is not None}
    for record in import_records:
        working = validated_by_key.get(record.record_key)
        if working is None:
            continue
        record.working_values = dict(working.working_values)
        record.issues = _issue_dicts(working)
        record.zip_class = working.zip_class.value if working.zip_class else record.zip_class
        if record.disposition in {Disposition.MERGED_LOSER.value, Disposition.REJECTED.value}:
            continue
        still_open = (
            record.id in open_record_ids
            or (record.cluster_id is not None and record.cluster_id in open_cluster_ids)
            or (record.property_id is not None and record.property_id in open_property_ids)
        )
        if still_open:
            record.disposition = Disposition.PENDING_REVIEW.value
        else:
            record.disposition = working.disposition.value

    if item.property_id:
        property_row = session.get(PropertyRow, item.property_id)
        if property_row is not None:
            merged_values = {column: getattr(property_row, column) for column in _PROPERTY_COLUMNS}
            merged_values.update(values)
            if records:
                merged_values.update(
                    {field: records[0].working_values.get(field) for field in values}
                )
            old = {column: _jsonable(getattr(property_row, column)) for column in _PROPERTY_COLUMNS}
            _apply_values_to_property(property_row, merged_values)
            property_row.last_review_edit_at = utcnow()
            _reviewer_audit(
                session,
                import_id=item.import_id,
                entity_type=EntityType.PROPERTY,
                entity_id=property_row.id,
                actor_detail=actor,
                reason=reason,
                old_value=old,
                new_value=values,
            )


def _approve_weak_match(session: Session, item: ReviewItemRow, pack: RulePack) -> None:
    payload = item.payload or {}
    left_id = payload.get("left_record_id")
    right_id = payload.get("right_record_id")
    if not left_id or not right_id:
        return
    left = session.get(RecordRow, UUID(str(left_id)))
    right = session.get(RecordRow, UUID(str(right_id)))
    if left is None or right is None:
        return
    members = [_working_from_record(session, left, pack), _working_from_record(session, right, pack)]
    cluster_key = f"review:{left.record_key}:{right.record_key}"
    decision = FieldAwareMergePolicy().merge_cluster(
        MatchClusterDraft(
            cluster_key=cluster_key,
            blocking_key=str(payload.get("blocking_key") or cluster_key),
            member_record_keys=(left.record_key, right.record_key),
        ),
        members,
        pack,
    )
    cluster = MatchClusterRow(
        import_id=item.import_id,
        cluster_key=cluster_key,
        blocking_key=str(payload.get("blocking_key") or cluster_key),
        status=cluster_status_for(decision).value,
        member_record_ids=[str(left.id), str(right.id)],
    )
    session.add(cluster)
    session.flush()
    property_row = None
    if left.property_id:
        property_row = session.get(PropertyRow, left.property_id)
    if property_row is None:
        property_row = PropertyRow(cluster_id=cluster.id, trusted=_trusted_disposition(decision.disposition))
        session.add(property_row)
        session.flush()
    right_property_id = right.property_id
    _apply_values_to_property(property_row, decision.canonical_values)
    property_row.cluster_id = cluster.id
    property_row.trusted = _trusted_disposition(decision.disposition)
    property_row.last_import_id = item.import_id
    cluster.canonical_property_id = property_row.id
    left.cluster_id = cluster.id
    right.cluster_id = cluster.id
    left.property_id = property_row.id
    right.property_id = property_row.id
    item.cluster_id = cluster.id
    item.property_id = property_row.id
    if right_property_id and right_property_id != property_row.id:
        other = session.get(PropertyRow, right_property_id)
        if other is not None:
            other.trusted = False


def _property_summary(row: PropertyRow) -> PropertySummary:
    return PropertySummary(
        id=row.id,
        trusted=row.trusted,
        address=row.address,
        city=row.city,
        state=row.state,
        zip=row.zip,
        property_type=row.property_type,
        list_price=_as_float(row.list_price),
        status=row.status,
        source=row.source,
        listed_date=row.listed_date,
    )


def list_properties(
    session: Session,
    *,
    trusted: bool | None,
    city: str | None,
    state: str | None,
    source: str | None,
    status: str | None,
    q: str | None,
    limit: int,
    offset: int,
) -> tuple[list[PropertySummary], PageMeta]:
    query = select(PropertyRow)
    count_query = select(func.count()).select_from(PropertyRow)
    if trusted is not None:
        query = query.where(PropertyRow.trusted == trusted)
        count_query = count_query.where(PropertyRow.trusted == trusted)
    if city:
        query = query.where(PropertyRow.city == city)
        count_query = count_query.where(PropertyRow.city == city)
    if state:
        query = query.where(PropertyRow.state == state)
        count_query = count_query.where(PropertyRow.state == state)
    if source:
        query = query.where(PropertyRow.source == source)
        count_query = count_query.where(PropertyRow.source == source)
    if status:
        query = query.where(PropertyRow.status == status)
        count_query = count_query.where(PropertyRow.status == status)
    if q:
        like = f"%{q}%"
        clause = or_(
            PropertyRow.address.ilike(like),
            PropertyRow.city.ilike(like),
            PropertyRow.zip.ilike(like),
        )
        query = query.where(clause)
        count_query = count_query.where(clause)
    total = int(session.scalar(count_query) or 0)
    rows = session.scalars(query.order_by(PropertyRow.created_at.desc()).limit(limit).offset(offset)).all()
    return [_property_summary(row) for row in rows], PageMeta(total=total, limit=limit, offset=offset)


def _audit_out(row: AuditEventRow) -> AuditEventOut:
    return AuditEventOut(
        id=row.id,
        actor=AuditActor(row.actor),
        actor_detail=row.actor_detail,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        field=row.field,
        old_value=row.old_value,
        new_value=row.new_value,
        reason=row.reason,
        rule_id=row.rule_id,
        import_id=row.import_id,
        created_at=row.created_at,
    )


def get_property(session: Session, property_id: UUID) -> PropertyDetail | None:
    row = session.get(PropertyRow, property_id)
    if row is None:
        return None
    entity_ids = {row.id}
    if row.cluster_id:
        entity_ids.add(row.cluster_id)
        cluster = session.get(MatchClusterRow, row.cluster_id)
        if cluster is not None:
            for record_id in cluster.member_record_ids:
                entity_ids.add(UUID(record_id))
    events = session.scalars(
        select(AuditEventRow)
        .where(AuditEventRow.entity_id.in_(entity_ids))
        .order_by(AuditEventRow.created_at.asc())
    ).all()
    summary = _property_summary(row)
    return PropertyDetail(
        **summary.model_dump(),
        cluster_id=row.cluster_id,
        beds=_as_float(row.beds),
        baths=_as_float(row.baths),
        sqft=_as_float(row.sqft),
        year_built=row.year_built,
        lot_sqft=_as_float(row.lot_sqft),
        arv_estimate=_as_float(row.arv_estimate),
        repair_estimate=_as_float(row.repair_estimate),
        rent_estimate_monthly=_as_float(row.rent_estimate_monthly),
        days_listed=row.days_listed,
        field_lineage=dict(row.field_lineage or {}),
        last_review_edit_at=row.last_review_edit_at,
        last_import_id=row.last_import_id,
        audit_timeline=[_audit_out(event) for event in events],
        cluster=get_cluster(session, row.cluster_id) if row.cluster_id else None,
    )


def export_trusted_csv(session: Session) -> str:
    rows = session.scalars(
        select(PropertyRow).where(PropertyRow.trusted.is_(True)).order_by(PropertyRow.created_at.asc())
    ).all()
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(EXPORT_CSV_COLUMNS))
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                "id": str(row.id),
                "address": row.address or "",
                "city": row.city or "",
                "state": row.state or "",
                "zip": row.zip or "",
                "property_type": row.property_type or "",
                "beds": "" if row.beds is None else _as_float(row.beds),
                "baths": "" if row.baths is None else _as_float(row.baths),
                "sqft": "" if row.sqft is None else _as_float(row.sqft),
                "year_built": "" if row.year_built is None else row.year_built,
                "lot_sqft": "" if row.lot_sqft is None else _as_float(row.lot_sqft),
                "list_price": "" if row.list_price is None else _as_float(row.list_price),
                "arv_estimate": "" if row.arv_estimate is None else _as_float(row.arv_estimate),
                "repair_estimate": "" if row.repair_estimate is None else _as_float(row.repair_estimate),
                "rent_estimate_monthly": "" if row.rent_estimate_monthly is None else _as_float(row.rent_estimate_monthly),
                "days_listed": "" if row.days_listed is None else row.days_listed,
                "status": row.status or "",
                "source": row.source or "",
                "listed_date": row.listed_date or "",
            }
        )
    return buffer.getvalue()


def active_rule_pack_response(session: Session) -> RulePackResponse:
    pack, _row = ensure_rule_pack(session)
    session.commit()
    return RulePackResponse(pack=pack, read_only=True)
