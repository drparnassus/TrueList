"""Default pack loads as data and stays within the frozen schema."""

from __future__ import annotations

from app.contracts.rule_pack import RulePack
from app.rules.loader import load_default_rule_pack


def test_default_pack_loads_and_validates() -> None:
    pack = load_default_rule_pack()
    assert isinstance(pack, RulePack)
    assert pack.id == "default"
    assert pack.matcher.trust_inbound_property_id is False
    assert pack.rule_by_id("money_bounds_list_price").parameters["min"] < (
        pack.rule_by_id("money_bounds_list_price").parameters["max"]
    )
    assert pack.outlier.min_sample_size >= 3
    assert "County Records" in pack.source_aliases.values()
