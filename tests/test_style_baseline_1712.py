"""Owner 17/12 (Shaco AD + Big Shot shown C, build stayed AP)."""
from types import SimpleNamespace

from backend.tierdb.augment_tiers import build_augment_tiers
from backend.tierdb.build_adapt import choose_style
from backend.tierdb.style_baseline import style_baselines, style_win_rates

TAGS = {"ie": ("CriticalStrike", "Damage"), "col": ("Damage", "CriticalStrike"),
        "lia": ("Health", "SpellDamage"), "dcap": ("SpellDamage",), "bork": ("Damage",)}
SHACO_ITEMS = {"ie": (440, 1000), "col": (450, 1000), "lia": (540, 1000), "dcap": (530, 900)}


def test_style_rates_only_for_champions_bought_both_ways():
    rates = style_win_rates({"shaco": SHACO_ITEMS, "jinx": {"ie": (500, 1000), "dcap": (5, 10)}},
                            TAGS, 0.2)
    assert set(rates) == {"shaco"}
    assert round(rates["shaco"]["crit"], 3) == 0.445
    assert round(rates["shaco"]["ap"], 3) == round(1070 / 1900, 3)


def test_big_shot_measured_against_crit_shaco():
    names = {"3018": "Big Shot", "1": "Shadow Runner", "2": "Lich Brain"}
    pairs = {("shaco", "3018"): (434, 1000), ("shaco", "1"): (495, 2000), ("shaco", "2"): (5, 10)}
    base = style_baselines(pairs, {"shaco": SHACO_ITEMS}, TAGS, names)
    assert set(base) == {("shaco", "3018"), ("shaco", "2")}
    assert round(base[("shaco", "3018")], 3) == 0.445


def test_style_p0_lifts_the_augment_effect():
    champions = {"shaco": (4760, 10000)}
    pairs = {("shaco", "3018"): (434, 1000), ("shaco", "1"): (495, 1000), ("shaco", "4"): (480, 1000)}
    rarity = {"3018": "gold", "1": "gold", "4": "gold"}
    before, _ = build_augment_tiers(champions, pairs, rarity, {}, {})
    after, _ = build_augment_tiers(champions, pairs, rarity, {}, {},
                                   style_p0={("shaco", "3018"): 0.445})
    eff = lambda rows: next(r.effect_pp for r in rows if r.augment_id == "3018")
    assert eff(after) > eff(before) + 2


def test_big_shot_moves_the_build_to_ad_when_the_champion_has_an_ad_build():
    big_shot = SimpleNamespace(name="Big Shot", description="Gain Critical Strike Damage")
    assert choose_style([big_shot], [], "ap", {}, available=["ad", "ap"]) == (
        "ad", "Big Shot → ad build")
    # No measured AD build for this champion: the default stays.
    assert choose_style([big_shot], [], "ap", {}, available=["ap"]) == ("ap", None)
    # Older callers without the available styles keep the old behaviour.
    assert choose_style([big_shot], [], "ap", {}) == ("ap", None)


def test_big_shot_rises_on_attack_speed_carries_only_with_the_one_shot_combo():
    from backend.engine.augment_synergies import SynergyContext, load_table
    table = load_table()
    wod = frozenset({"weaponofdestiny"})
    assert table.evaluate("Big Shot", SynergyContext(champion_id="vayne", chosen=wod))[0] == 1
    assert table.evaluate("Big Shot", SynergyContext(
        champion_id="vayne", chosen=frozenset({"upgradeinfinityedge"})))[0] == 1
    assert table.evaluate("Big Shot", SynergyContext(champion_id="vayne"))[0] == 0
    assert table.evaluate("Big Shot", SynergyContext(champion_id="lux", chosen=wod))[0] == 0


def _ctx(champ, chosen, build_tags=None):
    from backend.engine.augment_synergies import SynergyContext
    from backend.engine.augment_synergies import _norm
    return SynergyContext(champion_id=champ, chosen=frozenset(_norm(c) for c in chosen),
                          build_tags=build_tags or {})


def test_package_reference_in_chosen_any():
    """Owner 17/12: "@PK_..." in chosen_any means any member of that package."""
    from backend.engine.augment_synergies import SynergyTable
    data = {"packages": [{"id": "PK_X", "augments": ["Goliath", "Tank Engine"]}],
            "rules": [{"id": "T", "augments": ["Lich Brain"], "effect": 1,
                       "confidence": "certo", "when": {"chosen_any": ["@PK_X"]}}],
            "settings": {"packages_enabled": False}}
    t = SynergyTable(data)
    assert t._cond("chosen_any", ["@PK_X"], _ctx("Sion", ["Tank Engine"])) is True
    assert t._cond("chosen_any", ["@PK_X"], _ctx("Sion", ["Big Shot"])) is False
    assert t._cond("chosen_none", ["@PK_X"], _ctx("Sion", ["Goliath"])) is False


def test_converters_follow_their_stat_category():
    """Owner 17/12: converters rise when their stat category is already chosen."""
    from backend.engine.augment_synergies import load_table
    t = load_table()
    assert t.evaluate("Mind to Matter", _ctx("Sion", ["Goliath"]))[2] == "CONV_HP_OUT"
    assert t.evaluate("Gift of the Drowned", _ctx("Sion", ["Quest: Steel Your Heart"]))[0] == 1
    assert t.evaluate("Lich Brain", _ctx("Sion", ["Mind to Matter"]))[0] == 1
    assert t.evaluate("Eureka", _ctx("Lux", [], {"SpellDamage": 3}))[0] == 1
    assert t.evaluate("One Hit Wonder", _ctx("Lux", ["Pentakill: HEAVY"]))[0] == 1
    assert t.evaluate("Big Shot", _ctx("Lucian", ["Flow of Spirit"]))[0] == 1
    assert t.evaluate("Armored Impact", _ctx("Malphite", ["Fortified"]))[0] == 1
    assert t.evaluate("ADAPt", _ctx("Shaco", ["Big Shot"]))[:3:2] == (-1, "A1")
    assert t.evaluate("ADAPt", _ctx("Shaco", []))[0] == 0
