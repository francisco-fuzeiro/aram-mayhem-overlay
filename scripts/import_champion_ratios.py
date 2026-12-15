"""Ability scaling ratios per champion (owner 15/12: "a lista de rácio").

Source: DeepARAM simulator/data/champions.json (MIT, Nico Thomas), itself
parsed from Riot's game data (CommunityDragon). Only the ability and passive
scaling coefficients are kept; the "cn" block (101.qq.com, no licence) and
every win rate are dropped.

    python scripts/import_champion_ratios.py DeepARAM/simulator/data/champions.json

Writes data/champions/scaling_ratios.json:
  champion -> {"ap": per-cast AP ratio, "share": {anvil stat: share}}.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "champions" / "scaling_ratios.json"
# Scaling key -> (Stat Anvil stat, typical late-game amount of that stat).
KEYS = {"ap": ("ap", 300.0), "bonus_ad": ("ad", 200.0), "bonus_hp": ("hp", 1500.0),
        "max_hp": ("hp", 1500.0), "bonus_armor": ("armor", 150.0),
        "bonus_mr": ("mr", 100.0), "crit": ("crit", 1.0), "crit_x_bonus_ad": ("crit", 200.0),
        "crit_x_ap": ("crit", 300.0), "lethality": ("lethality", 30.0)}
R_WEIGHT = 0.5   # the ultimate is cast less often


def _norm(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def ratios(champ: dict) -> dict:
    ap = 0.0
    amount: dict[str, float] = {}

    def add(scaling: dict, weight: float) -> None:
        nonlocal ap
        for key, coeff in (scaling or {}).items():
            if key not in KEYS or not isinstance(coeff, (int, float)):
                continue
            stat, typical = KEYS[key]
            amount[stat] = amount.get(stat, 0.0) + weight * float(coeff) * typical
            if key == "ap":
                ap += weight * float(coeff)

    for ability in champ.get("abilities") or []:
        weight = R_WEIGHT if ability.get("slot") == "R" else 1.0
        for hit in ability.get("hits") or []:
            if not hit.get("alt"):
                add(hit.get("scaling"), weight)
        for key in ("shield", "heal"):
            if isinstance(ability.get(key), dict):
                add(ability[key].get("scaling"), weight)
    for passive in champ.get("passives") or []:
        for hit in passive.get("hits") or []:
            if not hit.get("alt"):
                add(hit.get("scaling"), 1.0)
    total = sum(amount.values())
    share = {k: round(v / total, 3) for k, v in sorted(amount.items())} if total else {}
    return {"ap": round(ap, 3), "share": share}


def main(path: str) -> None:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {_norm(c["id"]): ratios(c) for c in doc["champions"]}
    OUT.write_text(json.dumps({
        "source": "DeepARAM simulator/data/champions.json (MIT), parsed from Riot game data",
        "patch": (doc.get("meta") or {}).get("game_version"),
        "note": "ap = per-cast AP ratio summed over Q/W/E/passive, ultimate x0.5; "
                "share = scaling share by Stat Anvil stat at typical late-game stats",
        "champions": out}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(out)} champions -> {OUT}")


if __name__ == "__main__" and len(sys.argv) == 2:
    main(sys.argv[1])


TYPICAL = {"const": 1.0, "ap": 300.0, "bonus_ad": 200.0, "bonus_hp": 1500.0, "max_hp": 1500.0,
           "bonus_armor": 150.0, "bonus_mr": 100.0, "crit_x_bonus_ad": 200.0,
           "crit_x_ap": 300.0, "lethality": 30.0}


def key_abilities(champ: dict) -> dict:
    """Owner 15/12 ("marcar as key abilities"): per-cast damage of each slot
    at typical late-game stats, its share of the kit, and the key slot."""
    burst: dict[str, float] = {}
    for ability in champ.get("abilities") or []:
        total = 0.0
        for hit in ability.get("hits") or []:
            if hit.get("alt") or hit.get("target") != "flat":
                continue
            total += sum(float(c) * TYPICAL.get(k, 0.0)
                         for k, c in (hit.get("scaling") or {}).items()
                         if isinstance(c, (int, float)))
        burst[ability.get("slot")] = burst.get(ability.get("slot"), 0.0) + total
    kit = sum(burst.values())
    if kit <= 0:
        return {}
    share = {s: round(v / kit, 3) for s, v in sorted(burst.items())}
    return {"key": max(share, key=share.get), "share": share}


def main_keys(path: str) -> None:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {_norm(c["id"]): key_abilities(c) for c in doc["champions"]}
    target = OUT.parent / "key_abilities.json"
    target.write_text(json.dumps({
        "source": "DeepARAM simulator/data/champions.json (MIT), parsed from Riot game data",
        "patch": (doc.get("meta") or {}).get("game_version"),
        "note": "share = per-cast damage of each slot at typical late-game stats "
                "(300 AP, 200 bonus AD, 1500 bonus HP); key = largest",
        "champions": {k: v for k, v in out.items() if v}}, indent=1, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"{len(out)} champions -> {target}")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "--keys":
    main_keys(sys.argv[1])
