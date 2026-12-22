"""Frozen TrueList contracts.

Later agents implement stages, routes, and UI against these modules.
Do not reopen names, enums, stored objects, or API shapes unless a packet
explicitly unfreezes a contract.

Import convention: the Python package root is `backend/`, so modules import
as `from app.contracts...`.
"""

from app.contracts.api import (
    ClusterDetail,
    ImportCreateResponse,
    ImportDetail,
    ImportListResponse,
    ImportReport,
    PropertyDetail,
    PropertyListResponse,
    ReviewDecisionRequest,
    ReviewEditRequest,
    ReviewItemDetail,
    ReviewItemListResponse,
    RulePackResponse,
)
from app.contracts.enums import (
    AuditActor,
    CandidateDecision,
    Disposition,
    ErrorType,
    FieldType,
    ImportStatus,
    MergeRole,
    ReviewAction,
    ReviewItemKind,
    ReviewItemStatus,
    RuleAction,
    RuleSeverity,
    ZipClass,
)
from app.contracts.field_catalog import (
    FIELD_CATALOG,
    OPTIONAL_HEADERS,
    REQUIRED_HEADERS,
    V1_FIELD_NAMES,
    FieldSpec,
    get_field,
    normalize_header,
)
from app.contracts.models import Base
from app.contracts.pipeline import (
    CoerceStage,
    ImportStage,
    MatchStage,
    MatcherStrategy,
    MergePolicy,
    MergeStage,
    ValidateStage,
)
from app.contracts.rule_pack import RuleDefinition, RulePack
from app.contracts.types import (
    AuditEventDraft,
    CandidatePair,
    Issue,
    QualityCounts,
    RawRecordDraft,
    WorkingRecord,
)

__all__ = [
    "AuditActor",
    "AuditEventDraft",
    "Base",
    "CandidateDecision",
    "CandidatePair",
    "ClusterDetail",
    "CoerceStage",
    "Disposition",
    "ErrorType",
    "FIELD_CATALOG",
    "FieldSpec",
    "FieldType",
    "ImportCreateResponse",
    "ImportDetail",
    "ImportListResponse",
    "ImportReport",
    "ImportStage",
    "ImportStatus",
    "Issue",
    "MatchStage",
    "MatcherStrategy",
    "MergePolicy",
    "MergeRole",
    "MergeStage",
    "OPTIONAL_HEADERS",
    "PropertyDetail",
    "PropertyListResponse",
    "QualityCounts",
    "REQUIRED_HEADERS",
    "RawRecordDraft",
    "ReviewAction",
    "ReviewDecisionRequest",
    "ReviewEditRequest",
    "ReviewItemDetail",
    "ReviewItemKind",
    "ReviewItemListResponse",
    "ReviewItemStatus",
    "RuleAction",
    "RuleDefinition",
    "RulePack",
    "RulePackResponse",
    "RuleSeverity",
    "V1_FIELD_NAMES",
    "ValidateStage",
    "WorkingRecord",
    "ZipClass",
    "get_field",
    "normalize_header",
]
