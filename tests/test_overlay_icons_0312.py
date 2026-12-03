"""Redesign 03/12: icon sources and key validation (no network)."""
from backend.overlay import icons


def test_invalid_keys_never_build_a_path_or_url():
    for kind, key in (("item", "../x"), ("item", "a/b"), ("nope", "1"), ("item", ""),
                      ("champion", "x" * 65)):
        assert icons.cache_path(kind, key) is None
        assert icons.source_url(kind, key) is None


def test_stat_icons_are_unversioned_ddragon_paths():
    assert icons.source_url("stat", "hp").endswith(
        "/cdn/img/perk-images/StatMods/StatModsHealthScalingIcon.png")
    assert icons.source_url("stat", "omnivamp") is None


def test_game_data_paths_map_to_communitydragon_and_reject_traversal():
    url = icons.game_data_url(
        "/lol-game-data/assets/ASSETS/UX/Kiwi/Augments/Icons/StillHere_large.png")
    assert url == icons.CD_GAME_DATA + "assets/ux/kiwi/augments/icons/stillhere_large.png"
    assert icons.game_data_url("/lol-game-data/assets/../x.png") is None
    assert icons.game_data_url("http://evil/x.png") is None


def test_augment_rows_prefer_the_large_icon():
    rows = [{"id": 1, "augmentSmallIconPath": "s.png", "augmentLargeIconPath": "l.png"},
            {"id": 2, "augmentSmallIconPath": "s2.png"}, {"name": "no id"}]
    assert icons.augment_icon_paths(rows) == {"1": "l.png", "2": "s2.png"}


def test_champion_aliases_resolve_to_data_dragon_ids():
    index = icons.champion_id_index({"data": {
        "MonkeyKing": {"id": "MonkeyKing", "name": "Wukong"},
        "DrMundo": {"id": "DrMundo", "name": "Dr. Mundo"}}})
    assert index["wukong"] == "MonkeyKing" and index["monkeyking"] == "MonkeyKing"
    assert index["drmundo"] == "DrMundo"


def test_cached_icon_is_served_without_network(tmp_path, monkeypatch):
    monkeypatch.setattr(icons, "ICON_DIR", tmp_path)
    path = tmp_path / "item" / "3065.png"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\x89PNG fake")
    monkeypatch.setattr(icons, "source_url", lambda *a: (_ for _ in ()).throw(AssertionError))
    assert icons.get_icon("item", "3065") == path


def test_ability_icons_come_from_the_champion_spells_in_qwer_order(monkeypatch):
    detail = {"data": {"Sett": {"spells": [{"image": {"full": n + ".png"}}
                                           for n in ("SettQ", "SettW", "SettE", "SettR")]}}}
    assert icons.ability_images(detail) == ["SettQ", "SettW", "SettE", "SettR"]
    assert icons.ability_images({"data": {"X": {"spells": [{"image": {"full": "../a.png"}}] * 4}}}) == []
    monkeypatch.setattr(icons, "_dd_version", lambda: "16.23.1")
    monkeypatch.setattr(icons, "_champion_ids", {"sett": "Sett"})
    monkeypatch.setattr(icons, "_ability_images", {"Sett": ["SettQ", "SettW", "SettE", "SettR"]})
    assert icons.source_url("ability", "Sett_W").endswith("/cdn/16.23.1/img/spell/SettW.png")
    assert icons.source_url("ability", "Sett_X") is None
    assert icons.source_url("ability", "Nobody_Q") is None
