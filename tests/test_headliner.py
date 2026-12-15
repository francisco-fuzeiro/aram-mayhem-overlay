from types import SimpleNamespace

from backend.engine.headliner import detect


def test_signals():
    assert detect(12, ["3171", "1001"]) == ("Pentakill", "pentakill_cards")
    assert detect(20, []) == ("Superfans", "superfans_level")
    assert detect(18, ["1001"]) is None


def test_server_notes_it_once():
    from backend.api import server
    state = server.GameState()
    server._headliner_tick(state, SimpleNamespace(level=10))
    assert state.headliner is None and state.headliner_checked
    state.augment_choices[:] = ["3172"]
    server._headliner_tick(state, SimpleNamespace(level=10))
    assert state.headliner == "Pentakill"
