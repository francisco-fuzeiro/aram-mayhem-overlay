"""Owner 15/12 (Lux): the AP package should lift Ominous Pact only a little."""
from backend.engine.augment_synergies import load_table


def test_ominous_pact_gets_a_reduced_ap_package_vote():
    table = load_table()
    rules = [r for r in table.by_augment.get("ominouspact", ()) if r.get("package")]
    assert rules and all(r.get("vote_scale") == 0.4 for r in rules
                         if r["id"].startswith("PK_AP_SCALING"))
    assert table.vote_scale("PK_AP_SCALING:Ominous Pact") == 0.4
    assert table.vote_scale("PK_AP_SCALING") == 1.0
    full = [r for r in table.by_augment.get("eureka", ()) if r.get("id") == "PK_AP_SCALING"]
    assert full


def test_scaling_augments_rise_on_a_build_that_feeds_them():
    """Owner 15/12: Phenomenal Evil is flat AP but stacks without limit."""
    from backend.engine.augment_synergies import SynergyContext
    table = load_table()
    mage = SynergyContext(champion_id="lux", role="Mage", build_tags={"SpellDamage": 5})
    step, reason, rule = table.evaluate("Phenomenal Evil", mage)
    assert step == 1 and rule in ("SCALE_AP", "SCALE_AP_HIGH")
    tank = SynergyContext(champion_id="chogath", role="Tank", build_tags={"Health": 4})
    assert table.evaluate("Tank Engine", tank)[2] == "SCALE_HP"
    adc = SynergyContext(champion_id="jinx", role="Marksman", build_tags={"Damage": 5})
    assert table.evaluate("Phenomenal Evil", adc)[0] != 1


def test_flat_ap_gains_half_a_step_from_the_ap_package():
    table = load_table()
    assert table.vote_scale("PK_AP_SCALING:Witchful Thinking") == 0.5


def test_back_to_basics_blocks_every_ultimate_augment():
    """Owner 15/12: no R after Back to Basics, so no R augments."""
    from backend.engine.augment_synergies import BLOCK, SynergyContext
    table = load_table()
    ctx = SynergyContext(champion_id="lux", chosen=frozenset({"backtobasics"}))
    for name in ("Ultimate Recursion", "It's Killing Time", "Can't Touch This",
                 "Arcane Axiom", "Pentakill: DOOM", "RISE"):
        assert table.evaluate(name, ctx)[0] == BLOCK, name
    ctx = SynergyContext(champion_id="lux", chosen=frozenset({"ultimaterecursion"}))
    assert table.evaluate("Back to Basics", ctx)[0] == BLOCK


def test_high_ap_ratio_mage_gets_the_full_scaling_step():
    from backend.engine.augment_synergies import SynergyContext
    table = load_table()
    lux = SynergyContext(champion_id="lux", build_tags={"SpellDamage": 4})
    step, _reason, rule = table.evaluate("Phenomenal Evil", lux)
    assert (step, rule) == (1, "SCALE_AP_HIGH") and table.vote_scale(rule) == 1.0
    yasuo = SynergyContext(champion_id="yasuo", build_tags={"SpellDamage": 4})
    assert table.vote_scale(table.evaluate("Phenomenal Evil", yasuo)[2]) == 0.5


def test_ratios_reorder_only_stats_the_build_uses():
    from backend.tierdb.anvil_stats import with_ratios
    demand = {"ap": 0.5, "ah": 0.2, "mpen": 0.15, "ad": 0.01}
    out = with_ratios(demand, "Lux")
    assert out["ap"] > 0.5 and out["ad"] == 0.01
    assert with_ratios(demand, "nobody") == demand


def test_katarina_resets_make_basic_haste_worse():
    """Owner 15/12: Katarina's passive resets cooldowns, haste is not that interesting."""
    from backend.engine.augment_synergies import SynergyContext
    table = load_table()
    kata = SynergyContext(champion_id="katarina")
    assert table.evaluate("Recursion", kata)[0] == -1
    assert table.evaluate("Recursion", SynergyContext(champion_id="lux"))[0] != -1
