"""Field 30/11 (Xin Zhao): "B #57/237" — the tier is a share of the rows with
champion games, so the shown position must use that same denominator."""
from backend.tierdb.runtime import _apply_rank_tiers


def test_shown_total_is_the_tier_base_for_played_rows():
    played = [{"rank": r, "level": "champion", "rank_total": 237} for r in range(1, 181)]
    borrowed = [{"rank": r, "level": "borrowed", "rank_total": 237} for r in range(181, 238)]
    _apply_rank_tiers(played + borrowed)
    still_here = played[56]
    assert (still_here["tier"], still_here["rank"], still_here["rank_total"]) == ("B", 57, 180)
    assert played[4]["tier"] == "OP" and played[4]["rank_total"] == 180
    assert borrowed[0]["tier"] == "E" and borrowed[0]["rank_total"] == 237
