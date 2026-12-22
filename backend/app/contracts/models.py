"""SQLAlchemy stored objects.

Raw rows stay immutable. Canonical updates happen only through the pipeline
or a persisted review action. Failed imports never touch `properties`.

JSON columns hold original values, extra CSV columns, issue lists, metrics,
and rule-pack payloads so later extras can add views without a remodel.

Agent 4 owns engine/session wiring. These models do not create connections.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON


class Base(DeclarativeBase):
    pass


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class RulePackRow(TimestampMixin, Base):
    __tablename__ = "rule_packs"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_rule_packs_name_version"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    pack_key: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class RuleRow(Base):
    __tablename__ = "rules"
    __table_args__ = (UniqueConstraint("rule_pack_id", "rule_key", name="uq_rules_pack_key"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    rule_pack_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("rule_packs.id"), nullable=False, index=True
    )
    rule_key: Mapped[str] = mapped_column(String(128), nullable=False)
    fields: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    error_type: Mapped[str] = mapped_column(String(32), nullable=False)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")


class ImportRow(TimestampMixin, Base):
    __tablename__ = "imports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    rule_pack_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("rule_packs.id"), nullable=False
    )
    rule_pack_version: Mapped[str] = mapped_column(String(64), nullable=False)
    row_count_arrived: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blank_rows_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extra_headers: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    summary_metrics: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RawRecordRow(Base):
    __tablename__ = "raw_records"
    __table_args__ = (
        UniqueConstraint("import_id", "row_number", name="uq_raw_records_import_row"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=False, index=True
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_values: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    extra_columns: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    is_blank: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RecordRow(TimestampMixin, Base):
    __tablename__ = "records"
    __table_args__ = (
        UniqueConstraint("import_id", "raw_record_id", name="uq_records_import_raw"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=False, index=True
    )
    raw_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("raw_records.id"), nullable=False
    )
    record_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    original_values: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    working_values: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    extra_columns: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    issues: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    disposition: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_normalized: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    zip_class: Mapped[str | None] = mapped_column(String(32), nullable=True)
    cluster_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("match_clusters.id"), nullable=True, index=True
    )
    property_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("properties.id"), nullable=True, index=True
    )


class MatchClusterRow(TimestampMixin, Base):
    __tablename__ = "match_clusters"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=False, index=True
    )
    cluster_key: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    blocking_key: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    member_record_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    canonical_property_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("properties.id"), nullable=True
    )


class MatchCandidateRow(Base):
    __tablename__ = "match_candidates"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    cluster_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("match_clusters.id"), nullable=False, index=True
    )
    left_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("records.id"), nullable=False
    )
    right_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("records.id"), nullable=False
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    strategy_id: Mapped[str] = mapped_column(String(128), nullable=False)
    blocking_key: Mapped[str] = mapped_column(String(256), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class PropertyRow(TimestampMixin, Base):
    __tablename__ = "properties"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    cluster_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("match_clusters.id"), nullable=True, index=True
    )
    trusted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    address: Mapped[str | None] = mapped_column(String(512), nullable=True)
    city: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(2), nullable=True, index=True)
    zip: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)
    property_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    beds: Mapped[Any] = mapped_column(Numeric(6, 2), nullable=True)
    baths: Mapped[Any] = mapped_column(Numeric(6, 2), nullable=True)
    sqft: Mapped[Any] = mapped_column(Numeric(12, 2), nullable=True)
    year_built: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lot_sqft: Mapped[Any] = mapped_column(Numeric(12, 2), nullable=True)
    list_price: Mapped[Any] = mapped_column(Numeric(14, 2), nullable=True)
    arv_estimate: Mapped[Any] = mapped_column(Numeric(14, 2), nullable=True)
    repair_estimate: Mapped[Any] = mapped_column(Numeric(14, 2), nullable=True)
    rent_estimate_monthly: Mapped[Any] = mapped_column(Numeric(14, 2), nullable=True)
    days_listed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    listed_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    field_lineage: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    last_review_edit_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_import_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=True
    )


class ReviewItemRow(TimestampMixin, Base):
    __tablename__ = "review_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("records.id"), nullable=True
    )
    cluster_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("match_clusters.id"), nullable=True
    )
    property_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("properties.id"), nullable=True
    )
    field: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    proposed_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    resolution: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    actor: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_detail: Mapped[str] = mapped_column(String(256), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    field: Mapped[str | None] = mapped_column(String(64), nullable=True)
    old_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    new_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    rule_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    import_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )


class QualitySnapshotRow(Base):
    __tablename__ = "quality_snapshots"
    __table_args__ = (
        UniqueConstraint("import_id", "scope", "source", name="uq_quality_import_scope_source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uuid)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("imports.id"), nullable=False, index=True
    )
    scope: Mapped[str] = mapped_column(String(32), nullable=False)
    # Import-level snapshots use source="" so the unique constraint is reliable.
    source: Mapped[str] = mapped_column(String(256), nullable=False, default="")
    record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expected_fields: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    present_valid_not_in_review: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    counts_before: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    counts_after: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


STORED_TABLES: tuple[str, ...] = (
    "rule_packs",
    "rules",
    "imports",
    "raw_records",
    "records",
    "match_clusters",
    "match_candidates",
    "properties",
    "review_items",
    "audit_events",
    "quality_snapshots",
)
