"""Continuous situational augment score (owner decisions 24/11)."""
import json

import pytest

from backend.api import server
from backend.tierdb import service as tier_service
from backend.tierdb.situational_score import (
    SituationalWeights, load_weights, position_of, situational_delta)

HAND = SituationalWeights()


def test_hand_weights_file_is_the_decided_proposal():
    w = load_weights(calibration=None)
    assert w.source == "hand" and w.total_cap_pp == 3.0
    assert w.pp("build") == 1.5 and w.pp("synergy") == 1.5 and w.pp("impact") == 0.0


def test_total_is_capped_at_three_points():
    votes = {"build": (1.0, "fits your build"), "synergy": (1.0, "stacks"),
             "enemy": (1.0, "tanks"), "sustain": (1.0, "heals")}
    delta, reason, parts = situational_delta(votes, HAND)
    assert sum(parts.values()) == 5.0
    assert delta == 3.0
    assert reason in {"fits your build", "stacks"}  # the biggest contributor leads


def test_no_votes_no_change_and_missing_data_never_moves():
    assert situational_delta({}, HAND) == (0.0, None, {})
    assert situational_delta({"build": (0.0, None)}, HAND)[0] == 0.0


def test_position_excludes_its_own_base_entry():
    effects = [5.0, 3.0, 1.0, 0.0, -1.0]
    assert position_of(1.0, 1.0, effects) == 3        # unchanged
    assert position_of(4.0, 1.0, effects) == 2        # +3 pp passes the 3.0 entry
    assert position_of(-2.0, 1.0, effects) == 5       # below everything else


def test_calibration_needs_acceptance(tmp_path):
    cal = tmp_path / "cal.json"
    cal.write_text(json.dumps({"accepted": False, "pp_per_vote": {"build": 9}}))
    assert load_weights(calibration=cal).pp("build") == 1.5
    cal.write_text(json.dumps({"accepted": True, "pp_per_vote": {"build": 2.0, "impact": 5}}))
    w = load_weights(calibration=cal)
    assert w.source == "calibrated" and w.pp("build") == 2.0
    assert w.pp("impact") == 0.0          # impact keeps its own holdout gate


EXPORT = {
    "schema_version": 1, "patch": "16.23", "run_id": 1,
    "generated_at": "2026-11-24T00:00:00+00:00", "sources": [],
    "augment_columns": ["augment_id", "rank", "tie_group", "tier", "level", "confidence",
                        "rank_all", "effect_pp"],
    "augments": {"ahri": {"gold": [
        ["1", 1, 1, "S", "champion", "high", i + 1, round(6.0 - i * 0.5, 2)]
        for i in range(0)] + [
        [str(100 + i), i + 1, i + 1, "S", "champion", "high", i + 1, round(10.0 - i * 0.2, 2)]
        for i in range(40)] + [["900", 41, 41, "E", "borrowed", "low", 41, 12.0]]}},
    "champion_columns": ["champion_id", "rank", "tie_group", "tier", "confidence", "potential"],
    "champions": [["ahri", 1, 1, "S", "high", "low"]],
}


@pytest.fixture()
def tiers(tmp_path, monkeypatch):
    export = tmp_path / "tierlist.json"
    export.write_text(json.dumps(EXPORT), encoding="utf-8")
    svc = tier_service.TierListService(export_path=export,
                                       preferences_path=tmp_path / "p.json",
                                       db_path=tmp_path / "t.sqlite")
    monkeypatch.setattr(server, "tier_service", svc)
    monkeypatch.setattr("backend.tierdb.situational_score.CALIBRATION_FILE", tmp_path / "none.json")
    return svc


def _adjuster(votes, block=None):
    def adjust(_aid):
        return 0, None
    adjust.situational = lambda _aid: {"block": block, "votes": votes}
    return adjust


def test_offer_moves_by_position_and_never_leaks_the_effect(tiers):
    # #31 of 40 (effect 4.0, tier D by share) + 3 pp -> 7.0 -> position 16 -> tier B
    out = server._augment_tier_payload(
        "ahri", ["130"], adjust=_adjuster({"build": (1.0, "fits your build"),
                                           "synergy": (1.0, "stacks with your augments")}))
    t = out["augment_tiers"]["130"]
    assert t["tier"] == "D" and t["adjusted_rank"] == 16 and t["adjusted_tier"] == "B"
    assert t["adjust"] == 1 and t["adjust_reason"] in {"fits your build",
                                                       "stacks with your augments"}
    assert "effect_pp" not in t


def test_borrowed_tier_follows_its_effect_in_the_champion_list():
    from backend.tierdb.runtime import _place_borrowed
    effects = [10.0 - i * 0.2 for i in range(40)]
    rows = [{"level": "borrowed", "tier": "E", "effect_pp": 1.0},
            {"level": "borrowed", "tier": "E", "effect_pp": None},
            {"level": "champion", "tier": "S", "effect_pp": 9.0}]
    _place_borrowed(rows, effects)
    assert rows[0]["tier"] == "E"          # below every measured augment
    assert rows[1]["tier"] == "E"          # no effect -> unchanged
    assert rows[2]["tier"] == "S"          # champion rows untouched
    rows = [{"level": "borrowed", "tier": "E", "effect_pp": 7.1}]
    _place_borrowed(rows, effects)
    assert rows[0]["estimated_rank"] == 16 and rows[0]["tier"] == "C"   # B capped at C


def test_borrowed_is_capped_at_c_and_block_is_e(tiers):
    # Owner 14/12: no games on the champion -> class/global effect placed in
    # the champion's list, never above C (owner 14/12, second pass).
    out = server._augment_tier_payload("ahri", ["900"], adjust=_adjuster({"build": (1.0, "x")}))
    t = out["augment_tiers"]["900"]
    assert t["tier"] == "C" and t["adjusted_tier"] == "C" and t["level"] == "borrowed"
    out = server._augment_tier_payload("ahri", ["101"], adjust=_adjuster({}, block="needs mana"))
    t = out["augment_tiers"]["101"]
    assert t["adjusted_tier"] == "E" and t["adjust_reason"] == "needs mana"


def test_affinity_raises_one_tier_and_never_beats_a_block(tiers):
    # Owner 14/12 (proposal 2): Thread the Needle on Katarina-like champions.
    adjust = _adjuster({})
    adjust.affinity = lambda aid: (1, "uses both AD and AP") if aid == "130" else (0, None)
    t = server._augment_tier_payload("ahri", ["130"], adjust=adjust)["augment_tiers"]["130"]
    assert t["tier"] == "D" and t["adjusted_tier"] == "C"
    assert t["adjust"] == 1 and t["adjust_reason"] == "uses both AD and AP"
    blocked = _adjuster({}, block="needs mana")
    blocked.affinity = adjust.affinity
    t = server._augment_tier_payload("ahri", ["130"], adjust=blocked)["augment_tiers"]["130"]
    assert t["adjusted_tier"] == "E"


def test_affinity_table_reads_lists_and_names():
    from backend.engine.augment_affinity import load_affinities
    table = load_affinities()
    assert table.evaluate("Thread the Needle", "katarina")[0] == 1
    assert table.evaluate("Master of Duality", "ezreal")[0] == 1
    assert table.evaluate("Overflow", "ryze")[0] == 1
    assert table.evaluate("Thread the Needle", "garen") == (0, None)


def test_owner_override_sets_the_tier_and_survives_the_context(tmp_path, monkeypatch, tiers):
    # Owner 14/12 (option 3): Miss Fortune + Vulnerability is OP whatever the data says.
    from backend.tierdb import runtime
    path = tmp_path / "owner.json"
    path.write_text(json.dumps({"overrides": [
        {"champion": "Ahri", "augment": "x", "augment_id": "130", "tier": "OP"}]}))
    monkeypatch.setattr(runtime, "OWNER_OVERRIDES_FILE", path)
    server.tier_service.provider._mtime = None
    out = server._augment_tier_payload("ahri", ["130", "131"], adjust=_adjuster({}))
    t = out["augment_tiers"]["130"]
    assert t["tier"] == "OP" and t["adjusted_tier"] == "OP" and t["owner_pick"] is True
    assert out["augment_tiers"]["131"]["owner_pick"] is None
    server.tier_service.provider._mtime = None
    out = server._augment_tier_payload("ahri", ["130"], adjust=_adjuster({}, block="needs mana"))
    assert out["augment_tiers"]["130"]["adjusted_tier"] == "E"


def test_shipped_owner_overrides_cover_the_owner_cases():
    from backend.tierdb.runtime import load_owner_overrides
    table = load_owner_overrides()
    assert table[("missfortune", "1092")]["tier"] == "OP"
    assert table[("nidalee", "1113")]["tier"] == "S"


def test_affinity_lifts_a_few_data_augment_past_its_cap(tiers):
    # Owner 14/12: few-data capped at C, a kit affinity may still add one step.
    adjust = _adjuster({})
    adjust.affinity = lambda aid: (1, "scales with mana")
    t = server._augment_tier_payload("ahri", ["900"], adjust=adjust)["augment_tiers"]["900"]
    assert t["tier"] == "C" and t["adjusted_tier"] == "B"


def test_arammayhem_trap_lowers_one_tier_and_never_beats_a_block(tiers):
    # Owner 15/12 (R3): a "trap" combo tag moves the shown tier down one step,
    # never into E, and always shows the conflict arrow with the credit.
    adjust = _adjuster({})
    adjust.affinity = lambda aid: (0, None)
    adjust.combo = lambda aid, level=None: ((-1, "known trap combo (Data: arammayhem.com)")
                                            if aid == "130" else (0, None))
    t = server._augment_tier_payload("ahri", ["130"], adjust=adjust)["augment_tiers"]["130"]
    assert t["tier"] == "D" and t["adjusted_tier"] == "D"   # E is for blocks only
    assert t["signal"] == -1 and "arammayhem" in t["signal_reason"]
    blocked = _adjuster({}, block="needs mana")
    blocked.affinity = adjust.affinity
    blocked.combo = lambda aid, level=None: (1, "known strong combo (Data: arammayhem.com)")
    t = server._augment_tier_payload("ahri", ["130"], adjust=blocked)["augment_tiers"]["130"]
    assert t["adjusted_tier"] == "E"
