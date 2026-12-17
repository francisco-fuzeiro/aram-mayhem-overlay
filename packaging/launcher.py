"""Entry point of the Windows installer build ("ARAM Oracle.exe").

Sets up what a source checkout gets from the developer's PC: a log file
(windowed builds have no console), the bundled Tesseract, and then starts
the normal desktop app (Settings + tray + overlay).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def _app_dir() -> Path:
    return Path(sys.executable).resolve().parent


def _data_dir() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(root) / "ARAMOracle"


def _redirect_output() -> None:
    """Send logging, print and tracebacks of the installed app to logs/app.log.

    Field 17/12: v1.0.5 left an empty app.log. Do not depend on sys.stdout
    being None: always attach a file handler to the root logger (basicConfig
    calls later in the app then become no-ops) and route stdout/stderr there.
    """
    import faulthandler
    import logging
    from logging.handlers import RotatingFileHandler
    logs = _data_dir() / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(logs / "app.log", maxBytes=2_000_000, backupCount=3,
                                  encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(message)s",
                                           "%H:%M:%S"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    class _ToHandler:
        """print()/tracebacks follow the handler's current file across rollovers."""
        encoding = "utf-8"

        def write(self, text):
            if handler.stream is None:
                handler.stream = handler._open()
            return handler.stream.write(text)

        def flush(self):
            if handler.stream is not None:
                handler.stream.flush()

        def isatty(self):
            return False

        def fileno(self):
            # faulthandler (server start-up watchdog) needs a real descriptor;
            # without it v1.0.10 crashed before any window opened (17/12).
            if handler.stream is None:
                handler.stream = handler._open()
            return handler.stream.fileno()

    sys.stdout = sys.stderr = _ToHandler()
    try:
        faulthandler.enable(handler.stream)
    except (RuntimeError, ValueError, OSError):
        pass


CREATE_NO_WINDOW = 0x08000000


def _hide_child_consoles() -> None:
    """Start every child process (tesseract.exe, PowerShell) without a console.

    The installed app has no console of its own, so each OCR call would get a
    fresh console window. pytesseract only asks for SW_HIDE, which Windows 11
    ignores when Windows Terminal is the default console host: a window flashed
    several times per second and pulled the fullscreen game out of focus
    (field report 15/12, v1.0.3). CREATE_NO_WINDOW creates no window at all.
    """
    if sys.platform != "win32":
        return
    import subprocess
    original = subprocess.Popen.__init__
    if getattr(original, "_aram_no_window", False):
        return

    def init(self, *args, **kwargs):
        kwargs["creationflags"] = int(kwargs.get("creationflags") or 0) | CREATE_NO_WINDOW
        original(self, *args, **kwargs)

    init._aram_no_window = True
    subprocess.Popen.__init__ = init


def _use_bundled_tesseract() -> None:
    exe = _app_dir() / "tesseract" / "tesseract.exe"
    if exe.is_file() and not os.environ.get("TESSERACT_PATH"):
        os.environ["TESSERACT_PATH"] = str(exe)
        os.environ.setdefault("TESSDATA_PREFIX", str(exe.parent / "tessdata"))


def _self_test(target: str) -> int:
    """CI smoke test of the frozen bundle: imports and bundled tools, no UI."""
    report: dict = {}
    for name in ("backend.api.server", "backend.desktop.window", "PyQt6.QtWebEngineWidgets",
                 "onnxruntime", "backend.collectors.slot_title_ocr"):
        try:
            __import__(name)
            report[name] = "ok"
        except Exception as error:  # report every failure, not only the first
            report[name] = f"{type(error).__name__}: {error}"
    try:
        import pytesseract
        from backend.collectors import screen_ocr  # noqa: F401  (applies TESSERACT_PATH)
        report["tesseract"] = str(pytesseract.get_tesseract_version())
    except Exception as error:
        report["tesseract"] = f"{type(error).__name__}: {error}"
    import subprocess
    report["no_window_children"] = bool(
        sys.platform != "win32" or getattr(subprocess.Popen.__init__, "_aram_no_window", False))
    import asyncio
    import faulthandler
    import logging
    logging.getLogger("aram-oracle.launcher").info("self-test")
    try:  # what the API start-up does; needs sys.stderr.fileno()
        faulthandler.dump_traceback_later(60, repeat=False)
        faulthandler.cancel_dump_traceback_later()
        report["faulthandler"] = "ok"
    except Exception as error:
        report["faulthandler"] = f"{type(error).__name__}: {error}"
    try:  # the real API lifespan, as the desktop app runs it
        from backend.api.server import app, lifespan

        async def _start_stop():
            async with lifespan(app):
                pass
        asyncio.run(asyncio.wait_for(_start_stop(), 120))
        report["api_lifespan"] = "ok"
    except Exception as error:
        report["api_lifespan"] = f"{type(error).__name__}: {error}"
    print("self-test print", flush=True)
    log_file = _data_dir() / "logs" / "app.log"
    report["app_log_bytes"] = log_file.stat().st_size if log_file.is_file() else 0
    from backend.static_data.loader import CACHE_DIR
    report["cache_dir_outside_install"] = not str(CACHE_DIR).startswith(str(_app_dir()))
    from backend.build_info import build_info
    from backend.feature_diagnostics import code_version
    report["build_info"] = build_info()
    report["running_code"] = code_version()
    Path(target).write_text(json.dumps(report, indent=2), encoding="utf-8")
    ok = all(v == "ok" for k, v in report.items() if k.startswith(("backend.", "PyQt6", "onnx")))
    return 0 if (ok and report["no_window_children"] and report["running_code"]
                 and report["app_log_bytes"] > 0 and report["cache_dir_outside_install"]
                 and report["faulthandler"] == "ok" and report["api_lifespan"] == "ok"
                 and "Error" not in report["tesseract"]) else 1


def main() -> int:
    import multiprocessing
    multiprocessing.freeze_support()
    _redirect_output()
    _hide_child_consoles()
    _use_bundled_tesseract()
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        return _self_test(sys.argv[2])
    _log_start()
    from backend.desktop.__main__ import main as desktop_main
    return desktop_main([])


def _log_start() -> None:
    """One dated line per start, so a shared app.log shows which build ran."""
    import logging
    from datetime import datetime
    from backend.build_info import build_info
    info = build_info()
    logging.getLogger("aram-oracle.launcher").info(
        "==== %s ARAM Oracle v%s (Running code %s) ====",
        f"{datetime.now():%Y-%m-%d}", info.get("version", "?"), info.get("code", "?"))


if __name__ == "__main__":
    sys.exit(main())
