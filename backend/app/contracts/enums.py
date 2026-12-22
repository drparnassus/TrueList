"""Shared enumerations frozen for pipeline, persistence, and API."""

from enum import StrEnum


class FieldType(StrEnum):
    STRING = "string"
    ENUM = "enum"
    INTEGER = "integer"
    DECIMAL = "decimal"
    MONEY = "money"
    AREA = "area"
    DATE = "date"
    ZIP = "zip"
    STATE = "state"
    SOURCE = "source"


class MergeRole(StrEnum):
    """How merge policy treats a field.

    `none` is for inbound row identifiers that are stored but never used as
    house identity. `provenance` is the source label itself.
    """

    IDENTITY = "identity"
    PHYSICAL = "physical"
    LISTING = "listing"
    ESTIMATE = "estimate"
    PROVENANCE = "provenance"
    NONE = "none"


class ErrorType(StrEnum):
    SCHEMA = "schema"
    COERCION = "coercion"
    MISSING = "missing"
    INVALID = "invalid"
    SUSPICIOUS = "suspicious"
    IDENTITY = "identity"


class RuleAction(StrEnum):
    COERCE = "coerce"
    FLAG = "flag"
    REVIEW = "review"
    REJECT_IMPORT = "reject_import"


class RuleSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ImportStatus(StrEnum):
    STAGED = "staged"
    FAILED_SCHEMA = "failed_schema"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Disposition(StrEnum):
    """Working-record outcome after pipeline or review."""

    SKIPPED_BLANK = "skipped_blank"
    WORKING = "working"
    FLAGGED = "flagged"
    PENDING_REVIEW = "pending_review"
    TRUSTED = "trusted"
    REJECTED = "rejected"
    MERGED_LOSER = "merged_loser"


class ZipClass(StrEnum):
    MISSING = "missing"
    FIVE_DIGIT = "five_digit"
    ZIP_PLUS_4 = "zip_plus_4"
    TRUNCATED = "truncated"
    WRONG_LENGTH = "wrong_length"
    UNPARSABLE = "unparsable"


class DateParseOutcome(StrEnum):
    PARSED = "parsed"
    FORCED_MDY = "forced_mdy"
    FORCED_DMY = "forced_dmy"
    AMBIGUOUS = "ambiguous"
    IMPOSSIBLE = "impossible"
    MISSING = "missing"
    UNPARSABLE = "unparsable"


class ReviewItemKind(StrEnum):
    MISSING_REQUIRED = "missing_required"
    INVALID_VALUE = "invalid_value"
    AMBIGUOUS_DATE = "ambiguous_date"
    SUSPICIOUS_VALUE = "suspicious_value"
    FIELD_CONFLICT = "field_conflict"
    WEAK_MATCH = "weak_match"
    IMPORT_CONFLICT = "import_conflict"


class ReviewItemStatus(StrEnum):
    OPEN = "open"
    APPROVED = "approved"
    REJECTED = "rejected"
    EDITED = "edited"


class ReviewAction(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"


class CandidateDecision(StrEnum):
    AUTO_MERGE = "auto_merge"
    REVIEW = "review"
    REJECT = "reject"


class ClusterStatus(StrEnum):
    OPEN = "open"
    AUTO_MERGED = "auto_merged"
    PENDING_REVIEW = "pending_review"
    RESOLVED = "resolved"


class AuditActor(StrEnum):
    PIPELINE = "pipeline"
    REVIEWER = "reviewer"
    SYSTEM = "system"


class EntityType(StrEnum):
    IMPORT = "import"
    RAW_RECORD = "raw_record"
    RECORD = "record"
    CLUSTER = "cluster"
    PROPERTY = "property"
    REVIEW_ITEM = "review_item"
    RULE_PACK = "rule_pack"


class QualityScope(StrEnum):
    IMPORT = "import"
    SOURCE = "source"
