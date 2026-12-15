from types import SimpleNamespace

from backend.collectors import anvil_popup


class FakeWatcher:
    def __init__(self, stage):
        self.last_scan_stage = stage
        self.current_slots = SimpleNamespace(slots={"left": ("a",), "centre": ("b",), "right": ("c",)})
        self._skip_ocr_without_cards = True

    def check(self, names):
        return "unchanged", None


def test_no_cards_on_screen_never_returns_the_last_popup_ids(monkeypatch):
    monkeypatch.setattr(anvil_popup, "_watcher", FakeWatcher("cards_absent"))
    assert anvil_popup.run_anvil_check({}) == ("no_augments", None)


def test_unchanged_cards_on_screen_keep_their_ids(monkeypatch):
    monkeypatch.setattr(anvil_popup, "_watcher", FakeWatcher("titles_unchanged"))
    assert anvil_popup.run_anvil_check({}) == ("unchanged", ["a", "b", "c"])
