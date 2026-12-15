import json

from backend.storage import db, share


def _rows(champs=("Ahri", "Garen", "Lux", "Jinx", "Sona", "Zed", "Ashe", "Nami", "Fiora", "Swain"),
          me=0):
    return [{"team": 100 if i < 5 else 200, "champion_id": c, "win": i < 5,
             "augments": ["A1"], "items": ["3089"], "damage_to_champions": 30000 + i,
             "heal_shield": 1000, "heal_total": 2000, "damage_taken": 20000,
             "damage_mitigated": 5000, "kills": 5, "deaths": 3, "assists": 10,
             "is_self": i == me} for i, c in enumerate(champs)]


def test_export_import_roundtrip_and_dedupe(tmp_path):
    her, mine = tmp_path / "her.db", tmp_path / "mine.db"
    db.init_db(her); db.init_db(mine)
    db.record_participants("111", 900, _rows(), db_path=her)
    db.record_participants("222", 1000, _rows(champs=tuple("ABCDEFGHIJ")), db_path=her)
    db.record_participants("111", 900, _rows(me=3), db_path=mine)  # played together

    payload = json.loads(json.dumps(share.export_games(her)))
    text = json.dumps(payload)
    assert "111" not in text and "222" not in text  # no match ids leave the PC
    assert share.import_games(payload, mine) == {"added": 1, "duplicates": 1, "invalid": 0}
    assert share.import_games(payload, mine) == {"added": 0, "duplicates": 2, "invalid": 0}

    rows = db.get_participants(mine)
    assert len(rows) == 20
    assert sum(r["is_self"] for r in rows) == 1  # her games never count as mine


def test_reexport_does_not_bounce_shared_games(tmp_path):
    her, mine = tmp_path / "her.db", tmp_path / "mine.db"
    db.record_participants("1", 900, _rows(), db_path=her)
    share.import_games(share.export_games(her), mine)
    assert share.export_games(mine)["games"] == []


def test_own_sync_replaces_shared_copy(tmp_path):
    her, mine = tmp_path / "her.db", tmp_path / "mine.db"
    db.record_participants("1", 900, _rows(), db_path=her)
    share.import_games(share.export_games(her), mine)
    assert db.record_participants("1", 900, _rows(me=2), db_path=mine) == 10
    assert len(db.get_participants(mine)) == 10


def test_rejects_foreign_or_bad_files(tmp_path):
    import pytest
    with pytest.raises(ValueError):
        share.import_games({"format": "other"}, tmp_path / "x.db")
    bad = {"format": share.FORMAT, "version": 1,
           "games": [{"duration": 900, "players": [{"champion_id": "Ahri", "kills": "9"}] * 10},
                     {"duration": 60, "players": _rows()}]}
    assert share.import_games(bad, tmp_path / "x.db") == {"added": 0, "duplicates": 0, "invalid": 2}


def test_api_export_and_import(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from backend.api import server
    target = tmp_path / "mine.db"
    monkeypatch.setattr(db, "DB_PATH", target)
    monkeypatch.setattr(share, "_default_export_folder", lambda: tmp_path)
    db.record_participants("9", 900, _rows(), db_path=target)
    client = TestClient(server.app)
    out = client.post("/api/history/export").json()
    assert out["games"] == 1 and (tmp_path / out["file"]).is_file()
    other = tmp_path / "other.db"
    monkeypatch.setattr(db, "DB_PATH", other)
    reply = client.post("/api/history/share-import",
                        content=(tmp_path / out["file"]).read_bytes())
    assert reply.status_code == 200 and reply.json()["added"] == 1
    assert client.post("/api/history/share-import", content=b"{}").status_code == 400
