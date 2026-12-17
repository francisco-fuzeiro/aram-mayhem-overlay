"""Per-champion augment tier lists (design: docs/plans/DESENHO_TIERDB_2026-11-23.md §4).

All empirical values are deltas against the champion's own baseline. For a
champion ``c`` and augment ``a``:

* baseline ``p0`` = win rate of ``c`` in games *without* ``a``;
* posterior ``Beta(w + k*p0, g - w + k*(1 - p0))`` shrinks small samples to
  the baseline (``k = 300``, AramHex's own recommendation; calibrate in F7);
* ``ΔWR = logit(p) - logit(p0)``.

Levels (decided fallback): champion+augment (max OP) -> role+augment (max S)
-> global augment (max S) -> curated heuristic (max A) -> no data. Levels
blend smoothly with ``w_j = n_j / (n_j + k_j)``; the level shown is the one
with the largest effective weight. Each component is mapped to [0, 1] by a
mid-rank empirical CDF within ``rarity x patch x level``; missing components
have their weight redistributed; without ΔWR a level is unavailable.

Uncertainty is propagated by Monte-Carlo draws with a fixed seed, so runs are
reproducible. Nothing here is shown to users except tier, rank, tie group,
level and confidence.
"""
from __future__ import annotations

import json
from pathlib import Path
from dataclasses import dataclass, field

import numpy as np

TIER_ORDER = ("OP", "S", "A", "B", "C", "D", "E")
LEVELS = ("champion", "role", "global", "curated", "borrowed")
# "borrowed": no game of this augment on this champion; the score only comes
# from the class/global/curated levels. Owner decision 24/11 (OP.GG check):
# such augments rank after every augment with champion games. Owner 14/12
# ("ability augments are among the best on OP.GG but we show E"): their tier
# comes from the class/global effect placed in the champion's list, at most C
# (owner 14/12, second pass: 0 games in 15M matches and never in the OP.GG
# top 3 of the 50 most played champions; a kit affinity may still add one).
LEVEL_CAP = {"champion": "OP", "role": "S", "global": "S", "curated": "A", "borrowed": "C"}
LEVEL_CONFIDENCE = {"champion": "high", "role": "medium", "global": "low", "borrowed": "low",
                    "curated": "heuristic"}


@dataclass(frozen=True)
class AugmentTierConfig:
    k_win: float = 300.0
    k_levels: tuple[float, float, float] = (200.0, 500.0, 1000.0)
    draws: int = 400
    seed: int = 20261123
    tie_probability: float = 0.75
    # Tier lower bounds as percentiles of the patch reference distribution.
    percentiles: dict = field(default_factory=lambda: {
        "OP": 97, "S": 85, "A": 65, "B": 40, "C": 20, "D": 7})
    # Decided 2026-11-23 (win rate >= 50 %, rest proportional).
    weights: dict = field(default_factory=lambda: {
        "win": 50, "combat": 15, "participation": 12,
        "duration": 8, "context": 8, "consistency": 7})
    # Owner 24/11: ARAM is played for performance and fun, so win rate alone
    # can mislead. An augment that is popular on the champion (top share of
    # its games within the rarity) and only slightly negative (>= -floor pp)
    # ranks as neutral instead of sinking. Out-of-sample cost 16.22->16.23:
    # Spearman 0.915 -> 0.914, top-10 ΔWR unchanged. Thresholds decided 24/11 (adjustable after the test).
    # Owner 14/12 (Miss Fortune + Vulnerability at -1.2 pp, 3rd most picked):
    # floor widened to 2 pp; holdout 16.23 -> 16.24 top-10 ΔWR +4.88 pp both ways.
    popular_floor_pp: float = 2.0
    popular_top_share: float = 0.2
    # Owner 14/12 (option 1, judged on the owner's gold set): how often the
    # augment is picked on the champion counts. Effect += pp * ln(games /
    # champion median), the log clipped to +-3; augments picked less than the
    # median use rare_penalty_pp. Gold good>=A 116 -> 153 of 169, bad<=C 1 -> 5
    # of 10; holdout 16.23 -> 16.24 top-10 dWR +4.88 -> +4.05 pp.
    # Owner 15/12: weight 2 (gold 164 -> 166/179, OP.GG top-8 overlap
    # 10 -> 15/30, holdout tau 0.609 -> 0.576).
    popularity_pp: float = 2.0
    rare_penalty_pp: float = 3.0
    # Owner 30/11 (change 6): quests count as "held at game end" only when the
    # match lasted until they paid off, so their measured effect is mostly the
    # match going well (AramHex itself drops one quest for this bias). DOOM
    # and Hand of Baron rank no higher than the first A position (top 15 %
    # of the list is OP/S) until the per-round test of 16.24.
    # Owner 15/12 (DeepARAM D2): simulated performance prior per champion x
    # augment (data/augments/sim_prior.json, scripts/build_sim_prior.py).
    # Effect += sim_pp_per_z * z, clipped to +-sim_cap_pp; only augments with
    # games on the champion. Measured: owner gold 158 -> 158, arammayhem tags
    # 115 -> 116; holdout 16.23 -> 16.24 tau 0.619 -> 0.621, top-5 lead
    # 4.66 -> 4.48 pp. 0 switches it off.
    sim_pp_per_z: float = 0.25
    sim_cap_pp: float = 2.0
    capped_augments: tuple[str, ...] = ("3173", "1389")  # DOOM, Hand of Baron
    capped_top_share: float = 0.15
    # Owner 15/12 (Lux test, card "Sim, aplica o travão"): an augment whose
    # measured effect on the champion (blended ΔWR, before the popularity
    # terms) is <= -brake_pp never ranks above B (first position after the
    # top 30 %), however popular; the overlay keeps it at B or below too.
    # 0 switches it off.
    brake_pp: float = 3.0
    brake_top_share: float = 0.30


@dataclass(frozen=True)
class AugmentTierRow:
    champion_id: str
    augment_id: str
    rarity: str
    score: float | None
    score_p20: float | None
    score_p80: float | None
    rank: int | None
    tie_group: int | None
    tier: str | None
    level: str
    confidence: str
    n_eff: float
    # Owner 24/11: one list per champion across ALL rarities (like the public
    # sites), ordered by the blended ΔWR effect. None = no empirical data.
    rank_all: int | None = None
    # Blended posterior-median ΔWR in percentage points (logit x 25). Local
    # only: the situational score (owner 24/11) adds context to it; the
    # overlay never shows it.
    effect_pp: float | None = None
    # Owner 15/12 (Lux test): measured effect <= -brake_pp; never above B.
    brake: bool = False


def combine_components(z: dict, weights: dict):
    """Weighted 0-10 score of [0, 1] components; missing ones redistribute.

    Returns None when the win component is missing: a level is not scored
    from secondary metrics alone. Works on floats or numpy arrays.
    """
    if z.get("win") is None:
        return None
    present = {k: v for k, v in z.items() if v is not None and k in weights}
    total = sum(weights[k] for k in present)
    return 10.0 * sum(weights[k] * v for k, v in present.items()) / total


def baseline_without(champ_wins: int, champ_games: int, wins: int, games: int) -> float:
    """Champion win rate in games without the augment (falls back to overall)."""
    rest_g, rest_w = champ_games - games, champ_wins - wins
    if rest_g > 0 and 0 <= rest_w <= rest_g:
        p = rest_w / rest_g
    else:
        p = champ_wins / champ_games if champ_games > 0 else 0.5
    return float(min(max(p, 1e-4), 1 - 1e-4))


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def _delta(wins: float, games: float, p0: float, k: float, rng, draws: int):
    """(posterior-median ΔWR, ΔWR draws) for wins/games against baseline p0."""
    a, b = wins + k * p0, (games - wins) + k * (1 - p0)
    median = float(_logit(a / (a + b)) - _logit(p0))
    samples = _logit(rng.beta(a, b, size=draws)) - _logit(p0)
    return median, samples


def _midrank_cdf(reference: np.ndarray, values):
    """Mid-rank empirical CDF: ties sit in the middle, not at the top."""
    lo = np.searchsorted(reference, values, side="left")
    hi = np.searchsorted(reference, values, side="right")
    return (lo + hi) / (2.0 * len(reference))


def _tier_for(score: float, p20: float, thresholds: dict, level: str) -> str:
    tier = "E"
    for name in TIER_ORDER[:-1]:
        if score >= thresholds[name] and (name != "OP" or p20 >= thresholds[name]):
            tier = name
            break
    cap = LEVEL_CAP[level]
    return TIER_ORDER[max(TIER_ORDER.index(tier), TIER_ORDER.index(cap))]


def _popular_floor(champion, augment_ids, effect, pairs, rarity, config) -> dict:
    """Effects (logit) used for the list order, with the popular-floor rule."""
    out = {a: float(effect[(champion, a)]) for a in augment_ids}
    floor = config.popular_floor_pp / 25.0
    if floor <= 0 or config.popular_top_share <= 0:
        return _popularity(champion, augment_ids, out, pairs, config)
    by_rarity: dict[str, list[str]] = {}
    for a in augment_ids:
        if (champion, a) in pairs:
            by_rarity.setdefault(rarity.get(a, ""), []).append(a)
    for augs in by_rarity.values():
        augs.sort(key=lambda a: (-pairs[(champion, a)][1], a))
        for a in augs[:max(1, round(config.popular_top_share * len(augs)))]:
            if -floor <= out[a] < 0:
                out[a] = 0.0
    return _popularity(champion, augment_ids, out, pairs, config)


SIM_PRIOR_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "sim_prior.json"


def _sim_prior() -> dict:
    try:
        return json.loads(SIM_PRIOR_FILE.read_text(encoding="utf-8")).get("champions") or {}
    except (OSError, ValueError):
        return {}


def _apply_sim_prior(champion, out: dict, config, prior: dict | None = None) -> dict:
    """Owner 15/12 (DeepARAM D2): simulated performance term on the list effect."""
    if config.sim_pp_per_z <= 0:
        return out
    z = (prior if prior is not None else _sim_prior()).get(champion) or {}
    cap = config.sim_cap_pp / 25.0
    for a in out:
        if a in z:
            out[a] += max(-cap, min(cap, config.sim_pp_per_z * float(z[a]) / 25.0))
    return out


def _popularity(champion, augment_ids, out, pairs, config) -> dict:
    """Owner 14/12: pick-rate term on the list effect (see AugmentTierConfig)."""
    if config.popularity_pp <= 0 and config.rare_penalty_pp <= 0:
        return out
    games = [pairs[(champion, a)][1] for a in augment_ids if (champion, a) in pairs]
    if not games:
        return out
    med = max(float(np.median(games)), 1.0)
    for a in augment_ids:
        if (champion, a) in pairs:
            lift = float(np.log(max(pairs[(champion, a)][1], 1) / med))
            weight = config.rare_penalty_pp if lift < 0 else config.popularity_pp
            out[a] += weight / 25.0 * max(-3.0, min(3.0, lift))
    return out


def build_augment_tiers(
    champions: dict[str, tuple[int, int]],
    pairs: dict[tuple[str, str], tuple[int, int]],
    rarity: dict[str, str],
    roles: dict[str, str],
    heuristic: dict[tuple[str, str], float | None],
    config: AugmentTierConfig = AugmentTierConfig(),
    style_p0: dict[tuple[str, str], float] | None = None,
) -> tuple[list[AugmentTierRow], dict[str, dict[str, float]]]:
    """Return (rows, thresholds per rarity).

    ``champions``: champion -> (wins, games); ``pairs``: (champion, augment)
    -> (wins, games); ``rarity``: catalog of the patch (every augment listed
    appears for every champion); ``heuristic``: optional curated 0-10 score.
    ``style_p0``: owner 17/12, baseline of a style augment on a champion
    played with both AD and AP items (backend/tierdb/style_baseline.py);
    replaces the champion-level baseline of that pair only.
    """
    style_p0 = style_p0 or {}
    rng = np.random.default_rng(config.seed)
    D = config.draws
    k1, k2, k3 = config.k_levels
    champs = sorted(set(champions) | {c for c, _ in heuristic})

    # Per-pair baseline (games without the augment) and level aggregates.
    p0 = {}
    role_agg: dict[tuple[str, str], list[float]] = {}
    glob_agg: dict[str, list[float]] = {}
    for (c, a), (w, g) in sorted(pairs.items()):
        if c not in champions or a not in rarity or g <= 0:
            continue
        p0[(c, a)] = baseline_without(*champions[c], w, g)
        for agg, key in ((role_agg, (roles.get(c, ""), a)), (glob_agg, a)):
            acc = agg.setdefault(key, [0.0, 0.0, 0.0])
            acc[0] += w
            acc[1] += g
            acc[2] += g * p0[(c, a)]

    def level_stats(agg):
        out = {}
        for key in sorted(agg):
            w, g, gp = agg[key]
            out[key] = (g, *_delta(w, g, gp / g, config.k_win, rng, D))
        return out

    glob = level_stats(glob_agg)          # aug -> (n, median, draws)
    role = level_stats(role_agg)          # (role, aug) -> ...
    champ = {}
    for key in sorted(p0):
        w, g = pairs[key]
        champ[key] = (g, *_delta(w, g, style_p0.get(key, p0[key]), config.k_win, rng, D))

    # Reference distributions per (level, rarity) of posterior medians.
    def refs(stats, aug_of):
        out: dict[str, list[float]] = {}
        for key, (_, med, _) in stats.items():
            out.setdefault(rarity[aug_of(key)], []).append(med)
        return {r: np.sort(np.array(v)) for r, v in out.items()}

    ref_champ = refs(champ, lambda k: k[1])
    ref_role = refs(role, lambda k: k[1])
    ref_glob = refs(glob, lambda k: k)

    def level_score(stats, ref, key, r):
        item = stats.get(key)
        if item is None or r not in ref:
            return None, 0.0
        n, _, draws = item
        z = _midrank_cdf(ref[r], draws)
        return combine_components({"win": z}, config.weights), float(n)

    raw: dict[tuple[str, str], tuple] = {}
    effect: dict[tuple[str, str], float] = {}
    for c in champs:
        for a in sorted(rarity):
            r = rarity[a]
            levels = []
            deltas = []
            for name, stats, ref, key, k in (
                ("champion", champ, ref_champ, (c, a), k1),
                ("role", role, ref_role, (roles.get(c, ""), a), k2),
                ("global", glob, ref_glob, a, k3),
            ):
                s, n = level_score(stats, ref, key, r)
                if s is not None:
                    levels.append((name, s, n, n / (n + k)))
                    deltas.append((stats[key][1], n / (n + k)))
            h = heuristic.get((c, a))
            if h is not None:
                levels.append(("curated", np.full(D, float(h)), 0.0, 1.0))
            if not levels:
                raw[(c, a)] = None
                continue
            # Nested blend from the bottom: acc = w_j*S_j + (1-w_j)*acc.
            acc = None
            for name, s, n, w in reversed(levels):
                acc = s if acc is None else w * s + (1 - w) * acc
            # Effective weights; the lowest present level takes the residual.
            eff, remaining = [], 1.0
            for i, (name, s, n, w) in enumerate(levels):
                share = remaining if i == len(levels) - 1 else remaining * w
                eff.append((share, name, n))
                remaining -= share
            _, level, n_eff = max(eff, key=lambda t: t[0])
            if (c, a) not in champ:
                level = "borrowed"
            raw[(c, a)] = (acc, level, n_eff)
            if deltas:  # same nested blend on the posterior-median ΔWR
                d = None
                for med_, w_ in reversed(deltas):
                    d = med_ if d is None else w_ * med_ + (1 - w_) * d
                effect[(c, a)] = d

    # Frozen thresholds per rarity from the empirical (levels 1-2) reference.
    thresholds: dict[str, dict[str, float]] = {}
    for r in sorted(set(rarity.values())):
        scored = [(float(np.median(v[0])), v[1]) for (c, a), v in raw.items()
                  if v is not None and rarity[a] == r]
        ref = [s for s, lvl in scored if lvl in ("champion", "role")] or [s for s, _ in scored]
        if ref:
            thresholds[r] = {t: float(np.percentile(ref, p))
                             for t, p in config.percentiles.items()}

    rows: list[AugmentTierRow] = []
    for c in champs:
        for r in sorted(set(rarity.values())):
            augs = [a for a in sorted(rarity) if rarity[a] == r]
            scored = [(a, raw[(c, a)]) for a in augs if raw.get((c, a)) is not None]
            scored.sort(key=lambda t: (t[1][1] == "borrowed",
                                       -float(np.median(t[1][0])), t[0]))
            group = 0
            leader, leader_level = None, None
            for rank, (a, (draws, level, n_eff)) in enumerate(scored, start=1):
                # Tied = not distinguishable from the group's first augment
                # (comparing neighbours only chained whole lists together).
                if (leader is None or level == "borrowed" and leader_level != "borrowed"
                        or float(np.mean(leader > draws)) >= config.tie_probability):
                    group = rank
                    leader, leader_level = draws, level
                med = float(np.median(draws))
                p20, p80 = (float(x) for x in np.percentile(draws, [20, 80]))
                rows.append(AugmentTierRow(
                    champion_id=c, augment_id=a, rarity=r,
                    score=round(med, 4), score_p20=round(p20, 4), score_p80=round(p80, 4),
                    rank=rank, tie_group=group,
                    tier=_tier_for(med, p20, thresholds[r], level),
                    level=level, confidence=LEVEL_CONFIDENCE[level], n_eff=n_eff,
                ))
            for a in augs:
                if raw.get((c, a)) is None:
                    rows.append(AugmentTierRow(
                        champion_id=c, augment_id=a, rarity=r, score=None,
                        score_p20=None, score_p80=None, rank=None, tie_group=None,
                        tier=None, level="none", confidence="none", n_eff=0.0,
                    ))
    # One ranking per champion across every rarity (owner decision 24/11).
    sim_prior = _sim_prior() if config.sim_pp_per_z > 0 else {}
    from dataclasses import replace as _replace
    by_champ: dict[str, list[int]] = {}
    for idx, row in enumerate(rows):
        if row.rank is not None and (row.champion_id, row.augment_id) in effect:
            by_champ.setdefault(row.champion_id, []).append(idx)
    for c, idxs in by_champ.items():
        ranked = _popular_floor(c, [rows[i_].augment_id for i_ in idxs], effect, pairs,
                                rarity, config)
        measured = {rows[i_].augment_id for i_ in idxs if rows[i_].level != "borrowed"}
        sim_part = _apply_sim_prior(c, {a: 0.0 for a in measured}, config, sim_prior)
        for a, extra in sim_part.items():
            ranked[a] += extra
        idxs.sort(key=lambda i_: (rows[i_].level == "borrowed",
                                  -ranked[rows[i_].augment_id], rows[i_].augment_id))
        capped = set(config.capped_augments)
        if capped:
            # Same rounding as the overlay's rank bands (runtime.rank_tier).
            with_games = sum(rows[i_].level != "borrowed" for i_ in idxs)
            first_a = max(1, round(config.capped_top_share * with_games)) + 1
            head = [i_ for i_ in idxs[:first_a - 1] if rows[i_].augment_id in capped
                    and rows[i_].level != "borrowed"]
            if head and len(idxs) >= first_a:
                rest = [i_ for i_ in idxs if i_ not in head]
                ceiling = ranked[rows[rest[first_a - 2]].augment_id] if first_a >= 2 else None
                idxs = rest[:first_a - 1] + head + rest[first_a - 1:]
                for i_ in head:  # the situational score must not lift it back
                    if ceiling is not None:
                        ranked[rows[i_].augment_id] = min(ranked[rows[i_].augment_id], ceiling)
        braked: set[str] = set()
        if config.brake_pp > 0:
            limit = -config.brake_pp / 25.0
            braked = {rows[i_].augment_id for i_ in idxs if rows[i_].level != "borrowed"
                      and float(effect[(c, rows[i_].augment_id)]) <= limit}
            with_games = sum(rows[i_].level != "borrowed" for i_ in idxs)
            first_b = max(1, round(config.brake_top_share * with_games)) + 1
            head = [i_ for i_ in idxs[:first_b - 1] if rows[i_].augment_id in braked]
            if head and with_games - len(head) >= first_b - 1:  # stay above the borrowed tail
                rest = [i_ for i_ in idxs if i_ not in head]
                ceiling = ranked[rows[rest[first_b - 2]].augment_id] if first_b >= 2 else None
                idxs = rest[:first_b - 1] + head + rest[first_b - 1:]
                for i_ in head:
                    if ceiling is not None:
                        ranked[rows[i_].augment_id] = min(ranked[rows[i_].augment_id], ceiling)
        for pos, idx in enumerate(idxs, start=1):
            # effect_pp is the ranking effect, so the in-match situational
            # score places augments on the same scale as the list.
            rows[idx] = _replace(rows[idx], rank_all=pos, effect_pp=round(
                25.0 * float(ranked[rows[idx].augment_id]), 3),
                brake=rows[idx].augment_id in braked)
    return rows, thresholds
