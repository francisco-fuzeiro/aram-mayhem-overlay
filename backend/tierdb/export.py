"""Overlay export: tiers, ranks, tie groups, levels and confidence only.

Win rates, wins, games, sample sizes, scores and lifts never leave the local
database (owner rule: the overlay never shows win rates).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from backend.tierdb.store import TierStore

EXPORT_SCHEMA_VERSION = 1
# Bump when the ranking rules change, so the desktop rebuilds an export made by
# older rules on its own (3: champion pool + popular floor + kit synergies, 25/11;
# 4: augments with < 100 games on the champion are borrowed, 30/11;
# 5: style builds by share, quest cap, Tear measured by the cores, 30/11;
# 6: popularity term, damage-kind filter, owner item exclusions, 14/12;
# 7: purchase-share order for in-match choices, AP boots rule, 14/12;
# 8: AramMeta champion+item data blended into the items, 14/12;
# 9: hybrid / bruiser styles and core items, 15/12;
# 10: brake on losing augments, 15/12; 11: popularity weight 2, 15/12;
# 12: style baselines for crit/AD/AP augments on AD+AP champions, 17/12).
BUILD_VERSION = 12
FORBIDDEN_KEYS = frozenset({
    "wins", "games", "n", "n_eff", "win_rate", "winrate", "wr", "score",
    "score_p20", "score_p80", "lift", "delta", "components",
})
AUGMENT_COLUMNS = ("augment_id", "rank", "tie_group", "tier", "level", "confidence",
                   "rank_all", "effect_pp", "brake")
ITEM_COLUMNS = ("item_id", "rank", "tie_group", "tier", "level", "confidence")
CHAMPION_COLUMNS = ("champion_id", "rank", "tie_group", "tier", "confidence",
                    "potential")


def export_run(store: TierStore, run_id: int, path: Path | str) -> dict:
    con = store.connection
    patch, snapshot_ids = con.execute(
        "SELECT patch, snapshot_ids_json FROM tier_run WHERE id=?", (run_id,)).fetchone()
    snapshot_ids = json.loads(snapshot_ids)
    marks = ",".join("?" * len(snapshot_ids))
    sources = [
        {"name": r[0], "license": r[1], "attribution": r[2], "url": r[3]}
        for r in con.execute(
            f"""SELECT DISTINCT src.name, src.license, src.attribution, src.url
                FROM snapshot s JOIN source src ON src.id = s.source_id
                WHERE s.id IN ({marks}) ORDER BY src.name""", snapshot_ids)
    ]
    augments: dict[str, dict[str, list]] = {}
    for row in con.execute(
        """SELECT champion_id, rarity, augment_id, rank, tie_group, tier, level, confidence,
                  rank_all, effect_pp, brake
           FROM augment_tier WHERE run_id=?
           ORDER BY champion_id, rarity, rank IS NULL, rank, augment_id""", (run_id,)):
        augments.setdefault(row[0], {}).setdefault(row[1], []).append(list(row[2:]))
    champions = [
        list(r) for r in con.execute(
            """SELECT champion_id, rank, tie_group, tier, confidence, potential
               FROM champion_tier WHERE run_id=? ORDER BY rank""", (run_id,))
    ]
    items: dict[str, dict] = {}
    for row in con.execute(
        """SELECT champion_id, kind, item_id, rank, tie_group, tier, level, confidence
           FROM item_tier WHERE run_id=?
           ORDER BY champion_id, kind, rank IS NULL, rank, item_id""", (run_id,)):
        entry = items.setdefault(row[0], {"final": [], "boots": [], "reference": [],
                                         "boots_reference": None, "stat_demand": {},
                                         "fate": {}})
        entry[row[1]].append(list(row[2:]))
    for champion, slot, iid in con.execute(
            "SELECT champion_id, slot, item_id FROM reference_build WHERE run_id=? "
            "ORDER BY champion_id, slot", (run_id,)):
        if champion not in items:
            continue
        if slot == 0:
            items[champion]["boots_reference"] = iid
        else:
            items[champion]["reference"].append(iid)
    for champion, style, is_default, share, iid, source in con.execute(
            "SELECT champion_id, style, is_default, share, item_id, source FROM style_build "
            "WHERE run_id=? ORDER BY champion_id, style, slot", (run_id,)):
        if champion not in items:
            continue
        st = items[champion].setdefault("styles", {}).setdefault(
            style, {"share": round(share, 4), "items": [], "core": []})
        st["items"].append(iid)
        # Owner 15/12 (B2): the two core items that set the build's direction.
        if source == "core" and len(st["core"]) < 2:
            st["core"].append(iid)
        if is_default:
            items[champion]["default_style"] = style
    for champion, stat, weight in con.execute(
            "SELECT champion_id, stat, weight FROM champion_stat_demand WHERE run_id=?",
            (run_id,)):
        if champion in items:
            items[champion]["stat_demand"][stat] = round(weight, 4)
    for champion, aug, iid in con.execute(
            f"""SELECT champion_id, augment_id, item_id FROM item_observation
                WHERE scope='champ_aug_item' AND snapshot_id IN ({marks})
                ORDER BY champion_id, augment_id, n DESC""", snapshot_ids):
        if champion in items:
            items[champion]["fate"].setdefault(aug, []).append(iid)
    # Owner 14/12: in-match choices (adaptation, "next item" options) follow
    # what players buy, like the reference (30/11). Order only, no counts:
    # finished items of the champion, most bought first.
    finals_of = {c: {r[0] for r in e["final"]} for c, e in items.items()}
    for champion, iid in con.execute(
            f"""SELECT champion_id, item_id FROM item_observation
                WHERE scope='champ_item' AND snapshot_id IN ({marks})
                ORDER BY champion_id, n DESC, item_id""", snapshot_ids):
        if champion in items and iid in finals_of[champion]:
            order = items[champion].setdefault("by_share", [])
            if iid not in order:
                order.append(iid)
    doc = {
        "schema_version": EXPORT_SCHEMA_VERSION,
        "build_version": BUILD_VERSION,
        "patch": patch,
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources": sources,
        "augment_columns": list(AUGMENT_COLUMNS),
        "augments": augments,
        "champion_columns": list(CHAMPION_COLUMNS),
        "champions": champions,
        "item_columns": list(ITEM_COLUMNS),
        "items": items,
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)
    return doc
