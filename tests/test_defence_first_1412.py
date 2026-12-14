"""Owner 14/12 (Fiora vs full AP): the first resistance item moves up the plan."""
from types import SimpleNamespace

from backend.api import server

PROPS = {"hydra": (), "vamp": (), "hunger": (), "dd": ("armor",), "visage": ("magic_resist",),
         "maw": ("magic_resist",)}
SD = SimpleNamespace(get_item=lambda iid: SimpleNamespace(properties=PROPS.get(iid, ())))
PLAN = ["hydra", "vamp", "hunger", "visage", "dd", "maw"]
FULL_AP = {"enemies_analyzed": 5, "magic_pressure": 0.9, "physical_pressure": 0.1}


def test_full_ap_moves_first_mr_item_to_slot_two():
    out = server._defence_first(PLAN, set(), FULL_AP, SD)
    assert out == ["hydra", "visage", "vamp", "hunger", "dd", "maw"]


def test_owned_items_stay_and_mr_goes_after_them():
    out = server._defence_first(PLAN, {"hydra", "vamp"}, FULL_AP, SD)
    assert out == ["hydra", "vamp", "visage", "hunger", "dd", "maw"]


def test_full_ad_moves_armor_and_mixed_team_changes_nothing():
    ad = {"enemies_analyzed": 5, "magic_pressure": 0.1, "physical_pressure": 0.8}
    assert server._defence_first(PLAN, set(), ad, SD)[1] == "dd"
    mixed = {"enemies_analyzed": 5, "magic_pressure": 0.5, "physical_pressure": 0.5}
    assert server._defence_first(PLAN, set(), mixed, SD) == PLAN
    assert server._defence_first(PLAN, set(), {"magic_pressure": 1.0}, SD) == PLAN
