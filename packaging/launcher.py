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
    """Windowed builds have sys.stdout/stderr = None, which breaks uvicorn logging."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    logs = _data_dir() / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    stream = open(logs / "app.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or stream
    sys.stderr = sys.stderr or stream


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
    from backend.build_info import build_info
    from backend.feature_diagnostics import code_version
    report["build_info"] = build_info()
    report["running_code"] = code_version()
    Path(target).write_text(json.dumps(report, indent=2), encoding="utf-8")
    ok = all(v == "ok" for k, v in report.items() if k.startswith(("backend.", "PyQt6", "onnx")))
    return 0 if ok and report["no_window_children"] and report["running_code"] and "Error" not in report["tesseract"] else 1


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
    from datetime import datetime
    from backend.build_info import build_info
    info = build_info()
    print(f"==== {datetime.now():%Y-%m-%d %H:%M:%S} ARAM Oracle "
          f"v{info.get('version', '?')} (Running code {info.get('code', '?')}) ====",
          flush=True)


if __name__ == "__main__":
    sys.exit(main())
