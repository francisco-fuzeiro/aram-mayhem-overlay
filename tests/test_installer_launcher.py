import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest


def _launcher():
    path = Path(__file__).resolve().parents[1] / "packaging" / "launcher.py"
    spec = importlib.util.spec_from_file_location("aram_launcher", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only console flag")
def test_children_get_no_console_window(monkeypatch):
    launcher = _launcher()
    seen = {}

    def fake_init(self, *args, **kwargs):
        seen.update(kwargs)

    monkeypatch.setattr(subprocess.Popen, "__init__", fake_init)
    launcher._hide_child_consoles()
    subprocess.Popen.__init__(object.__new__(subprocess.Popen), ["tesseract"], creationflags=0x10)
    assert seen["creationflags"] == 0x10 | launcher.CREATE_NO_WINDOW


def test_noop_off_windows(monkeypatch):
    launcher = _launcher()
    monkeypatch.setattr(launcher.sys, "platform", "linux")
    before = subprocess.Popen.__init__
    launcher._hide_child_consoles()
    assert subprocess.Popen.__init__ is before


def test_app_log_receives_logging_print_and_start_line(tmp_path, monkeypatch):
    import logging
    launcher = _launcher()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    out, err = sys.stdout, sys.stderr
    try:
        launcher._redirect_output()
        launcher._log_start()
        logging.getLogger("aram-oracle").info("hello from the app")
        print("printed line", flush=True)
        logging.basicConfig(level=logging.INFO)  # later app call must not replace it
        logging.getLogger("x").info("after basicConfig")
        import faulthandler
        faulthandler.dump_traceback_later(60, repeat=False)  # API start-up does this
        faulthandler.cancel_dump_traceback_later()
    finally:
        added = [h for h in root.handlers if h not in handlers]
        for h in added:
            h.flush()
            root.removeHandler(h)
            h.close()
        root.setLevel(level)
        sys.stdout, sys.stderr = out, err
    text = (tmp_path / "ARAMOracle" / "logs" / "app.log").read_text(encoding="utf-8")
    assert "ARAM Oracle v" in text and "Running code" in text
    assert "hello from the app" in text and "printed line" in text
    assert "after basicConfig" in text


def test_frozen_cache_dir_is_user_data(monkeypatch, tmp_path):
    import importlib
    from backend.static_data import loader
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert loader._default_cache_dir() == tmp_path / "ARAMOracle" / "cache"
    monkeypatch.delattr(sys, "frozen")
    assert loader._default_cache_dir().parts[-2:] == ("data", "cache")


def test_release_is_gated_by_every_installer_check():
    """Field 15-17/12: console windows, empty app.log, no start, install in repo."""
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "windows-installer.yml").read_text(encoding="utf-8")
    order = [workflow.index(step) for step in (
        "name: Smoke test the frozen app",
        "name: Real start of the installed-style app",
        "name: Build installer",
        "name: Publish release",
    )]
    assert order == sorted(order)
    for check in ("/health", "app.log is empty", "Running code", "App exited after start"):
        assert check in workflow
    launcher = (root / "packaging" / "launcher.py").read_text(encoding="utf-8")
    for check in ('report["no_window_children"]', 'report["app_log_bytes"] > 0',
                  'report["faulthandler"] == "ok"', 'report["api_lifespan"] == "ok"',
                  'report["cache_dir_outside_install"]'):
        assert check in launcher
    installer = (root / "packaging" / "installer.iss").read_text(encoding="utf-8")
    assert "InsideGitRepo(WizardDirValue)" in installer and "DisableDirPage=no" in installer
