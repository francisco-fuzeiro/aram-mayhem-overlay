"""Owner 15/12 (Lux, Silver Anvil Crit / Attack Speed / Magic Resist)."""
from backend.tierdb.anvil_stats import rank_anvil_options, stat_order

LUX = {"ap": 0.491, "ah": 0.2014, "mpen": 0.155, "ms": 0.0446, "hp": 0.0189,
       "armor": 0.0155, "mr": 0.0104, "as": 0.0095, "ad": 0.0093, "crit": 0.009}


def _shards(*stats):
    return [{"id": s, "tier": "silver", "stats": {s: 10.0}} for s in stats]


def test_off_build_offer_prefers_a_defensive_shard_and_says_why():
    ranked = rank_anvil_options(_shards("crit", "as", "mr"), LUX)
    assert ranked[0]["id"] == "mr"
    assert ranked[0]["reason"].startswith("survival")
    assert all(r["reason"] == "this champion's build does not use it" for r in ranked[1:])


def test_ties_are_broken_by_the_unrounded_score_not_the_id():
    demand = {"ap": 1.0, "as": 0.0104, "crit": 0.0095}
    ranked = rank_anvil_options(_shards("as", "crit"), demand)
    assert [r["id"] for r in ranked] == ["as", "crit"]
    ranked = rank_anvil_options(_shards("crit", "as"), {"ap": 1.0, "crit": 0.0104, "as": 0.0095})
    assert ranked[0]["id"] == "crit"


def test_stats_already_taken_lose_value():
    plain = rank_anvil_options(_shards("ap", "ah"), LUX)
    assert plain[0]["id"] == "ap"
    after = rank_anvil_options(_shards("ap", "ah"), LUX, taken={"ap": 4})
    assert after[0]["id"] == "ah" and "already 4 taken" in after[1]["reason"]


def test_stat_order_lists_only_stats_the_build_uses():
    assert stat_order(LUX) == ["ap", "ah", "mpen"]
    assert stat_order(LUX, {"ap": 4})[0] == "ah"


def test_jeweled_gauntlet_makes_the_crit_shard_worth_taking():
    """Owner 15/12: "a não ser que tenha Jeweled Gauntlet"."""
    ranked = rank_anvil_options(_shards("crit", "as", "mr"), LUX, augment_stats={"crit": 1.0})
    assert ranked[0]["id"] == "crit" and ranked[0]["reason"] == "fits your augments"
    assert "crit" in stat_order(LUX, boost={"crit": 1.0})


def test_jeweled_gauntlet_is_read_by_name():
    from types import SimpleNamespace
    from backend.api.server import _augment_anvil_boost
    sd = SimpleNamespace(get_augment=lambda i: SimpleNamespace(name="Jeweled Gauntlet",
                                                               contribution=None))
    assert _augment_anvil_boost(["x"], sd)["crit"] == 1.0


def test_lich_bane_makes_attack_speed_count():
    """Owner 15/12: "imagina que faço Lich Bane para dar proc na passiva"."""
    from backend.api.server import _item_anvil_boost
    boost = _item_anvil_boost(["3100"])
    ranked = rank_anvil_options(_shards("crit", "as", "mr"), LUX, augment_stats=boost)
    assert ranked[0]["id"] == "as"
    assert "as" in stat_order(LUX, boost=boost)
    assert _item_anvil_boost(["6655"]) == {}


def test_a_bought_stat_is_never_called_unused():
    from backend.tierdb.context_adjust import context_votes
    demand = {"ap": 1.0, "cdr": 0.4}
    votes = context_votes({"cdr": 0.7}, demand=demand)
    assert votes["build"][0] >= 0          # Apex Inventor on a mage
    votes = context_votes({"crit": 0.7}, demand=demand)
    assert votes["build"][0] == -1.0
