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
    from backend.build_info import build_info
    from backend.feature_diagnostics import code_version
    report["build_info"] = build_info()
    report["running_code"] = code_version()
    Path(target).write_text(json.dumps(report, indent=2), encoding="utf-8")
    ok = all(v == "ok" for k, v in report.items() if k.startswith(("backend.", "PyQt6", "onnx")))
    return 0 if ok and report["running_code"] and "Error" not in report["tesseract"] else 1


def main() -> int:
    import multiprocessing
    multiprocessing.freeze_support()
    _redirect_output()
    _use_bundled_tesseract()
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        return _self_test(sys.argv[2])
    from backend.desktop.__main__ import main as desktop_main
    return desktop_main([])


if __name__ == "__main__":
    sys.exit(main())
