"""Field 17/12 (Shaco night): stuck Anvil cards and an unread cards-seen window."""
import asyncio
from pathlib import Path
from types import SimpleNamespace

from backend.api import server
from backend.api.server import GameState, _anvil_popup_tick, _unread_window_absence_close
from backend.engine.stat_anvil_offer import title_catalog
from backend.static_data.stat_anvil_catalog import load_catalog

ROOT = Path(__file__).resolve().parent.parent
CATALOG = {s.id: s for s in load_catalog(ROOT, "16.23")}
BY_TITLE = {v: k for k, v in title_catalog(CATALOG.values()).items()}
IDS = [BY_TITLE[t] for t in ("Omnivamp Shard", "Tenacity Shard", "Move Speed Shard")]


def _deps(results, stage="titles_unidentified"):
    async def to_thread(fn, *args):
        return fn(*args)

    sd = SimpleNamespace(stat_anvil_catalog=lambda: dict(CATALOG),
                         get_stat_anvil=lambda i: CATALOG.get(i))
    return SimpleNamespace(
        run_anvil_check=lambda names: results.pop(0) if results else ("no_augments", None),
        static_data=sd, to_thread=to_thread, ocr_available=lambda: True,
        screen_watcher=SimpleNamespace(last_scan_stage=stage, verifying_named=False))


def _state():
    state = GameState()
    state.match_id = "m"
    state.had_game_last_tick = True
    return state


def test_anvil_offer_expires_when_ticks_never_reach_the_ocr():
    state = _state()
    deps = _deps([("detected", IDS)])
    asyncio.run(_anvil_popup_tick(state, deps, 100.0))
    assert state.anvil_offer is not None
    # Augment titles read in an open window: the watcher returns early every
    # tick, which used to leave the Anvil offer on screen for good.
    state.scan_window_open = True
    state.ocr_slot_choices = {"left": "1", "centre": None, "right": None}
    asyncio.run(_anvil_popup_tick(state, deps, 104.0))
    assert state.anvil_offer is not None
    asyncio.run(_anvil_popup_tick(state, deps, 109.0))
    assert state.anvil_offer is None
    assert state.anvil_closed_ids == tuple(IDS)


def test_full_reads_keep_the_anvil_offer():
    state = _state()
    deps = _deps([("detected", IDS)] + [("unchanged", IDS)] * 5)
    for t in (100.0, 103.0, 106.0, 109.0, 112.0, 115.0):
        asyncio.run(_anvil_popup_tick(state, deps, t))
    assert state.anvil_offer is not None


def _open_cards_seen(state):
    state.scan_window_open = True
    state.scan_open_reason = "cards_seen"
    state.scan_window_level = 17
    state.ocr_slot_choices = None


def test_unread_cards_seen_window_closes_after_three_cardless_ticks():
    state = _state()
    _open_cards_seen(state)
    deps = _deps([], stage="cards_absent")
    for _ in range(2):
        asyncio.run(_unread_window_absence_close(state, deps))
    assert state.scan_window_open
    asyncio.run(_unread_window_absence_close(state, deps))
    assert not state.scan_window_open


def test_cards_back_reset_the_count_and_read_windows_stay():
    state = _state()
    _open_cards_seen(state)
    absent, present = _deps([], stage="cards_absent"), _deps([], stage="titles_unidentified")
    for deps in (absent, absent, present, absent, absent):
        asyncio.run(_unread_window_absence_close(state, deps))
    assert state.scan_window_open
    state.ocr_slot_choices = {"left": "1", "centre": "2", "right": "3"}
    for _ in range(4):
        asyncio.run(_unread_window_absence_close(state, absent))
    assert state.scan_window_open  # a read offer is closed by the presence/absence path


def test_level_due_window_is_not_closed_by_this_rule():
    state = _state()
    _open_cards_seen(state)
    state.scan_open_reason = "level_due"
    deps = _deps([], stage="cards_absent")
    for _ in range(5):
        asyncio.run(_unread_window_absence_close(state, deps))
    assert state.scan_window_open
