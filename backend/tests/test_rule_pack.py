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
    for rule_id in (
        "money_bounds_list_price",
        "money_bounds_arv_estimate",
        "money_bounds_repair_estimate",
        "money_bounds_rent_estimate",
        "area_bounds_sqft",
        "area_bounds_lot_sqft",
        "outlier_numeric",
        "ratio_list_price_arv",
        "ratio_price_per_sqft",
    ):
        assert pack.rule_by_id(rule_id).action == "review"
