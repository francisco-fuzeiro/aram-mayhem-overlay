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
