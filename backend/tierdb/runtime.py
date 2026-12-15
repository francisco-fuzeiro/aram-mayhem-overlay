"""Live access to the exported tier list, behind an instant kill switch.

Owner decision 2026-11-23: empirical tiers are shown now, without waiting for
Riot's written answer, behind ``empirical_tiers_enabled`` (default on). The
switch is read on every lookup, so turning it off takes effect immediately;
callers then fall back to the curated heuristic.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from backend import feature_diagnostics as diag

logger = logging.getLogger("aram-oracle.tierdb")

TIER_PREFERENCES_FILE = Path.home() / ".aram-oracle" / "tierlist_preferences.json"
DEFAULT_EXPORT_FILE = Path.home() / ".aram-oracle" / "tierlist.json"
DEFAULT_ENABLED = True


def load_empirical_tiers_enabled(path: Path | None = None) -> bool:
    source = path if path is not None else TIER_PREFERENCES_FILE
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return DEFAULT_ENABLED
    except (OSError, ValueError) as exc:
        logger.warning("Unreadable tier preference %s: %s", source, exc)
        return DEFAULT_ENABLED
    value = payload.get("empirical_tiers_enabled") if isinstance(payload, dict) else None
    return value if isinstance(value, bool) else DEFAULT_ENABLED


def save_empirical_tiers_enabled(enabled: bool, path: Path | None = None) -> None:
    if not isinstance(enabled, bool):
        raise ValueError("empirical_tiers_enabled must be a boolean")
    target = path if path is not None else TIER_PREFERENCES_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps({"empirical_tiers_enabled": enabled}) + "\n", encoding="utf-8")
    os.replace(tmp, target)


def _add_spans(entries: list[dict]) -> None:
    """Add ``rank_total`` (ranked rows) and ``tie_end`` (last rank of the group)."""
    ranked = [e for e in entries if e.get("rank") is not None]
    ends: dict = {}
    for e in ranked:
        ends[e["tie_group"]] = max(ends.get(e["tie_group"], 0), e["rank"])
    for e in entries:
        e["rank_total"] = len(ranked)
        e["tie_end"] = ends.get(e.get("tie_group")) if e.get("rank") is not None else None


# Owner decision 24/11: the tier IS the position in the list ("top 5 OP, S up
# to 15"). Bands below S approved 24/11: A 16-30, B 31-50, C 51-75, D 76-100,
# E after. Ranking order is unchanged; evidence caps (e.g. curated-only
# augments at most A) still apply so a guess is never shown as OP.
RANK_BANDS = (("OP", 5), ("S", 15), ("A", 30), ("B", 50), ("C", 75), ("D", 100))
# Owner decision 25/11 (field: 237 augments in one list put 58% in E): the same
# bands as shares of the list with champion data. E is then only what has no
# games on the champion (borrowed), which ranks after all of them.
RANK_SHARES = (("OP", 0.05), ("S", 0.15), ("A", 0.30), ("B", 0.50), ("C", 0.75), ("D", 1.0))


def rank_tier(rank, level: str | None = None, fallback: str | None = None,
              total: int | None = None) -> str | None:
    """Tier of a list position; with ``total`` the bands are shares of it."""
    if not isinstance(rank, int) or rank < 1:
        return fallback
    if isinstance(total, int) and total > 0:
        tier = next((name for name, share in RANK_SHARES
                     if rank <= max(1, round(share * total))), "E")
    else:
        tier = next((name for name, last in RANK_BANDS if rank <= last), "E")
    from backend.tierdb.augment_tiers import LEVEL_CAP, TIER_ORDER
    cap = LEVEL_CAP.get(level or "")
    if cap is not None:
        tier = TIER_ORDER[max(TIER_ORDER.index(tier), TIER_ORDER.index(cap))]
    return tier


def _apply_rank_tiers(entries: list[dict], by_share: bool = True) -> None:
    total = sum(1 for e in entries
                if e.get("rank") is not None and e.get("level") != "borrowed")
    for e in entries:
        e["score_tier"] = e.get("tier")
        e["tier"] = rank_tier(e.get("rank"), e.get("level"), e.get("tier"),
                              total if by_share else None)
        if (by_share and total and e.get("level") != "borrowed"
                and isinstance(e.get("rank"), int) and e["rank"] <= total):
            # Field 30/11 (Xin Zhao): "#57/237" next to tier B looked wrong;
            # the bands are shares of the rows WITH champion games, so the
            # shown position uses that same list ("#57/180" is B).
            e["rank_total"] = total


def _place_borrowed(entries: list[dict], effects: list[float]) -> None:
    """Owner 14/12: an augment with no games on the champion gets the tier its
    class/global effect would take in the champion's own list (cap A via
    LEVEL_CAP), instead of a blanket E. Its rank stays after the champion
    rows, so a tie with champion data still goes to the measured augment."""
    from backend.tierdb.situational_score import position_of
    if not effects:
        return
    for e in entries:
        if e.get("level") != "borrowed" or not isinstance(e.get("effect_pp"), (int, float)):
            continue
        position = position_of(float(e["effect_pp"]), None, effects)
        e["tier"] = rank_tier(position, "borrowed", e.get("tier"), len(effects))
        e["estimated_rank"] = position


OWNER_OVERRIDES_FILE = (Path(__file__).resolve().parents[2] / "data" / "augments"
                        / "owner_overrides.json")


def _norm(text) -> str:
    return "".join(ch for ch in str(text or "").lower() if ch.isalnum())


def load_owner_overrides(path: Path | None = None) -> dict[tuple[str, str], dict]:
    """(normalized champion, augment id) -> {tier, note}. The id matches the
    export; the name in the file is for people."""
    try:
        doc = json.loads((path or OWNER_OVERRIDES_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    from backend.tierdb.augment_tiers import TIER_ORDER
    out = {}
    for row in doc.get("overrides") or []:
        if isinstance(row, dict) and row.get("tier") in TIER_ORDER and row.get("augment_id"):
            out[(_norm(row.get("champion")), str(row["augment_id"]))] = {
                "tier": row["tier"], "note": str(row.get("note") or "")}
    return out


def _apply_owner_overrides(champion: str, entries: list[dict], overrides: dict) -> None:
    """Owner 14/12 (option 3): the owner's tier replaces the data tier and the
    entry is marked ``owner_pick``; the data tier stays in ``data_tier``."""
    for e in entries:
        o = overrides.get((_norm(champion), str(e.get("augment_id"))))
        if o is not None:
            e["data_tier"], e["tier"], e["owner_pick"] = e.get("tier"), o["tier"], True


def load_item_rules(path: Path | None = None) -> list[dict]:
    """Owner rules "augment X is tier T on champions whose build has item I"."""
    try:
        doc = json.loads((path or OWNER_OVERRIDES_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    from backend.tierdb.augment_tiers import TIER_ORDER
    return [r for r in doc.get("item_rules") or []
            if isinstance(r, dict) and r.get("tier") in TIER_ORDER
            and r.get("augment_id") and r.get("item_id")]


def _apply_item_rules(augments: dict, items: dict, rules: list[dict]) -> None:
    """Owner 14/12 (Steel Your Heart on Heartsteel champions is OP): the
    owner's tier for an augment when its item is in the champion's measured
    build (reference or any style build)."""
    from backend.tierdb.augment_tiers import TIER_ORDER

    def built(champ, iid):
        it = items.get(champ) or {}
        return iid in it.get("reference", []) or any(
            iid in s.get("items", []) for s in (it.get("styles") or {}).values())

    for rule in rules:
        aid, iid, tier = str(rule["augment_id"]), str(rule["item_id"]), rule["tier"]
        # floor: "at least this tier" (owner 14/12, item upgrades at least A);
        # without data the augment gets the floor where the item is built.
        floor = bool(rule.get("floor"))
        for (champ, a), e in augments.items():
            if a != aid or e.get("owner_pick") or not built(champ, iid):
                continue
            current = e.get("tier")
            if floor and current in TIER_ORDER and TIER_ORDER.index(current) <= TIER_ORDER.index(tier):
                continue
            e["data_tier"], e["tier"], e["owner_pick"] = current, tier, True
        if floor and rule.get("rarity"):
            for champ in items:
                if (champ, aid) not in augments and built(champ, iid):
                    augments[(champ, aid)] = {
                        "rank": None, "tie_group": None, "tier": tier, "level": "owner",
                        "confidence": "low", "effect_pp": None, "rarity": rule["rarity"],
                        "rank_scope": "owner", "rank_total": None, "tie_end": None,
                        "data_tier": None, "owner_pick": True}


class TierListProvider:
    def __init__(self, export_path: Path | None = None, enabled=None):
        self.export_path = Path(export_path) if export_path else DEFAULT_EXPORT_FILE
        self._enabled = enabled or load_empirical_tiers_enabled
        self._mtime = None
        self._augments: dict = {}
        self._effects: dict = {}
        self._champions: dict = {}
        self._items: dict = {}
        self.patch: str | None = None
        self.sources: list = []

    def _load(self) -> None:
        try:
            mtime = self.export_path.stat().st_mtime_ns
        except OSError:
            self._augments, self._champions, self._mtime, self._items = {}, {}, None, {}
            self._effects = {}
            diag.record("tierdb.load", "failed", "export_missing")
            return
        if mtime == self._mtime:
            return
        try:
            doc = json.loads(self.export_path.read_text(encoding="utf-8"))
            cols = doc["augment_columns"]
            augments = {}
            effects: dict[str, list[float]] = {}
            overrides = load_owner_overrides()
            for champ, by_rarity in doc["augments"].items():
                every = []
                for rarity, rows in by_rarity.items():
                    entries = [dict(zip(cols, row)) for row in rows]
                    for entry in entries:
                        entry["rarity"] = rarity
                    every.extend(entries)
                    if not any(isinstance(e.get("rank_all"), int) for e in entries):
                        # Older export: ranks within each rarity.
                        _add_spans(entries)
                        _apply_rank_tiers(entries, by_share=False)
                        entry_scope = "rarity"
                        for entry in entries:
                            entry["rank_scope"] = entry_scope
                combined = [e for e in every if isinstance(e.get("rank_all"), int)]
                if combined:
                    # Owner 24/11: one list across all rarities; the tier is
                    # the position in it (OP 1-5, S 6-15, ...).
                    for e in every:
                        e["rank"] = e.get("rank_all")
                        e["tie_group"] = e["rank"]
                        e["rank_scope"] = "all"
                    _add_spans(every)
                    _apply_rank_tiers(every)
                # Situational score (owner 24/11): effects of the augments with
                # champion games, best first, to place a re-scored augment.
                effects[champ] = sorted(
                    (float(e["effect_pp"]) for e in every
                     if isinstance(e.get("effect_pp"), (int, float))
                     and e.get("level") != "borrowed"), reverse=True)
                _place_borrowed(every, effects[champ])
                _apply_owner_overrides(champ, every, overrides)
                for entry in every:
                    entry.pop("rank_all", None)
                    aid = entry.pop("augment_id")
                    augments[(champ, aid)] = entry
            ccols = doc["champion_columns"]
            entries = [dict(zip(ccols, row)) for row in doc["champions"]]
            _add_spans(entries)
            _apply_rank_tiers(entries)
            champions = {e.pop("champion_id"): e for e in entries}
            icols = doc.get("item_columns") or []
            items = {}
            for champ, entry in (doc.get("items") or {}).items():
                lists = {}
                for kind in ("final", "boots"):
                    rows = [dict(zip(icols, row)) for row in entry.get(kind, [])]
                    _add_spans(rows)
                    lists[kind] = {r.pop("item_id"): r for r in rows}
                items[champ] = {
                    **lists,
                    "reference": list(entry.get("reference") or []),
                    "boots_reference": entry.get("boots_reference"),
                    "stat_demand": dict(entry.get("stat_demand") or {}),
                    "fate": {k: list(v) for k, v in (entry.get("fate") or {}).items()},
                    "styles": {k: {"share": v.get("share"), "items": list(v.get("items") or []),
                                   "core": list(v.get("core") or [])}
                               for k, v in (entry.get("styles") or {}).items()},
                    "default_style": entry.get("default_style"),
                    "by_share": list(entry.get("by_share") or []),
                }
        except (OSError, ValueError, KeyError, TypeError) as exc:
            logger.warning("Invalid tier list export %s: %s", self.export_path, exc)
            diag.record("tierdb.load", "failed", "export_invalid")
            return
        _apply_item_rules(augments, items, load_item_rules())
        self._augments, self._champions, self._mtime = augments, champions, mtime
        self._effects = effects
        self._items = items
        self.patch, self.sources = doc.get("patch"), doc.get("sources", [])
        diag.record("tierdb.load", "ok", "loaded", min(len(champions), 1000))

    @property
    def loaded(self) -> bool:
        return self._mtime is not None

    def augment_tier(self, champion_id: str, augment_id: str) -> dict | None:
        if not self._enabled():
            return None
        self._load()
        entry = self._augments.get((champion_id, str(augment_id)))
        return dict(entry) if entry else None

    def augment_effects(self, champion_id: str) -> list[float]:
        """Effects (pp) of the champion's augments with champion games, best first."""
        if not self._enabled():
            return []
        self._load()
        return list(self._effects.get(champion_id, ()))

    def items(self, champion_id: str) -> dict | None:
        """Item/boots tiers, reference build, stat demand and Weapon of Fate items."""
        if not self._enabled():
            return None
        self._load()
        entry = self._items.get(champion_id)
        if not entry:
            return None
        return {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
                for k, v in entry.items()}

    def champion_tier(self, champion_id: str) -> dict | None:
        if not self._enabled():
            return None
        self._load()
        entry = self._champions.get(champion_id)
        return dict(entry) if entry else None

    # -- Read-only browse view for the desktop "Tier list" tab (owner 14/12) --
    # Only tiers, order and marks: never win rates, effects or sample sizes
    # (decision 23/11), and never a bulk export (AramMeta terms, 25/11).

    def champion_list(self) -> list[dict]:
        """Champions best first: id, tier, potential (word), position."""
        if not self._enabled():
            return []
        self._load()
        rows = [{"champion_id": cid, "tier": e.get("tier"), "rank": e.get("rank"),
                 "potential": e.get("potential")} for cid, e in self._champions.items()]
        return sorted(rows, key=lambda r: (r["rank"] if isinstance(r["rank"], int) else 10**6,
                                           r["champion_id"]))

    def augment_list(self, champion_id: str) -> list[dict]:
        """One list for the champion across rarities, ordered by shown tier.

        Owner picks keep their tier; augments without champion games (few
        data) come after measured ones of the same tier."""
        if not self._enabled():
            return []
        self._load()
        from backend.tierdb.augment_tiers import TIER_ORDER
        rows = []
        for (champ, aid), e in self._augments.items():
            if champ != champion_id:
                continue
            tier = e.get("tier") if e.get("tier") in TIER_ORDER else "E"
            few = e.get("level") == "borrowed" or (tier == "E" and not e.get("rank"))
            rows.append({"augment_id": aid, "tier": tier, "rarity": e.get("rarity"),
                         "owner_pick": bool(e.get("owner_pick")), "few_data": few,
                         "_order": (TIER_ORDER.index(tier),
                                    0 if e.get("owner_pick") else 2 if few else 1,
                                    e.get("rank") if isinstance(e.get("rank"), int) else 10**6,
                                    aid)})
        rows.sort(key=lambda r: r["_order"])
        for r in rows:
            r.pop("_order")
        return rows

