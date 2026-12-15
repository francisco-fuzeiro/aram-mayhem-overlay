from backend.tierdb.context_adjust import context_votes


def test_shred_is_never_not_used_by_a_build_without_pen_items():
    ryze = {"ap": 1.0, "mana": 0.8, "hp": 0.3, "cdr": 0.4}
    votes = context_votes({"pen": 0.7}, demand=ryze)
    assert votes["build"][0] >= 0
    votes = context_votes({"crit": 0.7}, demand=ryze)
    assert votes["build"][0] < 0
