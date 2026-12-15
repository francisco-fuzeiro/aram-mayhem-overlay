"""DeepARAM augment knowledge (MIT, imported by ``scripts/import_deeparam.py``).

Owner 15/12: a second source for augment synergies, behind a flag that stays
off until the owner's gold check and the author's confirmation.

* ``pair_vote``: augments already chosen that feed (or clash with) the offered
  one. DeepARAM's points are win-rate points (2 strong, 1 some, negative =
  clash); the vote is ``sum(points) / pair_points_per_vote`` clamped to -1..1
  and goes into the same "synergy" channel as our own rules (stronger wins).
* ``kit_step``: a hand-checked champion x augment interaction raises the shown
  tier by at most one step, like a champion x stat affinity.
* ``slot_share``: share of a champion's first buys of an item in each
  legendary slot (1st..6th), for ordering the later slots of a build.

Missing file, flag off or unknown names never move anything.
"""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from backend.engine.augment_synergies import _norm

logger = logging.getLogger("aram-oracle.deeparam")

DEEPARAM_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "deeparam.json"


class DeepAramKnowledge:
    def __init__(self, data: dict, force_enabled: bool | None = None):
        self.settings = {"enabled": False, "kit_enabled": True, "pairs_enabled": True,
                         "kit_only_confirmed": True, "pair_points_per_vote": 2.0,
                         "slots_enabled": True, **(data.get("settings") or {})}
        if force_enabled is not None:
            self.settings["enabled"] = bool(force_enabled)
        self.pairs: dict[str, list[tuple[str, float, str]]] = {}
        for p in data.get("pairs") or []:
            a, b, pts = _norm(p.get("a")), _norm(p.get("b")), p.get("points")
            if not a or not b or not isinstance(pts, (int, float)):
                continue
            why = str(p.get("why") or "")
            self.pairs.setdefault(a, []).append((b, float(pts), why))
            self.pairs.setdefault(b, []).append((a, float(pts), why))
        self.kit: dict[tuple[str, str], tuple[str, bool]] = {}
        for k in data.get("kit") or []:
            key = (_norm(k.get("champion")), _norm(k.get("augment")))
            if all(key):
                self.kit[key] = (str(k.get("text") or ""), bool(k.get("confirmed")))
        slots = data.get("item_slots") or {}
        self.slots_all = slots.get("all") or {}
        self.slots_champ = slots.get("champions") or {}

    @property
    def enabled(self) -> bool:
        return bool(self.settings.get("enabled"))

    def pair_vote(self, augment_name, chosen_names) -> tuple[float, str | None]:
        """(vote -1..1, reason) from augments already chosen."""
        if not self.enabled or not self.settings.get("pairs_enabled", True):
            return 0.0, None
        chosen = {_norm(c) for c in chosen_names or () if c}
        total, best = 0.0, (0.0, None)
        for other, pts, why in self.pairs.get(_norm(augment_name), ()):
            if other in chosen:
                total += pts
                if abs(pts) > abs(best[0]):
                    best = (pts, why)
        if not total:
            return 0.0, None
        per_vote = float(self.settings.get("pair_points_per_vote") or 2.0)
        return max(-1.0, min(1.0, total / per_vote)), best[1]

    def kit_step(self, augment_name, champion) -> tuple[int, str | None]:
        """(0 or 1, reason) for a hand-checked kit interaction."""
        if not self.enabled or not self.settings.get("kit_enabled", True):
            return 0, None
        hit = self.kit.get((_norm(champion), _norm(augment_name)))
        if not hit:
            return 0, None
        text, confirmed = hit
        if self.settings.get("kit_only_confirmed", True) and not confirmed:
            return 0, None
        return 1, text or None

    def slot_share(self, champion_key, item_id) -> list[float] | None:
        """Share of first buys of ``item_id`` per legendary slot (6 values)."""
        if not self.enabled or not self.settings.get("slots_enabled", True):
            return None
        counts = (self.slots_champ.get(str(champion_key)) or {}).get(str(item_id)) \
            or self.slots_all.get(str(item_id))
        if not counts or not sum(counts):
            return None
        total = float(sum(counts))
        return [c / total for c in counts]


@lru_cache(maxsize=2)
def _load(path: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.info("No DeepARAM knowledge (%s): %s", path, exc)
        return {}
    return data if isinstance(data, dict) else {}


def load_knowledge(path: Path | None = None, force_enabled: bool | None = None) -> DeepAramKnowledge:
    return DeepAramKnowledge(_load(str(path or DEEPARAM_FILE)), force_enabled)
