from backend.tierdb.anvil_stats import crit_room, stat_order, with_crit_room


def test_crit_shard_is_worth_the_crit_still_missing():
    assert crit_room({"critChance": 0.0}) == 1.0
    assert abs(crit_room({"critChance": 0.5}) - 0.5) < 1e-9
    assert crit_room({"critChance": 1.0}) == 0.05      # Yasuo IE + one crit item
    assert crit_room({"critChance": 92}) == 0.05       # percent form
    assert crit_room({}) is None


def test_full_crit_drops_crit_from_the_stat_order_and_the_jeweled_boost():
    demand = {"crit": 0.4, "ad": 0.35, "as": 0.2, "hp": 0.05}
    assert stat_order(demand)[0] == "crit"
    capped, boost = with_crit_room(demand, {"crit": 1.0}, {"critChance": 1.0})
    assert stat_order(capped, boost=boost)[0] != "crit"
    assert boost["crit"] < 0.1 and demand["crit"] == 0.4   # input not mutated


def test_yasuo_keeps_crit_worth_as_ad_past_the_cap_and_jhin_values_attack_speed():
    demand = {"crit": 0.4, "ad": 0.35, "as": 0.05, "hp": 0.05}
    yas, _ = with_crit_room(demand, None, {"critChance": 1.0}, "Yasuo")
    assert abs(yas["crit"] - 0.73 * 0.35) < 1e-9
    lux, _ = with_crit_room(demand, None, {"critChance": 1.0}, "Lux")
    assert lux["crit"] < 0.05
    jhin, _ = with_crit_room(demand, None, None, "Jhin")
    assert abs(jhin["as"] - 0.8 * 0.35) < 1e-9
