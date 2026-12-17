"""Editorial champion + augment combos from arammayhem.com (owner 15/12, R3-R4).

Data: arammayhem.com (https://arammayhem.com/data/), CC BY 4.0. Their combo
catalogue tags champion + augment pairs as god / strong / trap. The tags
agreed with the owner's good/bad labels on 26 of 26 shared pairs (site matrix
15/12), so they act like extra owner labels:

* ``trap`` lowers the shown tier one step at any data level;
* ``god`` / ``strong`` raise it one step only when the champion has no own
  games for the augment (level borrowed or role), letting a few-data augment
  pass its cap once, like a kit affinity. With the champion's own games the
  data decides.

Blocks still win. Switch: ``settings.enabled`` in this module's loader via
ARAM_ORACLE_ARAMMAYHEM_COMBOS=0.
"""
from __future__ import annotations

import os

from backend.engine.augment_synergies import _norm

REASON = {"trap": "known trap combo (Data: arammayhem.com)",
          "god": "known strong combo (Data: arammayhem.com)",
          "strong": "known strong combo (Data: arammayhem.com)"}


class ComboTable:
    def __init__(self, combos):
        self.by_pair: dict[tuple[str, str], str] = {}
        for combo in combos or ():
            tag = combo.get("tag")
            if tag in REASON:
                key = (_norm(combo.get("champion")), _norm(combo.get("augment")))
                # A trap tag wins over a positive one for the same pair.
                if self.by_pair.get(key) != "trap":
                    self.by_pair[key] = tag

    def tag(self, augment_name, champion_id) -> str | None:
        return self.by_pair.get((_norm(champion_id), _norm(augment_name)))

    def evaluate(self, augment_name, champion_id, level=None) -> tuple[int, str | None]:
        """(step -1..1, reason) for one augment on one champion."""
        tag = self.by_pair.get((_norm(champion_id), _norm(augment_name)))
        if tag == "trap":
            return -1, REASON[tag]
        if tag in ("god", "strong") and level != "champion":
            return 1, REASON[tag]
        return 0, None


def enabled() -> bool:
    return os.environ.get("ARAM_ORACLE_ARAMMAYHEM_COMBOS", "1") == "1"


def load_combos_table() -> ComboTable:
    from backend.tierdb.arammayhem import load_combos
    return ComboTable(load_combos() if enabled() else [])
