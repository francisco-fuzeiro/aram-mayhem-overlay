<p align="center">
  <h1 align="center">ARAM Oracle</h1>
  <p align="center">Real-time build recommendation engine for League of Legends ARAM Mayhem</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/tests-104%20passing-brightgreen" alt="Tests">
  <img src="https://img.shields.io/badge/status-alpha-orange" alt="Alpha">
</p>

---

ARAM Oracle connects to League's Live Client Data API during an ARAM Mayhem match and provides real-time augment recommendations, item build paths, and reroll advice through a lightweight overlay.

## Features

- **Augment Scoring** -- 12-dimensional stat vector model with role weights, synergy multipliers, CC-CDR bonuses, and enemy comp awareness
- **OCR Augment Detection** -- Tesseract-based screen reading with perceptual hashing for fast change detection (~1ms per tick)
- **Stat-Delta Matching** -- Cosine similarity on champion stat changes to auto-detect which augment was chosen
- **Build Path Suggestions** -- Dynamic item recommendations that adapt to your augments and gold
- **Reroll Advisor** -- Compares best option against champion ceiling to suggest when to reroll
- **Enemy Comp Analysis** -- CC profiling of enemies to weight defensive/offensive augments
- **Personal history import** -- disabled by default pending Riot-policy review and explicit opt-in
- **Overlay UI** -- 320px dark-themed companion panel with WebSocket live updates

## Quick Start

### Prerequisites

- Python 3.11+
- League of Legends (running an ARAM Mayhem match for live data)
- Tesseract OCR *(optional, for screen-based augment detection)*

### Install

```bash
git clone https://github.com/fabs133/league-aram-builder.git
cd league-aram-builder
pip install -e .
```

For OCR support, install Tesseract:

```bash
winget install UB-Mannheim.TesseractOCR
```

### Run

```bash
# Start the server (polls game API, serves overlay)
python -m backend.main

# Open the overlay in your browser
# http://localhost:8765/overlay
```

The overlay connects via WebSocket and updates automatically when a game is detected.

### Optional: Desktop Overlay

```bash
# PyQt6 overlay (click-through window on top of game)
pip install -e ".[overlay]"
python -m backend.overlay

# Or lightweight pywebview overlay
pip install -e ".[webview-overlay]"
python -m backend.overlay
```

### Pre-game Settings and feedback (Qt)

Run `python -m backend.overlay --renderer qt` and choose **Open Settings**
from the ARAM Oracle icon in the Windows notification area. Alternatively,
with the local companion running, visit:

- http://127.0.0.1:8765/settings

Settings works before entering League. Choose and save a preferred build
style (**Balanced**, **Damage**, **Survival**, or **Utility**). It is stored in
`%USERPROFILE%\\.aram-oracle\\preferences.json`, restored on restart,
and shared with the open overlay through the local WebSocket. In a match,
the next live poll re-evaluates the build under the selected style; the
selection does not change your items or automatically buy anything.

The transparent in-game panel shows the current style rather than a
dropdown. Use Settings > **Feedback & diagnostics** to save an issue report
outside the game. Reports are stored as JSON under
`%USERPROFILE%\\.aram-oracle\\bug-reports`; the report includes the
submitted description, local diagnostic state and recent application logs.
If GitHub issue reporting was separately configured, the report can also
be sent there. An unavailable disk or a 30-second submission cooldown is
shown as an error and **must not** be presented as a successful save.

Qt **Alt+O** still toggles interaction, **Alt+H** still shows/hides the
overlay, and clicking through remains the normal in-game mode. In the managed Qt app, the system tray opens the native Settings window;
the browser `/settings` URL remains a fallback. Neither route changes the
overlay's transparency or mouse handling.

### Desktop and overlay application (D2 prototype)

Install the Qt/WebEngine dependency, then start the unified desktop host:

```powershell
python -m pip install -e ".[overlay]"
python -m backend.desktop
```

This opens a normal, resizable Settings window and starts the existing
FastAPI engine on loopback if no compatible API is already available.
The separate transparent Qt overlay can be shown from the single ARAM Oracle
notification-area icon. Settings uses the existing `/settings`, preference,
feedback and WebSocket endpoints; there is no additional engine or settings
store. Closing Settings hides it to the tray when available. **Quit ARAM
Oracle** in that menu stops the owned API and closes the Qt application.
With no system tray, closing Settings quits instead of stranding a process.

The tested transparent overlay launcher remains available:

```powershell
python -m backend.overlay --renderer qt
```

It now starts the same managed Qt application with the overlay shown. A
second invocation of either command activates the corresponding window of
the already running instance; it does not create a second API or tray. The
main launcher chooses Qt when available. The explicit
`--renderer webview` path remains an un-managed developer fallback.
Alt+H still shows/hides the overlay; Alt+O still toggles click-through.
Do not use the interaction toggle while actively fighting.

Startup refuses unrelated services on port 8765, or reports an unresponsive
existing ARAM Oracle owner rather than taking over its lock. If the primary
process crashes, the OS releases its per-user lock automatically, so a
subsequent launch may reclaim ownership. A pre-existing compatible API may
be reused; **Quit** never terminates an API owned by another process.

D2 is a developer prototype, **not** a packaged application or installer.
Real Windows tray, repeated launch, close/reopen, port conflict and shutdown
behavior still require on-device acceptance. Browser `/settings` remains
available as a fallback when the local API is running. Tesseract availability
does not validate recognition of three Mayhem augments or rerolls.

### In-game augment options or build items are missing?### Experimental PP-OCRv4 (V1.2, opt-in)

The original Tesseract recognizer remains the default. An experimental
**PP-OCRv4 ONNX CPU** engine is now available for controlled tests. It
uses the same physical three-card crops and strict 90/8 matching; it
does not automatically download models while playing.

From the repository root, before starting the desktop application:

```powershell
python -m pip install -e ".[overlay,ocr-v4]"
python -m scripts.setup_ppocr_v4
python -m scripts.setup_ppocr_v4 --check
$env:ARAM_ORACLE_OCR_ENGINE = "ppocrv4"
python -m backend.desktop
```

Set the environment variable before launching the single-instance app;
quit the previous instance first. For a safe rollback, remove
`ARAM_ORACLE_OCR_ENGINE` and restart the app. If v4 cannot start, the
existing Tesseract path is used; uncertain v4 text is not silently
overridden by a separate recognition guess.

See [the OCR V1.2 plan](docs/plans/ARAM_OCR_V12_PP_OCRV4.md) for the
model SHA, public-repository privacy rule, comparative **retrospective**
benchmark evidence and outstanding native League acceptance gates.
No actual user Windows/League recognition success is claimed yet.



If the overlay badge reads **NO OCR**, the local Tesseract executable could
not be launched. Install Tesseract OCR (separately from the Python packages)
and restart the overlay:

```powershell
winget install --id UB-Mannheim.TesseractOCR --exact
Test-Path 'C:\Program Files\Tesseract-OCR\tesseract.exe'
python -m backend.overlay --renderer qt
```

If installed elsewhere, set `TESSERACT_PATH` to the complete path of
`tesseract.exe` in that PowerShell session before launching.

**Manual fallback:** With the overlay visible, press **Alt+O** to enable
interaction, expand **DETECT AUGMENTS**, search for the three offered
augment names and click **Evaluate**. You can then select your actual
pick using **Choose this**. The manual fallback does not need OCR.

The build planner counts only live-client inventory slots **0–5**.
Trinket-slot objects like Poro-Snax (slot 6) are not equipment and must
not consume a build slot or contribute to enemy equipment coverage.
Different item IDs with the same catalog name are not presented as
separate build alternatives. Actual Mayhem shop eligibility, component
costs and contextual item ranking still need match-level verification.

### Windows overlay has a white background?

The lightweight pywebview/Edge WebView2 backend can render a white rectangle
instead of transparent unused space on some Windows/WebView2 combinations.
This is a native compositor issue; changing the CSS alone will not necessarily
fix it. The launcher defaults to pywebview for backward compatibility.

Try the **PyQt6 transparency fallback** without uninstalling pywebview:

```powershell
python -m pip install -e ".[overlay]"
python -m backend.overlay --renderer qt
```

With either backend, press **Alt+O** to toggle click-through and interact with
the overlay controls, then press it again to return mouse input to the game.

In the **Qt renderer**, the top-right **−** button hides the overlay without
stopping the engine, and **×** quits the application. To click these buttons,
first press **Alt+O** to disable click-through. Press **Alt+H** at any time to
show/hide the overlay (including while League has focus). A Windows notification
area (system tray) icon also has **Show/Hide overlay**, **Toggle interaction**
and **Quit overlay** commands; double-clicking its icon shows/hides the window.
If the Windows notification area is unavailable, the **Alt+H** shortcut still
works. Hiding is different from quitting: to reopen after quitting, run the
launch command again.

If a window shows "Waiting for game..." outside a match, that is normal;
it is not evidence of failed transparency or working in-game detection.

To explicitly compare the original WebView2 renderer:

```powershell
python -m backend.overlay --renderer webview
```

Close the previous overlay before launching another renderer. If Qt also
shows a white background or fails to start, report the terminal message and
Windows screenshot; neither backend is guaranteed without on-device testing.

## Champion Select — experimental composite rating

During ARAM champion select, the app reads the local League Client API
(read-only). It displays your current champion and the visible ARAM bench,
together with explanations of how they complement allied team roles.
It never changes your selection.

**Important:** The 0.0–10.0 score and S/A/B/C labels represent an
*experimental composite rating*, not a win-rate percentage, prediction of
winning, or verified champion-strength ranking. It combines champion kit
compatibility (35%), allied team fit (25%), and empirical personal match
performance (up to 40% when sufficient samples exist). Statistical confidence
gradually increases the weight of match evidence. Missing evidence is excluded,
not replaced by invented data. No augment win rates are displayed.

Champion IDs are resolved using a local read-only champion-summary asset.
If the client data are unavailable, the app does not invent ratings.

When the Champion Select panel is visible, **Sync my Mayhem matches** reads
up to 40 recent games from the local League client, with an explicit click.
The read-only importer identifies only the logged-in player's participant
record and stores outcomes, augments, and final items in local SQLite.
It never returns PUUIDs or opponent player IDs to the overlay.

No automatic external match uploads occur as part of the importer. The sample
size is shown alongside the composite rating, and the 0.0–10.0 rating is not
equivalent to an empirical win percentage.

If the overlay remains on "Waiting for game..." during champion select, open
http://127.0.0.1:8765/api/champ-select/status to check detection (no account
names or client credentials are returned).

For a non-default League installation, set an override to your actual lockfile
path in the same PowerShell terminal before launching the overlay:

    $env:ARAM_ORACLE_LCU_LOCKFILE = "D:\Riot Games\League of Legends\lockfile"
    python -m backend.overlay

The lockfile exists only while the League client is running.

**Riot policy:** The League Developer Policy prohibits displaying augment win
rates and apps that dictate player decisions. Keep this as a private prototype
until the complete experience is registered/reviewed through the Riot Developer
Portal. This screen shows several explained alternatives rather than
automatically choosing a champion.

## Experimental augment score (0.0–10.0)

The augment panel now uses an **absolute 0.0–10.0 composite rating**:
- Champion-kit and already selected augment fit, using the existing
  ARAM Oracle scoring engine.
- Enemy composition from the Live Client Data API, where available.
- An optional *personal* match-history component, confidence-shrunk by
  sample size (minimum 5 games). Missing performance evidence is excluded.

The scoring engine uses a bounded nonlinear normalization of its heuristic
output, **not a transformation of win rate into a 0–10 number**.
A very weak offer does not automatically receive 10/10 because it is the
best of three. Rerolls use a provisional absolute-fit threshold; this is
not a mathematical estimate of future reroll outcomes.

The feature flag `experimental_augment_evidence` is **false by default**.
Only enable it after the app's live recommendation behavior has been reviewed
against Riot's current requirements. This private prototype is not a claim
of Riot approval, and it does not show raw augment win rates.

## Dynamic enemy and allied-team context (experimental)

The shared game-state pipeline now considers known allied champion roles and
the opponent champions, items, and kill/death figures that League's local
Live Client API already exposes to the player. Unknown or hidden champions
and items are **never guessed**.

- Enemy Threat Profile: tank-like frontline, CC, burst, sustain, shields,
  visible armor/magic resistance items, and high-kill opponents.
- Ally Profile: known frontline, magic damage roles, physical damage roles,
  and utility role coverage.
- The **same profiles** influence augment context and the item build planner.
  The build panel presents Balanced (default), Damage, Survival, and Utility
  routes, while preserving items you already own.
- Estimated pressure values are **kit-based heuristics, not observed damage
  percentages**. Known enemy items are counted only when matched in the
  local item catalogue. The scores still require calibration with Mayhem
  gameplay data; no win chances are asserted.
- The normal item catalogue currently cannot prove every Mayhem shop or
  quest constraint. Strict item-buyability, component paths, and conditional
  augment requirements remain follow-up validation tasks.

All new code was independently implemented from our own product specification.
Mayhem Advisor was examined only as a **functionality reference**. Its
all-rights-reserved source, assets, algorithms, and wording were not copied.

## Architecture

```
League Client (port 2999)
       |
       v
  +-----------+     +-------------+     +----------+
  | Collectors |---->|   Engine    |---->| Pipeline |
  | lcda.py   |     | scoring.py  |     |          |
  | screen_ocr|     | ranker.py   |     +----+-----+
  +-----------+     | augment_det.|          |
                    | build_sugg. |          v
                    +-------------+     +----------+     +-----------+
                                        | FastAPI  |---->| Frontend  |
                                        | server.py|     | (overlay) |
                                        | /ws/game |     +-----------+
                                        +----------+
                                             |
                                             v
                                        +----------+
                                        | SQLite   |
                                        | winrates |
                                        +----------+
```

| Layer | Description |
|-------|-------------|
| **Collectors** | Poll Live Client Data API, OCR screen capture, LCU client |
| **Engine** | Pure scoring functions -- dot products on stat vectors, overlap penalties, scaling specs |
| **Pipeline** | Orchestrates engine calls, resolves augment/item/champion data |
| **API** | FastAPI + WebSocket server, augment detection state machine, poll loop |
| **Frontend** | Vanilla HTML/CSS/JS overlay, 320px dark layout, WS-driven updates |
| **Storage** | SQLite personal winrate tracking, game history |

## Configuration

Create `~/.aram-oracle/config.toml` (all values are optional):

```toml
[server]
port = 8765
poll_interval = 2.0

[ocr]
match_threshold = 65          # Fuzzy match score (0-100)
hash_change_threshold = 30    # Perceptual hash sensitivity
# ocr_region = [0.15, 0.22, 0.85, 0.50]  # Custom screen region

[augment_detector]
confidence_threshold = 0.3    # Minimum cosine similarity for auto-confirm
confidence_gap = 0.05         # Min gap between best and second-best

[overlay]
overlay_width = 320

[github]
# github_token = "ghp_..."   # For automatic bug report filing
# github_repo = "owner/repo"
```

## Tech Stack

- **Backend:** Python 3.11, FastAPI, WebSocket, NumPy, aiosqlite
- **OCR:** Tesseract, Pillow, rapidfuzz
- **Overlay:** PyQt6 / pywebview (optional)
- **Data Sources:** Riot DataDragon, CommunityDragon, AramHex (CC BY-NC 4.0), AramMeta (by permission), [Data: arammayhem.com](https://arammayhem.com/data/) (CC BY 4.0, combo tags), [Data: DeepARAM](https://github.com/nicothomas02/DeepARAM) (MIT, augment pairs and kit interactions)
- **Packaging:** PyInstaller

## Riot notice and policy status

ARAM Oracle isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

Riot's [League policy](https://developer.riotgames.com/docs/lol) explicitly forbids displaying Augment win rates and applications that dictate player decisions. Static pre-game overlays appear among its approved use-case examples. Dynamic game-session recommendations, OCR, local hotkeys, enemy-visible-item context and LCU history access are **not individually approved by that listing**. This prototype must not be distributed as Riot-approved; registration and policy review are outstanding. Local LCU match-history import and global mouse click hints are OFF by default. Turning a setting on does not grant Riot authorization.

The original MIT license from [fabs133/league-aram-builder](https://github.com/fabs133/league-aram-builder) is retained as [LICENSE](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for further code attribution and license restrictions.

## Local game-data access

The runtime reads Riot's local **Live Client Data API** (`https://127.0.0.1:2999`) for information exposed to the player. Champion-select integration also uses local League Client API endpoints; optional match-history import is disabled by default. Neither API access nor an existing third-party app establishes Riot approval. ARAM Oracle does not inject code or modify game memory.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, coding conventions, and how to submit changes.

## License

[MIT](LICENSE) -- see the LICENSE file for details.
