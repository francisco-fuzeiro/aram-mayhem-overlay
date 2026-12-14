"""Field 13/12: only the first three-card offer showed on the HUD.

Synthetic flow: offer at level 3 read and picked by the cursor probe, then
the level-7 offer read. The page shows an offer only when the newest ledger
entry is visible, OCR-sourced and fenced to the epoch the update carries.
"""

from unittest.mock import Mock

import pytest

from backend.api import server
from backend.api.server import poll_tick
from tests.test_poll_tick_m1 import make_harness, make_snapshot


def rows(prefix):
    return [{"slot": s, "id": f"{prefix}-{s}", "name": f"Synthetic {prefix} {s}",
             "confidence": 98} for s in ("left", "centre", "right")]


@pytest.mark.asyncio
async def test_second_offer_after_cursor_pick_is_visible_on_its_epoch():
    first, second = rows("one"), rows("two")
    state, deps, events = make_harness(
        [{"tick": i} for i in range(1, 6)],
        [make_snapshot(level=3), make_snapshot(level=3), make_snapshot(level=7),
         make_snapshot(level=7), make_snapshot(level=7)],
        ocr=True,
    )
    deps.run_watcher_check = Mock(side_effect=[
        ("detected", [r["id"] for r in first], first),
        ("no_augments", [], None),
        ("no_augments", [], None),
        ("detected", [r["id"] for r in second], second),
        ("detected", [r["id"] for r in second], second),
    ])
    await poll_tick(state, deps, 100.0)
    assert state.offer_ledger.offers[0].state == "visible"
    server._augment_cards_gone(state, "left")
    assert state.offer_ledger.offers[0].state == "confirmed"
    for t in (110.0, 200.0, 202.0, 204.0):
        await poll_tick(state, deps, t)
    offer = state.offer_ledger.offers[-1]
    assert offer.level == 7
    assert offer.state == "visible"
    assert offer.slots["left"].augment_id == "two-left"
    assert offer.epoch == state.offer_epoch
    assert state.ocr_phase == "detected" and state.ocr_stale is False


@pytest.mark.asyncio
async def test_off_schedule_cards_after_closed_offers_get_their_own_offer(monkeypatch):
    """Field 13/12 20:52: cards seen at level 10 with offers 1 and 2 picked.
    The ledger had no open offer, so the read titles were dropped."""
    from backend import feature_diagnostics
    recorded = []
    monkeypatch.setattr(feature_diagnostics, "record",
                        lambda *a, **k: recorded.append(a) or True)
    first, second, third = rows("one"), rows("two"), rows("three")
    state, deps, _events = make_harness(
        [{"tick": i} for i in range(1, 8)],
        [make_snapshot(level=3), make_snapshot(level=7), make_snapshot(level=7),
         make_snapshot(level=10), make_snapshot(level=10), make_snapshot(level=11),
         make_snapshot(level=11)],
        ocr=True,
    )
    deps.run_watcher_check = Mock(side_effect=[
        ("detected", [r["id"] for r in first], first),
        ("no_augments", [], None),
        ("detected", [r["id"] for r in second], second),
        ("detected", [r["id"] for r in third], third),
        ("unchanged", [], None),
        ("unchanged", [], None),
        ("unchanged", [], None),
    ])
    await poll_tick(state, deps, 100.0)
    server._augment_cards_gone(state, "left")
    await poll_tick(state, deps, 200.0)
    await poll_tick(state, deps, 202.0)
    server._augment_cards_gone(state, "centre")
    assert [o.state for o in state.offer_ledger.offers] == ["confirmed", "confirmed"]
    # Cards on screen at level 10: the probe opens the window ("cards_seen").
    async with state.lock:
        server._open_augment_scan(state, deps, make_snapshot(level=10), 300.0, 10,
                                  len(state.offer_ledger.offers), 2, 2, "cards_seen")
    await poll_tick(state, deps, 301.0)
    offer = state.offer_ledger.offers[-1]
    assert len(state.offer_ledger.offers) == 3
    assert offer.state == "visible"
    assert offer.slots["left"].augment_id == "three-left"
    assert offer.epoch == state.offer_epoch
    assert ("augment.extra_offer", "ok", "cards_seen") in recorded
    # Reaching level 11 does not stack a second offer over the same cards.
    await poll_tick(state, deps, 303.0)
    await poll_tick(state, deps, 305.0)
    assert len(state.offer_ledger.offers) == 3
    assert state.offer_ledger.offers[-1].slots["left"].augment_id == "three-left"


def test_extra_offer_over_the_same_cards_is_dropped():
    """Field 14/12 23:25: cursor pick at 23:25:15, the same cards read again
    at 23:25:20. They are the closed offer, not an off-schedule one."""
    from backend.workflow.offer_ledger import LedgerError, OfferLedger
    ledger = OfferLedger((3, 7, 11, 15))
    first = ledger.on_level(3)
    ledger.on_verified_titles({"left": "a", "centre": "b", "right": "c"}, first.epoch)
    ledger.confirm_inferred("left")
    extra = ledger.open_extra(3)
    with pytest.raises(LedgerError):
        ledger.on_verified_titles({"left": "a", "centre": "b", "right": None}, extra.epoch)
    assert len(ledger.offers) == 1
    # New cards still get their own offer, and the schedule is untouched.
    extra = ledger.open_extra(5)
    ledger.on_verified_titles({"left": "x", "centre": "y", "right": "z"}, extra.epoch)
    assert ledger.offers[-1].state == "visible" and ledger.offers[-1].extra


def test_offer_shown_ack_is_accepted_with_its_closed_reasons(monkeypatch):
    from backend import feature_diagnostics
    seen = []
    monkeypatch.setattr(feature_diagnostics.events, "transition",
                        lambda name, **f: seen.append(f) or True)
    for reason in ("ocr_mismatch", "not_visible", "epoch_mismatch", "stale", "not_detected"):
        assert server._handle_feature_ack({"type": "feature_ack", "feature": "tierdb.offer_shown",
                                           "status": "skipped", "reason": reason})
    assert server._handle_feature_ack({"type": "feature_ack", "feature": "tierdb.offer_shown",
                                       "status": "ok", "reason": "rendered", "count": 3})
    assert not server._handle_feature_ack({"type": "feature_ack", "feature": "tierdb.offer_shown",
                                           "status": "skipped", "reason": "free text"})
    assert len(seen) == 6
