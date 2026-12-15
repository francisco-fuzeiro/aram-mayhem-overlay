"""Owner 15/12 (playaram.gg comparison, B2-B4): hybrid on-hit and bruiser
styles read from the most played cores, the two core items exported, and
items that transform shown with their final form."""
import sqlite3

from backend.tierdb.item_forms import display_name, final_form
from backend.tierdb.item_tiers import (ItemTierConfig, build_item_tiers, core_archetype,
                                       hybrid_item, style_builds)

CFG = ItemTierConfig(draws=50)
TYPES = {
    "heart": ("Health",), "visage": ("Health", "SpellBlock"), "botrk": ("Damage", "AttackSpeed"),
    "trinity": ("Health", "Damage"), "dd": ("Damage", "Armor"), "hydra": ("Damage",),
    "nashor": ("SpellDamage", "AttackSpeed"), "guinsoo": ("Damage", "AttackSpeed", "SpellDamage"),
    "wits": ("AttackSpeed", "SpellBlock"), "rabadon": ("SpellDamage",),
    "ardent": ("SpellDamage", "ManaRegen", "AttackSpeed"), "moon": ("SpellDamage", "Health", "ManaRegen"),
    "redemption": ("Health", "ManaRegen"), "mikael": ("ManaRegen", "SpellBlock"),
}
STYLES_OF = {"heart": "tank", "visage": "tank", "botrk": "ad", "trinity": "ad", "dd": "ad",
             "hydra": "ad", "rabadon": "ap", "redemption": "tank", "mikael": "ap",
             "ardent": "ap", "moon": "ap"}


def _rows(name, data):
    return build_item_tiers({name: data}, CFG, eligible=set(TYPES), boots_eligible=set())


def test_hybrid_and_bruiser_cores_are_recognised():
    assert hybrid_item(TYPES["nashor"]) and hybrid_item(TYPES["guinsoo"])
    assert core_archetype(("guinsoo", "nashor", "wits"), STYLES_OF, TYPES) == "hybrid"
    assert core_archetype(("heart", "botrk", "visage"), STYLES_OF, TYPES) == "bruiser"
    assert core_archetype(("trinity", "dd", "hydra"), STYLES_OF, TYPES) == "ad"


def test_enchanter_cores_stay_ap():
    # Ardent Censer has AP + attack speed, Redemption has health: both are
    # enchanter items, not hybrid or bruiser.
    assert not hybrid_item(TYPES["ardent"])
    assert core_archetype(("ardent", "moon", "redemption"), STYLES_OF, TYPES) == "ap"


def _trundle():
    # Most played core mixes tank and AD; the AD / tank split hides it.
    return {"base": (5000, 10000),
            "finals": {"heart": (3000, 6000), "botrk": (2600, 5000), "visage": (2000, 4000),
                       "trinity": (1600, 3000), "dd": (1300, 2500), "hydra": (900, 1800),
                       "rabadon": (500, 1000)},
            "boots": {}, "boots_base": (5000, 10000),
            "cores": [(("heart", "botrk", "visage"), 900, 1700, 0.17),
                      (("trinity", "dd", "hydra"), 500, 1000, 0.1)]}


def test_bruiser_build_becomes_default_with_its_core_first():
    data = _trundle()
    default, styles = style_builds("trundle", data, _rows("trundle", data), TYPES, config=CFG)
    assert default == "bruiser"
    b = styles["bruiser"]
    assert b.items[:3] == ("heart", "botrk", "visage")
    assert b.sources[:3] == ("core", "core", "core")
    assert "rabadon" not in b.items          # only the core's damage kind fills
    assert {"ad", "tank"} <= set(styles)     # in-match styles still there


def test_archetypes_can_be_switched_off():
    data = _trundle()
    cfg = ItemTierConfig(draws=50, archetypes=False)
    default, styles = style_builds("trundle", data, _rows("trundle", data), TYPES, config=cfg)
    assert "bruiser" not in styles and default in ("ad", "tank")


def test_final_form_names():
    assert final_form("3004") == "3042" and final_form("3031") is None
    names = {"3004": "Manamune", "3042": "Muramana", "3031": "Infinity Edge"}
    assert display_name("3004", names.get) == "Manamune → Muramana"
    assert display_name("3031", names.get) == "Infinity Edge"


def test_old_style_build_table_is_migrated(tmp_path):
    from backend.tierdb.store import SCHEMA, TierStore
    db = tmp_path / "t.sqlite"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA.replace("'ap', 'ad', 'tank', 'hybrid', 'bruiser'", "'ap', 'ad', 'tank'"))
    con.close()
    store = TierStore(db)
    sql = store.connection.execute(
        "SELECT sql FROM sqlite_master WHERE name='style_build'").fetchone()[0]
    store.close()
    assert "'hybrid'" in sql and "'bruiser'" in sql


def test_browse_builds_show_share_core_and_final_form(tmp_path, monkeypatch):
    import json
    from fastapi.testclient import TestClient
    from backend.api import server
    from backend.tierdb import service as tier_service
    from tests.test_tierlist_browse_tab_1412 import EXPORT, FORBIDDEN, _keys
    doc = dict(EXPORT, item_columns=["item_id", "rank", "tie_group", "tier", "level",
                                     "confidence"])
    doc["items"] = {"ahri": {
        "final": [], "boots": [], "reference": [], "boots_reference": "3020",
        "default_style": "hybrid",
        "styles": {"hybrid": {"share": 0.43, "items": ["3115", "3004", "3089", "3135"],
                              "core": ["3115", "3004"]},
                   "ap": {"share": 0.31, "items": ["6655", "3089", "3135", "4645"], "core": []}}}}
    export = tmp_path / "tierlist.json"
    export.write_text(json.dumps(doc), encoding="utf-8")
    svc = tier_service.TierListService(export_path=export,
                                       preferences_path=tmp_path / "p.json",
                                       db_path=tmp_path / "t.sqlite")
    monkeypatch.setattr(server, "tier_service", svc)
    names = {"3004": "Manamune", "3042": "Muramana"}

    class _Item:
        def __init__(self, n):
            self.name = n
    monkeypatch.setattr(server.static_data, "get_item",
                        lambda i: _Item(names[str(i)]) if str(i) in names else None)
    body = TestClient(server.app).get("/api/tierlist/browse/ahri").json()
    builds = body["builds"]
    assert [b["style"] for b in builds] == ["hybrid", "ap"]
    assert builds[0]["default"] and builds[0]["label"] == "Hybrid on-hit"
    assert builds[0]["share"] == 45 and builds[1]["share"] == 30
    assert [i["core"] for i in builds[0]["items"]] == [True, True, False, False]
    assert builds[0]["items"][1]["name"] == "Manamune → Muramana"
    assert builds[0]["boots"]["id"] == "3020"
    assert not set(_keys(builds)) & FORBIDDEN
