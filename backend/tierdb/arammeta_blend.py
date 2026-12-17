"""Blend AramMeta champion+item aggregates into the AramHex item data.

Owner decision 14/12: the item tiers and builds use both sources, the
AramMeta sample weighing at least as much as the AramHex (CN) one, to temper
regional habits. AramMeta terms (permission 25/11): a local snapshot per patch
(``arammeta.py``), few requests, no republishing, "Data: AramMeta" shown.

Method: the two samples are mixed as populations. AramMeta counts are first
put on the AramHex scale of the champion (f = AramHex games / AramMeta games),
then every count becomes (1 - w) * AramHex + w * f * AramMeta. Items that
AramMeta does not list count as zero there. The snapshot schema is unstable,
so any unreadable file leaves the champion on AramHex alone.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

GLOBAL_WEIGHT = 0.5   # owner 14/12: the global sample counts at least as much


def _single_items(doc: dict) -> dict[str, tuple[float, float]]:
    """{item id: (games, win rate)} from every single-item list in the file."""
    out: dict[str, tuple[float, float]] = {}
    lists = []
    for key in ("singleItems", "items"):
        block = doc.get(key) or {}
        for name in ("top", "bot", "popularBad"):
            lists.extend(block.get(name) or [])
    for e in lists:
        if not isinstance(e, dict):
            continue
        ids = [str(i.get("id")) for i in e.get("items") or [] if isinstance(i, dict)]
        iid = ids[0] if len(ids) == 1 else (str(e.get("slug")) if not ids else None)
        if not iid or not iid.isdigit():
            continue
        g, wr = float(e.get("g") or 0), float(e.get("wr") or 0)
        if g > 0 and iid not in out:
            out[iid] = (g, wr)
    return out


def _champion_games(doc: dict) -> float | None:
    """AramMeta games of the champion, from items with a large pick share."""
    est = []
    for key in ("singleItems", "items", "boots"):
        for name in ("top", "bot", "popularBad"):
            for e in (doc.get(key) or {}).get(name) or []:
                pick, g = float(e.get("pick") or 0), float(e.get("g") or 0)
                if pick >= 0.05 and g > 0:
                    est.append(g / pick)
    if not est:
        return None
    est.sort()
    return est[len(est) // 2]


def _boots(doc: dict) -> dict[str, tuple[float, float]]:
    out = {}
    for name in ("top", "bot"):
        for e in (doc.get("boots") or {}).get(name) or []:
            iid = str(e.get("slug") or "")
            if iid.isdigit() and float(e.get("g") or 0) > 0 and iid not in out:
                out[iid] = (float(e["g"]), float(e.get("wr") or 0))
    return out


def _cores(doc: dict) -> list[tuple[tuple[str, ...], float, float]]:
    out = []
    for grp in (doc.get("itemClusters") or {}).get("groups") or []:
        core = [str(c.get("id")) for c in grp.get("core") or [] if isinstance(c, dict)]
        for o in grp.get("options") or []:
            g = float(o.get("exactGames") or 0)
            if len(core) == 2 and g > 0:
                out.append(((*core, str(o.get("id"))), g, float(o.get("wr") or 0)))
    return out


def blend_champion(d: dict, doc: dict, weight: float = GLOBAL_WEIGHT) -> bool:
    """Mix one champion's AramMeta file into its AramHex data ``d`` in place."""
    base_w, base_n = d.get("base") or (0, 0)
    games = _champion_games(doc)
    singles = _single_items(doc)
    if not base_n or not games or not singles:
        return False
    f = base_n / games
    a, b = 1.0 - weight, weight * f

    def mix(table: dict, extra: dict) -> dict:
        out = {i: [a * w, a * n] for i, (w, n) in table.items()}
        for iid, (g, wr) in extra.items():
            acc = out.setdefault(iid, [0.0, 0.0])
            acc[0] += b * g * wr
            acc[1] += b * g
        return {i: (int(round(w)), int(round(n))) for i, (w, n) in out.items() if n >= 0.5}

    d["finals"] = mix(d.get("finals") or {}, singles)
    boots = _boots(doc)
    if boots and d.get("boots") is not None:
        d["boots"] = mix(d["boots"], boots)
    cores = [(items, a * (w or 0), a * (n or 0), v) for items, w, n, v in d.get("cores") or []]
    for items, g, wr in _cores(doc):
        cores.append((items, b * g * wr, b * g, g / games))
    d["cores"] = [(items, int(round(w)), int(round(n)), v) for items, w, n, v in cores
                  if n >= 0.5]
    d["sources"] = ("aramhex", "arammeta")
    return True


def load_snapshot(patch: str, root: Path | None = None) -> dict[str, dict]:
    """{champion id (lower-case alias): AramMeta champion file} for a patch."""
    from backend.tierdb import arammeta
    root = root or arammeta.SNAPSHOT_DIR
    try:
        state = json.loads((root / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    keys = state.get("champion_keys") or {}
    folder = root / str(patch) / "champions"
    out = {}
    for alias, key in keys.items():
        path = folder / f"{key}.json"
        if not path.exists():
            continue
        try:
            out[alias] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            logger.info("AramMeta file unreadable: %s", path.name)
    return out
