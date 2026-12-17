"""Items that transform during the match (owner 15/12, B3).

Players buy Manamune, Archangel's Staff or Winter's Approach and the item
becomes Muramana, Seraph's Embrace or Fimbulwinter. Builds keep the item you
buy (that is what the shop sells) and show the final form next to it.
"""
from __future__ import annotations

# bought item id -> transformed item id
TRANSFORMS = {
    "3004": "3042",  # Manamune -> Muramana
    "3003": "3040",  # Archangel's Staff -> Seraph's Embrace
    "3119": "3121",  # Winter's Approach -> Fimbulwinter
}


def final_form(item_id) -> str | None:
    return TRANSFORMS.get(str(item_id))


def display_name(item_id, name_of) -> str:
    """'Manamune → Muramana' for items that transform, else the plain name."""
    base = name_of(str(item_id))
    final = final_form(item_id)
    if not final:
        return base
    after = name_of(final)
    return f"{base} → {after}" if after and after != final and after != base else base
