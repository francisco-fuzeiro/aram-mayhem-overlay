"""Local per-patch snapshot of the arammayhem.com open dataset (CC BY 4.0).

Owner 15/12: use arammayhem.com data wherever it helps, with the credit
"Data: arammayhem.com" and a link. Only the published dataset is under
CC BY 4.0 (https://arammayhem.com/data/): pick rates per champion and per
augment, the combo catalogue (champion + augments + editorial tags) and the
item catalogue. Win rates, tiers and builds shown on their pages are NOT in
the dataset and are never fetched here.

Files live under ``~/.aram-oracle/arammayhem/<patch>/``; at most one check a
day. ``load_combos`` turns the snapshot (or the committed seed in
``data/augments/arammayhem_combos.json``) into single-augment combos with a
god/strong/trap tag, keeping only augments of the current Mayhem catalogue.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)

BASE = "https://arammayhem.com/data/v1"
FILES = ("champions", "augments", "combos", "items")
SNAPSHOT_DIR = Path.home() / ".aram-oracle" / "arammayhem"
SEED_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "arammayhem_combos.json"
CATALOG_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "mayhem_catalog_wiki.json"
USER_AGENT = "mayhem-overlay"
CHECK_EVERY_S = 24 * 3600
ATTRIBUTION = "Data: arammayhem.com"
ATTRIBUTION_URL = "https://arammayhem.com/data/"
TAGS = ("god", "strong", "trap")

_lock = threading.Lock()


def _default_fetch(url: str) -> bytes:
    import requests
    response = requests.get(url, timeout=(10, 30), headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    return response.content


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)


def _read_state(root: Path) -> dict:
    try:
        return json.loads((root / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def current_patch(root: Path | None = None) -> str | None:
    return _read_state(root or SNAPSHOT_DIR).get("patch")


def refresh(*, root: Path | None = None, fetch=None, now: float | None = None) -> str | None:
    """Fetch index.json at most once a day and the four files once per patch."""
    root = root or SNAPSHOT_DIR
    fetch = fetch or _default_fetch
    now = time.time() if now is None else now
    with _lock:
        state = _read_state(root)
        if now - float(state.get("checked_at") or 0) < CHECK_EVERY_S and state.get("patch"):
            return state["patch"]
        index = json.loads(fetch(f"{BASE}/index.json").decode("utf-8"))
        patch = str(index.get("latestPatch") or "").strip()
        if not patch or "/" in patch or ".." in patch:
            raise ValueError("arammayhem index without a usable latestPatch")
        licence = str((index.get("license") or {}).get("name") or "")
        if "CC BY" not in licence:
            raise ValueError(f"arammayhem licence changed: {licence!r}")
        for name in FILES:
            target = root / patch / f"{name}.json"
            if not target.exists():
                data = fetch(f"{BASE}/latest/{name}.json")
                json.loads(data.decode("utf-8"))  # store only valid JSON
                _write(target, data)
        _write(root / "state.json", json.dumps(
            {"patch": patch, "checked_at": now, "license": licence}).encode("utf-8"))
        return patch


def snapshot_in_background() -> None:
    """Best effort, never blocks the overlay or raises."""
    def work():
        try:
            refresh()
        except Exception as exc:  # noqa: BLE001 - network, schema change, disk
            logger.info("arammayhem snapshot skipped: %s", type(exc).__name__)
    threading.Thread(target=work, name="arammayhem-snapshot", daemon=True).start()


def _key(text) -> str:
    return "".join(ch for ch in str(text or "").lower().replace("quest:", "quest")
                   if ch.isalnum())


def _catalog_names(path: Path = CATALOG_FILE) -> dict[str, str]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {_key(a["name"]): a["name"] for a in doc.get("augments") or () if a.get("name")}


def _tag(types) -> str | None:
    types = set(types or ())
    if "trap" in types:
        return "trap"
    for tag in ("god", "strong"):
        if tag in types:
            return tag
    return None


def combos_from_dataset(doc: dict, catalog: dict[str, str]) -> list[dict]:
    """Single-augment tagged combos whose augment is in the current catalogue."""
    out = []
    for row in doc.get("rows") or ():
        augs = row.get("augmentIds") or []
        tag = _tag(row.get("types"))
        if len(augs) != 1 or not tag:
            continue
        name = catalog.get(_key(augs[0]))
        if name:
            out.append({"champion": str(row.get("championId") or ""), "augment": name, "tag": tag})
    return out


def load_combos(*, root: Path | None = None) -> list[dict]:
    """Snapshot of the current patch when present, else the committed seed."""
    root = root or SNAPSHOT_DIR
    patch = current_patch(root)
    if patch:
        try:
            doc = json.loads((root / patch / "combos.json").read_text(encoding="utf-8"))
            combos = combos_from_dataset(doc, _catalog_names())
            if combos:
                return combos
        except (OSError, ValueError) as exc:
            logger.info("arammayhem snapshot unreadable, using seed: %s", type(exc).__name__)
    try:
        seed = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [c for c in seed.get("combos") or () if c.get("tag") in TAGS]
