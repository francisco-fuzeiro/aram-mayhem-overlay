"""Heuristic Stat Anvil ranking per champion (owner decision 2026-11-23).

No legal source measures Stat Anvil choices (AramHex, arammayhem.com and the
Riot API have none), so every result here is an *estimate*: tier capped at A,
level "estimate", never a win rate.

Which stats help a champion (``stat_demand``) comes from data where it can:
the stat types of the champion's best measured items (AramHex tier list),
falling back to a role prior. Ability-ratio demand from CommunityDragon
champion bins is the planned second half (design §3) and is not wired yet;
until then its weight redistributes to the measured builds.

The shard catalogue is game data pinned per patch by #107
(``data/anvils/stat_anvils_<patch>.json``, from CommunityDragon
``game/maps/modespecificdata/statanvils.bin.json`` on 16.23). Each shard
carries canonical ``stats`` ({stat: value}); ranking uses them, so hybrids
score on both stats, weighted by value against the pure shard of the same
tier. Side effects (size, ranged omnivamp share) never score. A shard with no
known stat abstains ("unmodelled").
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from functools import lru_cache

# 14 Anvil/item stats. The augment StatVector (12 dims) lacks armor, MR,
# movement speed, tenacity, omnivamp and heal/shield power, so Anvils use
# their own space.
ANVIL_STATS = ("ad", "ap", "as", "hp", "armor", "mr", "ah", "crit", "ms",
               "lethality", "mpen", "omnivamp", "tenacity", "heal_shield")

# Canonical catalogue stats (#107) -> Anvil demand stats.
_CATALOG_STAT = {"hp_pct": "hp", "armor_pen_pct": "lethality", "mpen_pct": "mpen",
                 "crit_damage": "crit"}
SIDE_EFFECT_STATS = frozenset({"size", "omnivamp_ranged"})

_KIND_PATTERNS = (
    ("lethality", r"lethality|armorpen"),
    ("mpen", r"magicpen|magicpenetration|spellpen|^mpen$"),
    ("mr", r"magicresist|spellblock|^mr$"),
    ("armor", r"armor|^ar$"),
    ("ap", r"abilitypower|^ap$|magicdamage"),
    ("ad", r"attackdamage|^ad$|physicaldamage"),
    ("as", r"attackspeed|^as$"),
    ("ah", r"abilityhaste|cooldown|^ah$"),
    ("crit", r"crit"),
    ("ms", r"movespeed|movementspeed|^ms$"),
    ("omnivamp", r"omnivamp|lifesteal|spellvamp|vamp"),
    ("tenacity", r"tenacity"),
    ("heal_shield", r"healshield|^hs$"),
    ("hp", r"health|^hp$|maxhealth"),
)

# DDragon/AramHex item type tags -> stats.
_TAG_STATS = {
    "SpellDamage": ("ap",), "Damage": ("ad",), "AttackSpeed": ("as",),
    "Health": ("hp",), "Armor": ("armor",), "SpellBlock": ("mr",),
    "MagicResist": ("mr",), "AbilityHaste": ("ah",), "CooldownReduction": ("ah",),
    "CriticalStrike": ("crit",), "NonbootsMovement": ("ms",),
    "ArmorPenetration": ("lethality",), "MagicPenetration": ("mpen",),
    "LifeSteal": ("omnivamp",), "SpellVamp": ("omnivamp",), "Tenacity": ("tenacity",),
}

_ROLE_PRIOR = {
    "marksman": {"as": 3, "crit": 3, "ad": 3, "omnivamp": 1, "ms": 1},
    "mage": {"ap": 4, "ah": 2, "mpen": 2, "hp": 1},
    "assassin": {"ad": 3, "lethality": 3, "ah": 1, "ap": 1},
    "fighter": {"ad": 3, "hp": 2, "ah": 2, "armor": 1, "omnivamp": 1},
    "tank": {"hp": 4, "armor": 2, "mr": 2, "ah": 1},
    "support": {"ah": 3, "hp": 2, "heal_shield": 2, "ap": 1, "ms": 1},
}

MAX_TIER = "A"
_TIER_CUTS = (("A", 8.0), ("B", 6.0), ("C", 4.0), ("D", 2.0))


def anvil_stat_for_kind(kind: str) -> str | None:
    """Map one shard kind, catalogue stat or raw DataValues name to a stat.

    Multi-stat kinds ("as+ah", "MinAS+MinAH") return None: hybrids are ranked
    from the catalogue's ``stats`` instead.
    """
    if not isinstance(kind, str) or "+" in kind:
        return None
    if kind in ANVIL_STATS:
        return kind
    if kind in _CATALOG_STAT:
        return _CATALOG_STAT[kind]
    if kind in SIDE_EFFECT_STATS:
        return None
    key = re.sub(r"[^a-z]", "", kind.lower()).replace("flat", "").replace("percent", "")
    key = re.sub(r"^min(?=[a-z])", "", key)
    for stat, pattern in _KIND_PATTERNS:
        if re.search(pattern, key):
            return stat
    return None


def _normalise(weights: dict) -> dict:
    total = sum(weights.values())
    if total <= 0:
        return {s: 1.0 / len(ANVIL_STATS) for s in ANVIL_STATS}
    return {s: weights.get(s, 0.0) / total for s in ANVIL_STATS}


def _item_stats(iid: str, item_types: dict) -> set[str]:
    return {s for tag in item_types.get(iid, ()) for s in _TAG_STATS.get(tag, ())}


def stat_demand(role: str, top_items: list[str], item_types: dict,
                popular: dict[str, float] | None = None) -> dict[str, float]:
    """How much each stat helps this champion, summing to 1.

    Measured part: half from the champion's best items (tier order, earlier
    items weigh more), half from what players actually build on it (items
    weighted by games). Field test 23/11: Master Yi's best-ranked items are
    crit/lethality, yet attack speed is in most Yi builds; ranking alone hid
    it. Fallback: role prior. A small floor keeps every stat rankable.
    """
    weights = {s: 0.0 for s in ANVIL_STATS}
    used = 0
    for pos, iid in enumerate(top_items[:8]):
        stats = _item_stats(iid, item_types)
        if not stats:
            continue
        used += 1
        for s in stats:
            weights[s] += (1.0 / (1 + 0.25 * pos)) / len(stats)
    pop = {s: 0.0 for s in ANVIL_STATS}
    for iid, games in (popular or {}).items():
        stats = _item_stats(iid, item_types)
        if stats and games > 0:
            for s in stats:
                pop[s] += float(games) / len(stats)
    if not used and not any(pop.values()):
        base = _normalise({s: float(v) for s, v in _ROLE_PRIOR.get(role, {}).items()})
    elif not any(pop.values()):
        base = _normalise(weights)
    elif not used:
        base = _normalise(pop)
    else:
        a, b = _normalise(weights), _normalise(pop)
        base = {s: 0.5 * a[s] + 0.5 * b[s] for s in ANVIL_STATS}
    return _normalise({s: base[s] + 0.01 for s in ANVIL_STATS})


def _context(stat: str, enemy: dict | None, allies: dict | None,
             augment_stats: dict | None) -> tuple[float, float, str | None]:
    """(multiplier, additive augment demand in units of the peak, reason)."""
    mult, reason = 1.0, None
    enemy = enemy or {}
    magic, physical = enemy.get("magic_pressure"), enemy.get("physical_pressure")
    if stat == "mr" and magic is not None and magic >= 0.55:
        mult, reason = 1.0 + 2.0 * magic, "enemies deal mostly magic damage"
    elif stat == "armor" and physical is not None and physical >= 0.55:
        mult, reason = 1.0 + 2.0 * physical, "enemies deal mostly physical damage"
    elif stat == "tenacity" and enemy.get("cc_pressure", 0) >= 0.5:
        mult, reason = 1.0 + 2.0 * enemy["cc_pressure"], "heavy enemy crowd control"
    elif stat == "mr" and magic is not None and magic <= 0.3:
        mult = 0.6
    elif stat == "armor" and physical is not None and physical <= 0.3:
        mult = 0.6
    if stat in ("hp", "armor", "mr") and allies and allies.get("known") and \
            allies.get("frontline", 1) == 0:
        mult *= 1.2
        reason = reason or "allies lack frontline"
    boost = max(0.0, min(float((augment_stats or {}).get(stat, 0.0)), 1.0))
    if boost > 0:
        reason = reason or "fits your augments"
    return mult, boost, reason


def _shard_components(shard: dict) -> dict[str, float] | None:
    """{stat: value} from catalogue stats; None if the shard has no stats field."""
    stats = shard.get("stats")
    if not isinstance(stats, dict):
        return None
    out: dict[str, float] = {}
    for name, value in stats.items():
        if name in SIDE_EFFECT_STATS:
            continue
        stat = anvil_stat_for_kind(name)
        if stat is None or not isinstance(value, (int, float)):
            continue
        out[stat] = out.get(stat, 0.0) + abs(float(value))
    return out


def _pure_values(shards: list[dict], reference: list[dict] | None) -> dict:
    """(tier, stat) -> value of the single-stat shard, for hybrid weighting."""
    pure: dict[tuple, float] = {}
    for shard in list(reference or ()) + list(shards):
        comps = _shard_components(shard)
        if comps and len(comps) == 1:
            (stat, value), = comps.items()
            pure.setdefault((shard.get("tier"), stat), value)
    return pure


# Owner 15/12 (Lux, Silver Anvil Crit / Attack Speed / Magic Resist): with no
# offered stat in the build, three ~0.2 scores tied and the shard id broke the
# tie (Attack Speed "best"). Defensive stats keep a survival value for every
# champion; each shard of a stat already taken lowers that stat (diminishing
# returns, the game's own "Anvil Stats" total).
DEFENSIVE_FLOOR = {"hp": 0.3, "armor": 0.3, "mr": 0.3, "tenacity": 0.15, "ms": 0.15}
TAKEN_DECAY = 0.75
OFF_BUILD_SHARE = 0.1
STAT_LABELS = {"ad": "Attack Damage", "ap": "Ability Power", "as": "Attack Speed",
               "hp": "Health", "armor": "Armor", "mr": "Magic Resist",
               "ah": "Ability Haste", "crit": "Crit", "ms": "Move Speed",
               "lethality": "Lethality", "mpen": "Magic Pen", "omnivamp": "Omnivamp",
               "tenacity": "Tenacity", "heal_shield": "Heal and Shield Power"}


RATIO_WEIGHT = 0.25
RATIO_FILE = Path(__file__).resolve().parents[2] / "data" / "champions" / "scaling_ratios.json"


def _ratio_table() -> dict:
    try:
        return json.loads(RATIO_FILE.read_text(encoding="utf-8")).get("champions") or {}
    except (OSError, ValueError):
        return {}


def with_ratios(demand: dict[str, float], champion_id) -> dict[str, float]:
    """Owner 15/12: the champion's own ability ratios reorder the stats its
    build already uses (share of scaling x RATIO_WEIGHT of the top stat).
    A stat the build ignores is never brought in by the ratios alone."""
    key = "".join(ch for ch in str(champion_id or "").lower() if ch.isalnum())
    share = (_ratio_table().get(key) or {}).get("share") or {}
    peak = max(demand.values()) if demand else 0.0
    if not share or peak <= 0:
        return dict(demand)
    return {s: v + (RATIO_WEIGHT * peak * float(share.get(s, 0.0))
                    if v / peak >= OFF_BUILD_SHARE else 0.0)
            for s, v in demand.items()}


CRIT_FULL = 0.9   # owner 15/12: past ~90% crit a Crit shard is almost wasted
CRIT_FLOOR = 0.05


def crit_room(live_stats) -> float | None:
    """Share of the crit cap still open, from the Live Client critChance
    (0-1; Yasuo/Yone already show the doubled value). None when unknown."""
    crit = (live_stats or {}).get("critChance") if isinstance(live_stats, dict) else None
    if not isinstance(crit, (int, float)):
        return None
    crit = float(crit) / 100.0 if crit > 1.0 else float(crit)
    if crit >= CRIT_FULL:
        return CRIT_FLOOR
    return max(CRIT_FLOOR, 1.0 - crit)


# Owner 15/12: kit conversions checked on the wiki (data/champions/
# stat_conversions.json): a shard of one stat is also worth another.
CONVERSIONS_PATH = Path(__file__).resolve().parents[2] / "data" / "champions" / "stat_conversions.json"


def _key(champion_id) -> str:
    return "".join(ch for ch in str(champion_id or "").lower() if ch.isalnum())


@lru_cache(maxsize=1)
def _conversions() -> tuple[dict, dict]:
    try:
        raw = json.loads(CONVERSIONS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}
    rows: dict[str, list] = {}
    for row in raw.get("conversions") or []:
        rows.setdefault(_key(row.get("champion")), []).append(row)
    innate = {_key(k): float((v or {}).get("crit", 0.0))
              for k, v in (raw.get("innate_crit") or {}).items()}
    return rows, innate


def with_crit_room(demand: dict, boost: dict | None, live_stats,
                   champion_id=None) -> tuple[dict, dict | None]:
    """Owner 15/12: a Crit shard is worth the crit still missing to the cap
    (Yasuo/Yone reach it with two items), and kit conversions checked on
    the wiki add what a shard turns into (Pyke health -> AD, Vladimir
    health <-> AP, Rammus resistances -> AD, Jhin attack speed -> AD...)."""
    rows, innate = _conversions()
    key = _key(champion_id)
    demand = dict(demand)
    base = dict(demand)
    stats = dict(live_stats) if isinstance(live_stats, dict) else None
    if stats is not None and key in innate and isinstance(stats.get("critChance"), (int, float)):
        crit = float(stats["critChance"])
        crit = crit / 100.0 if crit > 1.0 else crit
        stats["critChance"] = crit + innate[key]
    room = crit_room(stats)
    capped = room is not None and room < 1.0
    if capped and "crit" in demand:
        demand["crit"] = demand["crit"] * room
    if capped and boost and "crit" in boost:
        boost = {**boost, "crit": boost["crit"] * room}
    for row in rows.get(key, ()):
        src, dst, factor = row.get("from"), row.get("to"), float(row.get("factor") or 0.0)
        worth = factor * float(base.get(dst, 0.0))
        if not src or worth <= 0 or (row.get("past_cap") and not capped):
            continue
        as_cap = row.get("as_cap")
        if as_cap is not None:
            speed = (stats or {}).get("attackSpeed")
            if not isinstance(speed, (int, float)) or speed < float(as_cap):
                continue
        if row.get("replace") or row.get("past_cap"):
            demand[src] = max(float(demand.get(src, 0.0)), worth)
        else:
            demand[src] = float(demand.get(src, 0.0)) + worth
    return demand, boost
    if "crit" in demand:
        demand["crit"] = demand["crit"] * room
        if key in CRIT_EXCESS_TO_AD and ad > 0:
            demand["crit"] = max(demand["crit"], CRIT_EXCESS_TO_AD[key] * ad)
    if boost and "crit" in boost:
        boost = {**boost, "crit": boost["crit"] * room}
    return demand, boost


def stat_value(stat: str, demand: dict[str, float], taken: dict | None = None) -> float:
    """Worth of one more point of ``stat`` in units of the most wanted stat."""
    peak = max(demand.values()) if demand else 1.0
    share = demand.get(stat, 0.0) / peak if peak > 0 else 0.0
    share = max(share, DEFENSIVE_FLOOR.get(stat, 0.0))
    return share * TAKEN_DECAY ** int((taken or {}).get(stat, 0))


def stat_order(demand: dict[str, float], taken: dict | None = None, n: int = 4,
               boost: dict | None = None) -> list[str]:
    """Stats in the order they help now (owner 15/12), off-build ones left out.
    ``boost``: stats the chosen augments use (0-1, in units of the top stat)."""
    peak = max(demand.values()) if demand else 1.0
    if boost:
        demand = {s: demand.get(s, 0.0) + peak * max(0.0, min(float(v), 1.0))
                  for s, v in {**demand, **boost}.items()}
        peak = max(demand.values())
    wanted = [s for s in demand if peak > 0 and demand[s] / peak >= OFF_BUILD_SHARE]
    return sorted(wanted, key=lambda s: (-stat_value(s, demand, taken), s))[:n]


def rank_anvil_options(
    shards: list[dict],
    demand: dict[str, float],
    *,
    enemy: dict | None = None,
    allies: dict | None = None,
    augment_stats: dict | None = None,
    reference: list[dict] | None = None,
    taken: dict | None = None,
) -> list[dict]:
    """Rank Stat Anvil shards; estimates only.

    A shard is {id, tier, stats} from the pinned catalogue (preferred), or
    {id, stat} / {id, kind} for one stat. Score 0-10 is relative to the most
    wanted stat for this champion, adjusted by enemies, allies and confirmed
    augments. A hybrid adds each stat's score times its value over the pure
    shard of the same tier (from ``reference`` or the shards given; 1/n when
    unknown). Tier is capped at A.
    """
    peak = max(demand.values()) if demand else 1.0
    pure = _pure_values(shards, reference)
    out = []
    for shard in shards:
        comps = _shard_components(shard)
        if comps is None:
            stat = shard.get("stat") if shard.get("stat") in ANVIL_STATS \
                else anvil_stat_for_kind(shard.get("kind"))
            comps = {stat: None} if stat else {}
        if not comps:
            out.append({"id": shard.get("id"), "stat": None, "score": None, "tier": None,
                        "rank": None, "level": "unmodelled", "reason": None})
            continue
        parts = []
        for stat, value in comps.items():
            if len(comps) == 1:
                share = 1.0
            else:
                ref = pure.get((shard.get("tier"), stat))
                share = min(1.0, value / ref) if ref and value is not None else 1.0 / len(comps)
            mult, boost, reason = _context(stat, enemy, allies, augment_stats)
            part = share * 10.0 * (stat_value(stat, demand, taken) + boost) * mult
            if reason is None:
                own = demand.get(stat, 0.0) / peak if peak > 0 else 0.0
                if own >= OFF_BUILD_SHARE:
                    reason = f"{STAT_LABELS.get(stat, stat)} suits this champion"
                elif stat in DEFENSIVE_FLOOR:
                    reason = "survival: the other shards do not suit this champion"
                else:
                    reason = "this champion's build does not use it"
                if (taken or {}).get(stat) and own >= OFF_BUILD_SHARE:
                    reason += f" (already {int(taken[stat])} taken)"
            parts.append((part, stat, reason))
        score = min(10.0, sum(p for p, _, _ in parts))
        _, stat, reason = max(parts, key=lambda p: (p[0], p[1]))
        tier = next((t for t, cut in _TIER_CUTS if score >= cut), "E")
        out.append({"id": shard.get("id"), "stat": stat, "score": round(score, 1),
                    "raw": score, "tier": tier, "rank": None, "level": "estimate",
                    "reason": reason})
    ranked = sorted((r for r in out if r["score"] is not None),
                    key=lambda r: (-r["raw"], str(r["id"])))
    for r in out:
        r.pop("raw", None)
    for pos, row in enumerate(ranked, start=1):
        row["rank"] = pos
    return ranked + [r for r in out if r["score"] is None]


def top_stats(demand: dict[str, float], n: int = 5) -> list[str]:
    return [s for s, _ in sorted(demand.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]
