"""Which Mayhem headliner this game has (DeepARAM D5; port of headliner.rs, MIT).

The match data has no headliner field, so it is read from what the
headliner changes, strongest signal first. Implemented here: Pentakill's own
augment cards on offer (client ids 3170-3173) and Superfans' raised level
cap (anyone at level 20 or more). The announcement text and HUD panel need
screen reads this app does not take yet. Internal only: nothing is shown,
and no rule uses it yet; the diagnostic tells whether real games trigger it.
"""
from __future__ import annotations

PENTAKILL_CARDS = frozenset({"3170", "3171", "3172", "3173"})
SUPERFANS_LEVEL = 20


def detect(level, offered_ids) -> tuple[str, str] | None:
    """(headliner, how) or None."""
    if PENTAKILL_CARDS & {str(i) for i in offered_ids or ()}:
        return "Pentakill", "pentakill_cards"
    if isinstance(level, int) and level >= SUPERFANS_LEVEL:
        return "Superfans", "superfans_level"
    return None
