"""Weapon of Destiny: the first legendary item is the one that grows.

Augment 3081 turns the player's first completed legendary into the Weapon of
Destiny, which gains stats on every champion takedown. Owner 17/12: once it is
chosen and no legendary is owned yet, the overlay puts the best first item for
this champion in slot 1 (Next).

Source order:
1. AramMeta ``destinyItem`` per champion in the local tier-list snapshot
   (``arammeta.py``; win-rate gain of that first legendary with the augment,
   global sample; best then alternative). Only items with a positive gain.
2. AramHex first-legendary-with-augment list (``fate`` in the export, most
   bought first) when AramMeta has nothing for the champion.

No network access here; the snapshot is read from disk and cached per patch.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DESTINY_AUGMENT_ID = "3081"
DESTINY_NAME = "weaponofdestiny"

_cache: dict[tuple[str, str], dict[str, list[str]]] = {}


def _norm(text) -> str:
    return "".join(ch for ch in str(text or "").lower() if ch.isalnum())


def is_destiny(augment_id, augment_name=None) -> bool:
    return str(augment_id) == DESTINY_AUGMENT_ID or _norm(augment_name) == DESTINY_NAME


def _load(root: Path) -> dict[str, list[str]]:
    """{champion alias (lower case): [best item id, alt item id]}."""
    try:
        state = json.loads((root / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    patch = str(state.get("patch") or "")
    if not patch:
        return {}
    key = (str(root), patch)
    if key in _cache:
        return _cache[key]
    out: dict[str, list[str]] = {}
    try:
        doc = json.loads((root / patch / "tier-list.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        _cache[key] = out
        return out
    for champ in (doc.get("champs") or {}).values():
        if not isinstance(champ, dict):
            continue
        alias = _norm(champ.get("alias"))
        destiny = champ.get("destinyItem") or {}
        if not alias or not isinstance(destiny, dict):
            continue
        ids = []
        for entry in (destiny, destiny.get("alt") or {}):
            if not isinstance(entry, dict) or not entry.get("id"):
                continue
            try:
                lift = float(entry.get("lift") or 0)
            except (TypeError, ValueError):
                continue
            if lift > 0 and str(entry["id"]) not in ids:
                ids.append(str(entry["id"]))
        if ids:
            out[alias] = ids
    _cache[key] = out
    return out


def destiny_candidates(champion_id, fate: dict | None = None,
                       root: Path | None = None) -> tuple[list[str], str]:
    """(item ids best first, source) for this champion's first legendary."""
    if root is None:
        from backend.tierdb import arammeta
        root = arammeta.SNAPSHOT_DIR
    ids = _load(Path(root)).get(_norm(champion_id))
    if ids:
        return list(ids), "arammeta"
    measured = list((fate or {}).get(DESTINY_AUGMENT_ID) or [])
    return measured[:2], "aramhex" if measured else "none"


def destiny_first(plan, owned, chosen, champion_id, *, is_legendary, conflicts,
                  fate=None, root=None, names=None):
    """Return (plan, pull or None). ``chosen``: augment ids; ``names``: their
    names (same order) when known. ``is_legendary(item_id)`` tells whether an
    owned item already took the Weapon of Destiny slot."""
    names = list(names or [])
    chosen = [str(a) for a in chosen or []]
    if not any(is_destiny(a, names[i] if i < len(names) else None)
               for i, a in enumerate(chosen)):
        return list(plan), None
    if any(is_legendary(i) for i in owned or ()):
        return list(plan), None      # the weapon is already locked on an item
    candidates, source = destiny_candidates(champion_id, fate, root)
    plan = list(plan)
    for iid in candidates:
        if iid in owned or any(o != iid and conflicts(o, iid) for o in owned or ()):
            continue
        if plan and plan[0] == iid:
            return plan, None         # already Next
        if iid in plan:
            plan.remove(iid)
        elif plan:
            clash = next((i for i, x in enumerate(plan) if conflicts(x, iid)), None)
            plan.pop(clash if clash is not None else len(plan) - 1)
        plan.insert(0, iid)
        return plan, {"augment": "Weapon of Destiny", "item": iid, "rule": "WOD",
                      "source": source,
                      "reason": "first legendary becomes the Weapon of Destiny"}
    return plan, None
