from types import SimpleNamespace

from backend.engine.shop_extras import best_extra
from backend.feature_registry import FEATURES


def test_nothing_before_level_9_or_without_gold():
    assert best_extra("jinx", 8, 5000) is None
    assert best_extra("jinx", 12, 100) is None
    assert best_extra("notachampion", 12, 5000) is None


def test_names_an_affordable_buy_and_skips_running_elixirs():
    first = best_extra("jinx", 15, 5000)
    assert first and first["cost"] <= 5000
    if first["kind"] != "stat_bonus":
        second = best_extra("jinx", 15, 5000, running={first["kind"]})
        assert second is None or second["kind"] != first["kind"]
    # 600 gold cannot buy the Stat Bonus
    cheap = best_extra("jinx", 15, 600)
    assert cheap is None or cheap["cost"] == 500


def test_only_after_a_complete_build():
    from backend.api import server
    assert "build.shop_extra" in FEATURES
    snap = SimpleNamespace(game_time=900.0, level=15, current_gold=5000)
    bs = SimpleNamespace(champion_id="jinx", full_build=list("123456"),
                         purchased_items=list("12345"), owned_build_ids=[])
    assert server._shop_extra_payload(bs, snap) is None
    bs.purchased_items = list("123456")
    assert server._shop_extra_payload(bs, snap) is not None
