import json

from backend.engine.deeparam_knowledge import DEEPARAM_FILE, DeepAramKnowledge, load_knowledge
from backend.feature_registry import FEATURES

DATA = {
    "settings": {"enabled": True},
    "pairs": [
        {"a": "Big Shot", "b": "Jeweled Gauntlet", "points": 2, "why": "crits multiply"},
        {"a": "Back To Basics", "b": "Fey Magic", "points": -2, "why": "no ultimate"},
        {"a": "Deft", "b": "Jeweled Gauntlet", "points": 1, "why": "some"},
        {"a": "Test Alpha", "b": "Test Beta", "points": -2, "why": "they clash"},
    ],
    "kit": [
        {"champion": "Ashe", "augment": "Quantum Computing", "text": "E cuts W", "confirmed": True},
        {"champion": "Lux", "augment": "Deft", "text": "guess", "confirmed": False},
    ],
    "item_slots": {"all": {"3089": [1, 1, 2, 0, 0, 0]},
                   "champions": {"99": {"3089": [0, 3, 1, 0, 0, 0]}}},
}


def test_flag_off_moves_nothing():
    k = DeepAramKnowledge({**DATA, "settings": {"enabled": False}})
    assert k.pair_vote("Big Shot", ["jeweledgauntlet"]) == (0.0, None)
    assert k.kit_step("Quantum Computing", "Ashe") == (0, None)
    assert k.slot_share("99", "3089") is None


def test_pair_vote_both_directions_and_clamp():
    k = DeepAramKnowledge(DATA)
    assert k.pair_vote("Big Shot", ["jeweledgauntlet"]) == (1.0, "crits multiply")
    assert k.pair_vote("Jeweled Gauntlet", ["bigshot", "deft"]) == (1.0, "crits multiply")
    assert k.pair_vote("Fey Magic", ["backtobasics"]) == (-1.0, "no ultimate")
    assert k.pair_vote("Deft", ["jeweledgauntlet"]) == (0.5, "some")
    assert k.pair_vote("Deft", []) == (0.0, None)


def test_kit_step_only_confirmed_by_default():
    k = DeepAramKnowledge(DATA)
    assert k.kit_step("quantum computing", "ashe") == (1, "E cuts W")
    assert k.kit_step("Deft", "Lux") == (0, None)
    k2 = DeepAramKnowledge({**DATA, "settings": {"enabled": True, "kit_only_confirmed": False}})
    assert k2.kit_step("Deft", "Lux") == (1, "guess")


def test_slot_share_champion_then_global():
    k = DeepAramKnowledge(DATA)
    assert k.slot_share("99", "3089") == [0.0, 0.75, 0.25, 0.0, 0.0, 0.0]
    assert k.slot_share("1", "3089") == [0.25, 0.25, 0.5, 0.0, 0.0, 0.0]
    assert k.slot_share("1", "9999") is None


def test_shipped_file_is_on_and_attributed():
    data = json.loads(DEEPARAM_FILE.read_text(encoding="utf-8"))
    assert data["settings"]["enabled"] is True
    assert data["license"] == "MIT" and "Nico Thomas" in data["source"]
    assert len(data["pairs"]) > 500 and len(data["kit"]) > 50
    assert load_knowledge().enabled


def test_diagnostic_ids_registered():
    assert "tierdb.deeparam_pair" in FEATURES and "tierdb.deeparam_kit" in FEATURES


def _adjuster(monkeypatch, names, chosen):
    from types import SimpleNamespace

    from backend.api import server
    from backend.engine import deeparam_knowledge as dk
    from backend.models import StatVector

    monkeypatch.setattr(dk, "load_knowledge",
                        lambda *a, **k: DeepAramKnowledge(DATA))
    champ = SimpleNamespace(id="ashe", stats=StatVector())
    sd = SimpleNamespace(get_champion=lambda c: champ, get_item=lambda i: None,
                         get_augment=lambda a: SimpleNamespace(name=names[str(a)],
                                                               contribution=StatVector()))
    return server._offer_context_adjuster("ashe", chosen, {}, {}, sd)


def test_server_pair_and_kit_with_flag_on(monkeypatch):
    names = {"1": "Test Alpha", "2": "Test Beta", "3": "Quantum Computing"}
    adjust = _adjuster(monkeypatch, names, ["2"])
    assert adjust("1") == (-1, "they clash")
    assert adjust.situational("1")["votes"]["synergy"] == (-1.0, "they clash")
    assert adjust.affinity("3") == (1, "E cuts W")


def test_server_flag_off_changes_nothing(monkeypatch):
    from backend.api import server
    from backend.engine import deeparam_knowledge as dk
    from types import SimpleNamespace
    from backend.models import StatVector
    monkeypatch.setattr(dk, "load_knowledge", lambda *a, **k: DeepAramKnowledge(
        {**DATA, "settings": {"enabled": False}}))
    names = {"1": "Test Alpha", "2": "Test Beta", "3": "Quantum Computing"}
    champ = SimpleNamespace(id="ashe", stats=StatVector())
    sd = SimpleNamespace(get_champion=lambda c: champ, get_item=lambda i: None,
                         get_augment=lambda a: SimpleNamespace(name=names[str(a)],
                                                               contribution=StatVector()))
    adjust = server._offer_context_adjuster("ashe", ["2"], {}, {}, sd)
    assert "synergy" not in adjust.situational("1")["votes"] or \
        adjust.situational("1")["votes"]["synergy"][1] != "they clash"
    assert adjust.affinity("3") == (0, None)


def test_sim_prior_term_is_capped_and_switchable():
    from backend.tierdb.augment_tiers import AugmentTierConfig, _apply_sim_prior
    prior = {"jinx": {"1": 4.0, "2": -20.0}}
    out = _apply_sim_prior("jinx", {"1": 0.0, "2": 0.0, "3": 0.0}, AugmentTierConfig(), prior)
    assert abs(out["1"] - 1.0 / 25) < 1e-9          # 0.25 pp per z x 4
    assert abs(out["2"] + 2.0 / 25) < 1e-9          # capped at -2 pp
    assert out["3"] == 0.0
    off = _apply_sim_prior("jinx", {"1": 0.0}, AugmentTierConfig(sim_pp_per_z=0.0), prior)
    assert off == {"1": 0.0}
