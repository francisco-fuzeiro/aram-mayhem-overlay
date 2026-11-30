"""Field 30/11 (Zyra): Ice Cold was not raised with Rylai's slow in the build."""
from backend.engine.augment_synergies import SynergyContext, load_table


def _ctx(items):
    return SynergyContext(champion_id="zyra", build_items=frozenset(items))


def test_ice_cold_rises_with_a_slow_item_in_the_build():
    table = load_table()
    step, reason, rule = table.evaluate("Ice Cold", _ctx({"3116"}), champion_level=True)
    assert (step, rule) == (1, "S71") and "slow" in reason
    assert table.evaluate("Ice Cold", _ctx({"3089"}), champion_level=True)[0] == 0
