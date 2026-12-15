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
