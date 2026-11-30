"""AramHex data-v22 (30/11): hero_augment_items.json has no eligible_total/wins.

The live update failed with bad_dataset ("invalid 'eligible_total': None") and
the tier list stayed on the 25/11 export.
"""
import hashlib
import json

from backend.tierdb.aramhex import ingest_aramhex
from backend.tierdb.store import TierStore
from tests.test_tierdb_aramhex import _write_dataset
from tests.test_tierdb_items_import import ALIASES, _add_item_files


def _as_v22(directory):
    payload = {"1": {"3081": {
        "items": [{"control": {"games": 139644, "wins": 69244}, "games": 2314,
                   "item": "4645", "low_sample": False, "style": "ap",
                   "style_holders": 13390, "wins": 1191}],
        "recommendation_style": "destiny_style_v1", "show_delta": False,
        "source": "stats", "total": 13390}}}
    data = json.dumps(payload).encode()
    (directory / "hero_augment_items.json").write_bytes(data)
    meta_path = directory / "meta.json"
    meta = json.loads(meta_path.read_text())
    meta["files"]["hero_augment_items.json"] = hashlib.sha256(data).hexdigest()
    meta_path.write_text(json.dumps(meta))
    return directory


def test_v22_augment_items_import_without_eligible_totals(tmp_path):
    ds = _as_v22(_add_item_files(_write_dataset(tmp_path / "ds")))
    store = TierStore(tmp_path / "t.sqlite")
    try:
        ingest_aramhex(store, ds, ALIASES)
        (fate,) = store.item_observations("16.23", scope="champ_aug_item", champion_id="annie")
        assert (fate.augment_id, fate.item_id, fate.wins, fate.n) == ("3081", "4645", 1191, 2314)
        assert store.item_observations("16.23", scope="champ_aug_item_base") == []
        assert store.item_observations("16.23", scope="champ_item", champion_id="annie")
    finally:
        store.close()
