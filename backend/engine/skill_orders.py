"""Skill max order for the overlay (DeepARAM D9; data MIT, see THIRD_PARTY_NOTICES).

``data/skills/skill_orders.json`` holds, per champion and per build style,
the skill max orders other players used in real Mayhem lobbies, with how
many players used each. The overlay shows the most used order for the
style of the build being followed, and the player count; never a win rate.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Callable, Iterable

SKILL_FILE = Path(__file__).resolve().parents[2] / "data" / "skills" / "skill_orders.json"
MIN_PLAYERS = 5


@lru_cache(maxsize=2)
def _load(path: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")).get("champions") or {}
    except (OSError, ValueError):
        return {}


def build_style(item_ids: Iterable, get_item: Callable) -> str | None:
    """The data's style names from the build's DDragon item tags."""
    tags: dict[str, int] = {}
    for iid in item_ids or ():
        for t in getattr(get_item(str(iid)), "tags", None) or ():
            tags[t] = tags.get(t, 0) + 1
    if not tags:
        return None
    if tags.get("CriticalStrike", 0) >= 2:
        return "crit"
    if tags.get("ArmorPenetration", 0) >= 2:
        return "lethality"
    if tags.get("OnHit", 0) >= 2:
        return "onhit"
    if tags.get("SpellDamage", 0) >= 2:
        return "ap"
    defence = tags.get("Health", 0) + tags.get("Armor", 0) + tags.get("SpellBlock", 0)
    if tags.get("Damage", 0) >= 2:
        return "fighter"
    if defence >= 3:
        return "tank"
    return None


def skill_order(champion_id, style: str | None = None, path: Path | None = None) -> dict | None:
    """{"max": "QEW", "levels": "...", "players": n, "style": style|None} or None."""
    row = _load(str(path or SKILL_FILE)).get(str(champion_id or "").lower())
    if not row:
        return None
    for scope, rows in ((style, (row.get("styles") or {}).get(style or "")), (None, row.get("all"))):
        if rows and rows[0].get("games", 0) >= MIN_PLAYERS:
            top = rows[0]
            return {"max": top["max"], "levels": top["levels"], "players": int(top["games"]),
                    "style": scope}
    return None
