"""In-memory pipeline objects shared by every stage.

These types are the stored inputs and outputs of the pipeline. Persistence
maps them onto the SQLAlchemy models. Stages must not scrape UI state.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.contracts.enums import (
    AuditActor,
    CandidateDecision,
    DateParseOutcome,
    Disposition,
    EntityType,
    ErrorType,
    ReviewItemKind,
    RuleAction,
    RuleSeverity,
    ZipClass,
)


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Issue(ContractModel):
    error_type: ErrorType
    field: str | None = None
    rule_id: str | None = None
    action: RuleAction
    severity: RuleSeverity
    message: str
    original_value: Any = None
    working_value: Any = None
    details: dict[str, Any] = Field(default_factory=dict)


class FieldLineage(ContractModel):
    field: str
    original_value: Any = None
    working_value: Any = None
    coerced: bool = False
    winning_source: str | None = None
    winning_record_id: UUID | None = None


class RawRecordDraft(ContractModel):
    row_number: int = Field(ge=1)
    raw_values: dict[str, str | None]
    extra_columns: dict[str, str | None] = Field(default_factory=dict)
    is_blank: bool = False


class WorkingRecord(ContractModel):
    raw_row_number: int = Field(ge=1)
    record_key: str
    original_values: dict[str, Any]
    working_values: dict[str, Any]
    extra_columns: dict[str, str | None] = Field(default_factory=dict)
    issues: list[Issue] = Field(default_factory=list)
    disposition: Disposition = Disposition.WORKING
    source_normalized: str | None = None
    zip_class: ZipClass | None = None
    date_outcomes: dict[str, DateParseOutcome] = Field(default_factory=dict)
    lineage: list[FieldLineage] = Field(default_factory=list)
    inbound_id: str | None = None
    inbound_record_id: str | None = None


class ReviewItemDraft(ContractModel):
    kind: ReviewItemKind
    record_key: str | None = None
    cluster_key: str | None = None
    field: str | None = None
    current_value: Any = None
    proposed_value: Any = None
    payload: dict[str, Any] = Field(default_factory=dict)
    reason: str


class AuditEventDraft(ContractModel):
    actor: AuditActor
    actor_detail: str
    entity_type: EntityType
    entity_key: str
    field: str | None = None
    old_value: Any = None
    new_value: Any = None
    reason: str
    rule_id: str | None = None


class StagedImportResult(ContractModel):
    filename: str
    headers_normalized: tuple[str, ...]
    extra_headers: tuple[str, ...]
    missing_required_headers: tuple[str, ...]
    duplicate_headers: tuple[str, ...]
    blank_rows_skipped: int = Field(ge=0)
    raw_records: list[RawRecordDraft]
    file_issues: list[Issue] = Field(default_factory=list)
    rejected: bool = False


class CoerceResult(ContractModel):
    records: list[WorkingRecord]
    issues: list[Issue] = Field(default_factory=list)
    audit_events: list[AuditEventDraft] = Field(default_factory=list)


class ValidateResult(ContractModel):
    records: list[WorkingRecord]
    issues: list[Issue] = Field(default_factory=list)
    review_item_drafts: list[ReviewItemDraft] = Field(default_factory=list)
    audit_events: list[AuditEventDraft] = Field(default_factory=list)


class CandidatePair(ContractModel):
    left_record_key: str
    right_record_key: str
    score: float = Field(ge=0, le=1)
    reason: str
    strategy_id: str
    blocking_key: str
    decision: CandidateDecision


class MatchClusterDraft(ContractModel):
    cluster_key: str
    blocking_key: str
    member_record_keys: tuple[str, ...]
    candidates: list[CandidatePair] = Field(default_factory=list)


class MatchResult(ContractModel):
    clusters: list[MatchClusterDraft]
    unmatched_record_keys: tuple[str, ...] = ()
    review_item_drafts: list[ReviewItemDraft] = Field(default_factory=list)
    audit_events: list[AuditEventDraft] = Field(default_factory=list)


class FieldCandidate(ContractModel):
    field: str
    record_key: str
    source: str | None = None
    value: Any = None
    discarded: bool = False
    discard_reason: str | None = None


class MergeDecision(ContractModel):
    cluster_key: str
    canonical_values: dict[str, Any]
    field_candidates: list[FieldCandidate] = Field(default_factory=list)
    winning_record_keys: dict[str, str] = Field(default_factory=dict)
    disposition: Disposition
    review_item_drafts: list[ReviewItemDraft] = Field(default_factory=list)
    audit_events: list[AuditEventDraft] = Field(default_factory=list)


class MergeResult(ContractModel):
    decisions: list[MergeDecision]
    records: list[WorkingRecord]
    audit_events: list[AuditEventDraft] = Field(default_factory=list)


class ProblemTypeCounts(ContractModel):
    schema_errors: int = Field(default=0, alias="schema")
    coercion: int = 0
    missing: int = 0
    invalid: int = 0
    suspicious: int = 0
    identity: int = 0

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class QualityCounts(ContractModel):
    expected_fields: int = Field(ge=0)
    present_valid_not_in_review: int = Field(ge=0)
    score: float = Field(ge=0, le=100)
    counts_before: ProblemTypeCounts
    counts_after: ProblemTypeCounts


class SourceQuality(ContractModel):
    source: str
    record_count: int = Field(ge=0)
    quality: QualityCounts


class PipelineClock(ContractModel):
    """Optional injectable clock so year_built bounds stay testable."""

    now: datetime
