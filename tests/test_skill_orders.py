from types import SimpleNamespace

from backend.engine.skill_orders import build_style, skill_order
from backend.feature_registry import FEATURES, FEATURE_OUTCOMES, UI_FEATURES


def _items(tags_by_id):
    return lambda i: SimpleNamespace(tags=tags_by_id.get(str(i), []))


def test_style_from_build_tags():
    crit = _items({"1": ["CriticalStrike", "Damage"], "2": ["CriticalStrike", "AttackSpeed"]})
    assert build_style(["1", "2"], crit) == "crit"
    ap = _items({"1": ["SpellDamage"], "2": ["SpellDamage", "Mana"]})
    assert build_style(["1", "2"], ap) == "ap"
    assert build_style([], ap) is None


def test_miss_fortune_follows_her_build():
    # shipped data: AP Miss Fortune maxes E, crit Miss Fortune maxes Q
    assert skill_order("missfortune", "ap")["max"][0] == "E"
    assert skill_order("missfortune", "crit")["max"][0] == "Q"
    whole = skill_order("missfortune", None)
    assert whole["style"] is None and whole["players"] >= 5
    assert "wins" not in whole and "win_rate" not in whole


def test_unknown_champion_or_thin_style_falls_back():
    assert skill_order("notachampion") is None
    # a style with under 5 players falls back to all styles
    assert skill_order("missfortune", "onhit")["style"] is None


def test_diagnostics_registered():
    assert "build.skill_order" in FEATURES and "items.skill_order_render" in UI_FEATURES
    assert ("ok", "rendered") in FEATURE_OUTCOMES["items.skill_order_render"]


def test_payload_from_build_state():
    from backend.api import server
    bs = SimpleNamespace(champion_id="missfortune", full_build=["1", "2"], purchased_items=[])
    sd = SimpleNamespace(get_item=_items({"1": ["SpellDamage"], "2": ["SpellDamage"]}))
    out = server._skill_order_payload(bs, sd)
    assert out["max"][0] == "E" and out["style"] == "ap"
