"""Owner 14/12: AramMeta (global) blended into the AramHex item data."""
from backend.tierdb.arammeta_blend import blend_champion

DOC = {
    "singleItems": {"top": [
        {"slug": "3004", "g": 600, "wr": 0.55, "pick": 0.6, "items": [{"id": 3004}]},
        {"slug": "3118", "g": 100, "wr": 0.50, "pick": 0.1, "items": [{"id": 3118}]},
    ], "bot": [], "popularBad": []},
    "boots": {"top": [{"slug": "3006", "g": 500, "wr": 0.52, "pick": 0.5}], "bot": []},
    "itemClusters": {"groups": [{"core": [{"id": 3078}, {"id": 3004}],
                                 "options": [{"id": 3031, "exactGames": 200, "wr": 0.56}]}]},
}


def test_global_sample_weighs_as_much_as_the_cn_one():
    d = {"base": (5000, 10000), "finals": {"3118": (4000, 8000)},
         "boots": {"3020": (3000, 6000)}, "cores": [(("3118", "4005", "4628"), 2000, 4000, 0.4)]}
    assert blend_champion(d, DOC)
    # AramMeta has 1000 games (600 / 0.6): f = 10; 0.5 * 8000 + 0.5 * 10 * 100
    assert d["finals"]["3118"][1] == 4500
    assert d["finals"]["3004"][1] == 3000          # Tear item only global: 0.5 * 10 * 600
    assert d["boots"]["3006"][1] == 2500 and d["boots"]["3020"][1] == 3000
    assert (("3078", "3004", "3031"), 560, 1000, 0.2) in d["cores"]
    assert any(c[0] == ("3118", "4005", "4628") and c[2] == 2000 for c in d["cores"])


def test_unreadable_file_leaves_the_champion_on_aramhex():
    d = {"base": (50, 100), "finals": {"1": (5, 10)}, "boots": {}, "cores": []}
    assert not blend_champion(d, {})
    assert d["finals"] == {"1": (5, 10)}
