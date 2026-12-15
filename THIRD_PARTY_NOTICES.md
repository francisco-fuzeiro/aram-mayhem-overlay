# Third-party attribution

This project builds on ARAM Oracle (fabs133/league-aram-builder), licensed
under MIT. The original license is retained in the project root.

## Mayhem Overlay — Zac Pitts

Upstream: https://github.com/zp96-cmd/mayhem-overlay

Mayhem Overlay declares "license": "MIT" in package.json (inspected
November 18, 2026). Its root tree did not contain a LICENSE file at the
time of inspection. These ideas and implementations were adapted into Python:

- Additional Windows installation drives and a process-path fallback for
  League client lockfile discovery (backend/collectors/lcu.py).
- Multiline OCR matching with normalized names and adjacent-line joins
  (backend/collectors/screen_ocr.py).

Copyright (c) 2026 Zac Pitts

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## ARAM Mayhem Tracker — Sygnano (MIT)

Design reference only (no code copied): Stat Anvil data location in
CommunityDragon game bins (`AnvilData`, `RootSpell.mSpell.DataValues`,
`AnvilTypes` 0/8/9), shard titles from `lol.stringtable.json`, shard cards
sharing the augment card frame, and the idea of settling Silver/Gold by the
value lines. https://github.com/Sygnano/aram-mayhem-tracker — MIT License,
Copyright (c) 2026 Sygnano.

## Reviewed but not copied

- Mayhem Advisor (ItzStorDz/mayhem-advisor) is all-rights-reserved.
  Its license prohibits copying or derivatives without written permission.
- ARAMGG Client (valkia/aramgg_client) has no confirmed overall license.

No code or assets from either restricted/unconfirmed project were copied.
Riot game data and intellectual property may have separate terms; this
attribution does not imply Riot approval.

## Third-party data (downloaded at runtime, not redistributed in this repository)

### AramHex — ARAM: Mayhem statistics (CN server)

Source: https://github.com/czgreat/aramhex-data — licensed under
Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0).
Attribution: "海克斯大乱斗统计数据（github.com/czgreat/aramhex-data），CC BY-NC 4.0".
Not affiliated with Riot Games or Tencent.

ARAM Oracle uses these statistics only while it is a non-commercial
application (owner decision, 2026-11-23). The tier DB (`backend/tierdb/`)
downloads them to the user's machine, verifies their SHA-256 checksums and
derives tiers and ranks; win rates and sample sizes are never displayed. If
the application becomes commercial, this source must be removed or
authorised in writing; `ingest_aramhex(app_mode="commercial")` refuses it.

### arammayhem.com — ARAM: Mayhem open dataset

Source: https://arammayhem.com/data/ — licensed under Creative Commons
Attribution 4.0 International (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/). Attribution: "Data: arammayhem.com".
Only the published dataset is used (pick rates, combo catalogue with editorial
tags, item catalogue); win rates, tiers and builds shown on the site's pages
are not part of it and are not used. `data/augments/arammayhem_combos.json` is
a derived subset (single-augment combos with a god/strong/trap tag, names
mapped to the Mayhem catalogue); the desktop app refreshes it from a local
per-patch snapshot (`backend/tierdb/arammayhem.py`). arammayhem.com is not
endorsed by Riot Games and does not endorse this project.

### PP-OCRv4 text recognition model (PaddleOCR / RapidOCR)

The optional OCR engine uses the PP-OCRv4 recognition model
(`ch_PP-OCRv4_rec_infer.onnx`) from PaddleOCR (https://github.com/PaddlePaddle/PaddleOCR),
licensed under the Apache License 2.0, as packaged by RapidOCR
(`rapidocr-onnxruntime`, https://github.com/RapidAI/RapidOCR, Apache License 2.0).
`scripts/setup_ppocr_v4.py` downloads it to the user's machine only when the
user runs that script, and verifies its SHA-256. The model binary is not
redistributed in this repository. A copy of the Apache License 2.0 is
available at https://www.apache.org/licenses/LICENSE-2.0.

### League of Legends Wiki — champion kit conversions

Source: champion pages on https://wiki.leagueoflegends.com (Pyke, Vladimir,
Rammus, Galio, Malphite, Jhin, Yasuo, Yone, Senna, Tryndamere, Zeri) and stat
pages (Critical strike, Health, Armor, Magic resistance, Attack speed, Mana), checked
2026-12-15, CC BY-SA 3.0. Attribution: League of Legends Wiki contributors.
`data/champions/stat_conversions.json` paraphrases the conversion rules and is
shared under CC BY-SA 3.0, separately from the rest of this repository.

### League of Legends Wiki — ARAM: Mayhem augment list

Source: https://wiki.leagueoflegends.com/en-us/ARAM:_Mayhem/Augments —
text licensed under Creative Commons Attribution-ShareAlike 3.0 (CC BY-SA 3.0,
https://creativecommons.org/licenses/by-sa/3.0/), as stated by the wiki's
site information. Attribution: League of Legends Wiki contributors.

`data/augments/mayhem_catalog_wiki.json` holds the augment names and rarities
taken from that page (retrieved 2026-11-24). It is a derivative of the wiki
content and is therefore shared under CC BY-SA 3.0, separately from the rest of
this repository. It is used only to validate the augment catalog, never as a
tier or win-rate source. League of Legends and its augment names are
trademarks of Riot Games, Inc.

## Mayhem Tracker — Ryan Murphy (Yhprum) (MIT)

Upstream: https://github.com/Yhprum/mayhem-tracker (inspected at commit
06b7f71, December 15, 2026). These ideas were adapted into Python; no source
was copied verbatim:

- Fetching the game that just ended by its gameflow game id through
  `/lol-match-history/v1/games/{id}` instead of the client's cached match
  list, retried for about five and a half minutes
  (backend/storage/history_import.py, backend/api/server.py).
- Storing damage taken per participant; ARAM Mayhem as queue 2400 only, with
  2450 ("Mayhem Classic") kept apart.

MIT License

Copyright (c) 2026 Ryan Murphy (Yhprum)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.


## DeepARAM data and code (data/augments/deeparam.json, data/skills/, ports)

Augment pair rules, kit interactions and item slot counts imported from
https://github.com/nicothomas02/DeepARAM (commit 2ffb6c3) by
scripts/import_deeparam.py; skill max orders (data/skills/skill_orders.json,
wins dropped) by scripts/import_skill_orders.py; elixir and Stat Bonus values (data/shop/elixir_values.json);
ability scaling ratios per champion (data/champions/scaling_ratios.json, from
simulator/data/champions.json; its 101.qq.com block dropped) by scripts/import_champion_ratios.py;
the simulator run by
scripts/build_sim_prior.py; and the Stat Anvil stat-jump reader ported in
backend/collectors/anvil_stats_watch.py (from apps/desktop/src-tauri/src/anvil.rs).
Only the author's own files are used.

MIT License

Copyright (c) 2026 Nico Thomas

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Windows installer build

The installer (`packaging/`) redistributes, unmodified:

- **Tesseract OCR** (Apache-2.0), `tesseract.exe`, its DLLs and `eng`/`osd` data.
- **PP-OCRv4 recognition model** from `rapidocr-onnxruntime` 1.4.4 (Apache-2.0).
- **ONNX Runtime** (MIT), **PyQt6 / Qt 6** (GPL-3.0 / LGPL-3.0); the full source
  of this application is public in this repository.
