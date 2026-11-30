"""Field 30/11: the shop opened over a verified three-card offer (3rd pick).

Stable unreadable frames of the shop downgraded all three verified titles to
unknown, the presence guard disarmed and the pick had to be chosen by hand;
the same shop frame also matched the four-card gap pattern and reset the
verified titles. Synthetic pixels only; nothing opens League.
"""
from __future__ import annotations

from PIL import Image

from backend.collectors import screen_ocr
from backend.collectors.league_window import LeagueWindow
from backend.collectors.offer_visibility import CARD_BG_RGB
from backend.collectors.slot_temporal import SlotTemporalTracker
from backend.collectors.slot_title_ocr import SLOTS
from backend.collectors.window_capture import CaptureProof

# Visible card: teal card background with a title marker pixel at (0, 0).
TITLES = {1: ("a", "A", 99), 2: ("b", "B", 99), 3: ("c", "C", 99),
          4: ("d", "D", 99)}


def card(code):
    img = Image.new("RGB", (40, 10), CARD_BG_RGB)
    img.putpixel((0, 0), (code, code, code))
    return img


def shop(code=200):
    return Image.new("RGB", (40, 10), (code, code, code))  # no card background


def read(_slot, crop, _names):
    return TITLES.get(crop.getpixel((0, 0))[0])


def hash_image(crop):
    return str(crop.getpixel((0, 0)))


def distance(a, b):
    return 0 if a == b else 256


def observe(tracker, crops):
    return tracker.observe(crops, {}, read, hash_image, distance,
                           card_hidden=screen_ocr._card_hidden)


def ids(matches):
    return [m[0] if m else None for m in matches.slots.values()]


def verified_tracker():
    tracker = SlotTemporalTracker()
    cards = dict(zip(SLOTS, (card(1), card(2), card(3))))
    assert observe(tracker, cards) is None
    assert ids(observe(tracker, cards)) == ["a", "b", "c"]
    return tracker, cards


def test_shop_over_cards_never_erases_verified_titles():
    tracker, cards = verified_tracker()
    covered = dict(zip(SLOTS, (shop(), shop(), shop())))
    for _ in range(10):  # field: ~2.5 min of stable shop frames
        assert observe(tracker, covered) is None
        assert ids(tracker.snapshot()) == ["a", "b", "c"]
    assert tracker.has_pending  # advice withheld while covered
    # Shop closes, same cards: two reads restore them, nothing lost.
    observe(tracker, cards)
    assert not tracker.has_pending
    assert ids(tracker.snapshot()) == ["a", "b", "c"]


def test_partly_covered_offer_keeps_hidden_title_and_reads_visible_reroll():
    tracker, _cards = verified_tracker()
    crops = dict(zip(SLOTS, (card(4), shop(), card(3))))
    observe(tracker, crops)
    assert ids(observe(tracker, crops)) == ["d", "b", "c"]


def test_visible_unreadable_card_still_downgrades_fail_closed():
    tracker, _cards = verified_tracker()
    crops = dict(zip(SLOTS, (card(9), card(2), card(3))))  # reroll, no read
    observe(tracker, crops)
    assert ids(observe(tracker, crops)) == [None, "b", "c"]


GAME = LeagueWindow(77, 0, 0, 2544, 1353, False)


def _capture(timestamp):
    proof = CaptureProof("wgc", GAME.hwnd, GAME.rect, timestamp, "other")
    w, h = 2544, 1353
    a, b, c, d = screen_ocr.get_augment_region(w, h)
    img = Image.new("RGB", (int(w * (c - a)), int(h * (d - b))), (0, 0, 0))
    return screen_ocr.RegionCapture(img, proof, "ok")


def test_four_card_pattern_over_verified_three_titles_is_ignored(monkeypatch):
    stamps = iter(float(t) for t in range(10, 100))
    monkeypatch.setattr(screen_ocr, "is_available", lambda: True)
    monkeypatch.setattr(screen_ocr, "find_league_window", lambda: GAME)
    monkeypatch.setattr(screen_ocr, "capture_augment_region",
                        lambda *_a, **_k: _capture(next(stamps)))
    state = {"crops": dict(zip(SLOTS, (card(1), card(2), card(3)))),
             "four": False}
    monkeypatch.setattr(screen_ocr, "crop_title_slots",
                        lambda *_a: dict(state["crops"]))
    monkeypatch.setattr(screen_ocr.ScreenWatcher, "_four_cards",
                        staticmethod(lambda *_a: state["four"]))
    monkeypatch.setattr(screen_ocr, "recognize_title_slot", read, raising=False)
    import backend.collectors.slot_title_ocr as sto
    monkeypatch.setattr(sto, "recognize_title_slot", read)
    monkeypatch.setattr(screen_ocr, "_perceptual_hash", hash_image)
    monkeypatch.setattr(screen_ocr, "_hamming_distance", distance)
    watcher = screen_ocr.ScreenWatcher(sleep_fn=lambda _s: None)
    action, slots = watcher.check({})
    assert action == "detected" and ids(slots) == ["a", "b", "c"]
    # Shop opens: its frame matches the four-card gaps and covers the titles.
    state["four"] = True
    state["crops"] = dict(zip(SLOTS, (shop(), shop(), shop())))
    for _ in range(5):
        action, _ = watcher.check({})
        assert action != "detected"
        assert not watcher.last_scan_stage.startswith("four_")
        assert ids(watcher.current_slots) == ["a", "b", "c"]
    # Shop closes: the same three cards are current again.
    state["four"] = False
    state["crops"] = dict(zip(SLOTS, (card(1), card(2), card(3))))
    # One tick re-verifies the old identity (by design), the next shows it.
    watcher.check({})
    action, slots = watcher.check({})
    assert action == "detected" and ids(slots) == ["a", "b", "c"]


def test_partly_covered_row_never_downgrades_a_visible_unreadable_card():
    # Shop over the right card; the left card shows background but its title
    # is half-hidden too. Frame-level cue: no downgrade anywhere in the row.
    tracker, _cards = verified_tracker()
    crops = dict(zip(SLOTS, (card(9), card(2), shop())))
    for _ in range(4):
        tracker.observe(crops, {}, read, hash_image, distance,
                        card_hidden=screen_ocr._hidden_cue_for(crops))
    assert ids(tracker.snapshot()) == ["a", "b", "c"]
    full = dict(zip(SLOTS, (card(9), card(2), card(3))))
    assert screen_ocr._hidden_cue_for(full) is screen_ocr._card_hidden
