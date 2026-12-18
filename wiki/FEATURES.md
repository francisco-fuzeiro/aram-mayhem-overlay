# Feature map — initial inventory
Baseline v1.0.13. Implemented means code exists, not real-game acceptance. Individual test mappings remain to be expanded.
| ID | Feature | Implementation evidence | Acceptance pending |
|---|---|---|---|
| F01 | Champion select ranking | backend/tierdb/runtime.py champion_tier | changing allied composition |
| F02 | Augment OCR and rerolls | backend/api/server.py; PP-OCRv4 CI | real offers, latency |
| F03 | Three/four-card HUD | frontend/app.js; frontend/hud.js | slot alignment |
| F04 | Pick inference and correction | server.py:2599 | ambiguous cursor, stacked offers |
| F05 | Empirical tiers and contextual synergy | backend/tierdb/augment_tiers.py | independent holdout |
| F06 | Adaptive builds, alternatives, inventory | frontend/app.js:1198–1242 | full inventory and style switches |
| F07 | Weapon of Destiny | backend/tierdb/destiny_item.py | real match |
| F08 | Stat Anvils and stat order | frontend/hud.js:208–233 | disappearance and conversion |
| F09 | Enemy threat analysis | frontend/app.js:1240 | visible information only |
| F10 | Shop detection | server.py:4057–4082 | open/close, occlusion |
| F11 | Transparent HUD and hotkeys | backend/overlay/hud_window.py | focus, mixed DPI |
| F12 | Desktop settings and tier lists | frontend/settings.js; runtime.py | clean install |
| F13 | Personal history and impact gate | backend/tierdb/impact_gate.py | consent and independent validation |
| F14 | History sharing | backend/storage/share.py | dedupe and malformed imports |
| F15 | Installer and updater | packaging/; backend/desktop/updater.py | update integrity and rollback |
| F16 | Diagnostics and regression tests | .github/workflows/python-tests.yml | end-to-end replay |
| F17 | Patch data ingestion | backend/tierdb/service.py | stale patch handling |
