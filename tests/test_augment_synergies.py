"""Research S1-S70 synergies: data rules now, curated lists only with history."""
import json
from types import SimpleNamespace

from backend.engine.augment_synergies import (
    BLOCK, SYNERGY_FILE, SynergyContext, SynergyTable, build_context, load_table,
)
from backend.models import CCAbility, CCProfile


def ctx(**kw):
    return SynergyContext(**kw)


def test_table_is_valid_and_marked_as_proposal():
    data = json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))
    assert data["status"].startswith("Decidido")
    allowed = {1, -1, BLOCK}
    ids = [r["id"] for r in data["rules"]]
    assert len(ids) == len(set(ids)) and len(ids) >= 70
    for rule in data["rules"]:
        assert rule["effect"] in allowed and rule["confidence"] in {"certo", "provavel", "por_confirmar"}
        assert rule["augments"] and rule["reason"]
        # Curated champion lists are never "certo" (owner decision via coordinator 24/11),
        # unless the rule carries evidence checked against data (K rules, approved 25/11).
        conds = [rule.get("when") or {}] + rule.get("any_of", []) + rule.get("none_of", [])
        if any("champ" in c or "champ_not" in c or "allies_any" in c for c in conds):
            assert (rule["confidence"] in ("provavel", "por_confirmar")
                    or rule["id"] in {"S12", "S16"} or rule.get("evidence"))


def test_blocks_need_the_data_and_come_first():
    table = load_table()
    melee = ctx(champion_id="garen", role="fighter", attack_range=175.0)
    assert table.evaluate("Draw Your Sword", melee)[0] == BLOCK
    assert table.evaluate("Draw Your Sword", ctx(champion_id="x"))[0] == 0  # range unknown
    energy = ctx(champion_id="zed", resource="energy")
    assert table.evaluate("Overflow", energy)[:2] == (BLOCK, "needs mana")
    assert table.evaluate("Overflow", ctx(champion_id="ryze", resource="mana"))[0] == 0
    no_mark = ctx(spells=frozenset({"flash", "heal"}))
    assert table.evaluate("Biggest Snowball Ever", no_mark)[0] == BLOCK
    assert table.evaluate("Flashy", no_mark)[0] == 0
    assert table.evaluate("Biggest Snowball Ever", ctx(spells=frozenset({"mark", "flash"})))[0] == 0


def test_data_rules_apply_now():
    table = load_table()
    assert table.evaluate("Upgrade Collector", ctx(build_items=frozenset({"6676"})))[0] == 1
    assert table.evaluate("Upgrade Collector", ctx(build_items=frozenset({"3031"})))[0] == -1
    crit = ctx(role="fighter", build_tags={"CriticalStrike": 1})
    assert table.evaluate("It's Critical", crit)[0] == 1
    assert table.evaluate("Courage of the Colossus", ctx(hard_cc=2))[0] == 1
    assert table.evaluate("Courage of the Colossus", ctx(hard_cc=0))[0] == -1
    assert table.evaluate("Courage of the Colossus", ctx(hard_cc=1))[0] == 0
    # 15/12 (R14): Arena-only augments (Frost Wraith...) are gone from the table.
    assert table.evaluate("Frost Wraith", ctx(chosen=frozenset({"cruelty"})))[0] == 0


def test_curated_lists_need_confirming_history():
    table = load_table()
    swain = ctx(champion_id="swain", role="mage")
    assert table.evaluate("Dawnbringer's Resolve", swain)[0] == 0                  # no history
    assert table.evaluate("Dawnbringer's Resolve", swain, (10, 20), 0.5)[0] == 0   # n < 30
    assert table.evaluate("Dawnbringer's Resolve", swain, (20, 30), 0.5)[0] == 1   # confirmed
    assert table.evaluate("Dawnbringer's Resolve", swain, (12, 30), 0.5)[0] == 0   # record disagrees


def test_cap_and_switches():
    table = load_table()
    both = ctx(role="marksman", build_tags={"CriticalStrike": 2})
    assert table.evaluate("It's Critical", both)[0] == 1   # several +1 still +1
    off = SynergyTable({"settings": {"enabled": False},
                        "rules": json.loads(SYNERGY_FILE.read_text())["rules"]})
    assert off.evaluate("Upgrade Collector", ctx(build_items=frozenset({"6676"})))[0] == 0
    no_hist = SynergyTable({"settings": {"provavel_needs_history": False},
                            "rules": json.loads(SYNERGY_FILE.read_text())["rules"]})
    assert no_hist.evaluate("Dawnbringer's Resolve", ctx(champion_id="swain"))[0] == 1


def test_build_context_reads_kit_items_and_live_data():
    champ = SimpleNamespace(role="mage", cc_profile=CCProfile(abilities=[
        CCAbility("a", "stun", True, 1.0, 10.0), CCAbility("b", "slow", False, 1.0, 5.0)]))
    items = {"3157": SimpleNamespace(tags=["SpellDamage", "Active"])}
    sd = SimpleNamespace(get_item=lambda i: items.get(i))
    c = build_context("annie", champ, ["3157", ""], ["Cruelty", None], sd=sd,
                      live_stats={"attackRange": 625.0}, spells=["Flash", "Mark"],
                      resource="MANA")
    assert c.hard_cc == 1 and c.attack_range == 625.0 and c.resource == "mana"
    assert c.spells == {"flash", "mark"} and c.build_tags == {"SpellDamage": 1, "Active": 1}
    assert c.chosen == {"cruelty"}


def test_live_client_spells_and_resource_are_parsed():
    from backend.collectors.lcda import parse_game_snapshot
    from backend.models import GamePhase
    raw = {"activePlayer": {"riotId": "a#1", "championStats": {"resourceType": "ENERGY",
                                                               "attackRange": 125.0}},
           "allPlayers": [{"riotId": "a#1", "championName": "Zed", "team": "ORDER",
                           "summonerSpells": {"summonerSpellOne": {"displayName": "Flash"},
                                              "summonerSpellTwo": {"displayName": "Mark"}}}],
           "gameData": {}}
    snap = parse_game_snapshot(raw, GamePhase.IN_GAME)
    assert snap.summoner_spells == ["Flash", "Mark"] and snap.resource_type == "ENERGY"
    assert snap.champion_stats["attackRange"] == 125.0


def test_offer_tiers_show_blocked_augment_as_e(monkeypatch):
    from backend.api import server
    monkeypatch.setattr(server.tier_service, "enabled", lambda: True)
    monkeypatch.setattr(server.tier_service.provider, "augment_tier",
                        lambda c, a: {"tier": "S", "rank": 8, "level": "champion"})
    out = server._augment_tier_payload("zed", ["1"], adjust=lambda a: (BLOCK, "needs mana"))
    t = out["augment_tiers"]["1"]
    assert t["adjusted_tier"] == "E" and t["adjust"] == -1 and t["adjust_reason"] == "needs mana"


def test_kit_only_rules_are_priors_skipped_with_champion_games():
    """Owner 25/11: champion/role rules are already inside the champion ΔWR."""
    table = load_table()
    rules = {r["id"]: r for r in json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))["rules"]}
    assert SynergyTable.is_prior(rules["S41"]) and not SynergyTable.is_prior(rules["K1"])
    assert not SynergyTable.is_prior(rules["M5"])           # depends on chosen augments
    garen = ctx(champion_id="garen")
    assert table.evaluate("Spin To Win", garen, (20, 30), 0.5)[0] == 1
    assert table.evaluate("Spin To Win", garen, (20, 30), 0.5, champion_level=True)[0] == 0


def test_corrections_from_aramhex_are_applied():
    table = load_table()
    rules = {r["id"]: r for r in json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))["rules"]}
    assert "Dashing" not in rules["S37"]["augments"]
    assert "Goredrink" not in rules["S23"]["augments"]
    assert rules["S43"]["confidence"] == "por_confirmar"
    assert "gwen" not in table.lists["SPIN"]


def test_synergy_arrow_survives_when_the_tier_cannot_move(monkeypatch):
    """Owner 03/12: an OP augment with a kit synergy still shows the up arrow."""
    from backend.api import server
    monkeypatch.setattr(server.tier_service, "enabled", lambda: True)
    monkeypatch.setattr(server.tier_service.provider, "augment_tier",
                        lambda c, a: {"tier": "OP", "rank": 2, "level": "champion"})
    out = server._augment_tier_payload("sett", ["1"], adjust=lambda a: (1, "your damage comes from Q"))
    t = out["augment_tiers"]["1"]
    assert t["adjust"] == 0 and t["adjust_reason"] is None
    assert t["signal"] == 1 and t["signal_reason"] == "your damage comes from Q"
    out = server._augment_tier_payload("sett", ["1"], adjust=lambda a: (0, None))
    assert out["augment_tiers"]["1"]["signal"] == 0


def test_packages_raise_augments_of_the_chosen_package():
    """Owner 15/12 (P1): a chosen augment raises the other members of its
    package by one step. Packages come from the augment mechanics, not from
    any third-party pair list."""
    table = load_table()
    data = json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))
    packages = data["packages"]
    assert {p["id"] for p in packages} >= {"PK_TANK_HP", "PK_ON_HIT", "PK_CRIT", "PK_HASTE",
                                           "PK_MANA", "PK_HEAL_SHIELD", "PK_BURN"}
    for pack in packages:
        assert len(pack["augments"]) >= 2 and pack["reason"] and pack["confidence"] == "certo"
    tank = ctx(chosen=frozenset({"goliath"}))
    step, _reason, rule_id = table.evaluate("Heavy Hitter", tank)
    assert step == 1 and rule_id == "PK_TANK_HP"
    assert table.evaluate("Heavy Hitter", ctx())[0] == 0
    assert table.evaluate("Eureka", ctx(chosen=frozenset({"recursion"})))[2] == "PK_HASTE"
    assert table.evaluate("Jeweled Gauntlet", ctx(chosen=frozenset({"vulnerability"})))[0] == 1
    # A package never lifts a blocked augment (Overflow without mana).
    mana_pick = ctx(chosen=frozenset({"mindtomatter"}), resource="energy")
    assert table.evaluate("Overflow", mana_pick)[0] == BLOCK
    # Packages are situational (chosen augments), so they also apply at champion level.
    assert table.evaluate("Heavy Hitter", tank, champion_level=True)[0] == 1


def test_packages_can_be_switched_off():
    data = json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))
    data["settings"] = {**data["settings"], "packages_enabled": False}
    table = SynergyTable(data)
    assert table.evaluate("Heavy Hitter", ctx(chosen=frozenset({"goliath"})))[0] == 0


def test_package_members_are_mayhem_augments():
    """Owner 15/12: package members must exist in the Mayhem catalog (Arena
    names such as Slow Cooker or Holy Fire never fire), and the new packages
    from the 12 categories (ally support, AP, AD, mana, immobilize trigger)
    are present."""
    from backend.engine.augment_synergies import _norm
    catalog_file = SYNERGY_FILE.parent / "mayhem_catalog_wiki.json"
    catalog = {_norm(a["name"]) for a in json.loads(catalog_file.read_text(encoding="utf-8"))["augments"]}
    data = json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))
    ids = {p["id"] for p in data["packages"]}
    assert ids >= {"PK_AP_SCALING", "PK_AD", "PK_CC_TRIGGER", "PK_MANA", "PK_HEAL_SHIELD", "PK_BURN"}
    for pack in data["packages"]:
        missing = [a for a in pack["augments"] if _norm(a) not in catalog]
        assert not missing, (pack["id"], missing)
    table = load_table()
    assert table.evaluate("Cruelty", ctx(chosen=frozenset({"souleater"})))[2] == "PK_CC_TRIGGER"
    assert table.evaluate("Goliath", ctx(chosen=frozenset({"queststeelyourheart"})))[0] == 1


def test_site_matrix_rules_15_12():
    """Owner 15/12 (site matrix R5-R9, R13, packages): mechanic-confirmed pairs."""
    table = load_table()
    def chosen(*names):
        return ctx(chosen=frozenset(n.lower().replace(" ", "").replace("'", "").replace(":", "") for n in names))
    assert table.evaluate("Jeweled Bracelet", chosen("Jeweled Gauntlet"))[0] == 1
    assert table.evaluate("Don't Blink", chosen("Ice Cold"))[0] == 1
    assert table.evaluate("Goliath", chosen("Glass Cannon"))[0] == BLOCK
    assert table.evaluate("Glass Cannon", chosen("Tank Engine"))[0] == BLOCK
    assert table.evaluate("Overflow", ctx(resource="mana", chosen=frozenset({"ominouspact"})))[0] == -1
    assert table.evaluate("Final Form", chosen("Back To Basics"))[0] == BLOCK
    assert table.evaluate("Back To Basics", chosen("Fey Magic"))[0] == BLOCK
    assert table.evaluate("Mystic Punch", chosen("Ethereal Weapon"))[0] == 1
    assert table.evaluate("Phenomenal Evil", chosen("Shrink Engine"))[0] == 1
    assert table.evaluate("First-Aid Kit", chosen("Protein Shake"))[0] == 1
    assert table.evaluate("Zealot", chosen("Master of Duality"))[0] == 1


def test_no_arena_names_left():
    """R14: every augment named in the table exists in the Mayhem catalogue."""
    catalog = json.loads((SYNERGY_FILE.parent / "mayhem_catalog_wiki.json").read_text(encoding="utf-8"))
    def n(x):
        return "".join(c for c in x.lower() if c.isalnum())
    names = {n(a["name"]) for a in catalog["augments"]}
    names |= {n(a["name"].replace("Quest: ", "")) for a in catalog["augments"]}
    data = json.loads(SYNERGY_FILE.read_text(encoding="utf-8"))
    used = [a for r in data["rules"] for a in r["augments"] + (r.get("when") or {}).get("chosen_any", [])]
    used += [a for p in data["packages"] for a in p["augments"]]
    packs = {"@" + p["id"] for p in data["packages"]}
    assert [a for a in used if a.startswith("@") and a not in packs] == []
    used = [a for a in used if not a.startswith("@")]
    assert [a for a in used if n(a) not in names] == []
