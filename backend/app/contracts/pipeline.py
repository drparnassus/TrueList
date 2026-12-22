"""Pipeline stage interfaces.

Each stage reads stored inputs and writes stored outputs. A later feature
plugs into a stage. Matching is a strategy interface: blocking keys in,
candidate pairs with score and reason out.

Implementations live in later packets:
- Agent 2: ImportStage coerce half is catalog-driven staging plus CoerceStage
  and ValidateStage
- Agent 3: MatcherStrategy, MatchStage, MergePolicy, MergeStage
- Agent 4: orchestration, persistence, import isolation
"""

from __future__ import annotations

from typing import Protocol, Sequence, runtime_checkable

from app.contracts.field_catalog import FieldSpec
from app.contracts.rule_pack import RulePack
from app.contracts.types import (
    CandidatePair,
    CoerceResult,
    MatchClusterDraft,
    MatchResult,
    MergeDecision,
    MergeResult,
    RawRecordDraft,
    StagedImportResult,
    ValidateResult,
    WorkingRecord,
)


@runtime_checkable
class ImportStage(Protocol):
    """Parse a CSV into immutable raw rows. Schema failures reject the import."""

    def stage(
        self,
        file_bytes: bytes,
        filename: str,
        catalog: Sequence[FieldSpec],
    ) -> StagedImportResult:
        """Return staged raw records.

        Fail the result (`rejected=True`) for empty file, unreadable CSV,
        duplicate headers, or missing required headers. Extra columns are
        retained. Blank rows are skipped and counted. Canonical properties
        are not an input and must not be written here.
        """


@runtime_checkable
class CoerceStage(Protocol):
    """Format-only normalization. High-confidence changes are auto-applied."""

    def coerce(
        self,
        raw_records: Sequence[RawRecordDraft],
        catalog: Sequence[FieldSpec],
        rule_pack: RulePack,
    ) -> CoerceResult:
        """Produce working records.

        Coercion covers whitespace, casing, money symbols and separators,
        numeric units, mixed dates that are unambiguous, ZIP+4 to 5-digit
        canonical ZIP, and enum/source labels that differ only by case,
        spacing, or punctuation. Every auto-change emits an audit event.
        Ambiguous dates stay unresolved and are classified later as review.
        """


@runtime_checkable
class ValidateStage(Protocol):
    """Classify missing, invalid, and suspicious values using the rule pack."""

    def validate(
        self,
        records: Sequence[WorkingRecord],
        catalog: Sequence[FieldSpec],
        rule_pack: RulePack,
    ) -> ValidateResult:
        """Attach issues and dispositions.

        Missing is not invalid. Invalid is not suspicious. Thresholds come
        from `rule_pack`, never from literals copied out of a fixture file.
        `flag` keeps the working value. `review` creates a queue draft and
        keeps the record out of the trusted export until resolved.
        """


@runtime_checkable
class MatcherStrategy(Protocol):
    """Pluggable matcher. v1 is address-based. Later AI matching writes the same pairs."""

    strategy_id: str

    def candidates(
        self,
        records: Sequence[WorkingRecord],
        rule_pack: RulePack,
    ) -> Sequence[CandidatePair]:
        """Return candidate pairs.

        Do not trust inbound property `id`. Exact normalized address + state
        may auto-merge. Weaker address+ZIP or token-overlap candidates go to
        review. The same unreliable source id on different houses must not
        cluster by id.
        """


@runtime_checkable
class MatchStage(Protocol):
    def match(
        self,
        records: Sequence[WorkingRecord],
        rule_pack: RulePack,
        strategies: Sequence[MatcherStrategy],
    ) -> MatchResult:
        """Group records into clusters and persistable candidate pairs."""


@runtime_checkable
class MergePolicy(Protocol):
    def merge_cluster(
        self,
        cluster: MatchClusterDraft,
        members: Sequence[WorkingRecord],
        rule_pack: RulePack,
    ) -> MergeDecision:
        """Choose canonical values for one cluster.

        Identity and physical fields prefer more authoritative sources.
        Listing fields prefer more current market sources. Estimate fields
        follow listing precedence. Missing or invalid values fall through.
        Cluster consensus auto-merges. A statistical or structural outlier
        versus cluster peers is discarded and audited. Two remaining valid
        disagreements create one review item for the cluster. Raw rows are
        never dropped; merged losers stay linked to the cluster.
        """


@runtime_checkable
class MergeStage(Protocol):
    def merge(
        self,
        clusters: Sequence[MatchClusterDraft],
        records: Sequence[WorkingRecord],
        rule_pack: RulePack,
        policy: MergePolicy,
    ) -> MergeResult:
        """Apply merge policy to every cluster and singleton."""


STAGE_ORDER: tuple[str, ...] = (
    "stage",
    "coerce",
    "validate",
    "match",
    "merge",
)
