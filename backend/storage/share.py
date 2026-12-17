"""Share local match history between two ARAM Oracle installs (owner decision 15/12).

Export writes this PC's stored Mayhem games (all 10 players, no names, PUUIDs,
summoner or match ids) to one JSON file. Import adds another PC's file to the
local ``participants`` table, which feeds the impact holdout and situational
calibration. The file never leaves the PC unless the user sends it.

Game keys in ``participants`` are salted per PC, so the same match played by
both people has different keys on each PC. A content fingerprint (duration and
the 10 champions per team) detects those shared matches across PCs; the raw
match id is never exported.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from backend.storage import db

FORMAT = "aram-oracle-games"
VERSION = 1
MAX_GAMES = 20_000
_ROW_INT_FIELDS = (
    "team", "damage_to_champions", "heal_shield", "heal_total", "damage_taken",
    "damage_mitigated", "kills", "deaths", "assists",
)


def fingerprint(duration: int, rows: list[dict]) -> str:
    """Same match on two PCs -> same value; no identifiers involved."""
    teams = sorted(f"{r.get('team')}:{r.get('champion_id')}" for r in rows)
    text = f"{int(duration)}|" + ",".join(teams)
    return hashlib.sha256(text.encode()).hexdigest()[:20]


def _grouped(con: sqlite3.Connection, only_local: bool) -> dict[str, list[dict]]:
    fields = db._PARTICIPANT_FIELDS + ("imported_at", "source")
    where = " WHERE source IS NULL OR source='local'" if only_local else ""
    games: dict[str, list[dict]] = defaultdict(list)
    for row in con.execute("SELECT " + ", ".join(fields) + " FROM participants"
                           + where + " ORDER BY imported_at, rowid"):
        games[row[0]].append(dict(zip(fields, row)))
    return games


def export_games(db_path: Path | None = None) -> dict:
    """Payload with this PC's own imported games (not games imported from others)."""
    with db._connect(db_path or db.DB_PATH) as con:
        db._ensure_schema(con)
        games = _grouped(con, only_local=True)
    out = []
    for rows in games.values():
        duration = int(rows[0]["duration"])
        out.append({
            "fingerprint": fingerprint(duration, rows),
            "duration": duration,
            "imported_at": rows[0]["imported_at"],
            "players": [{
                "champion_id": r["champion_id"],
                "win": r["win"],
                "augments": json.loads(r["augments"] or "[]"),
                "items": json.loads(r["items"] or "[]"),
                "owner": bool(r["is_self"]),
                **{k: r[k] for k in _ROW_INT_FIELDS},
            } for r in rows],
        })
    return {"format": FORMAT, "version": VERSION,
            "exported_at": datetime.now(timezone.utc).isoformat(), "games": out}


def write_export(folder: Path | None = None, db_path: Path | None = None) -> tuple[Path, int]:
    payload = export_games(db_path)
    folder = folder or _default_export_folder()
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    path = folder / f"aram-oracle-games_{stamp}.json"
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return path, len(payload["games"])


def _default_export_folder() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.is_dir() else Path.home()


def _int_or_none(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("number expected")
    return int(value)


def _clean_player(p: dict) -> dict:
    if not isinstance(p, dict) or not isinstance(p.get("champion_id"), (str, int)):
        raise ValueError("bad player")
    augments, items = p.get("augments") or [], p.get("items") or []
    if not isinstance(augments, list) or not isinstance(items, list):
        raise ValueError("bad lists")
    win = p.get("win")
    if win is not None and not isinstance(win, (bool, int)):
        raise ValueError("bad win")
    return {
        "champion_id": str(p["champion_id"])[:40],
        "win": None if win is None else int(bool(win)),
        "augments": [str(a)[:80] for a in augments[:8]],
        "items": [str(i)[:20] for i in items[:12]],
        **{k: _int_or_none(p.get(k)) for k in _ROW_INT_FIELDS},
    }


def import_games(payload: dict, db_path: Path | None = None) -> dict:
    """Add another PC's games; returns counts only. Duplicates are skipped."""
    if not isinstance(payload, dict) or payload.get("format") != FORMAT:
        raise ValueError("Not an ARAM Oracle games file")
    if int(payload.get("version") or 0) > VERSION:
        raise ValueError("File made by a newer ARAM Oracle: update first")
    games = payload.get("games")
    if not isinstance(games, list) or len(games) > MAX_GAMES:
        raise ValueError("Games list missing or too large")
    added = duplicates = invalid = 0
    now = datetime.now(timezone.utc).isoformat()
    with db._connect(db_path or db.DB_PATH) as con:
        db._ensure_schema(con)
        known = {fingerprint(rows[0]["duration"], rows)
                 for rows in _grouped(con, only_local=False).values()}
        for game in games:
            try:
                duration = int(game["duration"])
                players = [_clean_player(p) for p in game["players"]]
                if duration < db.MIN_GAME_SECS or not 2 <= len(players) <= 10:
                    raise ValueError("bad game")
            except (KeyError, TypeError, ValueError):
                invalid += 1
                continue
            key = fingerprint(duration, players)
            if key in known:
                duplicates += 1
                continue
            known.add(key)
            when = str(game.get("imported_at") or now)[:40]
            con.executemany(
                "INSERT INTO participants (game, slot, duration, team, champion_id, win,"
                " augments, items, damage_to_champions, heal_shield, heal_total,"
                " damage_taken, damage_mitigated, kills, deaths, assists, is_self,"
                " imported_at, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,'shared')",
                [("s" + key[:15], i, duration, p["team"], p["champion_id"], p["win"],
                  json.dumps(p["augments"]), json.dumps(p["items"]),
                  p["damage_to_champions"], p["heal_shield"], p["heal_total"],
                  p["damage_taken"], p["damage_mitigated"], p["kills"], p["deaths"],
                  p["assists"], when) for i, p in enumerate(players)],
            )
            added += 1
    return {"added": added, "duplicates": duplicates, "invalid": invalid}
