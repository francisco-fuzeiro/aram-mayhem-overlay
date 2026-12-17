# Windows installer

`ARAM-Oracle-v1.0.<N>-setup.exe` installs ARAM Oracle for the current Windows
user (no admin, no Git, no Python). It is built only by GitHub Actions:

1. Push to `feat/windows-installer`: the installer is an artifact of the run (test).
2. Push the commit to ship to branch `installer-release` (or tag `release-*`): it also
   becomes the latest GitHub Release `v1.0.<run>`.
3. Installed copies check the latest release at start-up and offer the
   update; it installs silently and reopens the app.

Contents: PyInstaller bundle of `packaging/launcher.py` (desktop app),
Tesseract (English data only), the SHA-256 pinned PP-OCRv4 model and
`build_info.json` (version, build number, commit). The Settings report shows
the baked commit as **Running code**.

Install folder: chosen in the installer (default `%LOCALAPPDATA%\Programs\ARAM Oracle`; updates reuse it). User data stays in
`~\.aram-oracle` and `%LOCALAPPDATA%\ARAMOracle` (logs in `logs\app.log`).
No tier-list data is bundled: AramHex/AramMeta snapshots download at first
start, as on a source checkout.

## Sharing games between two installs

Settings → Preferences → **Share games with another PC**. *Export my games*
writes one JSON file to Downloads (all 10 players per stored game, no names,
PUUIDs or match ids). The other install uses *Import games from a file*;
shared matches are recognised by duration + champions and counted once.
Imported rows are stored with `source='shared'` and `is_self=0`.
Each install needs "Allow reading my match history" switched on to collect games.
