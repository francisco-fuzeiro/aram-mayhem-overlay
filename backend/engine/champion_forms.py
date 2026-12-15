"""Champion forms read from the items bought (owner 15/12, Kayn).

Some champions pick a form or path mid-game (Kayn: Rhaast or Shadow
Assassin). Item and augment data do not split forms, so a curated file names
the items that mark each form; the form with more marker gold wins. A form
can replace the reference build and the stat demand (Anvils). The default
form keeps the measured data untouched.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "data" / "champions" / "forms.json"
MIN_MARKERS = 1


@lru_cache(maxsize=1)
def _table() -> dict:
    try:
        return json.loads(PATH.read_text(encoding="utf-8")).get("champions") or {}
    except (OSError, ValueError):
        return {}


def _key(champion_id) -> str:
    return "".join(ch for ch in str(champion_id or "").lower() if ch.isalnum())


def detect_form(champion_id, owned_ids) -> tuple[str | None, str | None]:
    """(form id, label) from the items bought, or (None, None)."""
    entry = _table().get(_key(champion_id))
    if not entry:
        return None, None
    owned = {str(i) for i in owned_ids or ()}
    counts = {fid: len(owned & set(f.get("markers") or ()))
              for fid, f in (entry.get("forms") or {}).items()}
    if not counts:
        return None, None
    best = max(counts, key=lambda k: counts[k])
    if counts[best] < MIN_MARKERS or list(counts.values()).count(counts[best]) > 1:
        return None, None
    return best, entry["forms"][best].get("label") or best


def apply_form(champion_id, data: dict | None, owned_ids) -> tuple[dict | None, str | None]:
    """Copy of the champion's item data with the form's reference build and
    stat demand, and the form's label; the data itself when no form applies."""
    form, label = detect_form(champion_id, owned_ids)
    if not data or form is None:
        return data, None
    entry = _table()[_key(champion_id)]
    spec = entry["forms"][form]
    if form == entry.get("default") or not (spec.get("reference") or spec.get("demand")):
        return data, label
    out = dict(data)
    if spec.get("reference"):
        out["reference"] = list(spec["reference"])
        out["styles"] = {"form": {"share": 1.0, "items": list(spec["reference"]),
                                  "core": list(spec["reference"][:2])}}
        out["default_style"] = "form"
    if spec.get("demand"):
        out["stat_demand"] = dict(spec["demand"])
    return out, label


def has_forms(champion_id) -> bool:
    return _key(champion_id) in _table()
