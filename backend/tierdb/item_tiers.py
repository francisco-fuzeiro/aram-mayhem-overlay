"""Per-champion item tier lists and reference builds (design: DESENHO_ITENS_BUILDS_ANVILS).

Measured inputs come from AramHex equipment tables: finished items held at
game end (with their own champion denominator), Boots-typed holdings, and the
ordered first-three-legendary cores. Win-rate deltas are biased by game length
(items that finish late only appear in long games), so they only order items
within a champion, are shrunk to the champion's own equipment baseline and
share the score with core-build presence and stat fit:

    S = 10 * (0.50 * pct(ΔWR) + 0.30 * pct(core presence) + 0.20 * pct(fit))

Missing components redistribute their weight. Items below 2 % of the
champion's games (or 200 games) are not measured: they fall back to a
heuristic level ranked by fit only and capped at tier A. Nothing here is
exported except tier, rank, tie group, level and confidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

import numpy as np

from backend.tierdb.augment_tiers import TIER_ORDER, _logit, _midrank_cdf

ITEM_LEVELS = ("champion", "heuristic")
ITEM_LEVEL_CAP = {"champion": "OP", "heuristic": "A"}
ITEM_LEVEL_CONFIDENCE = {"champion": "high", "heuristic": "heuristic"}


@dataclass(frozen=True)
class ItemTierConfig:
    k_win: float = 300.0
    min_share: float = 0.02
    min_games: int = 200
    min_core_pick: float = 0.05
    # Field test 23/11 (Kha'Zix): 35/173 champions have no core >= 5 % pick (their
    # builds are spread over many variants), so the build fell back to item win
    # rate alone and rushed Death's Dance. The source's top cores are still the
    # most-played builds: use them when they have this many games.
    min_core_games_fallback: int = 5000
    draws: int = 300
    seed: int = 20261125
    tie_probability: float = 0.75
    percentiles: dict = field(default_factory=lambda: {
        "OP": 97, "S": 85, "A": 65, "B": 40, "C": 20, "D": 7})
    # Owner 30/11 (OP.GG review, change 3): an item's win rate mostly measures
    # the game state it is bought in (Endless Hunger wins on 92 % of champions,
    # Thornmail loses on 95 %), so the list is ordered by how often the
    # champion's players finish the item; win rate is a tie-breaker (<= 20 %).
    weights: dict = field(default_factory=lambda: {"share": 60, "core": 20, "win": 20})
    # Style builds (owner 30/11, changes 2-5).
    style_min_share: float = 0.15   # a style gets its own build from 15 % of items
    slot_min_share: float = 0.10    # slots 4-6: items in >= 10 % of the games
    slot_win_weight: float = 0.20   # win rate weight when ordering slots 4-6
    core_min_games: int = 100
    archetypes: bool = True         # owner 15/12 (B4): hybrid / bruiser styles


@dataclass(frozen=True)
class ItemTierRow:
    champion_id: str
    item_id: str
    kind: str  # final | boots
    score: float | None
    score_p20: float | None
    score_p80: float | None
    rank: int | None
    tie_group: int | None
    tier: str | None
    level: str
    confidence: str


@dataclass(frozen=True)
class ReferenceBuild:
    champion_id: str
    items: tuple[str, ...]
    sources: tuple[str, ...]  # core | tier | stat
    boots: str | None


def _shrunk(wins: float, games: float, p0: float, k: float) -> float:
    return (wins + k * p0) / (games + k)


def _merge(rows: dict, canonical: Callable[[str], str], eligible) -> dict:
    out: dict[str, list[int]] = {}
    for raw, (wins, games) in rows.items():
        iid = canonical(str(raw))
        if eligible is not None and iid not in eligible:
            continue
        acc = out.setdefault(iid, [0, 0])
        acc[0] += int(wins)
        acc[1] += int(games)
    return out


def _tier(score: float, p20: float, thresholds: dict, level: str) -> str:
    tier = "E"
    for name in TIER_ORDER[:-1]:
        if score >= thresholds[name] and (name != "OP" or p20 >= thresholds[name]):
            tier = name
            break
    cap = ITEM_LEVEL_CAP[level]
    return TIER_ORDER[max(TIER_ORDER.index(tier), TIER_ORDER.index(cap))]


def _score_one(champion: str, kind: str, base: tuple[int, int], items: dict,
               cores: list, fit: dict, config: ItemTierConfig, rng,
               extra_ids: Iterable[str], all_cores: list | None = None):
    """Score draws for one champion and one list (finals or boots)."""
    base_w, base_n = base
    p0 = (base_w + 1.0) / (base_n + 2.0)
    if kind == "final" and all_cores:
        # Owner 30/11 (change 5): AramHex's finished-item table has no
        # Muramana / Seraph's / Fimbulwinter, so Manamune, Archangel's and
        # Winter's Approach only count when they never transformed (short or
        # lost games). Where the item shows up more often in the cores (first
        # three items) than at game end, the core games measure it.
        items = dict(items)
        core_wg: dict[str, list[int]] = {}
        for core_items, w, g, _p in all_cores:
            for iid in set(core_items):
                acc = core_wg.setdefault(iid, [0, 0])
                acc[0] += int(w or 0)
                acc[1] += int(g or 0)
        for iid, (w, g) in core_wg.items():
            if iid in items and g > items[iid][1]:
                items[iid] = (w, g)
    measured = {iid: wg for iid, wg in items.items()
                if wg[1] >= config.min_games and base_n and wg[1] / base_n >= config.min_share}
    presence: dict[str, float] = {}
    core_games: dict[str, int] = {}
    if kind == "final":
        for core_items, _w, games, _p in all_cores or cores:
            for iid in set(core_items):
                core_games[iid] = core_games.get(iid, 0) + int(games or 0)
        for core_items, wins, games, pick in cores:
            weight = (pick or 0.0) * _shrunk(wins, games, p0, config.k_win)
            for iid in set(core_items):
                presence[iid] = presence.get(iid, 0.0) + weight
    weights = dict(config.weights)
    if kind != "final" or not presence:
        weights.pop("core", None)
    ids = sorted(set(items) | set(extra_ids))
    fit_known = {i: fit.get((champion, i)) for i in ids}
    if all(v is None for v in fit_known.values()):
        weights.pop("fit", None)
    if not base_n:
        weights.pop("share", None)
    result = {}
    meas_ids = sorted(measured)
    if meas_ids:
        a = np.array([measured[i][0] + config.k_win * p0 for i in meas_ids])
        b = np.array([measured[i][1] - measured[i][0] + config.k_win * (1 - p0) for i in meas_ids])
        median = _logit(a / (a + b)) - _logit(p0)
        draws = _logit(rng.beta(a[:, None], b[:, None], size=(len(meas_ids), config.draws))) \
            - _logit(p0)
        ref_sorted = np.sort(median)
        z_win = np.stack([_midrank_cdf(np.sort(draws[:, d]), draws[:, d])
                          for d in range(config.draws)], axis=1)
        pres = np.array([presence.get(i, 0.0) for i in meas_ids])
        z_core = _midrank_cdf(np.sort(pres), pres) if "core" in weights else None
        fits = np.array([fit_known.get(i) if fit_known.get(i) is not None else 0.5
                         for i in meas_ids])
        z_fit = _midrank_cdf(np.sort(fits), fits) if "fit" in weights else None
        z_share = None
        if "share" in weights:
            shares = np.array([max(measured[i][1], core_games.get(i, 0)) / base_n
                               for i in meas_ids])
            z_share = _midrank_cdf(np.sort(shares), shares)
        total = sum(weights.values())
        score_draws = weights["win"] * z_win
        if z_share is not None:
            score_draws = score_draws + weights["share"] * z_share[:, None]
        if z_core is not None:
            score_draws = score_draws + weights["core"] * z_core[:, None]
        if z_fit is not None:
            score_draws = score_draws + weights["fit"] * z_fit[:, None]
        score_draws = 10.0 * score_draws / total
        del ref_sorted
        for idx, iid in enumerate(meas_ids):
            result[iid] = ("champion", score_draws[idx])
    # Heuristic level: unmeasured items, ranked by fit only (capped at A).
    rest = [i for i in ids if i not in measured]
    if rest:
        fits = np.array([fit_known.get(i) if fit_known.get(i) is not None else 0.0
                         for i in rest])
        z = _midrank_cdf(np.sort(fits), fits) if len(rest) > 1 else np.array([0.5])
        for idx, iid in enumerate(rest):
            # Heuristic items stay below measured ones of equal fit.
            result[iid] = ("heuristic", np.full(config.draws, 10.0 * 0.5 * z[idx]))
    return result


def _rank(scored: dict, config: ItemTierConfig):
    ids = sorted(scored, key=lambda i: (-float(np.median(scored[i][1])), i))
    groups, group, leader = {}, 0, None
    for pos, iid in enumerate(ids, start=1):
        cur = scored[iid][1]
        # Tied = not distinguishable from the group's first item.
        if leader is None or float(np.mean(leader > cur)) >= config.tie_probability:
            group, leader = pos, cur
        groups[iid] = (pos, group)
    return ids, groups


def build_item_tiers(
    data: dict[str, dict],
    config: ItemTierConfig = ItemTierConfig(),
    *,
    eligible: set[str] | None = None,
    boots_eligible: set[str] | None = None,
    canonical: Callable[[str], str] | None = None,
    fit: dict[tuple[str, str], float] | None = None,
) -> list[ItemTierRow]:
    """Item and boots tiers per champion.

    ``data[champion]`` = {"base": (wins, games), "finals": {item: (wins, games)},
    "boots": {...}, "boots_base": (wins, games), "cores": [(items, wins, games, pick)]}.
    ``eligible`` (canonical ids) comes from the verified item pool; without it
    only observed items are listed. Eligible items without data are listed at
    the heuristic level so every recommendable item has a place.
    """
    canonical = canonical or (lambda x: x)
    fit = fit or {}
    rng = np.random.default_rng(config.seed)
    scored: dict[tuple[str, str], dict] = {}
    for champion in sorted(data):
        d = data[champion]
        finals = _merge(d.get("finals", {}), canonical, eligible)
        boots = _merge(d.get("boots", {}), canonical, boots_eligible)
        every_core = [(tuple(canonical(i) for i in items), w, g, pick)
                      for items, w, g, pick in d.get("cores", [])]
        cores = [c for c in every_core if (c[3] or 0) >= config.min_core_pick]
        scored[(champion, "final")] = _score_one(
            champion, "final", d.get("base", (0, 0)), finals, cores, fit, config, rng,
            eligible or (), all_cores=every_core)
        scored[(champion, "boots")] = _score_one(
            champion, "boots", d.get("boots_base", d.get("base", (0, 0))), boots, [], fit,
            config, rng, boots_eligible or ())
    reference = np.array(sorted(float(np.median(s)) for sc in scored.values()
                                for level, s in sc.values() if level == "champion"))
    thresholds = ({t: float(np.percentile(reference, p)) for t, p in config.percentiles.items()}
                  if len(reference) else {t: 10.0 for t in config.percentiles})
    rows: list[ItemTierRow] = []
    for (champion, kind), sc in scored.items():
        ids, groups = _rank(sc, config)
        for iid in ids:
            level, draws = sc[iid]
            med = float(np.median(draws))
            p20, p80 = (float(np.percentile(draws, q)) for q in (20, 80))
            rank, group = groups[iid]
            rows.append(ItemTierRow(
                champion_id=champion, item_id=iid, kind=kind, score=round(med, 4),
                score_p20=round(p20, 4), score_p80=round(p80, 4), rank=rank,
                tie_group=group, tier=_tier(med, p20, thresholds, level), level=level,
                confidence=ITEM_LEVEL_CONFIDENCE[level]))
    return rows


def damage_kind_from_tags(tags) -> str | None:
    """"ap" for SpellDamage without Damage, "ad" for Damage without SpellDamage."""
    tags = set(tags or ())
    if "SpellDamage" in tags and "Damage" not in tags:
        return "ap"
    if "Damage" in tags and "SpellDamage" not in tags:
        return "ad"
    return None


def reference_build(
    champion: str,
    cores: list,
    rows: list[ItemTierRow],
    *,
    config: ItemTierConfig = ItemTierConfig(),
    size: int = 6,
    conflicts: Callable[[str, str], bool] | None = None,
    canonical: Callable[[str], str] | None = None,
    required: dict[str, set[str]] | None = None,
    damage_kind: Callable[[str], str | None] | None = None,
) -> ReferenceBuild:
    """Slots 1-3 from the best measured core (order kept), 4-6 from item tiers.

    `required` = {stat: items giving it} for stats the champion's players build
    in most games (field test 23/11: a Master Yi build with no attack speed).
    If none of the six gives such a stat, the last tier slot is replaced by the
    best-ranked item that does (source "stat"); core slots are never touched.

    `damage_kind(item) -> "ap" | "ad" | None`: field 14/12 (Nasus: an AP core
    of Blackfire/Liandry/Rylai, then Shojin/Endless Hunger/Trinity from the
    overall item ranks): when two or more core items share a damage kind, the
    tier and stat slots skip items of the other kind. Core items are kept
    (Rite of Ruin is the most bought Yasuo item: 850k games, 64%).
    """
    canonical = canonical or (lambda x: x)
    conflicts = conflicts or (lambda a, b: False)
    mine = [r for r in rows if r.champion_id == champion]
    finals = sorted((r for r in mine if r.kind == "final"), key=lambda r: r.rank or 10**6)
    allowed = {r.item_id for r in finals}
    boots = sorted((r for r in mine if r.kind == "boots"), key=lambda r: r.rank or 10**6)
    items: list[str] = []
    sources: list[str] = []

    def fits(iid):
        return iid in allowed and iid not in items and not any(conflicts(iid, o) for o in items)

    best, best_value = None, -1.0
    total_w = sum(w for _, w, _, _ in cores) or 0
    total_g = sum(g for _, _, g, _ in cores) or 0
    p0 = (total_w + 1.0) / (total_g + 2.0)
    usable = [c for c in cores if (c[3] or 0) >= config.min_core_pick]
    if not usable:
        usable = [c for c in cores if (c[2] or 0) >= config.min_core_games_fallback]
    for core_items, wins, games, pick in usable:
        value = _shrunk(wins, games, p0, config.k_win)
        if value > best_value:
            best, best_value = tuple(canonical(i) for i in core_items), value
    for iid in best or ():
        if len(items) < size and fits(iid):
            items.append(iid)
            sources.append("core")
    kinds = [damage_kind(i) for i in items] if damage_kind else []
    style = ("ap" if kinds.count("ap") >= 2 and kinds.count("ap") > kinds.count("ad")
             else "ad" if kinds.count("ad") >= 2 and kinds.count("ad") > kinds.count("ap")
             else None)
    other = {"ap": "ad", "ad": "ap"}.get(style)

    def off_style(iid):
        return other is not None and damage_kind(iid) == other

    for row in finals:
        if len(items) >= size:
            break
        if fits(row.item_id) and not off_style(row.item_id):
            items.append(row.item_id)
            sources.append("tier")
    for stat, givers in sorted((required or {}).items()):
        if any(i in givers for i in items) or "tier" not in sources:
            continue
        slot = len(sources) - 1 - sources[::-1].index("tier")
        rest = items[:slot] + items[slot + 1:]
        pick = next((r.item_id for r in finals if r.item_id in givers
                     and r.item_id not in rest and not off_style(r.item_id)
                     and not any(conflicts(r.item_id, o) for o in rest)), None)
        if pick is not None:
            items[slot], sources[slot] = pick, "stat"
    return ReferenceBuild(champion, tuple(items), tuple(sources),
                          boots[0].item_id if boots else None)


# --- Style builds (owner 30/11, OP.GG review changes 2, 3 and 5) -------------

GLUTTONOUS_GREAVES = "3008"
SORCERERS_SHOES = "3020"


def default_boots(played: dict, reference: list, role: str, kind_of) -> str | None:
    """Owner 14/12: the champion's default boots, before the enemy rules.

    The most played boots, except: Gluttonous Greaves is never the default
    (CN favourite, rarely first elsewhere), and an AP build on a non-support
    takes Sorcerer's Shoes when they are played on the champion. Mercury's /
    Steelcaps still replace them live on heavy CC or physical damage.
    """
    if not played:
        return None
    order = sorted(played, key=lambda i: (-played[i], i))
    ap = sum(kind_of(i) == "ap" for i in reference) >= 3
    if ap and (role or "").lower() != "support" and SORCERERS_SHOES in played:
        return SORCERERS_SHOES
    rest = [i for i in order if i != GLUTTONOUS_GREAVES]
    return rest[0] if rest else order[0]


STYLES = ("ap", "ad", "tank")
# Bought in answer to the enemy team, so their win rate and share describe the
# match, not the champion: never in the measured build, only via the
# situational rules (owner 30/11, change 3).
REACTIVE_ITEMS = frozenset({
    "3075",  # Thornmail
    "3076",  # Bramble Vest
    "3143",  # Randuin's Omen
    "2504",  # Kaenic Rookern
    "3139",  # Mercurial Scimitar
    "3156",  # Maw of Malmortius
    "3102",  # Banshee's Veil
    "3033",  # Mortal Reminder
    "3165",  # Morellonomicon
    "6609",  # Chempunk Chainsword
    "3123",  # Executioner's Calling
    "3916",  # Oblivion Orb
})
# Tear items: kept in the build when the core has them (owner 30/11, change 5).
TEAR_ITEMS = frozenset({"3004", "3003", "3119", "3042", "3040", "3121"})


def item_style(types) -> str | None:
    """'ap', 'ad' or 'tank' from AramHex item type tags; None for utility."""
    t = set(types or ())
    if "SpellDamage" in t:
        # Hybrids (Guinsoo's, Statikk Shiv, Gunblade, Rite of Ruin) fit both.
        return None if t & {"Damage", "CriticalStrike"} else "ap"
    if t & {"Damage", "CriticalStrike", "AttackSpeed", "ArmorPenetration"}:
        return "ad"
    if t & {"Health", "Armor", "SpellBlock", "MagicResist"}:
        return "tank"
    return None


@dataclass(frozen=True)
class StyleBuild:
    style: str
    share: float
    items: tuple[str, ...]
    sources: tuple[str, ...]  # core | share | stat


def _style_ok(style: str, item_s: str | None) -> bool:
    if style == "tank":
        return item_s in ("tank", None)
    return item_s in (style, "tank", None)


def style_builds(
    champion: str,
    data: dict,
    rows: list[ItemTierRow],
    types: dict[str, tuple],
    *,
    config: ItemTierConfig = ItemTierConfig(),
    conflicts: Callable[[str, str], bool] | None = None,
    canonical: Callable[[str], str] | None = None,
    required: dict[str, set[str]] | None = None,
    size: int = 6,
) -> tuple[str | None, dict[str, StyleBuild]]:
    """(default style, {style: build}) for one champion.

    Owner 30/11: the build follows the style most played on the champion
    (AP / AD / tank, by the share of finished items), and every style played
    in >= 15 % of the items gets its own build so the overlay can switch when
    the match says so (augments, quests, purchases). Slots 1-3: the most played
    core of that style. Then items finished in >= 10 % of the games, ordered by
    that share with win rate as a <= 20 % tie-breaker; reactive items never.
    """
    canonical = canonical or (lambda x: x)
    conflicts = conflicts or (lambda a, b: False)
    base_w, base_n = data.get("base") or (0, 0)
    if not base_n:
        return None, {}
    allowed = {r.item_id for r in rows if r.champion_id == champion and r.kind == "final"}
    finals: dict[str, list[int]] = {}
    for raw, (w, g) in (data.get("finals") or {}).items():
        iid = canonical(str(raw))
        if iid in allowed:
            acc = finals.setdefault(iid, [0, 0])
            acc[0] += int(w)
            acc[1] += int(g)
    cores = [(tuple(canonical(i) for i in items), w, g, pick)
             for items, w, g, pick in data.get("cores") or []]
    core_wg: dict[str, list[int]] = {}
    for items, w, g, _p in cores:
        for iid in set(items):
            acc = core_wg.setdefault(iid, [0, 0])
            acc[0] += int(w or 0)
            acc[1] += int(g or 0)
    for iid, (w, g) in core_wg.items():  # Tear items: see _score_one
        if iid in finals and g > finals[iid][1]:
            finals[iid] = [w, g]
    share = {i: g / base_n for i, (_w, g) in finals.items()}
    p0 = (base_w + 1.0) / (base_n + 2.0)
    dwr = {i: _shrunk(w, g, p0, config.k_win) - p0 for i, (w, g) in finals.items()}
    styles_of = {i: item_style(types.get(i, ())) for i in finals}
    totals = {s: sum(share[i] for i in finals if styles_of[i] == s) for s in STYLES}
    total = sum(totals.values())
    if not total:
        return None, {}
    style_share = {s: v / total for s, v in totals.items()}
    default = max(STYLES, key=lambda s: (style_share[s], -STYLES.index(s)))
    kept = [s for s in STYLES if style_share[s] >= config.style_min_share or s == default]

    def pct(values: dict) -> dict:
        order = sorted(values, key=lambda i: values[i])
        n = len(order)
        return {i: (k + 0.5) / n for k, i in enumerate(order)} if n else {}

    out: dict[str, StyleBuild] = {}
    for style in kept:
        items: list[str] = []
        sources: list[str] = []

        def fits(iid):
            return (iid in allowed and iid not in items
                    and not any(conflicts(iid, o) for o in items))

        mine = [c for c in cores
                if sum(styles_of.get(i, item_style(types.get(i, ()))) == style
                       for i in c[0]) >= 2 and (c[2] or 0) >= config.core_min_games]
        if mine:
            best = max(mine, key=lambda c: (c[2], c[0]))
            for iid in best[0]:
                if len(items) < min(3, size) and fits(iid):
                    items.append(iid)
                    sources.append("core")
        cand = [i for i in finals if i not in REACTIVE_ITEMS
                and _style_ok(style, styles_of[i]) and i not in items]
        w = config.slot_win_weight
        # Without a core of the style, its own items come first (an AD build
        # must not open with three tank items because tanks buy more).
        own = sorted((i for i in cand if styles_of[i] == style),
                     key=lambda i: (-share[i], i))
        for iid in own:
            if sum(styles_of.get(i) == style for i in items) >= min(3, size):
                break
            if fits(iid):
                items.append(iid)
                sources.append("share")
        for floor in (config.slot_min_share, 0.03, 0.0):
            pool = [i for i in cand if share[i] >= floor]
            ps, pw = pct({i: share[i] for i in pool}), pct({i: dwr[i] for i in pool})
            for iid in sorted(pool, key=lambda i: (-((1 - w) * ps[i] + w * pw[i]), i)):
                if len(items) >= size:
                    break
                if fits(iid):
                    items.append(iid)
                    sources.append("share")
            if len(items) >= size:
                break
        if len(items) < size:  # thin data: the champion's tier order, same style
            ranked = sorted((r for r in rows if r.champion_id == champion
                             and r.kind == "final"), key=lambda r: r.rank or 10**6)
            for r in ranked:
                if len(items) >= size:
                    break
                s_ = styles_of.get(r.item_id, item_style(types.get(r.item_id, ())))
                if (r.item_id not in REACTIVE_ITEMS and _style_ok(style, s_)
                        and fits(r.item_id)):
                    items.append(r.item_id)
                    sources.append("tier")
        for stat, givers in sorted((required or {}).items()):
            if style != "ad" or any(i in givers for i in items) or "share" not in sources:
                continue
            slot = len(sources) - 1 - sources[::-1].index("share")
            rest = items[:slot] + items[slot + 1:]
            pick = max((i for i in cand if i in givers and i not in rest
                        and not any(conflicts(i, o) for o in rest)),
                       key=lambda i: (share[i], i), default=None)
            if pick is not None:
                items[slot], sources[slot] = pick, "stat"
        if items:
            out[style] = StyleBuild(style, round(style_share[style], 4),
                                    tuple(items), tuple(sources))
    if default not in out:
        default = next(iter(out), None)
    if config.archetypes:
        default = _archetype_builds(out, default, cores, finals, share, dwr, styles_of, types,
                                    allowed, conflicts, config, size)
    return default, out


# Owner 15/12 (B4, playaram.gg comparison): AD / AP / tank split hybrid builds
# in three (Trundle 34/36/30 %, Xin Zhao 36/37/27 %) and the AP third won by
# 1-2 pp. Two archetypes read from the most played cores fix that:
# * hybrid: the core has an AP item with attack speed, on-hit or AD
#   (Statikk Shiv, Dusk and Dawn, Nashor's, Guinsoo's, Gunblade);
# * bruiser: the core mixes damage (AD or AP) with tank items.
# They are extra styles: ap / ad / tank stay for in-match switching.
ARCHETYPES = ("hybrid", "bruiser")


def hybrid_item(types) -> bool:
    t = set(types or ())
    # Mana-regen items are enchanter items (Ardent Censer), never hybrids.
    return ("SpellDamage" in t and bool(t & {"AttackSpeed", "Damage", "CriticalStrike"})
            and "ManaRegen" not in t)


def core_archetype(items, styles_of, types) -> str:
    kinds = [styles_of.get(i, item_style(types.get(i, ()))) for i in items]
    if any(hybrid_item(types.get(i, ())) for i in items):
        return "hybrid"
    damage = [k for k in kinds if k in ("ad", "ap")]
    tanks = [i for i, k in zip(items, kinds)
             if k == "tank" and "ManaRegen" not in set(types.get(i, ()))]
    if tanks and damage:
        return "bruiser"
    return max(STYLES, key=lambda s: (kinds.count(s), -STYLES.index(s)))


def _archetype_builds(out, default, cores, finals, share, dwr, styles_of, types, allowed,
                      conflicts, config, size):
    played = [(items, g) for items, _w, g, _p in cores if (g or 0) >= config.core_min_games]
    total = sum(g for _i, g in played)
    if not total:
        return default
    by_kind: dict[str, float] = {}
    best: dict[str, tuple] = {}
    for items, g in played:
        kind = core_archetype(items, styles_of, types)
        by_kind[kind] = by_kind.get(kind, 0.0) + g / total
        if kind not in best or g > best[kind][1]:
            best[kind] = (items, g)
    for kind in ARCHETYPES:
        if by_kind.get(kind, 0.0) < config.style_min_share:
            continue
        core = best[kind][0]
        items: list[str] = []
        sources: list[str] = []

        def fits(iid):
            return (iid in allowed and iid not in items
                    and not any(conflicts(iid, o) for o in items))
        for iid in core:
            if len(items) < min(3, size) and fits(iid):
                items.append(iid)
                sources.append("core")
        # Fill with the core's own damage kind (plus tank and hybrids): an AD
        # crit core with Statikk Shiv (Senna) must not pull support AP items.
        damage = {styles_of.get(i) for i in core if not hybrid_item(types.get(i, ()))}
        damage &= {"ad", "ap"}
        ok = (damage or {"ad", "ap"}) | {"tank", None}
        w = config.slot_win_weight
        pool = [i for i in finals if i not in REACTIVE_ITEMS and styles_of.get(i) in ok
                and share[i] >= 0.03]
        order = sorted(pool, key=lambda i: (-((1 - w) * share[i] + w * max(dwr[i], 0) * 10), i))
        for iid in order:
            if len(items) >= size:
                break
            if fits(iid):
                items.append(iid)
                sources.append("share")
        if len(items) >= min(4, size):
            out[kind] = StyleBuild(kind, round(by_kind[kind], 4), tuple(items), tuple(sources))
    # The default follows the most played kind of core when it is an archetype.
    top = max(by_kind, key=lambda k: by_kind[k])
    if top in ARCHETYPES and top in out:
        return top
    return default
