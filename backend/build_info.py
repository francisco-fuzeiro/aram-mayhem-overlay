"""Build metadata baked into packaged (installer) builds.

A packaged build has no Git checkout, so the release workflow writes
``build_info.json`` next to the bundled ``backend`` package. Source
checkouts have no such file and fall back to ``git rev-parse``.
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

BUILD_INFO_FILE = Path(__file__).resolve().parents[1] / "build_info.json"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


@lru_cache(maxsize=1)
def build_info() -> dict:
    """Return ``{"version", "build", "code"}`` for packaged builds, else ``{}``."""
    try:
        data = json.loads(BUILD_INFO_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def packaged_code() -> str | None:
    code = str(build_info().get("code") or "").strip()
    return code[:7] or None


def packaged_build_number() -> int | None:
    try:
        return int(build_info().get("build"))
    except (TypeError, ValueError):
        return None
