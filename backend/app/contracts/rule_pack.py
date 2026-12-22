"""Rule-pack schema.

Rules are data. v1 loads a default pack from `backend/app/rules/`. Changing a
threshold is a pack change, not a code change. Agent 2 writes the default pack
values. This module freezes the shape those values must follow.

Default residential bounds, alias maps, and outlier parameters belong in the
pack. They must not be copied from outliers observed in the seed file.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.contracts.enums import ErrorType, RuleAction, RuleSeverity
from app.contracts.field_catalog import (
    CANONICAL_SOURCES,
    PROPERTY_TYPE_VALUES,
    STATUS_VALUES,
    V1_FIELD_NAMES,
)


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RuleDefinition(FrozenModel):
    id: str = Field(min_length=1)
    fields: tuple[str, ...] = Field(min_length=1)
    severity: RuleSeverity
    action: RuleAction
    error_type: ErrorType
    parameters: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    description: str = ""

    @field_validator("fields")
    @classmethod
    def fields_must_be_catalog_or_file(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        allowed = set(V1_FIELD_NAMES) | {"*", "_file", "_row"}
        unknown = [name for name in value if name not in allowed]
        if unknown:
            raise ValueError(f"Rule fields must be catalog names or _file/_row/*: {unknown}")
        return value


class SourcePrecedence(FrozenModel):
    """Lower index wins. Unknown sources rank after every listed source."""

    identity_and_physical: tuple[str, ...]
    listing: tuple[str, ...]
    estimate: tuple[str, ...]

    @model_validator(mode="after")
    def known_sources_present(self) -> SourcePrecedence:
        for label, sequence in (
            ("identity_and_physical", self.identity_and_physical),
            ("listing", self.listing),
            ("estimate", self.estimate),
        ):
            if len(sequence) != len(set(sequence)):
                raise ValueError(f"{label} precedence contains duplicates")
        return self


class MatcherConfig(FrozenModel):
    """v1 matcher settings. Later strategies add records; they do not change this shape."""

    strategy_id: str = "v1_address"
    exact_cluster_keys: tuple[str, ...] = ("normalized_address", "state")
    weak_candidate_keys: tuple[str, ...] = ("normalized_address", "zip")
    token_overlap_review_threshold: float = Field(ge=0, le=1, default=0.8)
    trust_inbound_property_id: bool = False
    street_suffix_aliases: dict[str, str] = Field(default_factory=dict)


class MergeConfig(FrozenModel):
    """Field-aware, source-aware merge. Disagreement after valid values opens review."""

    auto_merge_on_consensus: bool = True
    discard_cluster_outliers: bool = True
    review_on_valid_disagreement: bool = True
    unknown_source_rank_last: bool = True


class OutlierConfig(FrozenModel):
    method: str = Field(pattern="^(mad|iqr)$")
    min_sample_size: int = Field(ge=3)
    mad_threshold: float = Field(gt=0, default=3.5)
    iqr_multiplier: float = Field(gt=0, default=1.5)
    peer_group_fields: tuple[str, ...] = ("city", "property_type")


class RulePack(FrozenModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    rules: tuple[RuleDefinition, ...]
    source_aliases: dict[str, str] = Field(default_factory=dict)
    city_aliases: dict[str, str] = Field(default_factory=dict)
    enum_aliases: dict[str, dict[str, str]] = Field(default_factory=dict)
    canonical_sources: tuple[str, ...] = CANONICAL_SOURCES
    property_type_values: tuple[str, ...] = PROPERTY_TYPE_VALUES
    status_values: tuple[str, ...] = STATUS_VALUES
    source_precedence: SourcePrecedence
    matcher: MatcherConfig = Field(default_factory=MatcherConfig)
    merge: MergeConfig = Field(default_factory=MergeConfig)
    outlier: OutlierConfig
    current_year_override: int | None = Field(
        default=None,
        description="Optional test hook. Production uses the real current year.",
    )

    @model_validator(mode="after")
    def unique_rule_ids(self) -> RulePack:
        ids = [rule.id for rule in self.rules]
        if len(ids) != len(set(ids)):
            raise ValueError("Rule ids must be unique within a pack")
        if self.matcher.trust_inbound_property_id:
            raise ValueError("v1 matcher must not trust inbound property id")
        return self

    def rule_by_id(self, rule_id: str) -> RuleDefinition:
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        raise KeyError(rule_id)

    def enabled_rules(self) -> tuple[RuleDefinition, ...]:
        return tuple(rule for rule in self.rules if rule.enabled)


# Frozen default precedence labels. Agent 2 copies these into the default pack
# unless a later packet unfreezes merge policy.
DEFAULT_IDENTITY_PHYSICAL_PRECEDENCE: tuple[str, ...] = (
    "County Records",
    "Legacy System",
    "Partner Feed",
    "Agent Listing",
    "Manual Entry",
)
DEFAULT_LISTING_PRECEDENCE: tuple[str, ...] = (
    "Partner Feed",
    "Agent Listing",
    "Manual Entry",
    "Legacy System",
    "County Records",
)
# Estimates follow listing precedence: they are market figures, not county facts.
DEFAULT_ESTIMATE_PRECEDENCE: tuple[str, ...] = DEFAULT_LISTING_PRECEDENCE
