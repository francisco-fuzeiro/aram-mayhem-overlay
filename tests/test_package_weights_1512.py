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
    assert step == 1 and rule == "SCALE_AP"
    tank = SynergyContext(champion_id="chogath", role="Tank", build_tags={"Health": 4})
    assert table.evaluate("Tank Engine", tank)[2] == "SCALE_HP"
    adc = SynergyContext(champion_id="jinx", role="Marksman", build_tags={"Damage": 5})
    assert table.evaluate("Phenomenal Evil", adc)[0] != 1


def test_flat_ap_gains_half_a_step_from_the_ap_package():
    table = load_table()
    assert table.vote_scale("PK_AP_SCALING:Witchful Thinking") == 0.5
