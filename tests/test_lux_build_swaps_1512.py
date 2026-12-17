"""Owner 15/12 (Lux test): swaps kept taking out Void Staff; Spirit Visage
and Kaenic Rookern were offered to an AP mage."""
from types import SimpleNamespace

from backend.api.server import _item_context, _mark_replaced

PROPS = {"void": {"magic_pen"}, "rabadon": set(), "storm": set(), "horizon": set(),
         "visage": {"magic_resist", "health"}}


def _item(iid):
    return SimpleNamespace(id=iid, name=iid, properties=frozenset(PROPS.get(iid, ())),
                           stats=None, boots=False)


def test_swap_keeps_the_only_penetration_item():
    plan = ["luden", "malig", "rabadon", "shadow", "storm", "void"]
    alts = [{"id": "horizon"}]
    _mark_replaced(alts, plan, [], _item, lambda i: PROPS.get(i, set()), str)
    assert alts[0]["replaces"] == "storm"


def test_mage_gets_no_frontline_or_heal_amp_reason_from_tank_items():
    lux = SimpleNamespace(role="Mage", stats=SimpleNamespace(ap=1, ad=0))
    visage = SimpleNamespace(id="3065", name="Spirit Visage",
                             properties=frozenset({"magic_resist", "health"}),
                             stats=SimpleNamespace(heal_power=0.25, ap=0, ad=0))
    bonus, reason = _item_context(visage, lux, {}, {"known": True, "frontline": 0},
                                  set(), own_sustain=0.6)
    assert (bonus, reason) == (0.0, None)
    swain = SimpleNamespace(role="Fighter", stats=SimpleNamespace(ap=1, ad=0))
    _bonus, reason = _item_context(visage, swain, {}, {}, set(), own_sustain=0.6)
    assert reason == "amplifies your healing and shields"
