"""Pydantic API schemas for the frozen REST surface.

Endpoints:
- POST /api/imports
- GET /api/imports
- GET /api/imports/{id}
- GET /api/review-items
- POST /api/review-items/{id}/approve
- POST /api/review-items/{id}/reject
- POST /api/review-items/{id}/edit
- GET /api/clusters/{id}
- GET /api/properties
- GET /api/properties/{id}
- GET /api/exports/properties.csv
- GET /api/rules

Agent 1 may add GET /health for scaffold checks. That route is outside this
product contract. Do not invent other product endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.contracts.enums import (
    AuditActor,
    CandidateDecision,
    ClusterStatus,
    Disposition,
    ErrorType,
    ImportStatus,
    ReviewItemKind,
    ReviewItemStatus,
    RuleAction,
    RuleSeverity,
)
from app.contracts.rule_pack import RulePack
from app.contracts.types import ProblemTypeCounts, QualityCounts, SourceQuality


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class PageMeta(ApiModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=200, default=50)
    offset: int = Field(ge=0, default=0)


class IssueOut(ApiModel):
    error_type: ErrorType
    field: str | None = None
    rule_id: str | None = None
    action: RuleAction
    severity: RuleSeverity
    message: str
    original_value: Any = None
    working_value: Any = None
    details: dict[str, Any] = Field(default_factory=dict)


class ImportReport(ApiModel):
    """One report: what arrived, what was coerced, flagged, and needs a decision."""

    rows_arrived: int = Field(ge=0)
    blank_rows_skipped: int = Field(ge=0)
    extra_headers: list[str] = Field(default_factory=list)
    coerced_count: int = Field(ge=0)
    flagged_count: int = Field(ge=0)
    review_open_count: int = Field(ge=0)
    trusted_count: int = Field(ge=0)
    rejected_count: int = Field(ge=0)
    counts_before: ProblemTypeCounts
    counts_after: ProblemTypeCounts
    quality: QualityCounts
    quality_by_source: list[SourceQuality] = Field(default_factory=list)


class ImportSummary(ApiModel):
    id: UUID
    filename: str
    status: ImportStatus
    rule_pack_version: str
    created_at: datetime
    completed_at: datetime | None = None
    rows_arrived: int = Field(ge=0)
    review_open_count: int = Field(ge=0, default=0)
    quality_score: float | None = Field(default=None, ge=0, le=100)


class ImportCreateResponse(ApiModel):
    id: UUID
    filename: str
    status: ImportStatus
    error_message: str | None = None


class ImportDetail(ImportSummary):
    content_sha256: str
    blank_rows_skipped: int = Field(ge=0)
    extra_headers: list[str] = Field(default_factory=list)
    error_message: str | None = None
    report: ImportReport | None = None


class ImportListResponse(ApiModel):
    items: list[ImportSummary]
    page: PageMeta


class ReviewItemSummary(ApiModel):
    id: UUID
    import_id: UUID
    kind: ReviewItemKind
    status: ReviewItemStatus
    field: str | None = None
    record_id: UUID | None = None
    cluster_id: UUID | None = None
    property_id: UUID | None = None
    reason: str
    created_at: datetime


class ClusterMemberOut(ApiModel):
    record_id: UUID
    record_key: str
    source: str | None = None
    disposition: Disposition
    working_values: dict[str, Any]
    issues: list[IssueOut] = Field(default_factory=list)


class ClusterCandidateOut(ApiModel):
    left_record_id: UUID
    right_record_id: UUID
    score: float = Field(ge=0, le=1)
    reason: str
    strategy_id: str
    decision: CandidateDecision


class ClusterDetail(ApiModel):
    id: UUID
    import_id: UUID
    cluster_key: str
    blocking_key: str
    status: ClusterStatus
    canonical_property_id: UUID | None = None
    members: list[ClusterMemberOut]
    candidates: list[ClusterCandidateOut]
    field_candidates: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)


class ReviewItemDetail(ReviewItemSummary):
    current_value: Any = None
    proposed_value: Any = None
    payload: dict[str, Any] = Field(default_factory=dict)
    resolution: dict[str, Any] | None = None
    resolved_at: datetime | None = None
    resolved_by: str | None = None
    cluster: ClusterDetail | None = None


class ReviewItemListResponse(ApiModel):
    items: list[ReviewItemSummary]
    page: PageMeta


class ReviewDecisionRequest(ApiModel):
    reason: str | None = None
    actor: str = "reviewer"


class ReviewEditRequest(ApiModel):
    values: dict[str, Any]
    reason: str
    actor: str = "reviewer"


class ReviewActionResponse(ApiModel):
    item: ReviewItemDetail
    property_id: UUID | None = None


class PropertySummary(ApiModel):
    id: UUID
    trusted: bool
    address: str | None = None
    city: str | None = None
    state: str | None = None
    zip: str | None = None
    property_type: str | None = None
    list_price: float | None = None
    status: str | None = None
    source: str | None = None
    listed_date: str | None = None


class AuditEventOut(ApiModel):
    id: UUID
    actor: AuditActor
    actor_detail: str
    entity_type: str
    entity_id: UUID
    field: str | None = None
    old_value: Any = None
    new_value: Any = None
    reason: str
    rule_id: str | None = None
    import_id: UUID | None = None
    created_at: datetime


class PropertyDetail(PropertySummary):
    cluster_id: UUID | None = None
    beds: float | None = None
    baths: float | None = None
    sqft: float | None = None
    year_built: int | None = None
    lot_sqft: float | None = None
    arv_estimate: float | None = None
    repair_estimate: float | None = None
    rent_estimate_monthly: float | None = None
    days_listed: int | None = None
    estimate_fields: tuple[str, ...] = (
        "arv_estimate",
        "repair_estimate",
        "rent_estimate_monthly",
    )
    field_lineage: dict[str, Any] = Field(default_factory=dict)
    last_review_edit_at: datetime | None = None
    last_import_id: UUID | None = None
    audit_timeline: list[AuditEventOut] = Field(default_factory=list)
    cluster: ClusterDetail | None = None


class PropertyListResponse(ApiModel):
    items: list[PropertySummary]
    page: PageMeta


class RuleOut(ApiModel):
    id: str
    fields: tuple[str, ...]
    severity: RuleSeverity
    action: RuleAction
    error_type: ErrorType
    parameters: dict[str, Any]
    enabled: bool
    description: str


class RulePackResponse(ApiModel):
    """Read-only active pack. v1 does not edit rules through the API."""

    pack: RulePack
    read_only: bool = True


# Query parameter contracts. FastAPI agents should use these names.
IMPORT_LIST_QUERY = ("status", "limit", "offset")
REVIEW_LIST_QUERY = ("status", "import_id", "kind", "limit", "offset")
PROPERTY_LIST_QUERY = ("trusted", "city", "state", "source", "status", "q", "limit", "offset")

EXPORT_CSV_COLUMNS: tuple[str, ...] = (
    "id",
    "address",
    "city",
    "state",
    "zip",
    "property_type",
    "beds",
    "baths",
    "sqft",
    "year_built",
    "lot_sqft",
    "list_price",
    "arv_estimate",
    "repair_estimate",
    "rent_estimate_monthly",
    "days_listed",
    "status",
    "source",
    "listed_date",
)

API_ROUTES: tuple[tuple[str, str], ...] = (
    ("POST", "/api/imports"),
    ("GET", "/api/imports"),
    ("GET", "/api/imports/{id}"),
    ("GET", "/api/review-items"),
    ("POST", "/api/review-items/{id}/approve"),
    ("POST", "/api/review-items/{id}/reject"),
    ("POST", "/api/review-items/{id}/edit"),
    ("GET", "/api/clusters/{id}"),
    ("GET", "/api/properties"),
    ("GET", "/api/properties/{id}"),
    ("GET", "/api/exports/properties.csv"),
    ("GET", "/api/rules"),
)
