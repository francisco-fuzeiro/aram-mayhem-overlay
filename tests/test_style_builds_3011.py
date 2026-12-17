"""Owner 30/11 (OP.GG review, changes 2-6): style builds by share, the match
picks the style (augments/quests > purchases > most played), Tear kept,
reactive items out of the measured build, quests capped at A."""
from backend.models import AugmentData, AugmentTier, ItemData, StatVector
from backend.tierdb.augment_tiers import AugmentTierConfig, build_augment_tiers
from backend.tierdb.build_adapt import adapt_build, choose_style, follow_owned
from backend.tierdb.item_tiers import (ItemTierConfig, build_item_tiers, item_style,
                                       style_builds)

CFG = ItemTierConfig(draws=50)
TYPES = {
    "malig": ("SpellDamage", "Mana"), "storm": ("SpellDamage",), "rabadon": ("SpellDamage",),
    "luden": ("SpellDamage",), "heart": ("Health",), "warmog": ("Health",),
    "despair": ("Health", "Armor"), "3075": ("Health", "Armor"), "hunger": ("Damage",),
    "manamune": ("Damage", "Mana"), "trinity": ("Health", "Damage"), "shojin": ("Health", "Damage"),
    "guinsoo": ("Damage", "AttackSpeed", "SpellDamage"),
}


def _malphite():
    # AP finished in most games but spread over many cores; tank has one big core.
    return {"base": (5000, 10000),
            "finals": {"malig": (3300, 6700), "storm": (2200, 4500), "rabadon": (2500, 5000),
                       "luden": (1100, 2200), "heart": (1500, 2900), "warmog": (900, 1700),
                       "despair": (900, 1700), "3075": (1300, 3100), "hunger": (60, 100)},
            "boots": {}, "boots_base": (5000, 10000),
            "cores": [(("heart", "despair", "warmog"), 450, 800, 0.029),
                      (("malig", "storm", "rabadon"), 330, 700, 0.025),
                      (("malig", "rabadon", "luden"), 300, 600, 0.02)]}


def _rows(data):
    elig = set(TYPES)
    return build_item_tiers({"malphite": data}, CFG, eligible=elig, boots_eligible=set())


def test_hybrid_items_fit_both_styles():
    assert item_style(TYPES["guinsoo"]) is None
    assert item_style(TYPES["malig"]) == "ap" and item_style(TYPES["heart"]) == "tank"


def test_default_style_is_the_most_played_not_the_best_core():
    data = _malphite()
    default, styles = style_builds("malphite", data, _rows(data), TYPES, config=CFG)
    assert default == "ap"
    assert set(styles) == {"ap", "tank"}
    assert styles["ap"].items[:3] == ("malig", "storm", "rabadon")
    assert styles["tank"].items[:3] == ("heart", "despair", "warmog")


def test_reactive_and_rare_items_stay_out_of_the_measured_build():
    data = _malphite()
    _, styles = style_builds("malphite", data, _rows(data), TYPES, config=CFG)
    for sb in styles.values():
        assert "3075" not in sb.items       # bought against fed AD: rules only
        assert "hunger" not in sb.items[:4]  # 1 % of the games, high win rate


def test_tear_item_measured_by_the_cores_and_kept_in_the_build():
    data = {"base": (5000, 10000),
            "finals": {"manamune": (40, 200), "trinity": (3000, 6000), "shojin": (2000, 4000),
                       "hunger": (900, 1500)},
            "boots": {}, "boots_base": (5000, 10000),
            "cores": [(("trinity", "manamune", "shojin"), 2600, 5000, 0.5)]}
    rows = build_item_tiers({"ez": data}, CFG, eligible=set(TYPES), boots_eligible=set())
    mana = next(r for r in rows if r.item_id == "manamune" and r.champion_id == "ez")
    assert mana.level == "champion" and mana.rank <= 3
    _, styles = style_builds("ez", data, rows, TYPES, config=CFG)
    assert "manamune" in styles["ad"].items
    adapted = adapt_build(list(styles["ad"].items), {"manamune": 0.0, "x": 9.0},
                          context=lambda i: (3.0, "why") if i == "x" else (0.0, None),
                          protected={"manamune"})
    assert "manamune" in adapted.items


def _item(iid, name, cost=3000, **stats):
    props = frozenset(stats.pop("props", ()))
    return ItemData(id=iid, name=name, cost=cost, stats=StatVector(**stats),
                    properties=props, item_class="legendary")


def _aug(name, description="", **contribution):
    return AugmentData(id=name, name=name, tier=AugmentTier.GOLD, description=description,
                       contribution=StatVector(**contribution))


ITEM_STYLES = {"heartsteel": "tank", "rabadon's deathcap": "ap", "infinity edge": "ad"}


def test_quest_on_an_item_sets_the_style_before_any_purchase():
    quest = _aug("Steel Your Heart", "Requirement: Possess Heartsteel with 1000+ stacks.")
    style, reason = choose_style([quest], [], "ap", ITEM_STYLES)
    assert style == "tank" and "Steel Your Heart" in reason


def test_augment_beats_purchases_which_beat_the_default():
    ap_items = [_item("m", "Malignance", ap=80), _item("s", "Stormsurge", ap=90)]
    assert choose_style([], ap_items, "tank", ITEM_STYLES)[0] == "ap"
    quest = _aug("Steel Your Heart", "Possess Heartsteel.")
    assert choose_style([quest], ap_items, "ap", ITEM_STYLES)[0] == "tank"
    assert choose_style([], [], "tank", ITEM_STYLES) == ("tank", None)
    tanky = _aug("Big Health", hp=1.0)  # stat-only augments never move the style
    assert choose_style([tanky], [], "ap", ITEM_STYLES) == ("ap", None)


def test_tank_purchases_switch_an_ap_plan():
    items = {"m": _item("m", "Malignance", ap=80), "s": _item("s", "Stormsurge", ap=90),
             "r": _item("r", "Rabadon", ap=120),
             "h": _item("h", "Heartsteel", hp=900, props={"health"}),
             "w": _item("w", "Warmog", hp=1000, props={"health"}),
             "u": _item("u", "Despair", hp=400, props={"armor", "health"})}
    plan, follows = follow_owned(["m", "s", "r"], ["h", "w"], get_item=items.get,
                                 ranked=["m", "s", "r", "h", "w", "u"], size=4)
    assert follows == "tank"
    assert plan[:3] == ["h", "w", "u"]
    plan, follows = follow_owned(["m", "s", "r"], [], get_item=items.get,
                                 ranked=["m", "s", "r", "h", "w", "u"], size=3, style="tank")
    assert follows == "tank" and set(plan) == {"h", "w", "u"}


def test_quests_rank_no_higher_than_the_first_a_position():
    champions = {"swain": (50000, 100000)}
    pairs = {("swain", f"a{i}"): (5000 + 30 * (40 - i), 10000) for i in range(40)}
    pairs[("swain", "3173")] = (700, 1000)  # DOOM: +20 pp on a short sample
    rarity = {a: "gold" for _, a in pairs}
    rows, _ = build_augment_tiers(champions, pairs, rarity, {"swain": "mage"}, {},
                                  AugmentTierConfig(draws=100))
    doom = next(r for r in rows if r.augment_id == "3173")
    first_a = round(0.15 * 41) + 1
    assert doom.rank_all >= first_a   # 14/12: the popularity term may sink it further
    better = [r for r in rows if r.rank_all and r.rank_all < first_a]
    assert all(r.effect_pp >= doom.effect_pp for r in better)
