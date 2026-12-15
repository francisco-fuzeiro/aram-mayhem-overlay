from types import SimpleNamespace

from backend.engine.champion_forms import apply_form, detect_form, has_forms


def test_kayn_form_follows_the_items_bought():
    assert detect_form("Kayn", ["3071", "3047"])[0] == "rhaast"
    assert detect_form("kayn", ["6696", "6676"])[0] == "shadow_assassin"
    assert detect_form("kayn", ["3047"]) == (None, None)
    assert detect_form("kayn", ["3071", "6696"]) == (None, None)   # tie: no guess
    assert detect_form("lux", ["3071"]) == (None, None)
    assert has_forms("Kayn") and not has_forms("Lux")


def test_rhaast_swaps_reference_and_demand_shadow_keeps_the_data():
    data = {"reference": ["126697"], "stat_demand": {"lethality": 0.2}, "styles": {"ad": {}}}
    out, label = apply_form("kayn", data, ["3053"])
    assert label == "Rhaast" and out["reference"][0] == "6610"
    assert out["stat_demand"]["hp"] > out["stat_demand"]["lethality"]
    assert data["reference"] == ["126697"]                       # not mutated
    same, label = apply_form("kayn", data, ["6696"])
    assert same is data and label == "Shadow Assassin"


def test_form_probe_records_only_slot_changes(monkeypatch):
    from backend.api import server
    sent = []
    monkeypatch.setattr(server.event_log, "emit", lambda ev, **f: sent.append((ev, f)))
    state = SimpleNamespace(match_id="m1")
    snap = SimpleNamespace(champion_id="Kayn")
    raw = {"activePlayer": {"abilities": {"Q": {"displayName": "Reaping Slash"},
                                          "R": {"displayName": "Umbral Trespass"}}}}
    server._probe_form_abilities(state, snap, raw)
    raw["activePlayer"]["abilities"]["Q"]["displayName"] = "Reaping Slash (Darkin)"
    server._probe_form_abilities(state, snap, raw)
    server._probe_form_abilities(state, snap, raw)
    states = [f["state"] for _e, f in sent]
    assert states.count("baseline") == 2 and states.count("changed") == 1


def test_cassiopeia_never_gets_boots():
    from backend.api import server
    assert "cassiopeia" in server.NO_BOOTS


def test_mixed_range_champions_are_neither_melee_nor_ranged_only():
    from backend.engine.augment_synergies import SynergyContext, load_table
    table = load_table()
    for champ in ("Nidalee", "Elise", "Jayce", "Gnar", "Kayle"):
        step, _reason, _rule = table.evaluate(
            "Draw Your Sword", SynergyContext(champion_id=champ, attack_range=125.0))
        assert step != "block", champ
    step, _reason, _rule = table.evaluate(
        "Draw Your Sword", SynergyContext(champion_id="Garen", attack_range=175.0))
    assert step == "block"
