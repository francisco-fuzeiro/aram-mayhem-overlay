# ARAM Oracle — contextual UX implementation phases

Date: 2026-12-18. Status: **PLANNED / PARTIALLY IMPLEMENTED / NOT VALIDATED**.
Owner explicitly requested that all corrections be recorded for implementation in a subsequent session. This document governs UX work in preference to conflicting historical UX guidance; it does not change recommendation algorithms or release state.

## 0. Baseline, decisions and scope

- `main` was fast-forwarded with owner authorization to release v1.0.13 commit `33783436af3ed8be1eb3db61a2324a2eb8e6b4d3`. Previous main retained as `backup/main-before-release-sync-20261218`. No new installer/release created.
- Continue `fix/contextual-ux-next-item-20261218`, not another historical draft branch. At the planning checkpoint it was five commits ahead of main, zero behind, at `a464c85cd73a4111f74b230cc0f7aa160fb8caca`; no open PR for this branch was found.
- **Latest owner decision (18/12, superseding the earlier exception): the compact Next Item capsule must ONLY appear during active normal gameplay, when the shop, augment selection and anvil selection are ALL closed. It must NOT appear while any of those three is open.** Keep icon, name and remaining gold; known zero = Ready. Do not remove the contextual purchase guidance INSIDE the shop drawer. The earlier request to retain the capsule with the shop/offer open is superseded.
- Owner's broader established design: information only when relevant, one concise decision at a time; more detail on deliberate expansion, settings outside the game, no HUD obstruction. Single adaptive recommendation route, not a dashboard.
- Source: [historical UX audit notes](../audits/UX_AUDIT_SOURCE_NOTES_2026-11-23.md), [desktop architecture](../DESKTOP_ARCHITECTURE.md), [native findings](../PLAYTEST_FINDINGS_2026-11-20.md), latest owner instructions. Historical findings are audit targets, not proof of present defects. The original source was a condensed audit, not a current full runtime verification.

### Already changed in working branch (code inspected, not tested)

| Change | Commit | State |
| --- | --- | --- |
| First owner exception documented | `749995e3` | Superseded by this document |
| Capsule made independent of shop drawer | `5c8050c1` | **Incorrect under latest rule; fix in UX1** |
| Ready color | `2f551041` | Keep; verify |
| Unknown/negative gold no longer coerced to zero; build auto-expansion requires shop signal or manual pin | `5028ee50` | Keep intent; test across surfaces |
| Initial TODO | `a464c85c` | Updated by planning checkpoint |

No new behavior is implemented by this planning document. Local automated, exact-head Windows CI and native match evidence are pending.

## UX1 — decision-state arbitration and Next Item (P0, first)

**Goal:** one explicitly context-gated HUD with the compact capsule only during ordinary play. Define a shared, testable visibility contract for the HUD and legacy fallback; retain the purchase model for the shop drawer rather than deleting it just to hide the capsule.

| Current verified context | Compact Next Item | Main contextual content |
| --- | --- | --- |
| Active normal play, valid current next purchase, no shop/augment/anvil | Show | Icon/name, remaining gold or Ready |
| Verified shop open, no choice popup | Hide | Shop drawer with next eligible purchase |
| Augment choice open (including 4-card special/reroll/reading) | Hide | One correctly mapped augment decision |
| Anvil choice open (3 or 4 cards) | Hide | One correctly mapped stat decision |
| Shop and any choice simultaneously reported | Hide | Choice priority; do not obstruct cards with drawer |
| Both choice types reported / uncertain identity | Hide | Resolve via existing verified presence/epoch evidence; abstain on conflict |
| Match idle, loading, postgame, stale or disconnected | Hide | No stale in-game guidance |
| No actionable next purchase/unknown build | Hide | No fabricated item/Ready; full inventory recovery only if justified (validate existing blocked behavior) |

- Use actual shop signal and offer presence/closure; no death, gold, level threshold or elapsed-time guesses. A real open popup must suppress the capsule even if OCR text or score is incomplete. A historical ledger awaiting confirmation is not itself proof a popup is still onscreen: keep manual recovery separate. Return on verified close, latest live purchase only. Unknown/conflicting visibility: fail closed until reconciled.
- Known zero = Ready; positive = remaining gold; unknown = no numeric/Ready value; invalid negative/non-numeric rejected. Item swaps/boots and blocked inventory must not be presented as an impossible direct buy.
- Inspect `frontend/hud.js:render` (currently independent `if (model.next)`, shop drawer can render with choice tags), `frontend/app.js:buildHudModel`, `hudAnvil`, `offerCanOpen`, `activeOffer`, `fourOffer`, `publishHud`, legacy next/build rendering, existing backend presence events. Verify focus/match-change/disconnect propagation (the current `markStale` resets source state; confirm immediate HUD clearing over BroadcastChannel). Fix at source and receiver as justified, not just CSS.
- RED→GREEN tests in `tests/js/hud.test.cjs` and `tests/js/overlay-messages.test.cjs`: visibility matrix incl. open/close sequences, simultaneous states, partial OCR, awaiting-confirm vs presence, 3/4 cards, key/manual expansion, stale/disconnect/reconnect/new match, unavailable purchase, known zero/positive/null/invalid gold, HUD/fallback consistency; test the actual render DOM, not only model assumptions.

## UX2 — augment and Anvil choice UX (P0)

- Audit verified card presence, exact left/centre/right/four-card coordinates, real Anvil title/value/tier evidence, active epochs, reroll changed-slot updates and actual disappearance. One compact choice surface only; no unrelated next/build/enemy/debug panels.
- Concise ratings, best recommendation and short contextual reason, visible relevant attribution; no fabricated score, swapped slots, stale cards, or unsupported raw win-rate display. Show a quiet reading/unavailable fallback where useful without hiding native choices. Only show manual pick recovery when relevant; do not mistake recovery state for present cards.
- Preserve rerolls and safe read-only inputs; never auto-select. Separate uncertain detection diagnostics from normal game UI.
- Test partial/no OCR, wrong/mismatched epoch, 3/4 cards, simultaneous choice states, reroll one slot, close/expiry, recovery, loss of focus; prove current behavior first and repair regressions only where justified.

## UX3 — shop and adaptive build (P0)

- Auto-open only with verified shop open; collapse on verified close, independent of death/timer/gold. Deliberate expansion/pinning may expose details outside shop but may not obscure active choices; document precedence. No duplicate floating capsule while shop is open.
- Present one feasible next purchase inside the drawer, current ownership, component/recipe and remaining gold, one adaptive route; alternatives, enemy threats and Anvil priorities under deliberate expansion or contextually inside shop, not permanently visible during combat. Show swap target, its justification, full-build/optional boots swap and stat-anvil advice only if actionable. Respect gold/slot/eligibility and exclusive items. Never recommend impossible or augment-locked purchases without proven eligibility.
- Do not rewrite scoring, TierDB or build engine as part of UX. Evaluate existing data contracts first; isolate any proven engine defect with separate tests.
- Test shop open/close, death without shop, start-of-match without shop, purchase/components/slot blocked/eligibility, swap, full build and context changes; confirm shop does not compete with choice popup.

## UX4 — rest of overlay lifecycle, contextual panels and desktop controls

- Champion recommendations only during verified champion select; show fit/ranking and brief explanation, keep existing score/tier policy and attribution. Clear on phase change.
- Optional enemy context only when deliberately requested or reliably verified scoreboard; no permanent enemy list. Do not infer scoreboard state from unverified signals.
- Postgame summary in desktop; no in-game remnants. Remove redundant native champion/clock/gold copies and debug status during combat unless critical to recovery.
- Build strategy, OCR technical controls, diagnostics, feedback, opacity/scale/placement and hotkeys live in desktop Settings, configurable before game; retain read-only click-through, Alt+O / Alt+H and safe explicit manual recovery. Distinguish stale/unfocused/unavailable; do not capture unfocused desktop.
- Test phase transitions, desktop settings persistence, shortcuts/focus, no click interception, fallback when HUD unavailable, stale clear and manual visibility; preserve existing native lifecycle decisions.

## UX5 — layout, accessibility and performance

- Inspect the real screen impact: no obstruction of native score/time/gold, minimap, skill bar, shop or cards. Validate placement/scale/opacity at 1080p and 1440p, DPI changes, windowed/borderless and Alt+Tab; four-card geometry independently verified. Keep text readable and visual priorities clear. No redundant sections, arbitrary decoration or verbose debug copy.
- Validate no flicker, duplicate render, stale timer, gratuitous redraw or needless OCR/polling added. Use existing Qt/JS architecture, avoid extra workers and preserve transparency.
- Use synthetic/layout fixtures first; native verification separate. Third-party overlays are inspiration only; do not copy proprietary layouts/assets or assume policy approval. Preserve privacy, licenses and current Riot restrictions.

## UX6 — integration, evidence and release gate

- For each phase: inspect current code/branch and tests, write failing regression tests first when fixing a reproducible defect, smallest change, verify all existing relevant tests and report exact outcomes. Record code paths, task IDs and unresolved cases in PROJECT_STATE, TODO and DEVELOPMENT_LOG; use existing diagnostic instrumentation/allowlisted UI render ACK where required, without logging private gameplay data. Update single-match checklist.
- Draft PR targeting main after planned changes, check diff and exact-head Windows Actions (including Python/JS/OCR checks present in the actual workflows). Do not treat old CI or synthetic proof as native evidence.
- One final owner-controlled Mayhem match after the complete batch: ordinary play → shop open/close → augment choose/reroll → Anvil choose → purchase/update → full-build/swap if triggered → stale/focus/match end. Verify capsule absent in all three exclusion contexts and returning only during normal play. Additional triggers not observed remain NOT TESTED; use controlled safe tests where appropriate.
- No automatic game actions, private screenshots/logs, no forced branch update, no merge/main or new installer until applicable gates and owner acceptance. If checks fail, stay on the same phase/branch, RED→GREEN; do not call phase complete just because documents exist.

## Handoff

Resume on the same branch; fetch current refs/PRs/CI and read AGENTS.md, this plan, TODO, PROJECT_STATE, DEVELOPMENT_LOG and source audit. Start UX1 with failing tests for the newest visibility rule. Complete phases in order, splitting coherent commits and draft PRs only as needed. Do not run unrelated TierDB work. The exact branch head will change with this documentation checkpoint; verify it at startup rather than using the earlier code SHA as final. Owner requested a same-phase continuation prompt; phase remains incomplete.
