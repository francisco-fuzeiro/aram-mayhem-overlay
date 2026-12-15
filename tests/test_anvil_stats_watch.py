import json
from pathlib import Path

from backend.collectors.anvil_stats_watch import (
    AnvilStatsWatch, Seen, elixir_kind, name_jump, shards_from_catalog,
)

CAT = json.loads((Path(__file__).resolve().parents[1] / "data/anvils/stat_anvils_16.23.json").read_text())
SHARDS = shards_from_catalog((e["id"], e["stats"]) for e in CAT["entries"])
TIER = {e["id"]: (e["tier"], e["kind"]) for e in CAT["entries"]}


def st(**kw):
    m = {"abilityPower": 100.0, "attackDamage": 80.0, "maxHealth": 2000.0,
         "armor": 60.0, "magicResist": 50.0, "moveSpeed": 400.0}
    m.update(kw)
    return m


def named(**d):
    s = name_jump(SHARDS, d, st())
    return TIER[s.id] if s else None


def test_catalogue_loads_all_shards():
    assert len(SHARDS) == 34


def test_names_each_kind_of_jump():
    assert named(maxHealth=375.0) == ("gold", "hp")
    assert named(abilityPower=25.0, attackDamage=25.0) == ("gold", "ad+ap")
    assert named(abilityPower=67.5) == ("gold", "ap")  # Deathcap amplifies
    assert named(armor=10.0, magicResist=10.0) == ("silver", "armor+mr")
    assert named(moveSpeed=60.0) == ("prismatic", "ms+size")
    assert named(maxHealth=300.0) == ("prismatic", "hp_pct+size")
    assert named(abilityPower=3.0) is None
    assert named(attackSpeed=0.073) == ("silver", "as")
    assert named(attackSpeed=0.4245) is None  # Irelia's passive stacks


def test_shop_anvil_then_pick():
    w = AnvilStatsWatch(SHARDS)
    items = ["3089", "3157"]
    assert w.tick(2000, items, 16, st(), True) == []
    assert w.tick(1256, items, 16, st(), True) == [Seen("bought", 1)]
    assert w.tick(1260, items, 16, st(abilityPower=150.0), True) == []
    out = w.tick(1264, items, 16, st(abilityPower=150.0), True)
    assert [(o.kind, TIER[o.value]) for o in out] == [("took", ("gold", "ap"))]
    assert w.tick(1268, items, 16, st(abilityPower=150.0), True) == []


def test_empty_read_is_never_the_baseline():
    w = AnvilStatsWatch(SHARDS)
    zero = {k: 0.0 for k in st()}
    for g, s in ((500, zero), (502, st()), (504, st()), (506, zero), (508, st())):
        assert w.tick(g, ["3089"], 12, s, True) == []


def test_ignores_buffs_items_closed_screens_and_elixirs():
    w = AnvilStatsWatch(SHARDS)
    w.tick(500, ["3089"], 10, st(), True)
    assert w.tick(504, ["3089"], 10, st(abilityPower=150.0), True) == []
    assert w.tick(508, ["3089"], 10, st(), True) == []
    two = ["1052", "3089"]
    assert w.tick(100, two, 10, st(abilityPower=120.0), True) == []
    assert w.tick(104, two, 10, st(abilityPower=120.0), True) == []
    w.tick(108, two, 10, st(abilityPower=170.0), False)
    assert w.tick(112, two, 10, st(abilityPower=170.0), False) == []
    w = AnvilStatsWatch(SHARDS)
    w.tick(1000, ["3089"], 12, st(), True)
    assert w.tick(503, ["3089"], 12, st(), True) == []
    w.tick(506, ["3089"], 12, st(abilityPower=150.0), True)
    out = w.tick(509, ["3089"], 12, st(abilityPower=150.0), True)
    assert [(o.kind, o.value) for o in out] == [("elixir", "sorcery")]
    assert elixir_kind({"maxHealth": 300.0}) == "iron"
    w = AnvilStatsWatch(SHARDS)
    w.tick(3000, ["3089"], 18, st(), True)
    assert w.tick(1504, ["3089"], 18, st(), True) == [Seen("bought", 2)]


def test_server_confirms_and_corrects_the_cursor_pick():
    from types import SimpleNamespace
    from backend.api import server
    from backend.feature_registry import FEATURES, FEATURE_OUTCOMES
    assert "anvil.shard_from_stats" in FEATURES and "anvil.shard_from_stats" in FEATURE_OUTCOMES

    class Cat:
        def __init__(self, i, stats):
            self.id, self._s = i, stats

        def stat_map(self):
            return dict(self._s)

    cat = {e["id"]: Cat(e["id"], e["stats"]) for e in CAT["entries"]}
    deps = SimpleNamespace(static_data=SimpleNamespace(stat_anvil_catalog=lambda: cat))
    state = server.GameState()
    state.match_id = "m1"
    state.anvil_picked_ids = ["ARAM_StatAnvil_AD"]  # cursor guessed wrong
    state.anvil_followup_until = 100.0

    def snap(gold, ap):
        return SimpleNamespace(champion_stats=st(abilityPower=ap), current_gold=gold,
                               purchased_items=["3089"], level=12, is_dead=True)

    for t, (g, ap) in enumerate(((1000, 100.0), (1002, 150.0), (1004, 150.0))):
        server._anvil_stats_tick(state, snap(g, ap), deps, 90.0 + t)
    gold_ap = next(e["id"] for e in CAT["entries"] if e["tier"] == "gold" and e["kind"] == "ap")
    assert state.anvil_picked_ids == [gold_ap]
    assert state.anvil_stats_picks == [gold_ap]
