"""Redesign 03/12: HUD layer wiring that does not need a real Qt display."""
from pathlib import Path

from backend.overlay import hud_window

ROOT = Path(__file__).resolve().parents[1]


def test_hud_page_lives_next_to_the_overlay_page():
    assert hud_window.hud_url("http://localhost:8765/overlay?mode=overlay") == "http://localhost:8765/hud"
    assert hud_window.hud_url("http://127.0.0.1:9000/overlay") == "http://127.0.0.1:9000/hud"


def test_only_the_credited_site_can_leave_the_overlay():
    assert hud_window.external_link("https://arammeta.com/en/champions/sett/?ref=mayhem-overlay")
    for url in ("http://arammeta.com/", "https://evil.example/", "javascript:alert(1)",
                "https://arammeta.com.evil.example/", "file:///C:/x"):
        assert not hud_window.external_link(url)


def test_hud_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("ARAM_ORACLE_HUD", "0")
    assert hud_window.hud_enabled() is False
    assert hud_window.create_hud("http://localhost:8765/overlay?mode=overlay") is None
    monkeypatch.delenv("ARAM_ORACLE_HUD")
    assert hud_window.hud_enabled() is True


def test_hud_is_click_through_and_capture_excluded_by_construction():
    source = (ROOT / "backend/overlay/hud_window.py").read_text(encoding="utf-8")
    assert "WindowTransparentForInput" in source
    assert "WDA_EXCLUDEFROMCAPTURE" in source
    # The HUD never reads the screen or sends input to League.
    for forbidden in ("GetAsyncKeyState", "SendInput", "mouse_event", "capture_league_client"):
        assert forbidden not in source


def test_overlay_window_drives_hud_visibility_and_interaction():
    source = (ROOT / "backend/overlay/window.py").read_text(encoding="utf-8")
    assert "create_hud(url)" in source
    assert "def hideEvent(self, event):" in source
    assert "self._hud.set_interactive(not self._is_click_through)" in source


def test_panel_hands_offer_and_build_to_a_live_hud_only():
    css = (ROOT / "frontend/style.css").read_text(encoding="utf-8")
    app = (ROOT / "frontend/app.js").read_text(encoding="utf-8")
    assert "body.hud-active:not(.interactive-mode) #section-augments" in css
    assert 'document.body.classList.remove("hud-active")' in app  # heartbeat lost
