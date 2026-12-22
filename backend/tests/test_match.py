"""Matching: suffix/case clusters, colliding ids, weak matches, pack threshold."""

from __future__ import annotations

from app.contracts.enums import CandidateDecision, Disposition, ReviewItemKind
from app.contracts.pipeline import MatchStage, MatcherStrategy
from app.pipeline.address import normalize_address
from app.pipeline.match import AddressMatcherV1, AddressMatchStage
from app.rules.loader import load_default_rule_pack
from tests.helpers import coerce_and_validate, raw_record


def _validated(*records, pack=None):
    _, validated = coerce_and_validate(*records, pack=pack)
    return validated.records


def _match(records, pack=None):
    rule_pack = pack or load_default_rule_pack()
    matcher = AddressMatcherV1()
    return AddressMatchStage().match(records, rule_pack, [matcher]), matcher, rule_pack


def test_matcher_and_stage_satisfy_frozen_protocols() -> None:
    assert isinstance(AddressMatcherV1(), MatcherStrategy)
    assert isinstance(AddressMatchStage(), MatchStage)


def test_suffix_and_case_variants_share_a_normalized_address() -> None:
    pack = load_default_rule_pack()
    aliases = pack.matcher.street_suffix_aliases
    assert normalize_address("42 Pine St.", aliases) == normalize_address(
        "42 pine street", aliases
    )


def test_suffix_and_case_variants_cluster() -> None:
    records = _validated(
        raw_record(1, address="42 Pine St.", source="County Records"),
        raw_record(2, address="42 pine street", source="Partner Feed"),
    )
    result, matcher, pack = _match(records)
    pairs = matcher.candidates(records, pack)
    assert len(result.clusters) == 1
    assert set(result.clusters[0].member_record_keys) == {"row-1", "row-2"}
    assert result.unmatched_record_keys == ()
    assert any(pair.decision == CandidateDecision.AUTO_MERGE for pair in pairs)
    assert result.audit_events
    assert all(event.reason for event in result.audit_events)


def test_colliding_inbound_ids_do_not_cluster_different_houses() -> None:
    records = _validated(
        raw_record(1, id="SHARED-ID", address="10 Oak Street", city="Lakeside"),
        raw_record(2, id="SHARED-ID", address="88 Maple Avenue", city="Lakeside"),
    )
    result, matcher, pack = _match(records)
    pairs = matcher.candidates(records, pack)
    assert result.clusters == []
    assert set(result.unmatched_record_keys) == {"row-1", "row-2"}
    assert not any(
        {pair.left_record_key, pair.right_record_key} == {"row-1", "row-2"}
        and pair.decision == CandidateDecision.AUTO_MERGE
        for pair in pairs
    )


def test_same_address_and_zip_without_shared_state_goes_to_review() -> None:
    records = _validated(
        raw_record(1, address="15 Cedar Road", state="IL", zip="60000"),
        raw_record(2, address="15 Cedar Road", state="WI", zip="60000"),
    )
    result, matcher, pack = _match(records)
    pairs = matcher.candidates(records, pack)
    assert result.clusters == []
    assert any(pair.decision == CandidateDecision.REVIEW for pair in pairs)
    assert any(item.kind == ReviewItemKind.WEAK_MATCH for item in result.review_item_drafts)
    assert all(record.disposition == Disposition.PENDING_REVIEW for record in records)


def test_token_overlap_threshold_comes_from_the_rule_pack() -> None:
    records = _validated(
        raw_record(1, address="100 Lake Shore Drive", zip="60000"),
        raw_record(2, address="100 Lake Shore Drive West", zip="60000"),
    )
    default_pack = load_default_rule_pack()
    default_pairs = AddressMatcherV1().candidates(records, default_pack)
    default_review = [
        pair for pair in default_pairs if pair.decision == CandidateDecision.REVIEW
    ]

    loose = default_pack.model_copy(
        update={
            "matcher": default_pack.matcher.model_copy(
                update={"token_overlap_review_threshold": 0.99}
            )
        }
    )
    strict_pairs = AddressMatcherV1().candidates(records, loose)
    strict_review = [
        pair for pair in strict_pairs if pair.decision == CandidateDecision.REVIEW
    ]
    assert default_review
    assert strict_review == []
