"""Owner 14/12: default boots by damage kind, in-match choices by purchase share."""
from types import SimpleNamespace

from backend.api import server
from backend.tierdb.item_tiers import GLUTTONOUS_GREAVES, SORCERERS_SHOES, default_boots

KIND = {"ap1": "ap", "ap2": "ap", "ap3": "ap", "ad1": "ad"}.get


def test_ap_build_on_a_mage_defaults_to_sorcerers_shoes():
    played = {GLUTTONOUS_GREAVES: 260, SORCERERS_SHOES: 130, "3111": 90}
    assert default_boots(played, ["ap1", "ap2", "ap3", "x"], "mage", KIND) == SORCERERS_SHOES


def test_support_with_ap_build_keeps_its_most_played_boots():
    played = {"3158": 400, SORCERERS_SHOES: 70}
    assert default_boots(played, ["ap1", "ap2", "ap3"], "support", KIND) == "3158"


def test_gluttonous_greaves_is_never_the_default():
    played = {GLUTTONOUS_GREAVES: 210, "3006": 200, "3111": 50}
    assert default_boots(played, ["ad1"], "marksman", KIND) == "3006"
    assert default_boots({GLUTTONOUS_GREAVES: 10}, [], "marksman", KIND) == GLUTTONOUS_GREAVES


def test_vamp_reason_only_for_items_bought_on_the_champion():
    item = SimpleNamespace(id="eh", name="Endless Hunger", properties=frozenset({"omnivamp"}),
                           stats=None)
    _, reason = server._item_context(item, None, {}, {}, set(), own_sustain=1.0,
                                     common={"other"})
    assert reason != "more vamp for your sustain"
    _, reason = server._item_context(item, None, {}, {}, set(), own_sustain=1.0,
                                     common={"eh"})
    assert reason == "more vamp for your sustain"


def test_poke_and_ultimate_affinities_from_the_owner_notes():
    from backend.engine.augment_affinity import load_affinities
    table = load_affinities()
    assert table.evaluate("Skilled Sniper", "nidalee")[0] == 1
    assert table.evaluate("Skilled Sniper", "jayce")[0] == 1
    assert table.evaluate("Skilled Sniper", "garen")[0] == 0
    assert table.evaluate("Can't Touch This", "katarina")[0] == 1
    assert table.evaluate("Fey Magic", "katarina")[0] == 1


def test_item_rule_makes_steel_your_heart_op_on_heartsteel_builds():
    from backend.tierdb.runtime import _apply_item_rules
    aug = {("sett", "1152"): {"tier": "B"}, ("ashe", "1152"): {"tier": "C"}}
    items = {"sett": {"reference": ["3084"], "styles": {}},
             "ashe": {"reference": ["3118"], "styles": {"ap": {"items": ["3118"]}}}}
    rule = [{"augment_id": "1152", "item_id": "3084", "tier": "OP"}]
    _apply_item_rules(aug, items, rule)
    assert aug[("sett", "1152")] == {"tier": "OP", "data_tier": "B", "owner_pick": True}
    assert aug[("ashe", "1152")] == {"tier": "C"}


def test_item_upgrade_floor_keeps_better_tiers_and_creates_missing_entries():
    from backend.tierdb.runtime import _apply_item_rules
    aug = {("sett", "1336"): {"tier": "C"}, ("lucian", "1336"): {"tier": "S"}}
    items = {"sett": {"reference": ["3031", "3084"], "styles": {}},
             "lucian": {"reference": ["3031"], "styles": {}},
             "ashe": {"reference": ["3118"], "styles": {}}}
    rules = [{"augment_id": "1336", "item_id": "3031", "tier": "A", "floor": True},
             {"augment_id": "7010", "item_id": "3084", "tier": "A", "floor": True,
              "rarity": "gold"}]
    _apply_item_rules(aug, items, rules)
    assert aug[("sett", "1336")]["tier"] == "A" and aug[("sett", "1336")]["owner_pick"]
    assert aug[("lucian", "1336")] == {"tier": "S"}
    assert aug[("sett", "7010")]["tier"] == "A" and ("ashe", "7010") not in aug


def test_max_health_damage_rises_against_tanks():
    from backend.tierdb.context_adjust import context_votes
    tanks = {"enemies_analyzed": 5, "tanks": 3}
    v = context_votes({"ap": 1.0}, demand=None, enemy=tanks, max_hp_damage=True)
    assert v["enemy"] == (1.0, "max-health damage vs enemy tanks")
    assert context_votes({"ap": 1.0}, demand=None, enemy=tanks)["enemy"][0] == 0.0
    botrk = SimpleNamespace(id="3153", name="Blade of The Ruined King",
                            properties=frozenset({"lifesteal"}), stats=None)
    _, reason = server._item_context(botrk, None, tanks, {}, set())
    assert reason == "max-health damage vs enemy tanks"
    _, reason = server._item_context(botrk, None, {"enemies_analyzed": 5, "tanks": 0}, {}, set())
    assert reason is None
