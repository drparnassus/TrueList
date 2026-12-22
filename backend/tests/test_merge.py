"""Merge: consensus, outliers, disagreement review, precedence, and audit."""

from __future__ import annotations

from app.contracts.enums import ClusterStatus, Disposition, ReviewItemKind
from app.contracts.pipeline import MergePolicy, MergeStage
from app.pipeline.clusters import persistable_match_result
from app.pipeline.match import AddressMatcherV1, AddressMatchStage
from app.pipeline.merge import ClusterMergeStage, FieldAwareMergePolicy
from app.rules.loader import load_default_rule_pack
from tests.helpers import coerce_and_validate, raw_record


def _run_match_merge(*records, pack=None):
    rule_pack = pack or load_default_rule_pack()
    _, validated = coerce_and_validate(*records, pack=rule_pack)
    matched = AddressMatchStage().match(
        validated.records, rule_pack, [AddressMatcherV1()]
    )
    merged = ClusterMergeStage().merge(
        matched.clusters,
        validated.records,
        rule_pack,
        FieldAwareMergePolicy(),
    )
    return matched, merged, rule_pack


def test_merge_policy_and_stage_satisfy_frozen_protocols() -> None:
    assert isinstance(FieldAwareMergePolicy(), MergePolicy)
    assert isinstance(ClusterMergeStage(), MergeStage)


def test_cluster_consensus_beats_a_single_outlier() -> None:
    matched, merged, _pack = _run_match_merge(
        raw_record(1, address="70 Birch Lane", sqft="1600", source="County Records"),
        raw_record(2, address="70 Birch Lane", sqft="1600", source="Legacy System"),
        raw_record(3, address="70 Birch Lane", sqft="9100", source="Partner Feed"),
    )
    assert len(matched.clusters) == 1
    decision = next(
        item for item in merged.decisions if item.cluster_key == matched.clusters[0].cluster_key
    )
    assert decision.canonical_values["sqft"] == 1600.0
    assert decision.disposition == Disposition.TRUSTED
    discarded = [
        candidate
        for candidate in decision.field_candidates
        if candidate.field == "sqft" and candidate.discarded
    ]
    assert discarded
    assert any(
        event.field == "sqft" and "outlier" in event.reason for event in decision.audit_events
    )


def test_two_valid_disagreements_open_one_cluster_review() -> None:
    matched, merged, _pack = _run_match_merge(
        raw_record(1, address="19 Walnut Court", list_price="240000", source="County Records"),
        raw_record(2, address="19 Walnut Court", list_price="265000", source="Partner Feed"),
    )
    decision = next(
        item for item in merged.decisions if item.cluster_key == matched.clusters[0].cluster_key
    )
    assert decision.disposition == Disposition.PENDING_REVIEW
    assert len(decision.review_item_drafts) == 1
    assert decision.review_item_drafts[0].kind == ReviewItemKind.FIELD_CONFLICT
    assert "list_price" in decision.review_item_drafts[0].payload["fields"]
    assert decision.canonical_values["list_price"] == 265000.0
    assert all(
        record.disposition == Disposition.PENDING_REVIEW for record in merged.records
    )


def test_suffix_and_case_address_variants_agree_after_normalize() -> None:
    matched, merged, _pack = _run_match_merge(
        raw_record(1, address="42 Pine St.", source="County Records"),
        raw_record(2, address="42 pine street", source="Partner Feed"),
    )
    decision = next(
        item for item in merged.decisions if item.cluster_key == matched.clusters[0].cluster_key
    )
    assert decision.canonical_values["address"] == "42 Pine St."
    assert "address" not in {
        field
        for draft in decision.review_item_drafts
        for field in (draft.payload.get("fields") or {})
    }
    assert decision.disposition == Disposition.TRUSTED


def test_missing_or_invalid_values_fall_through_to_the_next_source() -> None:
    matched, merged, _pack = _run_match_merge(
        raw_record(1, address="5 Spruce Place", sqft="not-an-area", source="County Records"),
        raw_record(2, address="5 Spruce Place", sqft="1725", source="Partner Feed"),
    )
    decision = next(
        item for item in merged.decisions if item.cluster_key == matched.clusters[0].cluster_key
    )
    assert decision.canonical_values["sqft"] == 1725.0
    assert decision.winning_record_keys["sqft"] == "row-2"


def test_agreeing_identity_fields_prefer_the_more_authoritative_source() -> None:
    matched, merged, _pack = _run_match_merge(
        raw_record(1, address="8 Aspen Drive", source="Partner Feed"),
        raw_record(2, address="8 Aspen Drive", source="County Records"),
    )
    decision = next(
        item for item in merged.decisions if item.cluster_key == matched.clusters[0].cluster_key
    )
    assert decision.winning_record_keys["address"] == "row-2"
    winner = next(record for record in merged.records if record.record_key == "row-2")
    loser = next(record for record in merged.records if record.record_key == "row-1")
    assert winner.disposition == Disposition.TRUSTED
    assert loser.disposition == Disposition.MERGED_LOSER


def test_every_merge_auto_change_writes_an_audit_event() -> None:
    matched, merged, _pack = _run_match_merge(
        raw_record(1, address="3 Willow Way", source="County Records"),
        raw_record(2, address="3 Willow Way", source="Agent Listing"),
    )
    decision = next(
        item for item in merged.decisions if item.cluster_key == matched.clusters[0].cluster_key
    )
    assert decision.disposition == Disposition.TRUSTED
    assert decision.audit_events
    assert merged.audit_events
    assert any(event.field == "address" for event in decision.audit_events)
    assert any(event.entity_type == "record" for event in merged.audit_events)
    payloads = persistable_match_result(matched, merged)
    assert payloads[0]["status"] == ClusterStatus.AUTO_MERGED.value
    assert set(payloads[0]["member_record_keys"]) == {"row-1", "row-2"}
