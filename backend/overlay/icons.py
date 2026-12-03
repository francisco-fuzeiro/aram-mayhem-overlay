"""Official game icons for the overlay, cached on disk (redesign 03/12).

Sources are Riot's Data Dragon (items, champions, champion abilities, stat
shards) and CommunityDragon (Mayhem/Arena augment icons from
``cherry-augments.json``, the same file the augment catalogue uses). Each icon
is downloaded once and served locally afterwards, so a match never waits on
the network twice for the same picture. Keys are validated before any URL or
path is built; nothing from the request reaches the filesystem unchecked.
"""
from __future__ import annotations

import re
import threading
from pathlib import Path

import requests

from backend.static_data.loader import CACHE_DIR, CD_AUGMENTS_URL, DD_BASE_URL

ICON_DIR = CACHE_DIR / "icons"
CD_GAME_DATA = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/"
KEY_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
KINDS = ("item", "champion", "spell", "stat", "augment", "ability")
ABILITY_SLOTS = "QWER"

# Stat Anvil / shard stats that have an official stat-mod icon.
STAT_ICONS = {
    "hp": "StatModsHealthScalingIcon",
    "ah": "StatModsCDRScalingIcon",
    "ad": "StatModsAdaptiveForceIcon",
    "ap": "StatModsAdaptiveForceIcon",
    "armor": "StatModsArmorIcon",
    "mr": "StatModsMagicResIcon",
    "as": "StatModsAttackSpeedIcon",
    "ms": "StatModsMovementSpeedIcon",
    "tenacity": "StatModsTenacityIcon",
}

_lock = threading.Lock()
_version: str | None = None
_champion_ids: dict[str, str] | None = None
_augment_paths: dict[str, str] | None = None
_ability_images: dict[str, list[str]] = {}


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def game_data_url(asset_path: str) -> str | None:
    """CommunityDragon URL for a ``/lol-game-data/assets/...`` icon path."""
    marker = "/lol-game-data/assets/"
    if not isinstance(asset_path, str) or marker not in asset_path.lower():
        return None
    tail = asset_path[asset_path.lower().index(marker) + len(marker):]
    if ".." in tail or not tail.lower().endswith(".png"):
        return None
    return CD_GAME_DATA + tail.lower()


def augment_icon_paths(rows) -> dict[str, str]:
    """augment id -> icon asset path (large preferred) from cherry-augments rows."""
    out: dict[str, str] = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or "id" not in row:
            continue
        path = row.get("augmentLargeIconPath") or row.get("augmentSmallIconPath")
        if isinstance(path, str) and path:
            out[str(row["id"])] = path
    return out


def champion_id_index(champion_json: dict) -> dict[str, str]:
    """normalized name/id/key -> Data Dragon id (e.g. 'wukong' -> 'MonkeyKing')."""
    out: dict[str, str] = {}
    data = champion_json.get("data") if isinstance(champion_json, dict) else None
    for dd_id, row in (data or {}).items():
        if not isinstance(row, dict):
            continue
        for alias in (dd_id, row.get("name"), row.get("id")):
            if isinstance(alias, str) and alias:
                out[_norm(alias)] = dd_id
    return out


def ability_images(champion_detail: dict) -> list[str]:
    """Q, W, E, R icon names (without .png) from a champion/<id>.json body."""
    data = champion_detail.get("data") if isinstance(champion_detail, dict) else None
    row = next(iter(data.values()), None) if isinstance(data, dict) and data else None
    out = []
    for spell in (row or {}).get("spells") or []:
        full = (spell.get("image") or {}).get("full") if isinstance(spell, dict) else None
        name = full[:-4] if isinstance(full, str) and full.endswith(".png") else ""
        if not KEY_RE.match(name):
            return []
        out.append(name)
    return out if len(out) == 4 else []


def _dd_version() -> str:
    global _version
    if _version is None:
        r = requests.get(f"{DD_BASE_URL}/api/versions.json", timeout=5)
        r.raise_for_status()
        _version = r.json()[0]
    return _version


def source_url(kind: str, key: str) -> str | None:
    """Where an icon comes from, or None when the key is unknown/invalid."""
    global _champion_ids, _augment_paths
    if kind not in KINDS or not isinstance(key, str) or not KEY_RE.match(key):
        return None
    if kind == "stat":
        name = STAT_ICONS.get(key.lower())
        return f"{DD_BASE_URL}/cdn/img/perk-images/StatMods/{name}.png" if name else None
    if kind == "augment":
        if _augment_paths is None:
            r = requests.get(CD_AUGMENTS_URL, timeout=15)
            r.raise_for_status()
            _augment_paths = augment_icon_paths(r.json())
        return game_data_url(_augment_paths.get(key, ""))
    version = _dd_version()
    if kind == "item":
        return f"{DD_BASE_URL}/cdn/{version}/img/item/{key}.png" if key.isdigit() else None
    if kind == "spell":
        return f"{DD_BASE_URL}/cdn/{version}/img/spell/{key}.png"
    if _champion_ids is None:
        r = requests.get(f"{DD_BASE_URL}/cdn/{version}/data/en_US/champion.json", timeout=15)
        r.raise_for_status()
        _champion_ids = champion_id_index(r.json())
    if kind == "ability":
        champ, _, slot = key.rpartition("_")
        if len(slot) != 1 or slot.upper() not in ABILITY_SLOTS:
            return None
        dd_id = _champion_ids.get(_norm(champ))
        if not dd_id:
            return None
        if dd_id not in _ability_images:
            r = requests.get(f"{DD_BASE_URL}/cdn/{version}/data/en_US/champion/{dd_id}.json", timeout=15)
            r.raise_for_status()
            _ability_images[dd_id] = ability_images(r.json())
        names = _ability_images[dd_id]
        if not names:
            return None
        return f"{DD_BASE_URL}/cdn/{version}/img/spell/{names[ABILITY_SLOTS.index(slot.upper())]}.png"
    dd_id = _champion_ids.get(_norm(key))
    return f"{DD_BASE_URL}/cdn/{version}/img/champion/{dd_id}.png" if dd_id else None


def cache_path(kind: str, key: str) -> Path | None:
    if kind not in KINDS or not isinstance(key, str) or not KEY_RE.match(key):
        return None
    return ICON_DIR / kind / f"{key.lower()}.png"


def get_icon(kind: str, key: str) -> Path | None:
    """Local PNG for (kind, key), downloading it once; None when unavailable."""
    path = cache_path(kind, key)
    if path is None:
        return None
    if path.exists() and path.stat().st_size > 0:
        return path
    with _lock:
        if path.exists() and path.stat().st_size > 0:
            return path
        try:
            url = source_url(kind, key)
            if url is None:
                return None
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            if not r.content.startswith(b"\x89PNG"):
                return None
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(r.content)
            tmp.replace(path)
            return path
        except (requests.RequestException, ValueError, KeyError, IndexError, OSError):
            return None
