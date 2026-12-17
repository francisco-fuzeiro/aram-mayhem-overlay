from backend.desktop import updater


def _release(tag="v1.0.12", **extra):
    data = {
        "tag_name": tag, "draft": False, "prerelease": False, "body": "notes",
        "assets": [{"name": f"ARAM-Oracle-{tag}-setup.exe",
                    "browser_download_url": f"https://github.com/x/y/releases/download/{tag}/a-setup.exe"}],
    }
    data.update(extra)
    return data


def test_newer_release_is_an_update():
    update = updater.pick_update(_release("v1.0.12"), 11)
    assert update is not None and update.build == 12 and update.asset_name.endswith("-setup.exe")


def test_same_or_older_release_is_not_an_update():
    assert updater.pick_update(_release("v1.0.12"), 12) is None
    assert updater.pick_update(_release("v1.0.3"), 12) is None


def test_source_checkout_never_updates():
    assert updater.pick_update(_release("v1.0.99"), None) is None
    assert updater.check_for_update() is None  # tests are not frozen


def test_prerelease_bad_tag_and_foreign_asset_are_ignored():
    assert updater.pick_update(_release("v1.0.20", prerelease=True), 1) is None
    assert updater.pick_update(_release("nightly"), 1) is None
    bad = _release("v1.0.20")
    bad["assets"][0]["browser_download_url"] = "https://evil.example/a-setup.exe"
    assert updater.pick_update(bad, 1) is None


def test_baked_build_info_wins_over_git(tmp_path, monkeypatch):
    from backend import build_info, feature_diagnostics
    info = tmp_path / "build_info.json"
    info.write_text('{"version": "1.0.7", "build": 7, "code": "abcdef1234"}', encoding="utf-8")
    monkeypatch.setattr(build_info, "BUILD_INFO_FILE", info)
    build_info.build_info.cache_clear()
    try:
        assert build_info.packaged_build_number() == 7
        assert feature_diagnostics._git_sha() == "abcdef1"
    finally:
        build_info.build_info.cache_clear()
