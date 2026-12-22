"""v1 address matcher and match stage.

Inbound property ids are stored and never used as identity. Exact normalized
address + state may auto-merge. Weaker address+ZIP or token-overlap pairs go
to review.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from app.contracts.enums import (
    CandidateDecision,
    Disposition,
    EntityType,
    ErrorType,
    ReviewItemKind,
    RuleAction,
    RuleSeverity,
    ZipClass,
)
from app.contracts.pipeline import MatcherStrategy
from app.contracts.rule_pack import RulePack
from app.contracts.types import (
    AuditEventDraft,
    CandidatePair,
    Issue,
    MatchClusterDraft,
    MatchResult,
    ReviewItemDraft,
    WorkingRecord,
)
from app.pipeline.address import address_tokens, normalize_address, token_overlap
from app.pipeline.audit import audit_event

STRATEGY_ID = "v1_address"


def _is_missing(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _pair_keys(left: str, right: str) -> tuple[str, str]:
    return (left, right) if left < right else (right, left)


def _usable_zip(record: WorkingRecord) -> str | None:
    zip_code = record.working_values.get("zip")
    if _is_missing(zip_code):
        return None
    if record.zip_class not in {ZipClass.FIVE_DIGIT, ZipClass.ZIP_PLUS_4, None}:
        return None
    digits = str(zip_code)
    return digits[:5] if len(digits) >= 5 else None


def _state(record: WorkingRecord) -> str | None:
    state = record.working_values.get("state")
    if _is_missing(state):
        return None
    text = str(state).strip().upper()
    if len(text) != 2 or not text.isalpha():
        return None
    return text


class _UnionFind:
    def __init__(self, keys: Sequence[str]) -> None:
        self.parent = {key: key for key in keys}

    def find(self, key: str) -> str:
        parent = self.parent[key]
        if parent != key:
            self.parent[key] = self.find(parent)
        return self.parent[key]

    def union(self, left: str, right: str) -> None:
        root_left = self.find(left)
        root_right = self.find(right)
        if root_left == root_right:
            return
        if root_left < root_right:
            self.parent[root_right] = root_left
        else:
            self.parent[root_left] = root_right


class AddressMatcherV1:
    """Address-based matcher. Later strategies write the same CandidatePair records."""

    strategy_id: str = STRATEGY_ID

    def candidates(
        self,
        records: Sequence[WorkingRecord],
        rule_pack: RulePack,
    ) -> Sequence[CandidatePair]:
        if rule_pack.matcher.trust_inbound_property_id:
            raise ValueError("v1 matcher must not trust inbound property id")

        aliases = rule_pack.matcher.street_suffix_aliases
        strategy_id = rule_pack.matcher.strategy_id or self.strategy_id
        prepared: list[tuple[WorkingRecord, str | None, tuple[str, ...], str | None, str | None]] = []
        for record in records:
            address = record.working_values.get("address")
            tokens = address_tokens(None if _is_missing(address) else str(address), aliases)
            normalized = normalize_address(
                None if _is_missing(address) else str(address),
                aliases,
            )
            prepared.append((record, normalized, tokens, _state(record), _usable_zip(record)))

        pairs: dict[tuple[str, str], CandidatePair] = {}

        exact_groups: dict[tuple[str, str], list[WorkingRecord]] = defaultdict(list)
        for record, normalized, _tokens, state, _zip in prepared:
            if normalized and state:
                exact_groups[(normalized, state)].append(record)

        for (normalized, state), members in exact_groups.items():
            if len(members) < 2:
                continue
            blocking_key = f"exact:{normalized}|{state}"
            ordered = sorted(members, key=lambda item: item.record_key)
            anchor = ordered[0]
            for other in ordered[1:]:
                left, right = _pair_keys(anchor.record_key, other.record_key)
                pairs[(left, right)] = CandidatePair(
                    left_record_key=left,
                    right_record_key=right,
                    score=1.0,
                    reason="Exact normalized address and state.",
                    strategy_id=strategy_id,
                    blocking_key=blocking_key,
                    decision=CandidateDecision.AUTO_MERGE,
                )

        zip_groups: dict[tuple[str, str], list[tuple[WorkingRecord, str | None]]] = defaultdict(list)
        for record, normalized, _tokens, state, zip_code in prepared:
            if normalized and zip_code:
                zip_groups[(normalized, zip_code)].append((record, state))

        for (normalized, zip_code), members in zip_groups.items():
            if len(members) < 2:
                continue
            blocking_key = f"weak:{normalized}|{zip_code}"
            ordered = sorted(members, key=lambda item: item[0].record_key)
            for index, (left_record, left_state) in enumerate(ordered):
                for right_record, right_state in ordered[index + 1 :]:
                    if left_state and right_state and left_state == right_state:
                        continue
                    left, right = _pair_keys(left_record.record_key, right_record.record_key)
                    if (left, right) in pairs:
                        continue
                    pairs[(left, right)] = CandidatePair(
                        left_record_key=left,
                        right_record_key=right,
                        score=0.9,
                        reason="Same normalized address and ZIP without an exact state match.",
                        strategy_id=strategy_id,
                        blocking_key=blocking_key,
                        decision=CandidateDecision.REVIEW,
                    )

        threshold = rule_pack.matcher.token_overlap_review_threshold
        overlap_blocks: dict[str, list[tuple[WorkingRecord, str | None, tuple[str, ...]]]] = (
            defaultdict(list)
        )
        for record, normalized, tokens, state, zip_code in prepared:
            if not tokens:
                continue
            if zip_code:
                block = f"zip:{zip_code}"
            elif state:
                block = f"state:{state}"
            else:
                continue
            overlap_blocks[block].append((record, normalized, tokens))

        for block, members in overlap_blocks.items():
            if len(members) < 2:
                continue
            ordered = sorted(members, key=lambda item: item[0].record_key)
            for index, (left_record, left_normalized, left_tokens) in enumerate(ordered):
                for right_record, right_normalized, right_tokens in ordered[index + 1 :]:
                    if left_normalized and right_normalized and left_normalized == right_normalized:
                        continue
                    score = token_overlap(left_tokens, right_tokens)
                    if score < threshold:
                        continue
                    left, right = _pair_keys(left_record.record_key, right_record.record_key)
                    if (left, right) in pairs:
                        continue
                    pairs[(left, right)] = CandidatePair(
                        left_record_key=left,
                        right_record_key=right,
                        score=score,
                        reason="Address token overlap is high enough for review.",
                        strategy_id=strategy_id,
                        blocking_key=f"overlap:{block}",
                        decision=CandidateDecision.REVIEW,
                    )

        return tuple(pairs[key] for key in sorted(pairs))


class AddressMatchStage:
    """Group auto-merge pairs into clusters and draft weak-match review items."""

    def match(
        self,
        records: Sequence[WorkingRecord],
        rule_pack: RulePack,
        strategies: Sequence[MatcherStrategy],
    ) -> MatchResult:
        # MatchResult cannot return records, so identity issues and weak-match
        # dispositions are written onto the incoming working records.
        working = list(records)
        by_key = {record.record_key: record for record in working}
        active = list(strategies) if strategies else [AddressMatcherV1()]

        collected: list[CandidatePair] = []
        seen: set[tuple[str, str]] = set()
        for strategy in active:
            for pair in strategy.candidates(working, rule_pack):
                key = _pair_keys(pair.left_record_key, pair.right_record_key)
                if key in seen:
                    continue
                if pair.left_record_key not in by_key or pair.right_record_key not in by_key:
                    continue
                seen.add(key)
                collected.append(pair)

        union = _UnionFind([record.record_key for record in working])
        auto_pairs = [pair for pair in collected if pair.decision == CandidateDecision.AUTO_MERGE]
        review_pairs = [pair for pair in collected if pair.decision == CandidateDecision.REVIEW]
        for pair in auto_pairs:
            union.union(pair.left_record_key, pair.right_record_key)

        groups: dict[str, list[str]] = defaultdict(list)
        for record in working:
            groups[union.find(record.record_key)].append(record.record_key)

        clusters: list[MatchClusterDraft] = []
        unmatched: list[str] = []
        clustered_keys: set[str] = set()
        audit_events: list[AuditEventDraft] = []

        for root, members in sorted(groups.items()):
            member_keys = tuple(sorted(members))
            if len(member_keys) < 2:
                unmatched.append(member_keys[0])
                continue
            clustered_keys.update(member_keys)
            cluster_pairs = [
                pair
                for pair in collected
                if pair.left_record_key in member_keys and pair.right_record_key in member_keys
            ]
            blocking_key = next(
                (
                    pair.blocking_key
                    for pair in cluster_pairs
                    if pair.decision == CandidateDecision.AUTO_MERGE
                ),
                f"cluster:{root}",
            )
            cluster_key = blocking_key
            clusters.append(
                MatchClusterDraft(
                    cluster_key=cluster_key,
                    blocking_key=blocking_key,
                    member_record_keys=member_keys,
                    candidates=cluster_pairs,
                )
            )
            audit_events.append(
                audit_event(
                    actor_detail="match",
                    entity_type=EntityType.CLUSTER,
                    entity_key=cluster_key,
                    reason="Exact normalized address and state clustered these records.",
                    new_value=list(member_keys),
                )
            )
            for member_key in member_keys:
                record = by_key[member_key]
                record.issues.append(
                    Issue(
                        error_type=ErrorType.IDENTITY,
                        field="address",
                        action=RuleAction.FLAG,
                        severity=RuleSeverity.INFO,
                        message="Record clustered with another house on normalized address and state.",
                        working_value=record.working_values.get("address"),
                        details={"cluster_key": cluster_key},
                    )
                )

        review_item_drafts: list[ReviewItemDraft] = []
        weak_keys: set[str] = set()
        for pair in review_pairs:
            weak_keys.add(pair.left_record_key)
            weak_keys.add(pair.right_record_key)
            review_item_drafts.append(
                ReviewItemDraft(
                    kind=ReviewItemKind.WEAK_MATCH,
                    record_key=pair.left_record_key,
                    cluster_key=None,
                    field="address",
                    current_value=by_key[pair.left_record_key].working_values.get("address"),
                    proposed_value=by_key[pair.right_record_key].working_values.get("address"),
                    payload={
                        "left_record_key": pair.left_record_key,
                        "right_record_key": pair.right_record_key,
                        "score": pair.score,
                        "reason": pair.reason,
                        "strategy_id": pair.strategy_id,
                        "blocking_key": pair.blocking_key,
                    },
                    reason=pair.reason,
                )
            )

        for record_key in weak_keys:
            record = by_key[record_key]
            if record.disposition != Disposition.PENDING_REVIEW:
                record.disposition = Disposition.PENDING_REVIEW
            record.issues.append(
                Issue(
                    error_type=ErrorType.IDENTITY,
                    field="address",
                    action=RuleAction.REVIEW,
                    severity=RuleSeverity.WARNING,
                    message="Possible duplicate needs a review decision.",
                    working_value=record.working_values.get("address"),
                )
            )

        unmatched_keys = tuple(
            sorted(key for key in unmatched if key not in clustered_keys)
        )
        return MatchResult(
            clusters=clusters,
            unmatched_record_keys=unmatched_keys,
            review_item_drafts=review_item_drafts,
            audit_events=audit_events,
        )
