"""Map in-memory match and merge drafts onto persistable cluster payloads.

These helpers do not open a database session. Agent 4 assigns UUIDs and writes
`match_clusters` and `match_candidates`.
"""

from __future__ import annotations

from typing import Any

from app.contracts.enums import ClusterStatus, Disposition
from app.contracts.types import (
    CandidatePair,
    MatchClusterDraft,
    MatchResult,
    MergeDecision,
    MergeResult,
)


def cluster_status_for(decision: MergeDecision | None) -> ClusterStatus:
    """Derive stored cluster status from a merge decision."""
    if decision is None:
        return ClusterStatus.OPEN
    if decision.disposition == Disposition.PENDING_REVIEW or decision.review_item_drafts:
        return ClusterStatus.PENDING_REVIEW
    if decision.disposition == Disposition.TRUSTED:
        return ClusterStatus.AUTO_MERGED
    return ClusterStatus.OPEN


def persistable_cluster(
    cluster: MatchClusterDraft,
    decision: MergeDecision | None = None,
) -> dict[str, Any]:
    """Return a cluster payload keyed by record_key, not database ids."""
    return {
        "cluster_key": cluster.cluster_key,
        "blocking_key": cluster.blocking_key,
        "status": cluster_status_for(decision).value,
        "member_record_keys": list(cluster.member_record_keys),
        "candidates": [persistable_candidate(candidate) for candidate in cluster.candidates],
    }


def persistable_candidate(candidate: CandidatePair) -> dict[str, Any]:
    """Return a candidate-pair payload keyed by record_key."""
    return {
        "left_record_key": candidate.left_record_key,
        "right_record_key": candidate.right_record_key,
        "score": candidate.score,
        "reason": candidate.reason,
        "strategy_id": candidate.strategy_id,
        "blocking_key": candidate.blocking_key,
        "decision": candidate.decision.value,
    }


def persistable_match_result(
    match_result: MatchResult,
    merge_result: MergeResult | None = None,
) -> list[dict[str, Any]]:
    """Return persistable clusters for a match result, with merge status when known."""
    decisions = {}
    if merge_result is not None:
        decisions = {decision.cluster_key: decision for decision in merge_result.decisions}
    return [
        persistable_cluster(cluster, decisions.get(cluster.cluster_key))
        for cluster in match_result.clusters
    ]
