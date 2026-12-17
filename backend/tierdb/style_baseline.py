"""Owner 17/12 (Shaco AD + Big Shot shown C): style baselines for augments.

On a champion bought with both AD and AP items, the champion's average win
rate mixes two builds. Big Shot on Shaco (AramHex 16.24) won 43.4 % against
a Shaco average of 47.6 % (-4.2 pp, so the brake held it at C), while Shaco
games with crit items won ~44 % and with AP items ~53 %. Augments that only
pay off with one style's items are measured against that style's win rate
on the champion (data/augments/style_baseline.json).

The style win rate is the item-instance weighted win rate of the champion's
finished items of that style (AramHex champ_item rows): crit = items tagged
CriticalStrike, ad = Damage without SpellDamage, ap = SpellDamage without
Damage. A champion qualifies when AD and AP items each hold at least
``min_style_share`` of its AD+AP item purchases.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

STYLE_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "style_baseline.json"


def _norm(text) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def load_rules(path: Path = STYLE_FILE) -> tuple[dict[str, str], float]:
    """({normalized augment name: style}, min share). Names in two styles drop out."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, 1.0
    by_name: dict[str, str] = {}
    twice: set[str] = set()
    for style, names in (data.get("styles") or {}).items():
        for name in names or []:
            key = _norm(name)
            if key in by_name and by_name[key] != style:
                twice.add(key)
            by_name[key] = style
    for key in twice:
        by_name.pop(key, None)
    return by_name, float(data.get("min_style_share", 0.2))


def _item_style(tags) -> set[str]:
    tags = set(tags or ())
    out = set()
    if "SpellDamage" in tags and "Damage" not in tags:
        out.add("ap")
    if "Damage" in tags and "SpellDamage" not in tags:
        out.add("ad")
        if "CriticalStrike" in tags:
            out.add("crit")
    return out


def style_win_rates(item_obs, item_tags: dict, min_share: float) -> dict[str, dict[str, float]]:
    """{champion: {style: win rate}} for champions bought both AD and AP.

    ``item_obs``: champion -> {item id: (wins, games)} of finished items.
    """
    out: dict[str, dict[str, float]] = {}
    for champion, items in item_obs.items():
        acc = {k: [0, 0] for k in ("ap", "ad", "crit")}
        for iid, (w, g) in items.items():
            for style in _item_style(item_tags.get(str(iid), ())):
                acc[style][0] += w
                acc[style][1] += g
        ap, ad = acc["ap"][1], acc["ad"][1]
        if not ap or not ad or min(ap, ad) < min_share * (ap + ad):
            continue
        out[champion] = {k: w / g for k, (w, g) in acc.items() if g > 0}
    return out


def style_baselines(pairs, item_obs, item_tags: dict, augment_names: dict,
                    path: Path = STYLE_FILE) -> dict[tuple[str, str], float]:
    """{(champion, augment): baseline win rate} for style augments on mixed champions."""
    rules, min_share = load_rules(path)
    if not rules or not augment_names:
        return {}
    style_of = {}
    for aid, name in augment_names.items():
        style = rules.get(_norm(name))
        if style:
            style_of[str(aid)] = style
    rates = style_win_rates(item_obs, item_tags, min_share)
    out = {}
    for (c, a) in pairs:
        style = style_of.get(str(a))
        rate = (rates.get(c) or {}).get(style) if style else None
        if rate is not None:
            out[(c, a)] = float(min(max(rate, 1e-4), 1 - 1e-4))
    return out
