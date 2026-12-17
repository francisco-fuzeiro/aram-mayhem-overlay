"""Owner 14/12: a full inventory of components still has a Next; late boots swap."""
from types import SimpleNamespace

from backend.api import server


class FakeData:
    def __init__(self, items):
        self.items = items

    def get_item(self, iid):
        return self.items.get(str(iid))

    def canonical_item_id(self, iid):
        return str(iid)


def _item(iid, cls, cost, frm=(), boots=False, ms=0.0, name=None, tags=()):
    return SimpleNamespace(id=iid, item_class=cls, cost=cost, from_ids=tuple(frm), boots=boots,
                           move_speed_flat=ms, move_speed_percent=0.0, name=name or iid,
                           tags=tuple(tags), stats=None)


ITEMS = {
    "c1": _item("c1", "component", 400), "c2": _item("c2", "component", 300),
    "x": _item("x", "component", 500),
    "f1": _item("f1", "final", 3000, frm=("c1", "c2")),
    "f2": _item("f2", "final", 3000, frm=("x",)),
    "fast": _item("fast", "final", 3000, ms=5.0), "slow": _item("slow", "final", 3000),
    "b": _item("b", "boots_tier2", 1100, boots=True),
}
SD = FakeData(ITEMS)


def test_components_that_build_a_planned_item_do_not_block_next():
    bs = {"next_item_id": "f9", "slot_blocked": True, "owned_build_ids": [],
          "purchased_items": ["c1", "c2", "c1", "c2", "c1", "b"]}
    mayhem = {"adapted": [{"id": "f2"}, {"id": "f1"}]}
    out = server._align_next_with_mayhem_build(bs, mayhem, 0, SD)
    assert out["slot_blocked"] is False
    assert out["next_item_id"] == "f1" and out["next_item_gold_needed"] == 2300
    assert out["next_reason"] == "builds from your components"


def test_unrelated_components_keep_the_inventory_blocked():
    bs = {"next_item_id": "f9", "slot_blocked": True, "owned_build_ids": [],
          "purchased_items": ["c1"] * 6}
    out = server._align_next_with_mayhem_build(bs, {"adapted": [{"id": "f2"}]}, 0, SD)
    assert out["slot_blocked"] is True


def test_full_build_with_boots_suggests_a_move_speed_item_for_the_boots_slot():
    owned = ["f1", "f2", "o3", "o4", "o5", "b"]
    for i in ("o3", "o4", "o5"):
        ITEMS[i] = _item(i, "final", 3000)
    swap = server._boots_swap([], owned, {"slow": {}, "fast": {}}, ["slow", "fast"], None, SD,
                              lambda i: i)
    assert swap == {"id": "fast", "name": "fast", "sell": "b", "sell_name": "b",
                    "reason": "move speed and more power"}
    assert server._boots_swap([], owned[:5], {"fast": {}}, ["fast"], None, SD, str) is None
