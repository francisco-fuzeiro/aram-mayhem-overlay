"""Owner 17/12: Weapon of Destiny puts the best first legendary in slot 1."""
import json

from backend.tierdb import destiny_item
from backend.tierdb.destiny_item import destiny_candidates, destiny_first

LEGENDARY = {"rabadon", "ludens", "shadowflame", "eh", "hubris", "ie"}


def _snapshot(tmp_path, champs):
    (tmp_path / "16.24").mkdir()
    (tmp_path / "state.json").write_text(json.dumps({"patch": "16.24"}))
    (tmp_path / "16.24" / "tier-list.json").write_text(json.dumps({"champs": champs}))
    destiny_item._cache.clear()
    return tmp_path


def _run(tmp_path, plan, owned=(), chosen=("3081",), champ="Rengar", fate=None):
    root = _snapshot(tmp_path, {
        "107": {"alias": "Rengar", "destinyItem": {
            "id": "eh", "lift": 0.062, "alt": {"id": "hubris", "lift": -0.01}}},
        "99": {"alias": "Lux", "destinyItem": {"id": "rabadon", "lift": 0.064}},
    })
    return destiny_first(plan, set(owned), list(chosen), champ,
                         is_legendary=lambda i: i in LEGENDARY,
                         conflicts=lambda a, b: False, fate=fate, root=root)


def test_best_first_item_becomes_next(tmp_path):
    plan, pull = _run(tmp_path, ["hubris", "ie", "x", "y"])
    assert plan == ["eh", "hubris", "ie", "x"]
    assert pull["rule"] == "WOD" and pull["item"] == "eh" and pull["source"] == "arammeta"


def test_item_already_in_plan_moves_up(tmp_path):
    plan, _ = _run(tmp_path, ["ludens", "shadowflame", "rabadon"], champ="Lux")
    assert plan == ["rabadon", "ludens", "shadowflame"]


def test_negative_alt_is_ignored(tmp_path):
    root = _snapshot(tmp_path, {"107": {"alias": "Rengar", "destinyItem": {
        "id": "eh", "lift": 0.06, "alt": {"id": "hubris", "lift": -0.01}}}})
    assert destiny_candidates("rengar", root=root) == (["eh"], "arammeta")


def test_nothing_changes_once_a_legendary_is_owned(tmp_path):
    plan, pull = _run(tmp_path, ["hubris", "ie"], owned={"hubris"})
    assert plan == ["hubris", "ie"] and pull is None


def test_components_do_not_lock_the_weapon(tmp_path):
    plan, pull = _run(tmp_path, ["hubris", "ie"], owned={"long_sword"})
    assert plan[0] == "eh" and pull is not None


def test_without_the_augment_nothing_changes(tmp_path):
    plan, pull = _run(tmp_path, ["hubris", "ie"], chosen=("1234",))
    assert plan == ["hubris", "ie"] and pull is None


def test_aramhex_fallback_when_arammeta_lacks_the_champion(tmp_path):
    plan, pull = _run(tmp_path, ["ie", "x"], champ="Zed", fate={"3081": ["hubris", "ie"]})
    assert plan == ["hubris", "ie"] and pull["source"] == "aramhex"


def test_missing_snapshot_and_fate_change_nothing(tmp_path):
    destiny_item._cache.clear()
    plan, pull = destiny_first(["a", "b"], set(), ["3081"], "Zed",
                               is_legendary=lambda i: False, conflicts=lambda a, b: False,
                               root=tmp_path / "none")
    assert plan == ["a", "b"] and pull is None
