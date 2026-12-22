"""Field-aware, source-aware merge policy and merge stage.

Consensus auto-merges. A cluster outlier is discarded and audited. Two
remaining valid disagreements open one review item for the cluster.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from typing import Any

from app.contracts.enums import (
    DateParseOutcome,
    Disposition,
    EntityType,
    ErrorType,
    MergeRole,
    ReviewItemKind,
    RuleAction,
)
from app.contracts.field_catalog import FIELD_CATALOG, FieldSpec
from app.contracts.rule_pack import RulePack
from app.contracts.types import (
    AuditEventDraft,
    FieldCandidate,
    MatchClusterDraft,
    MergeDecision,
    MergeResult,
    ReviewItemDraft,
    WorkingRecord,
)
from app.pipeline.address import normalize_address
from app.pipeline.audit import audit_event
from app.pipeline.coerce import is_missing

_UNUSABLE_ERRORS = {ErrorType.MISSING, ErrorType.INVALID}
_UNUSABLE_DATES = {
    DateParseOutcome.AMBIGUOUS,
    DateParseOutcome.IMPOSSIBLE,
    DateParseOutcome.UNPARSABLE,
}


def _values_agree(left: Any, right: Any) -> bool:
    if is_missing(left) and is_missing(right):
        return True
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return float(left) == float(right)
    return left == right


def _field_unusable(record: WorkingRecord, field: str) -> bool:
    value = record.working_values.get(field)
    if is_missing(value):
        return True
    if record.date_outcomes.get(field) in _UNUSABLE_DATES:
        return True
    for issue in record.issues:
        if issue.field == field and issue.error_type in _UNUSABLE_ERRORS:
            return True
    return False


def _comparison_value(field: str, value: Any, rule_pack: RulePack) -> Any:
    """Compare identity addresses with the same key matching already uses."""
    if field == "address" and isinstance(value, str):
        return normalize_address(value, rule_pack.matcher.street_suffix_aliases) or value
    return _freeze(value)


def _source_label(record: WorkingRecord) -> str | None:
    if record.source_normalized:
        return record.source_normalized
    source = record.working_values.get("source")
    if is_missing(source):
        return None
    return str(source)


def _precedence_for(spec: FieldSpec, rule_pack: RulePack) -> tuple[str, ...]:
    if spec.merge_role in {MergeRole.IDENTITY, MergeRole.PHYSICAL}:
        return rule_pack.source_precedence.identity_and_physical
    if spec.merge_role == MergeRole.ESTIMATE:
        return rule_pack.source_precedence.estimate
    return rule_pack.source_precedence.listing


def _source_rank(source: str | None, precedence: tuple[str, ...], unknown_last: bool) -> int:
    if source is None:
        return len(precedence) + 1
    try:
        return precedence.index(source)
    except ValueError:
        return len(precedence) if unknown_last else len(precedence) + 1


def _has_open_review(record: WorkingRecord) -> bool:
    if record.disposition == Disposition.PENDING_REVIEW:
        return True
    return any(issue.action == RuleAction.REVIEW for issue in record.issues)


class FieldAwareMergePolicy:
    """Choose canonical values for one cluster from the active rule pack."""

    def merge_cluster(
        self,
        cluster: MatchClusterDraft,
        members: Sequence[WorkingRecord],
        rule_pack: RulePack,
    ) -> MergeDecision:
        ordered = sorted(members, key=lambda item: item.record_key)
        field_candidates: list[FieldCandidate] = []
        canonical_values: dict[str, Any] = {}
        winning_record_keys: dict[str, str] = {}
        audit_events: list[AuditEventDraft] = []
        disagreements: dict[str, list[dict[str, Any]]] = {}

        for spec in FIELD_CATALOG:
            chosen, candidates, audits, conflict = self._merge_field(
                spec, ordered, cluster.cluster_key, rule_pack
            )
            field_candidates.extend(candidates)
            audit_events.extend(audits)
            canonical_values[spec.name] = chosen[0]
            if chosen[1] is not None:
                winning_record_keys[spec.name] = chosen[1]
            if conflict:
                disagreements[spec.name] = conflict

        review_item_drafts: list[ReviewItemDraft] = []
        member_needs_review = any(_has_open_review(member) for member in ordered)

        if disagreements and rule_pack.merge.review_on_valid_disagreement:
            review_item_drafts.append(
                ReviewItemDraft(
                    kind=ReviewItemKind.FIELD_CONFLICT,
                    cluster_key=cluster.cluster_key,
                    field=None,
                    current_value=None,
                    proposed_value=None,
                    payload={"fields": disagreements, "member_record_keys": list(cluster.member_record_keys)},
                    reason="Cluster members still disagree on valid values.",
                )
            )
            disposition = Disposition.PENDING_REVIEW
        elif member_needs_review:
            disposition = Disposition.PENDING_REVIEW
        elif any(
            issue.action == RuleAction.FLAG and issue.error_type != ErrorType.IDENTITY
            for member in ordered
            for issue in member.issues
        ):
            disposition = Disposition.FLAGGED
        else:
            disposition = Disposition.TRUSTED

        if (
            len(ordered) > 1
            and disposition == Disposition.TRUSTED
            and rule_pack.merge.auto_merge_on_consensus
        ):
            audit_events.append(
                audit_event(
                    actor_detail="merge",
                    entity_type=EntityType.CLUSTER,
                    entity_key=cluster.cluster_key,
                    reason="Cluster values agreed after coercion and outlier discard.",
                    new_value=canonical_values,
                )
            )

        return MergeDecision(
            cluster_key=cluster.cluster_key,
            canonical_values=canonical_values,
            field_candidates=field_candidates,
            winning_record_keys=winning_record_keys,
            disposition=disposition,
            review_item_drafts=review_item_drafts,
            audit_events=audit_events,
        )

    def _merge_field(
        self,
        spec: FieldSpec,
        members: Sequence[WorkingRecord],
        cluster_key: str,
        rule_pack: RulePack,
    ) -> tuple[
        tuple[Any, str | None],
        list[FieldCandidate],
        list[AuditEventDraft],
        list[dict[str, Any]] | None,
    ]:
        precedence = _precedence_for(spec, rule_pack)
        unknown_last = rule_pack.merge.unknown_source_rank_last
        candidates: list[FieldCandidate] = []
        usable: list[tuple[WorkingRecord, Any]] = []

        for member in members:
            value = member.working_values.get(spec.name)
            source = _source_label(member)
            unusable = _field_unusable(member, spec.name)
            discard_reason = None
            if unusable:
                discard_reason = (
                    "ambiguous or invalid date"
                    if member.date_outcomes.get(spec.name) in _UNUSABLE_DATES
                    else "missing or invalid"
                )
            candidates.append(
                FieldCandidate(
                    field=spec.name,
                    record_key=member.record_key,
                    source=source,
                    value=value,
                    discarded=unusable,
                    discard_reason=discard_reason,
                )
            )
            if not unusable:
                usable.append((member, value))

        audits: list[AuditEventDraft] = []
        consensus_required = spec.merge_role not in {MergeRole.NONE, MergeRole.PROVENANCE}

        if (
            rule_pack.merge.discard_cluster_outliers
            and consensus_required
            and len(usable) >= 3
        ):
            usable, candidates, discard_audits = self._discard_consensus_outliers(
                spec.name, usable, candidates, cluster_key, rule_pack
            )
            audits.extend(discard_audits)

        if not usable:
            return (None, None), candidates, audits, None

        distinct: list[Any] = []
        for _member, value in usable:
            compared = _comparison_value(spec.name, value, rule_pack)
            if not any(_values_agree(compared, seen) for seen in distinct):
                distinct.append(compared)

        if len(distinct) > 1:
            winner_member, winner_value = self._pick_winner(usable, precedence, unknown_last)
            if consensus_required and rule_pack.merge.review_on_valid_disagreement:
                conflict = [
                    {
                        "record_key": member.record_key,
                        "source": _source_label(member),
                        "value": value,
                    }
                    for member, value in usable
                ]
                audits.append(
                    audit_event(
                        actor_detail="merge",
                        entity_type=EntityType.CLUSTER,
                        entity_key=cluster_key,
                        field=spec.name,
                        old_value=[value for _member, value in usable],
                        new_value=winner_value,
                        reason="Proposed canonical value chosen by source precedence pending review.",
                    )
                )
                return (winner_value, winner_member.record_key), candidates, audits, conflict
            audits.append(
                audit_event(
                    actor_detail="merge",
                    entity_type=EntityType.CLUSTER,
                    entity_key=cluster_key,
                    field=spec.name,
                    old_value=[value for _member, value in usable],
                    new_value=winner_value,
                    reason="Disagreement resolved by source precedence.",
                )
            )
            return (winner_value, winner_member.record_key), candidates, audits, None

        winner_member, winner_value = self._pick_winner(usable, precedence, unknown_last)
        if len(members) > 1:
            audits.append(
                audit_event(
                    actor_detail="merge",
                    entity_type=EntityType.CLUSTER,
                    entity_key=cluster_key,
                    field=spec.name,
                    old_value=[member.working_values.get(spec.name) for member in members],
                    new_value=winner_value,
                    reason="Canonical value chosen from agreeing cluster members.",
                )
            )
        return (winner_value, winner_member.record_key), candidates, audits, None

    def _discard_consensus_outliers(
        self,
        field: str,
        usable: list[tuple[WorkingRecord, Any]],
        candidates: list[FieldCandidate],
        cluster_key: str,
        rule_pack: RulePack,
    ) -> tuple[list[tuple[WorkingRecord, Any]], list[FieldCandidate], list[AuditEventDraft]]:
        counts = Counter(_comparison_value(field, value, rule_pack) for _member, value in usable)
        top_value, top_count = counts.most_common(1)[0]
        if top_count <= len(usable) / 2:
            return usable, candidates, []

        consensus_value = next(
            value
            for _member, value in usable
            if _comparison_value(field, value, rule_pack) == top_value
        )
        kept: list[tuple[WorkingRecord, Any]] = []
        audits: list[AuditEventDraft] = []
        discarded_keys: set[str] = set()
        for member, value in usable:
            if _comparison_value(field, value, rule_pack) == top_value:
                kept.append((member, value))
                continue
            discarded_keys.add(member.record_key)
            audits.append(
                audit_event(
                    actor_detail="merge",
                    entity_type=EntityType.CLUSTER,
                    entity_key=cluster_key,
                    field=field,
                    old_value=value,
                    new_value=consensus_value,
                    reason="Cluster value discarded as an outlier versus agreeing peers.",
                )
            )

        updated: list[FieldCandidate] = []
        for candidate in candidates:
            if (
                candidate.field == field
                and candidate.record_key in discarded_keys
                and not candidate.discarded
            ):
                updated.append(
                    candidate.model_copy(
                        update={
                            "discarded": True,
                            "discard_reason": "cluster outlier versus agreeing peers",
                        }
                    )
                )
            else:
                updated.append(candidate)
        return kept, updated, audits

    def _pick_winner(
        self,
        usable: Sequence[tuple[WorkingRecord, Any]],
        precedence: tuple[str, ...],
        unknown_last: bool,
    ) -> tuple[WorkingRecord, Any]:
        ranked = sorted(
            usable,
            key=lambda item: (
                _source_rank(_source_label(item[0]), precedence, unknown_last),
                item[0].record_key,
            ),
        )
        return ranked[0]


def _freeze(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, (int, float)):
        return float(value)
    return value


class ClusterMergeStage:
    """Apply merge policy to every cluster and singleton."""

    def merge(
        self,
        clusters: Sequence[MatchClusterDraft],
        records: Sequence[WorkingRecord],
        rule_pack: RulePack,
        policy: FieldAwareMergePolicy,
    ) -> MergeResult:
        working = [record.model_copy(deep=True) for record in records]
        by_key = {record.record_key: record for record in working}
        decisions: list[MergeDecision] = []
        audit_events: list[AuditEventDraft] = []

        all_clusters = list(clusters)
        for record in working:
            already = any(record.record_key in cluster.member_record_keys for cluster in all_clusters)
            if already:
                continue
            all_clusters.append(
                MatchClusterDraft(
                    cluster_key=f"singleton:{record.record_key}",
                    blocking_key=f"singleton:{record.record_key}",
                    member_record_keys=(record.record_key,),
                    candidates=[],
                )
            )

        for cluster in all_clusters:
            members = [by_key[key] for key in cluster.member_record_keys if key in by_key]
            if not members:
                continue
            decision = policy.merge_cluster(cluster, members, rule_pack)
            loser_audits = self._apply_decision(decision, members)
            decision.audit_events.extend(loser_audits)
            decisions.append(decision)
            audit_events.extend(decision.audit_events)

        return MergeResult(decisions=decisions, records=working, audit_events=audit_events)

    def _apply_decision(
        self,
        decision: MergeDecision,
        members: Sequence[WorkingRecord],
    ) -> list[AuditEventDraft]:
        winner_key = self._winner_record_key(decision, members)
        for member in members:
            for lineage in member.lineage:
                winner_for_field = decision.winning_record_keys.get(lineage.field)
                if winner_for_field is None:
                    continue
                winner = next(
                    (item for item in members if item.record_key == winner_for_field),
                    None,
                )
                if winner is None:
                    continue
                lineage.winning_source = _source_label(winner)
                lineage.working_value = decision.canonical_values.get(
                    lineage.field, lineage.working_value
                )

            if decision.disposition == Disposition.PENDING_REVIEW:
                member.disposition = Disposition.PENDING_REVIEW
            elif len(members) > 1 and member.record_key != winner_key:
                member.disposition = Disposition.MERGED_LOSER
            elif _has_open_review(member):
                member.disposition = Disposition.PENDING_REVIEW
            else:
                member.disposition = decision.disposition

        loser_audits: list[AuditEventDraft] = []
        for member in members:
            if member.disposition == Disposition.MERGED_LOSER:
                loser_audits.append(
                    audit_event(
                        actor_detail="merge",
                        entity_type=EntityType.RECORD,
                        entity_key=member.record_key,
                        reason="Record kept as a merged loser linked to the cluster.",
                        old_value=member.record_key,
                        new_value=winner_key,
                    )
                )
        return loser_audits

    def _winner_record_key(
        self,
        decision: MergeDecision,
        members: Sequence[WorkingRecord],
    ) -> str:
        counts: dict[str, int] = defaultdict(int)
        for record_key in decision.winning_record_keys.values():
            counts[record_key] += 1
        if counts:
            return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]
        return sorted(member.record_key for member in members)[0]
