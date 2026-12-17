"""Update check for installer builds (no Git needed on the user's PC).

Installer builds carry a build number in ``build_info.json``. At startup the
app asks GitHub Releases for the latest release of the public repository; a
release tag ``v1.0.<build>`` with a larger build number is an update. The user
confirms in a dialog, the installer asset is downloaded to a temporary folder
and started silently, and ARAM Oracle quits so the installer can replace it.

Only the public release metadata is requested: no game data, no identifiers.
Source checkouts (``git pull`` workflow) never check for updates.
"""
from __future__ import annotations

import logging
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from backend.build_info import is_frozen, packaged_build_number

logger = logging.getLogger("aram-oracle.updater")

REPOSITORY = "francisco-fuzeiro/aram-mayhem-overlay"
LATEST_RELEASE_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
INSTALLER_SUFFIX = "-setup.exe"
_TAG = re.compile(r"^v\d+\.\d+\.(\d+)$")


@dataclass(frozen=True)
class Update:
    build: int
    tag: str
    asset_url: str
    asset_name: str
    notes: str


def build_from_tag(tag: str) -> int | None:
    match = _TAG.match(str(tag or "").strip())
    return int(match.group(1)) if match else None


def pick_update(release: dict, current_build: int | None) -> Update | None:
    """Return the update described by a GitHub release payload, if newer."""
    if current_build is None or not isinstance(release, dict):
        return None
    if release.get("draft") or release.get("prerelease"):
        return None
    tag = str(release.get("tag_name") or "")
    build = build_from_tag(tag)
    if build is None or build <= current_build:
        return None
    for asset in release.get("assets") or []:
        name = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        if name.endswith(INSTALLER_SUFFIX) and url.startswith("https://github.com/"):
            notes = str(release.get("body") or "").strip()
            return Update(build, tag, url, name, notes[:600])
    return None


def check_for_update(timeout: float = 6.0) -> Update | None:
    """Network check; returns None on any failure (offline is not an error)."""
    if not is_frozen():
        return None
    current = packaged_build_number()
    if current is None:
        return None
    try:
        import requests
        response = requests.get(
            LATEST_RELEASE_URL, timeout=timeout,
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "aram-oracle-updater"},
        )
        if response.status_code != 200:
            logger.info("Update check skipped: HTTP %s", response.status_code)
            return None
        return pick_update(response.json(), current)
    except Exception as error:  # network, JSON, proxy
        logger.info("Update check skipped: %s", type(error).__name__)
        return None


def download_installer(update: Update, timeout: float = 60.0) -> Path:
    import requests
    folder = Path(tempfile.mkdtemp(prefix="aram-oracle-update-"))
    target = folder / Path(update.asset_name).name
    with requests.get(update.asset_url, stream=True, timeout=timeout,
                      headers={"User-Agent": "aram-oracle-updater"}) as response:
        response.raise_for_status()
        with target.open("wb") as stream:
            for chunk in response.iter_content(1024 * 256):
                stream.write(chunk)
    if target.stat().st_size < 1_000_000:
        raise ValueError("Downloaded installer is unexpectedly small")
    return target


def launch_installer(path: Path) -> None:
    """Start the Inno Setup installer silently; it relaunches the app at the end."""
    import subprocess
    subprocess.Popen(
        [str(path), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"],
        close_fds=True,
    )
