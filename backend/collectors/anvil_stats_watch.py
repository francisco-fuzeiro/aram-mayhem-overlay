"""Which Stat Anvil shard the player took, read from the game's own stat numbers.

Ported from DeepARAM's ``apps/desktop/src-tauri/src/anvil.rs`` (MIT, Nico Thomas;
see THIRD_PARTY_NOTICES.md). The shard table is ours: the patch-pinned
catalogue in ``data/anvils/stat_anvils_<patch>.json``.

Each poll gives gold, inventory, level and ``championStats`` (Live Client
Data). With inventory and level unchanged:

* gold down by ~750 per anvil -> a shop anvil was bought;
* gold down by ~500 -> an elixir, whose stat jump is not a shard;
* a stat jump that holds for two polls while an anvil screen can be open
  (dead, anvil just bought, anvil popup seen) -> the shard that best explains it.

This only confirms or corrects the cursor-inferred pick; it never opens a
popup or scores anything by itself.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

PRICE = 750.0
ELIXIR = 500.0

# Our catalogue's stat names -> (championStats field, exact amount?)
_FIELD: dict[str, tuple[str, bool]] = {
    "ap": ("abilityPower", True),
    "ad": ("attackDamage", True),
    "hp": ("maxHealth", True),
    "armor": ("armor", True),
    "mr": ("magicResist", True),
    "ah": ("abilityHaste", True),
    "lethality": ("physicalLethality", True),
    "mpen": ("magicPenetrationFlat", True),
    "as": ("attackSpeed", False),
    "crit": ("critChance", False),
    "crit_damage": ("critDamage", False),
    "omnivamp": ("omnivamp", False),
    "armor_pen_pct": ("armorPenetrationPercent", False),
    "mpen_pct": ("magicPenetrationPercent", False),
    "tenacity": ("tenacity", False),
    "heal_shield": ("healShieldPower", False),
}
# Percent shards: field and share of the current value (15 -> 0.15)
_PCT: dict[str, str] = {"hp_pct": "maxHealth", "ms": "moveSpeed"}

STABLE = (
    "abilityHaste", "abilityPower", "armor", "armorPenetrationPercent",
    "attackDamage", "attackSpeed", "critChance", "critDamage",
    "healShieldPower", "magicPenetrationFlat", "magicPenetrationPercent",
    "magicResist", "maxHealth", "moveSpeed", "omnivamp", "physicalLethality",
    "tenacity",
)


@dataclass(frozen=True)
class Shard:
    id: str
    want: tuple[tuple[str, float | None], ...]
    pct: tuple[tuple[str, float], ...]
    span: tuple[tuple[str, float, float], ...]


def shards_from_catalog(entries: Iterable[tuple[str, Mapping[str, float]]]) -> list[Shard]:
    out: list[Shard] = []
    for shard_id, stats in entries:
        want: list[tuple[str, float | None]] = []
        pct: list[tuple[str, float]] = []
        span: list[tuple[str, float, float]] = []
        for stat, n in stats.items():
            if stat in _PCT:
                pct.append((_PCT[stat], float(n) / 100.0))
                continue
            mapped = _FIELD.get(stat)
            if mapped is None:  # size, omnivamp_ranged: not in championStats
                continue
            name, exact = mapped
            want.append((name, float(n) if exact else None))
            if name == "attackSpeed":
                # bonus AS shows times the champion's AS ratio (0.6-0.8); the
                # API reports it as a fraction, the catalogue in percent
                share = float(n) / 100.0
                span.append((name, 0.4 * share, 1.1 * share))
        out.append(Shard(str(shard_id), tuple(want), tuple(pct), tuple(span)))
    return out


def fit(s: Shard, d: Mapping[str, float], before: Mapping[str, float]) -> int:
    """0 = the jump does not fit; more = more of it explained (exact numbers count most)."""
    if not s.want and not s.pct:
        return 0
    score = 0
    for f, n in s.want:
        x = d.get(f, 0.0)
        if n is not None:
            # AP/HP amplifiers (Deathcap, Overgrowth) scale a shard up, never down
            if 0.95 * n <= x <= 1.45 * n + 1.0:
                score += 3
            else:
                return 0
        elif x > 1e-6:
            score += 1
        else:
            return 0
    for f, lo, hi in s.span:
        x = d.get(f, 0.0)
        if x < lo or x > hi:
            return 0
    for f, n in s.pct:
        x = d.get(f, 0.0)
        b = max(before.get(f, 0.0), 1.0)
        if x / b < 0.8 * n or x / b > 1.3 * n:
            return 0
        score += 2
    return score


def name_jump(shards: Iterable[Shard], d: Mapping[str, float],
              before: Mapping[str, float]) -> Shard | None:
    best: tuple[int, Shard] | None = None
    for s in shards:
        n = fit(s, d, before)
        if n > 0 and (best is None or n > best[0]):
            best = (n, s)
    return best[1] if best else None


def elixir_kind(d: Mapping[str, float]) -> str:
    up = lambda k: d.get(k, 0.0) > 1e-6  # noqa: E731
    if up("attackDamage"):
        return "wrath"
    if up("abilityPower"):
        return "sorcery"
    if up("maxHealth") or up("tenacity"):
        return "iron"
    return "elixir"


def stable_stats(champion_stats: Mapping[str, float]) -> dict[str, float]:
    return {k: float(champion_stats[k]) for k in STABLE
            if isinstance(champion_stats.get(k), (int, float))}


@dataclass(frozen=True)
class Seen:
    kind: str            # "bought" | "took" | "elixir"
    value: str | int     # anvils bought, shard id, or elixir kind
    jump: Mapping[str, float] = field(default_factory=dict)


class AnvilStatsWatch:
    def __init__(self, shards: list[Shard]):
        self.shards = shards
        self.reset()

    def reset(self) -> None:
        self._gold: float | None = None
        self._items: tuple = ()
        self._level = 0
        self._base: dict[str, float] | None = None
        self._pending: dict[str, float] | None = None
        self._elixir = False

    def tick(self, gold: float, items: Iterable, level: int,
             stats: Mapping[str, float], open_: bool) -> list[Seen]:
        out: list[Seen] = []
        stats = stable_stats(stats)
        # the game's empty answer (loading, respawn frame) is never the baseline
        if stats.get("maxHealth", 0.0) <= 0.0:
            return out
        items_t = tuple(sorted(str(i) for i in items))
        same = items_t == self._items and level == self._level
        if self._gold is not None and same:
            drop = self._gold - gold  # gold keeps trickling in
            n = round(drop / PRICE)
            if n >= 1 and n * PRICE - 50.0 <= drop <= n * PRICE + 5.0:
                out.append(Seen("bought", int(n)))
            elif ELIXIR - 50.0 <= drop <= ELIXIR + 5.0:
                self._elixir = True
        self._gold = float(gold)
        if not same or self._base is None:
            self._items, self._level = items_t, level
            self._base, self._pending = stats, None
            return out
        base = self._base
        d = {k: v - base.get(k, v) for k, v in stats.items()
             if abs(v - base.get(k, v)) > 1e-6}
        if not d:
            self._pending = None
            return out
        if self._pending == stats:  # held two polls: a lasting change
            if self._elixir:
                self._elixir = False
                out.append(Seen("elixir", elixir_kind(d), d))
            elif open_:
                s = name_jump(self.shards, d, base)
                if s is not None:
                    out.append(Seen("took", s.id, d))
            self._base, self._pending = stats, None
        else:
            self._pending = stats
        return out
