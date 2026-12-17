"""Champion x stat affinity (owner proposal 2, approved 14/12).

A champion whose kit uses a stat (mana, AD+AP, move speed, ...) raises the
augments built on that stat by at most one tier. Unlike the kit synergy
priors it applies at every data level, because the champion's own win rate
for a rare augment is too thin to rule it out. Blocks still win; the win
rate stays the base. The data lives in ``data/augments/affinities.json`` so
the research catalogue can replace the lists without code changes.
"""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from backend.engine.augment_synergies import _norm

logger = logging.getLogger("aram-oracle.affinity")

AFFINITY_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "affinities.json"


class AffinityTable:
    def __init__(self, data: dict, lists: dict | None = None):
        self.settings = {"enabled": True, "max_step": 1, **(data.get("settings") or {})}
        lists = lists or {}
        self.stats: dict[str, tuple[frozenset[str], str]] = {}
        for key, spec in (data.get("stats") or {}).items():
            champs = spec.get("champions") if isinstance(spec, dict) else None
            if isinstance(champs, str) and champs.startswith("@"):
                members = frozenset(lists.get(champs[1:], ()))
            else:
                members = frozenset(_norm(c) for c in champs or ())
            self.stats[key] = (members, str(spec.get("reason") or key))
        self.by_augment = {_norm(name): list(keys)
                           for name, keys in (data.get("augments") or {}).items()}

    def evaluate(self, augment_name, champion_id) -> tuple[int, str | None]:
        """(step 0..max_step, reason) for one augment on one champion."""
        if not self.settings.get("enabled", True):
            return 0, None
        champ = _norm(champion_id)
        for key in self.by_augment.get(_norm(augment_name), ()):
            members, reason = self.stats.get(key, (frozenset(), ""))
            if champ in members:
                return max(0, min(1, int(self.settings.get("max_step", 1)))), reason
        return 0, None


@lru_cache(maxsize=2)
def _load(path: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("No augment affinity table (%s): %s", path, exc)
        return {}
    return data if isinstance(data, dict) else {}


def load_affinities(path: Path | None = None) -> AffinityTable:
    from backend.engine.augment_synergies import load_table
    return AffinityTable(_load(str(path or AFFINITY_FILE)), lists=load_table().lists)
