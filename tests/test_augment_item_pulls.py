"""Owner 14/12, proposal 4: chosen augments pull their items forward."""
from backend.tierdb.augment_items import _norm, load_rules, pull_augment_items

IDS = {_norm(n): i for n, i in (("Nashor's Tooth", "nash"), ("Blade of The Ruined King", "botrk"),
                                ("Infinity Edge", "ie"), ("Kraken Slayer", "kraken"))}
FINALS = {i: {"rank": r} for r, i in enumerate(
    ["a", "b", "nash", "c", "ie", "d", "e", "f", "botrk", "g", "h", "i", "j", "k", "kraken",
     "l", "m", "n", "o", "p"], start=1)}


def test_on_hit_item_moves_to_slot_two_and_replaces_the_last_open_slot():
    plan, pulls = pull_augment_items(["a", "b", "c", "d", "e", "f"], set(), ["Ethereal Weapon"],
                                     FINALS, IDS)
    assert plan == ["a", "nash", "b", "c", "d", "e"]
    assert pulls[0]["rule"] == "AI1" and pulls[0]["item"] == "nash"


def test_items_low_on_the_champion_list_are_not_pulled():
    finals = {i: e for i, e in FINALS.items() if i not in ("nash", "botrk")}
    finals.update({"nash": {"rank": 19}, "botrk": {"rank": 20}})
    plan, pulls = pull_augment_items(["a", "b", "c"], set(), ["Ethereal Weapon"], finals, IDS)
    assert plan == ["a", "b", "c"] and pulls == []


def test_upgrade_augment_forces_its_item_first_and_owned_slots_stay():
    plan, pulls = pull_augment_items(["a", "b", "c"], {"a"}, ["Upgrade Infinity Edge"],
                                     FINALS, IDS)
    assert plan == ["a", "ie", "b"] and pulls[0]["rule"] == "AI20"


def test_already_built_for_the_augment_changes_nothing():
    plan, pulls = pull_augment_items(["a", "b", "c"], {"botrk"}, ["Ethereal Weapon"], FINALS, IDS)
    assert plan == ["a", "b", "c"] and pulls == []


def test_rules_file_loads():
    rules = load_rules()
    assert len(rules) >= 20 and rules[0]["force"]


def test_pressure_cooker_pulls_max_health_items():
    """Owner 17/12 (Leona): Pressure Cooker burns for 0.5% of max health per second."""
    ids = {_norm("Heartsteel"): "hs"}
    finals = {i: {"rank": r} for r, i in enumerate(["a", "b", "hs", "c", "d", "e"], start=1)}
    plan, pulls = pull_augment_items(["a", "b", "c", "d"], set(), ["Pressure Cooker"], finals, ids)
    assert "hs" in plan[:2] and pulls[0]["rule"] == "AI9"
