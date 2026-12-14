"""Desktop Tier list tab (owner 14/12): read-only browse API.

Never win rates, effects or game counts (decision 23/11); data credit with
links on every response that carries tiers (AramMeta terms 25/11)."""
import json

import pytest
from fastapi.testclient import TestClient

from backend.api import server
from backend.tierdb import service as tier_service
from backend.tierdb.runtime import TierListProvider, save_empirical_tiers_enabled

EXPORT = {
    "schema_version": 1, "patch": "16.24", "run_id": 1,
    "sources": [{"name": "aramhex", "license": "CC-BY-NC-4.0",
                 "attribution": "Synthetic", "url": "https://github.com/czgreat/aramhex-data"}],
    "augment_columns": ["augment_id", "rank", "tie_group", "tier", "level", "confidence",
                        "rank_all", "effect_pp"],
    "augments": {"ahri": {
        "gold": [["1001", 1, 1, "S", "champion", "high", 2, 3.1],
                 ["1002", 2, 2, "A", "champion", "high", 3, 1.2]],
        "prismatic": [["3001", 1, 1, "S", "champion", "high", 1, 4.0],
                      ["3002", None, None, None, "borrowed", "low", None, 0.5]],
        "silver": [["2001", 1, 1, "B", "champion", "high", 4, -0.4]],
    }},
    "champion_columns": ["champion_id", "rank", "tie_group", "tier", "confidence", "potential"],
    "champions": [["garen", 2, 2, "B", "high", "low"], ["ahri", 1, 1, "S", "high", "very_high"]],
}
FORBIDDEN = {"wins", "games", "n", "win_rate", "wr", "effect_pp", "score", "confidence"}


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _keys(v)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    export = tmp_path / "tierlist.json"
    export.write_text(json.dumps(EXPORT), encoding="utf-8")
    prefs = tmp_path / "tierlist_preferences.json"
    svc = tier_service.TierListService(
        export_path=export, preferences_path=prefs, db_path=tmp_path / "t.sqlite")
    monkeypatch.setattr(server, "tier_service", svc)
    return TestClient(server.app), prefs


def test_provider_champion_list_is_ordered_by_rank(tmp_path):
    export = tmp_path / "tierlist.json"
    export.write_text(json.dumps(EXPORT), encoding="utf-8")
    p = TierListProvider(export, enabled=lambda: True)
    assert [r["champion_id"] for r in p.champion_list()] == ["ahri", "garen"]


def test_provider_augment_list_is_one_list_across_rarities(tmp_path):
    export = tmp_path / "tierlist.json"
    export.write_text(json.dumps(EXPORT), encoding="utf-8")
    p = TierListProvider(export, enabled=lambda: True)
    rows = p.augment_list("ahri")
    assert {r["rarity"] for r in rows} == {"gold", "prismatic", "silver"}
    ids = [r["augment_id"] for r in rows]
    assert ids.index("3001") < ids.index("1001")  # list rank, not rarity
    few = next(r for r in rows if r["augment_id"] == "3002")
    assert few["few_data"] is True
    assert ids[-1] == "3002" or few["tier"] != rows[-1]["tier"]
    assert not set(_keys(rows)) & FORBIDDEN


def test_browse_api_never_shows_win_rates_and_credits_sources(client):
    c, _ = client
    body = c.get("/api/tierlist/browse").json()
    assert body["enabled"] and [x["id"] for x in body["champions"]] == ["ahri", "garen"]
    assert body["champions"][0]["name"]
    labels = {s["label"]: s["url"] for s in body["sources"]}
    assert labels["AramHex"].startswith("https://") and "AramMeta" in labels
    detail = c.get("/api/tierlist/browse/Ahri").json()
    assert detail["champion"]["tier"] in ("OP", "S", "A", "B", "C", "D", "E")
    assert len(detail["augments"]) == 5
    meta = next(s for s in detail["sources"] if s["label"] == "AramMeta")
    assert meta["url"] == "https://arammeta.com/en/champions/ahri/?ref=mayhem-overlay"
    for payload in (body, detail):
        assert not set(_keys(payload)) & FORBIDDEN


def test_browse_api_respects_switch_and_unknown_champion(client):
    c, prefs = client
    assert c.get("/api/tierlist/browse/nobody").status_code == 404
    save_empirical_tiers_enabled(False, prefs)
    body = c.get("/api/tierlist/browse").json()
    assert body["enabled"] is False and body["champions"] == []
    assert c.get("/api/tierlist/browse/ahri").json()["augments"] == []


def test_settings_page_has_tierlist_tab_without_export():
    from pathlib import Path
    html = (Path(__file__).resolve().parents[1] / "frontend" / "settings.html").read_text("utf-8")
    assert 'id="tab-tierlist"' in html and 'id="panel-tierlist"' in html
    assert "/static/tierlist.js" in html
    js = (Path(__file__).resolve().parents[1] / "frontend" / "tierlist.js").read_text("utf-8")
    assert "export" not in html[html.index('id="panel-tierlist"'):].split("</section>")[0].lower()
    assert "clipboard" not in js.lower() and ".csv" not in js.lower()


def test_external_links_leave_the_settings_window():
    from backend.desktop.window import is_external_url
    assert is_external_url("https://arammeta.com/en/champions/ahri/?ref=mayhem-overlay")
    assert not is_external_url("http://localhost:8765/settings")
    assert not is_external_url("http://127.0.0.1:8765/static/settings.css")
