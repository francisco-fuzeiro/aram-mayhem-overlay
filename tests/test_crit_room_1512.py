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
    assert abs(jhin["as"] - (0.05 + 0.8 * 0.35)) < 1e-9


def test_wiki_conversions_pyke_vladimir_rammus_tryndamere():
    demand = {"ad": 0.4, "ap": 0.4, "hp": 0.1, "armor": 0.1, "mr": 0.1, "crit": 0.3}
    pyke, _ = with_crit_room(demand, None, None, "Pyke")
    assert abs(pyke["hp"] - 0.75 * 0.4) < 1e-9          # health is AD for Pyke
    vlad, _ = with_crit_room(demand, None, None, "Vladimir")
    assert vlad["hp"] > demand["hp"] and vlad["ap"] > demand["ap"]
    rammus, _ = with_crit_room(demand, None, None, "Rammus")
    assert rammus["armor"] > demand["armor"] and rammus["mr"] > demand["mr"]
    tryn, _ = with_crit_room(demand, None, {"critChance": 0.5}, "Tryndamere")
    assert tryn["crit"] < 0.3 * 0.1                      # 50% + 50% Fury = full
    other, _ = with_crit_room(demand, None, {"critChance": 0.5}, "Garen")
    assert abs(other["crit"] - 0.15) < 1e-9


def test_zeri_attack_speed_turns_into_ad_only_past_her_cap():
    demand = {"ad": 0.4, "as": 0.3}
    low, _ = with_crit_room(demand, None, {"attackSpeed": 1.2}, "Zeri")
    high, _ = with_crit_room(demand, None, {"attackSpeed": 1.6}, "Zeri")
    assert low["as"] == 0.3 and abs(high["as"] - (0.3 + 0.6 * 0.4)) < 1e-9
