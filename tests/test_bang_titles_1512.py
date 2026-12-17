"""Field 15/12 (Nasus): BONK! was never identified when OCR read "!" as I/1/l."""
import json
from pathlib import Path

import pytest

from backend.collectors.slot_title_ocr import strict_match_title

CATALOG = Path(__file__).resolve().parents[1] / "data" / "cache" / "augments_v8_16.24.1.json"


@pytest.fixture(scope="module")
def names():
    if not CATALOG.exists():  # local CommunityDragon cache, not in Git (CI has none)
        pytest.skip("augment catalogue cache for 16.24 not present")
    raw = json.loads(CATALOG.read_text(encoding="utf-8"))
    return {k: v["name"] for k, v in raw.items() if isinstance(v, dict) and v.get("name")}


@pytest.mark.parametrize("text", ["BONK!", "BONKI", "BONK1", "BONKl", "BONK|", "BONK"])
def test_bonk_misreads_match(names, text):
    assert strict_match_title(text, names)[:2] == ("2111", "BONK!")


@pytest.mark.parametrize("text,expected", [("BEESIII", "BEES!!!"), ("BEES111", "BEES!!!"),
                                           ("Stats!", "Stats!")])
def test_other_bang_titles(names, text, expected):
    match = strict_match_title(text, names)
    assert match is not None and match[1] == expected


def test_alias_is_not_a_rival_and_lowercase_l_kept(names):
    # Titles without "!" are unchanged; a real trailing l stays a letter.
    assert strict_match_title("Juiced", names)[1] == "Juiced"
    assert strict_match_title("Typhoon", names)[1] == "Typhoon"
    assert strict_match_title("BONKERS", {"1": "BONK!", "2": "Bonkers"})[0] == "2"
