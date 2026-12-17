"""What to buy once the build is complete: Stat Bonus or an elixir (DeepARAM D7).

Values per fight come from DeepARAM's simulator (``data/shop/elixir_values.json``,
MIT, estimated) per champion at levels 9/12/15/18. An elixir lasts three
minutes, the Stat Bonus (a permanent stat shard) the rest of the game, so
each is weighed by the minutes it will be up: min(3, minutes left) for an
elixir, all of them for the Stat Bonus. Only after the build is complete
(owner rule: build first); an elixir already running is not offered again.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

VALUES_FILE = Path(__file__).resolve().parents[2] / "data" / "shop" / "elixir_values.json"
# (name, item id, cost, index in the value row)
OPTIONS = (("Elixir of Iron", "2138", 500, 0, "iron"),
           ("Elixir of Sorcery", "2139", 500, 1, "sorcery"),
           ("Elixir of Wrath", "2140", 500, 2, "wrath"),
           ("Stat Bonus", "6032", 750, 3, None))
ELIXIR_MINUTES = 3.0


@lru_cache(maxsize=2)
def _load(path: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def best_extra(champion_id, level, gold, running=(), path: Path | None = None) -> dict | None:
    """{"name", "id", "cost", "kind"} of the best affordable buy, or None."""
    doc = _load(str(path or VALUES_FILE))
    rows = (doc.get("champions") or {}).get(str(champion_id or "").lower())
    if not rows or level is None or level < 9:
        return None
    at = max((int(k) for k in rows if int(k) <= level), default=None)
    if at is None:
        return None
    vals = rows[str(at)]
    minutes = (doc.get("minutesLeft") or {}).get(str(min(max(int(level), 6), 18)))
    if not minutes:
        return None
    best = None
    for name, iid, cost, i, kind in OPTIONS:
        v = vals[i] if i < len(vals) else None
        if v is None or v <= 0 or cost > (gold or 0) or (kind and kind in running):
            continue
        worth = v * (minutes if kind is None else min(ELIXIR_MINUTES, minutes))
        if best is None or worth > best[0]:
            best = (worth, {"name": name, "id": iid, "cost": cost, "kind": kind or "stat_bonus"})
    return best[1] if best else None
