"""Import DeepARAM's skill max orders (MIT, Nico Thomas) into data/skills/.

Source: ``data/estimates/skill_orders.json`` of github.com/nicothomas02/DeepARAM,
the skill orders of the other players in the author's own archived Mayhem
lobbies (real level-ups; the author left out). Wins are dropped on import:
the overlay shows the order and how many players used it, never a win rate.

    python scripts/import_skill_orders.py /path/to/DeepARAM
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "skills" / "skill_orders.json"


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def main(argv=None) -> int:
    root = Path((argv or sys.argv[1:])[0])
    src = json.loads((root / "data/estimates/skill_orders.json").read_text(encoding="utf-8"))
    champs = json.loads((root / "simulator/data/champions.json").read_text(encoding="utf-8"))["champions"]
    by_num = {str(c["champion_id"]): _key(c["id"]) for c in champs}
    strip = lambda rows: [{"max": r["max"], "levels": r["levels"], "games": r["games"]} for r in rows]  # noqa: E731
    out = {}
    for num, row in src["champions"].items():
        key = by_num.get(str(num))
        if not key:
            continue
        out[key] = {"all": strip(row.get("all") or []),
                    "styles": {s: strip(v) for s, v in (row.get("styles") or {}).items()}}
    doc = {"source": "DeepARAM data/estimates/skill_orders.json (MIT, Nico Thomas)",
           "built": src.get("built"), "players": src.get("games"),
           "note": "Other players' skill max orders in the author's archived Mayhem lobbies; wins dropped.",
           "champions": dict(sorted(out.items()))}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(len(out), "champions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
