"""Owner 15/12 (site matrix R2-R4): arammayhem.com CC BY dataset."""
import json

from backend.engine.augment_combos import ComboTable
from backend.tierdb import arammayhem


def test_seed_is_attributed_and_uses_catalogue_names():
    seed = json.loads(arammayhem.SEED_FILE.read_text(encoding="utf-8"))
    assert seed["license"] == "CC BY 4.0" and "arammayhem.com" in seed["attribution"]
    names = set(arammayhem._catalog_names().values())
    assert seed["combos"] and all(c["augment"] in names for c in seed["combos"])
    assert {c["tag"] for c in seed["combos"]} <= set(arammayhem.TAGS)


def test_trap_lowers_and_positive_needs_few_data():
    table = ComboTable([{"champion": "Azir", "augment": "Minionmancer", "tag": "trap"},
                        {"champion": "Maokai", "augment": "Circle of Death", "tag": "god"}])
    assert table.evaluate("Minionmancer", "azir", "champion")[0] == -1
    assert table.evaluate("Circle of Death", "maokai", "borrowed")[0] == 1
    assert table.evaluate("Circle of Death", "maokai", "champion") == (0, None)
    assert table.evaluate("Circle of Death", "zac", "borrowed") == (0, None)


def test_dataset_rows_keep_single_tagged_current_augments():
    doc = {"rows": [
        {"championId": "Brand", "augmentIds": ["infernal_conduit"], "types": ["god"]},
        {"championId": "Garen", "augmentIds": ["slow_and_steady"], "types": ["god"]},  # Arena
        {"championId": "Lux", "augmentIds": ["eureka", "recursion"], "types": ["strong"]},
        {"championId": "Ezreal", "augmentIds": ["ethereal_weapon"], "types": []},
        {"championId": "Twitch", "augmentIds": ["ethereal_weapon"], "types": ["fun", "trap"]}]}
    out = arammayhem.combos_from_dataset(doc, arammayhem._catalog_names())
    assert out == [{"champion": "Brand", "augment": "Infernal Conduit", "tag": "god"},
                   {"champion": "Twitch", "augment": "Ethereal Weapon", "tag": "trap"}]


def test_refresh_stores_one_snapshot_per_patch(tmp_path):
    calls = []
    payload = {"index.json": {"latestPatch": "26.24", "license": {"name": "CC BY 4.0"}}}

    def fetch(url):
        calls.append(url)
        name = url.rsplit("/", 1)[-1]
        return json.dumps(payload.get(name, {"rows": []})).encode()
    assert arammayhem.refresh(root=tmp_path, fetch=fetch, now=1000.0) == "26.24"
    assert {p.name for p in (tmp_path / "26.24").iterdir()} == {
        "champions.json", "augments.json", "combos.json", "items.json"}
    n = len(calls)
    assert arammayhem.refresh(root=tmp_path, fetch=fetch, now=2000.0) == "26.24"
    assert len(calls) == n          # checked less than a day ago


def test_refresh_refuses_a_changed_licence(tmp_path):
    def fetch(url):
        return json.dumps({"latestPatch": "26.24", "license": {"name": "All rights reserved"}}).encode()
    try:
        arammayhem.refresh(root=tmp_path, fetch=fetch, now=1.0)
    except ValueError as exc:
        assert "licence" in str(exc)
    else:
        raise AssertionError("must refuse")
