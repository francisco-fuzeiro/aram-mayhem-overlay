from backend.api.server import _cap_context_op


def test_context_cannot_create_op_but_list_op_and_owner_pick_stay():
    tiers = {
        "a": {"tier": "S", "adjusted_tier": "OP", "adjust": 1, "adjust_reason": "fits"},
        "b": {"tier": "OP", "adjusted_tier": "OP", "adjust": 0},
        "c": {"tier": "A", "adjusted_tier": "OP", "owner_pick": True},
        "d": {"tier": "A", "adjusted_tier": "OP", "adjust": 2, "adjust_reason": "x"},
    }
    assert _cap_context_op(tiers) == 2
    assert tiers["a"]["adjusted_tier"] == "S" and tiers["a"]["adjust"] == 0
    assert tiers["b"]["adjusted_tier"] == "OP"
    assert tiers["c"]["adjusted_tier"] == "OP"
    assert tiers["d"]["adjusted_tier"] == "S" and tiers["d"]["adjust"] == 2
