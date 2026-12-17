"""Owner 14/12: the weighting is judged against the owner's own labels."""
import json
from pathlib import Path

from scripts.evaluate_owner_gold import GOLD_FILE, verdict


def test_verdict_bands():
    assert verdict("good", "A") is True and verdict("good", "B") is False
    assert verdict("bad", "C") is True and verdict("bad", "B") is False
    assert verdict(None, "OP") is None and verdict("good", None) is None


def test_gold_file_is_well_formed():
    pairs = json.loads(Path(GOLD_FILE).read_text(encoding="utf-8"))["pairs"]
    assert {"champion", "augment", "augment_id", "label"} <= set(pairs[0])
    assert all(p["label"] in ("good", "bad", None) for p in pairs)
    assert any(p["champion"] == "missfortune" and p["augment_id"] == "1092"
               and p["label"] == "good" for p in pairs)


def test_second_gold_file_is_well_formed():
    from scripts.evaluate_owner_gold import SECOND_GOLD_FILE
    doc = json.loads(Path(SECOND_GOLD_FILE).read_text(encoding="utf-8"))
    assert "CC BY" in json.dumps(doc)
    pairs = doc["pairs"]
    assert len(pairs) >= 150
    assert all(p["label"] in ("good", "bad") for p in pairs)
    assert {p["label"] for p in pairs} == {"good", "bad"}
