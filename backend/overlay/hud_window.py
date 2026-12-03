"""Redesign 03/12: the HUD layer, a transparent window the size of the client.

It shows the tier tag inside each augment card, the Buy next capsule at the
top centre and the build drawer docked to the (draggable) shop. The page only
mirrors what the overlay panel already verified (BroadcastChannel); this
window never reads the screen and never sends input to League.

It is always click-through and excluded from screen capture, so the OCR that
reads the cards never sees our own tags. Alt+O (the panel's interaction
toggle) also makes it clickable, only so the "Data: AramMeta" credit link can
be followed; links open in the system browser, never inside the overlay.
"""
from __future__ import annotations

import ctypes
import logging
import os
import sys
from ctypes import wintypes
from urllib.parse import urlsplit, urlunsplit

logger = logging.getLogger("aram-oracle.hud")

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
WDA_EXCLUDEFROMCAPTURE = 0x11
FOLLOW_INTERVAL_MS = 500

# Only these sites may be opened from the overlay (owner permission 25/11).
EXTERNAL_HOSTS = frozenset({"arammeta.com", "www.arammeta.com"})


def hud_enabled() -> bool:
    """On by default; ARAM_ORACLE_HUD=0 brings back the panel-only overlay."""
    return os.environ.get("ARAM_ORACLE_HUD", "1") != "0"


def hud_url(overlay_url: str) -> str:
    """The HUD page on the same local server as the overlay page."""
    parts = urlsplit(overlay_url)
    return urlunsplit((parts.scheme or "http", parts.netloc or "localhost:8765", "/hud", "", ""))


def external_link(url: str) -> bool:
    """True for an https link the overlay may hand to the system browser."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and (parts.hostname or "") in EXTERNAL_HOSTS


try:
    from PyQt6.QtCore import Qt, QTimer, QUrl
    from PyQt6.QtGui import QDesktopServices
    from PyQt6.QtWidgets import QApplication, QMainWindow
    from PyQt6.QtWebEngineCore import QWebEnginePage
    from PyQt6.QtWebEngineWidgets import QWebEngineView

    PYQT_AVAILABLE = True
except ImportError:
    PYQT_AVAILABLE = False


if PYQT_AVAILABLE:

    class HudPage(QWebEnginePage):
        """Local page only; the credit link goes to the system browser."""

        def javaScriptConsoleMessage(self, level, message, line, source):
            if level.value >= QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel.value:
                logger.error("HUD JS [%s:%d]: %s", source, line, message)

        def acceptNavigationRequest(self, url, nav_type, is_main_frame):
            if nav_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
                if external_link(url.toString()):
                    QDesktopServices.openUrl(url)
                return False
            return nav_type in (QWebEnginePage.NavigationType.NavigationTypeTyped,
                                QWebEnginePage.NavigationType.NavigationTypeOther,
                                QWebEnginePage.NavigationType.NavigationTypeReload)

    class HudWindow(QMainWindow):
        """Transparent, click-through, capture-excluded layer over the client."""

        def __init__(self, url: str):
            super().__init__()
            self.setWindowTitle("ARAM Oracle HUD")
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
            self._interactive = False
            self._wanted_visible = True
            self._apply_flags()
            self._view = QWebEngineView(self)
            self._view.setPage(HudPage(self._view))
            self._view.page().setBackgroundColor(Qt.GlobalColor.transparent)
            self._view.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self._view.setStyleSheet("background: transparent;")
            self.setCentralWidget(self._view)
            self._view.setUrl(QUrl(url))
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._follow_client)
            self._timer.start(FOLLOW_INTERVAL_MS)

        def _apply_flags(self):
            flags = (Qt.WindowType.FramelessWindowHint
                     | Qt.WindowType.WindowStaysOnTopHint
                     | Qt.WindowType.Tool
                     | Qt.WindowType.WindowDoesNotAcceptFocus)
            if not self._interactive:
                flags |= Qt.WindowType.WindowTransparentForInput
            self.setWindowFlags(flags)

        def set_wanted_visible(self, visible: bool):
            """Follow the panel's Alt+H; the client check still applies."""
            self._wanted_visible = bool(visible)
            if not self._wanted_visible:
                self.hide()
            else:
                self._follow_client()

        def set_interactive(self, interactive: bool):
            """Mirror Alt+O so the credit link can be clicked, then back."""
            interactive = bool(interactive)
            if interactive == self._interactive:
                return
            self._interactive = interactive
            was_visible = self.isVisible()
            self._apply_flags()  # may recreate the native window
            if was_visible:
                self.show()
                self._apply_native_styles()
            self._view.page().runJavaScript(
                "document.body.classList.toggle('interactive-mode', %s);"
                "window.dispatchEvent(new Event('aram-interaction-changed'))"
                % ("true" if interactive else "false"))

        def _client_rect(self):
            """League's client in Qt logical coordinates, or None."""
            from backend.collectors.league_window import find_league_window
            from backend.overlay.hud_zones import physical_to_logical_rect

            game = find_league_window()
            if game is None:
                return None
            physical = (game.left, game.top, game.right - game.left, game.bottom - game.top)
            if physical[2] <= 0 or physical[3] <= 0:
                return None
            cx, cy = game.left + physical[2] / 2, game.top + physical[3] / 2

            def distance(screen):
                g = screen.geometry()
                ratio = screen.devicePixelRatio() or 1.0
                left, top = g.x(), g.y()
                right, bottom = left + g.width() * ratio, top + g.height() * ratio
                dx = max(left - cx, 0, cx - right)
                dy = max(top - cy, 0, cy - bottom)
                return dx * dx + dy * dy

            screens = QApplication.screens()
            if not screens:
                return None
            screen = min(screens, key=distance)
            dpr = screen.devicePixelRatio()
            return physical_to_logical_rect(physical, dpr if dpr > 0 else 1.0)

        def _follow_client(self):
            if not self._wanted_visible:
                return
            try:
                rect = self._client_rect()
            except (OSError, ValueError, RuntimeError) as exc:
                logger.debug("HUD client lookup failed: %s", exc)
                rect = None
            if rect is None:
                # No verified client: never leave a screen-sized surface up.
                if self.isVisible():
                    self.hide()
                return
            x, y, w, h = rect
            if (self.x(), self.y(), self.width(), self.height()) != (x, y, w, h):
                self.setGeometry(x, y, w, h)
            if not self.isVisible():
                self.show()
                self._apply_native_styles()

        def _apply_native_styles(self):
            """Click-through (unless Alt+O), no activation, excluded from capture."""
            if sys.platform != "win32":
                return
            try:
                hwnd = int(self.winId())
                user32 = ctypes.windll.user32
                style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE) | WS_EX_LAYERED | WS_EX_NOACTIVATE
                style = style & ~WS_EX_TRANSPARENT if self._interactive else style | WS_EX_TRANSPARENT
                user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
                set_affinity = user32.SetWindowDisplayAffinity
                set_affinity.argtypes = (wintypes.HWND, wintypes.DWORD)
                set_affinity.restype = wintypes.BOOL
                if not set_affinity(hwnd, WDA_EXCLUDEFROMCAPTURE):
                    logger.warning("HUD capture exclusion unsupported")
            except (AttributeError, OSError, TypeError, ValueError) as exc:
                logger.error("HUD native styles failed: %s", exc)


def create_hud(overlay_url: str):
    """The HUD window, or None when disabled or Qt is missing."""
    if not PYQT_AVAILABLE or not hud_enabled():
        return None
    try:
        return HudWindow(hud_url(overlay_url))
    except Exception as exc:  # the panel must keep working without the HUD
        logger.error("HUD window unavailable: %s", exc)
        return None
