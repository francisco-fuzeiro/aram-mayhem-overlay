# Audit index and phased optimization plans

Baseline v1.0.13 / 3378343. **Preliminary findings, not completed deep audits.** Scores are prior qualitative estimates. Each area requires its own full evidence report. Phases below are proposed, not approved or executed. Phase 1 establishes evidence, phase 2 addresses findings, phase 3 verifies outcomes. GitHub Actions only for automated execution; native live-game acceptance cannot be substituted by hosted CI.

## A01 — Product
Status: initial review; deep audit pending. Prior rating: 9/10.

Evidence: Original contextual UX mandate; HUD still renders Buy next outside shop (hud.js:237–255).

- [ ] Phase 1 — Define decision moments and non-goals
- [ ] Phase 2 — compare current flows against mandate
- [ ] Phase 3 — measure usefulness and distraction in real matches.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A02 — Features
Status: initial review; deep audit pending. Prior rating: 8.5/10.

Evidence: Feature map is preliminary; existence does not prove acceptance.

- [ ] Phase 1 — Enumerate registry and UI entrypoints
- [ ] Phase 2 — map each to tests and failure modes
- [ ] Phase 3 — verify full lifecycle with replay.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A03 — Augments
Status: initial review; deep audit pending. Prior rating: 7.5/10.

Evidence: augment_tiers.py uses popularity weight 2; development log reports owner agreement 164→166/179 but holdout tau .609→.576.

- [ ] Phase 1 — Freeze datasets and split by patch/time
- [ ] Phase 2 — ablate each modifier and detect double counting
- [ ] Phase 3 — calibrate confidence and require independent holdout non-regression.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A04 — Builds
Status: initial review; deep audit pending. Prior rating: 7/10.

Evidence: app.js:1198–1242 maps owned/next/planned items; Destiny change not field-tested.

- [ ] Phase 1 — Inventory legal item constraints
- [ ] Phase 2 — replay style switches and full builds
- [ ] Phase 3 — evaluate marginal value and compare optimizer against reference.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A05 — Stat Anvils
Status: initial review; deep audit pending. Prior rating: 6.5/10.

Evidence: Development log 17 Dec: stuck 201s window on older build; expiry fix needs field retest.

- [ ] Phase 1 — Replay stale/partial cards
- [ ] Phase 2 — verify stat caps and champion conversions
- [ ] Phase 3 — unify marginal stat valuation with builds.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A06 — Champion select
Status: initial review; deep audit pending. Prior rating: 7/10.

Evidence: runtime.py:337 champion_tier lookup; composition quality not established.

- [ ] Phase 1 — Trace available champion and ally signals
- [ ] Phase 2 — test changing bench and composition
- [ ] Phase 3 — validate ranking on temporal holdout without hidden information.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A07 — OCR
Status: initial review; deep audit pending. Prior rating: 6/10.

Evidence: Older field build had 41–64s unread offers; 36 model tests pass on frozen fixtures.

- [ ] Phase 1 — Collect consented cropped fixtures across DPI/language
- [ ] Phase 2 — benchmark precision and p50/p95 latency in Actions
- [ ] Phase 3 — test rerolls, ambiguous picks and expiry.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A08 — In-game UX
Status: initial review; deep audit pending. Prior rating: 7/10.

Evidence: hud.js:176–255 can show shop and offer together; app.js:175,310 marks stale without immediate HUD publication; hud.js:305–315 lacks model expiry.

- [ ] Phase 1 — Define exclusive context state machine
- [ ] Phase 2 — test disconnect/Alt+Tab/offer priority
- [ ] Phase 3 — visual acceptance at multiple resolutions.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A09 — Desktop
Status: initial review; deep audit pending. Prior rating: 7.5/10.

Evidence: Installer CI proves startup and health only; mixed DPI and onboarding not verified.

- [ ] Phase 1 — Inventory settings and lifecycle
- [ ] Phase 2 — exercise restart/tray/persistence
- [ ] Phase 3 — test clean Windows profiles and accessibility.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A10 — Installer
Status: initial review; deep audit pending. Prior rating: 7.5/10.

Evidence: Installer job 154485252158 passed freeze/startup/build; updater integrity check missing in prior review.

- [ ] Phase 1 — Inspect packaging and update trust
- [ ] Phase 2 — verify digest/signature and failure recovery
- [ ] Phase 3 — clean install/upgrade/uninstall matrix.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A11 — Performance
Status: initial review; deep audit pending. Prior rating: Unmeasured.

Evidence: No trustworthy live CPU/RAM/FPS baseline; server.py:3710 adapts polling during offers.

- [ ] Phase 1 — Instrument stage timings and process tree
- [ ] Phase 2 — benchmark deterministic replay in Actions
- [ ] Phase 3 — measure real FPS and memory on representative Windows hardware.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A12 — Automated tests
Status: initial review; deep audit pending. Prior rating: 8.5/10.

Evidence: 2682 Python + 122 JS + 36 OCR passed; 37 skipped; 82 Python warnings.

- [ ] Phase 1 — Map tests to features and inspect skips/warnings
- [ ] Phase 2 — add replay and negative cases
- [ ] Phase 3 — gate changes with independent acceptance evidence.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A13 — Architecture
Status: initial review; deep audit pending. Prior rating: 6/10.

Evidence: server.py 5176 lines; app.js 1927 lines; lifecycle and presentation coupled.

- [ ] Phase 1 — Map dependencies and state ownership
- [ ] Phase 2 — extract offer lifecycle behind characterization tests
- [ ] Phase 3 — separate presentation and recommendation services incrementally.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A14 — Repository
Status: report delivered; owner approval pending. Prior rating: 4/10. [Full A14 report](audits/A14-repository.md).

Evidence: Prior audit found old main and at least 30 open PRs; release branch verified at 3378343.

- [ ] Phase 1 — Enumerate full branch/PR ancestry
- [ ] Phase 2 — identify unique changes and conflicts
- [ ] Phase 3 — propose protected integration and release strategy without merging automatically.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A15 — Security
Status: initial review; deep audit pending. Prior rating: 5.5/10.

Evidence: server.py:2838 accepts WS before explicit origin check; loopback binding in desktop/service.py:48; share import reads body before size check.

- [ ] Phase 1 — Threat-model local browser and updater
- [ ] Phase 2 — test origin/auth, input bounds and history consent
- [ ] Phase 3 — dependency and artifact provenance gates.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

## A16 — Riot compliance
Status: initial review; deep audit pending. Prior rating: Unverified.

Evidence: runtime.py:1–36 defaults empirical tiers on pending written answer per owner decision; no formal approval evidence inspected.

- [ ] Phase 1 — Inventory data sources and outputs
- [ ] Phase 2 — map to current policy and permissions recorded in repo
- [ ] Phase 3 — prepare submission and require written clarification before broad distribution.

Acceptance: record baseline and post-change measurements, exact commit and Actions run where applicable, unresolved limitations and independent verification. No feature marked verified solely from implementation.

