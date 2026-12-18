# Overlay LoL — Development Log

## 2026-12-17 — Shaco field test: stuck Anvil cards, unread windows, Big Shot C

- The PC ran 2d351f0 (6 commits behind: no 81a64f7 Anvil fix, no a482903/24c0ed1 pick inference). Logs of 3 games (16-17/12 night).
- Stuck cards: a cards-seen augment window opened on Stat Anvil cards at level 17 read nothing (Anvil titles partial) and stayed open 3 min 21 s (75 of 89 ticks without cards). Such a window now closes after 3 consecutive ticks without cards (`augment.unread_window_close`, ocr_window reason `cards_gone_unread`). An Anvil offer with no full read of its cards for 8 s now closes too (`anvil.offer_expired`): the absence count only ran on ticks that reached the OCR.
- Slow reads: twice 41-64 s of `titles_unidentified` with cards on screen, then an instant read after the cards left and came back. Not proven from the logs; with `ocr_debug_screenshots` on, the title crops of the 3rd and 8th unidentified tick are now kept.
- Big Shot on Shaco (AramHex 16.24): 43.4 % vs Shaco 47.6 % -> brake -> C (#84/143). Shaco crit items win ~44 %, AP ~53 %. Owner 17/12 (card): style augments (data/augments/style_baseline.json: crit, AD, AP) on champions bought both AD and AP (>= 20 % each) are measured against that style's win rate on the champion (backend/tierdb/style_baseline.py). Big Shot Shaco C #84 -> A #35. Offline 16.24 run (no roles/heuristic): owner gold 160/179 -> 160/179, arammayhem 117/180 -> 117/180; 230 tier changes in 21 champions (105 up, 125 down). BUILD_VERSION 12.
- Choosing such an augment now moves the build to that style when the champion has a measured build of it (Big Shot -> AD); stat-only augments still do not.
- Tests: tests/test_field_shaco_1712.py, tests/test_style_baseline_1712.py.

## 2026-12-15 — Journal says why an augment offer was not drawn

- Field 15/12 (Shaco, level 7): the server read the three cards and attached tiers (one owner pick) but the page sent no `tierdb.offer_shown` at all, so the journal could not say why nothing was drawn. Cause not proven.
- The page now reports `tierdb.ui_error failed parse|render|hud` when a server message cannot be parsed or rendering throws, and `tierdb.offer_shown skipped no_active_offer` when the scan window is open but the latest ledger offer is not visible.

## 2026-12-15 — Anvil overlay no longer sticks after the pick

- Cause (PC logs, 15/12 evening): with no card background on screen the anvil ScreenWatcher returns "unchanged" (stage `cards_absent`), and `run_anvil_check` handed back the previous popup's shard ids. The server read that as `titles_matched`, reset the absent counter or reopened the offer, so the anvil panel stayed up for minutes.
- Fix: `run_anvil_check` returns `no_augments` when the last scan stage is `cards_absent`; every anvil close (presence fade, ambiguous cursor, absent ticks) records `anvil_closed_ids` so the same three shards cannot reopen the offer.
- Test: `tests/test_anvil_stale_slots_1512.py`.

## 2026-12-15 — No Mana, No Problem on mana scalers

- Field 15/12 (Ryze): No Mana, No Problem rose to A ("keeps scaling your AP") on a champion whose abilities scale with bonus mana (wiki Mana page). New rule K11m (-1 on @MANA_SCALERS) and the AP-scaling rules for this augment now skip those champions (SCALE_AP_NM, SCALE_AP_HIGH_NM). Lich Brain (flat AP + per level) stays S on Ryze (measured). Gold 166/179, arammayhem 122/180, holdout 0.577.

## 2026-12-15 — Shred is never "does not use these stats"

- Field 15/12 (Ryze): Erosion (armor and MR shred) read "your build does not use these stats" because its parsed vector was lethality + pen and Ryze buys no pen items. Curated Erosion = pen 0.7, and a pen-only augment never gets the negative build-fit vote (shred helps any damage dealer). Gold 166/179, arammayhem 122/180, holdout unchanged.

## 2026-12-15 — Pick inferred when the cards fade through "mixed"

- Field 15/12 (Ryze, first pick): after the click the title bands read "absent" once and then "mixed" for 8 s, so the two consecutive absent probes never came and Alt+N was needed (same as the Lux "Pick not seen"). Second pick of the same match: only "mixed" for 3 s, no absent at all. Now cards that were present and then read only absent/mixed for 2.5 s (`FADE_S`; "mixed" with the cards up never lasted more than ~0.4 s) also close the offer; the pick is the card under the cursor in the second before the last "present" probe. Not while the shop is open (it covers the cards). Diagnostic `augment.presence_probe ok faded`.

## 2026-12-15 — Kit conversions from the wiki in the Anvils

- Owner 15/12 ("na wiki podes confirmar ... para nao ter que apontar tudo"): `data/champions/stat_conversions.json` lists kit conversions checked on the League wiki, with the shard math. `anvil_stats.with_crit_room` applies them (replaces the Yasuo/Yone/Jhin constants): Pyke health -> AD (0.75 of an AD shard), Vladimir health <-> AP, Rammus armor/MR -> AD, Galio MR -> AP, Malphite armor -> AP, Jhin AS -> AD, Yasuo/Yone/Senna crit past the cap -> AD/life steal, Tryndamere crit counted with full Fury (+50%).
- Checked, no change: Ashe, Nilah, Kalista, Kog'Maw, Ryze (no mana shard).
- Full pass through the wiki stat pages (Critical strike, Health, Health/Scaling, Armor, Magic resistance, Attack speed, Mana): Zeri added (60% of bonus attack speed past her 1.5 cap becomes AD, `as_cap`); health/armor/MR scalers have no ratios on those pages and already rank defence first in the measured demand, so no change.
- Stat order changes on the PC export: Pyke ad>hp>lethality>ah; Malphite ap>armor>hp>ah; Galio mr before armor; Jhin ad>as>crit>lethality; Senna/Tryndamere at full crit drop crit. Augment gold sets unchanged by construction (Anvils only).

## 2026-12-15 — Crit shard worth the crit still missing

- Owner 15/12 (Yasuo/Yone: Infinity Edge plus one crit item already reach 100%): a Crit shard is worth the crit still missing to the cap, read from the Live Client `critChance` (Yasuo/Yone show the doubled value). Above 90% it keeps 5% of its value. Applied to the popup estimates, "Stat order" and the build panel, including the Jeweled Gauntlet boost (`anvil_stats.crit_room` / `with_crit_room`).
- Pyke (bonus health -> AD) left as is: no owner answer.
- Conversions (wiki, checked 15/12): Yasuo and Yone double crit and turn every 1% over 100% into 0.5 bonus AD, so past the cap a Crit shard keeps 0.73 of an AD shard's worth (silver: 8% -> 16% -> 8 AD vs 11 AD). Jhin gets +0.3% total AD per 1% bonus attack speed, so an AS shard is valued at 0.8 of an AD shard; his crit still stops at 100%.

## 2026-12-15 — Melee + ranged champions

- Owner 15/12: Nidalee, Elise, Jayce, Gnar and Kayle (melee before 6) have a melee and a ranged form, so range rules must not read them as one or the other from the live attack range. New list MIXED_RANGE in synergies.json; `range_lt`/`range_gte` are false for them (Draw Your Sword is no longer blocked when the live range shows the melee form).
- Range review: the only range-based rules are S50 (Draw Your Sword, live attack range) and the Serpent's Fang weight by role (mage/marksman). Glass Cannon S29r, Skilled Sniper and From Downtown use curated poke lists (Jayce, Nidalee kept: they poke in ranged form). Thornmail rules depend on enemy healing/auto-attacks, not on our range.

## 2026-12-15 — Kayn form from the items bought; Cassiopeia without boots

- Owner 15/12 ("sim"): a permanent form that changes the build is read from the finished items bought (`data/champions/forms.json`, `backend/engine/champion_forms.py`). Kayn: Black Cleaver, Sterak's, Sundered Sky, Spirit Visage, hydras... -> Rhaast (reference Sundered Sky > Black Cleaver > Sterak's > Death's Dance > Spirit Visage > Maw; bruiser stat demand for Anvils); lethality items -> Shadow Assassin (measured data kept). Ties and no markers: no guess. Overlay line "Form: Rhaast (from your items)"; diagnostic `build.champion_form`.
- Step 2: `_probe_form_abilities` records per slot whether the Live Client ability name changes after the transform (event `champion_form_probe`, enums only; names go to the console log). Detection through the Live Client is switched on only after a real Kayn game confirms it.
- Owner 15/12: forms that toggle during the game (Gnar, Shyvana, Kai'Sa, Udyr, Nidalee) are out of scope.
- Cassiopeia cannot buy boots: no boots line and no boots swap (`NO_BOOTS`); the data had Sorcerer's Shoes.

## 2026-12-15 — Glass Cannon on long-range champions with self-peel

- Owner 15/12: long-range champions with self-peel (CC, shield, blink) stay safe behind, so Glass Cannon's health cap costs little. Rule S29r (+1, situational so it also applies to champions with their own data) on the new list LONG_RANGE_SELF_PEEL (LONG_RANGE_POKE minus Kog'Maw). Owner exception: Lux + Glass Cannon = B.
- Measured: owner gold 166/179, arammayhem 122/180, holdout τ 0.576 unchanged (no labelled pairs touch Glass Cannon). Shown tier moves D -> C on Ashe, Caitlyn, Ezreal, Heimerdinger, Vel'Koz, Ziggs and C -> B on Jayce, Xerath; the rest stay D (data far below).

## 2026-12-15 — Popularity weight 2 in the augment list (owner decision)

- `popularity_pp` 1 -> 2 (owner card 15/12). Measured with the OP cap: owner gold 164 -> 166/179, arammayhem 123 -> 122/180, holdout τ 0.609 -> 0.576, top-5 4.46 -> 4.23 pp; top-8 overlap with OP.GG 10 -> 15/30. OP per champion 6-9.
- BUILD_VERSION 11 so the desktop rebuilds its export.

## 2026-12-15 — OP comes from the list, not from context

- Context bonuses (build fit, synergy, affinity, combos) could raise an S augment to OP, giving 6-13 OP per champion (median 8). Now an augment is shown as OP only when its list tier is OP; owner picks keep their tier (`_cap_context_op`, diagnostic `tierdb.op_cap`).
- Measured with `scripts/evaluate_all_together.py`: owner gold 164/179 and arammayhem 123/180 unchanged, holdout τ 0.609 / top-5 4.46 unchanged; OP per champion 6-9 (median 7) over 30 champions.
- Top-8 overlap with OP.GG (Teemo, Ezreal, Katarina, Lux) is 10/30 at a93f291, today and with no context, so context bonuses are not the source of the gap. Raising the popularity weight to 2 gives 15/30 and gold 166 but holdout τ 0.576; left to the owner.

## 2026-12-15 — Site matrix: arammayhem.com combos, mechanic pairs, swap slots

- Owner 15/12 chose all site-matrix rules R1-R14 + B1. Only CC BY / permitted data is used: arammayhem.com's `/data/v1/latest/*.json` (CC BY 4.0, pick rates, combos, items). Their page win rates, tiers and builds are not under the licence and are not used.
- R14: 21 synergy rules used Arena-only augment names (never offered in Mayhem); removed, the rest cleaned. R5-R13: mechanic pairs from the wiki (Jeweled Bracelet↔Gauntlet, Ice Cold↔Don't Blink, Ethereal Weapon↔Mystic Punch +1; Glass Cannon blocks HP augments; Ominous Pact -1 with mana/haste; Back To Basics blocks ultimate augments) and three packages.
- R2-R4: `backend/tierdb/arammayhem.py` snapshots the dataset per patch (max daily, licence string checked) and `backend/engine/augment_combos.py` applies tags after affinity: trap -1 (never E, blocks win), god/strong +1 only without champion games. Switch `ARAM_ORACLE_ARAMMAYHEM_COMBOS`.
- R1: `data/augments/arammayhem_gold.json` (180 pairs, 27 bad) as a second gold set.
- B1: each alternative carries `replaces`/`replaces_slot` (late slots 4-6 not bought; defensive takes a defensive slot).
- Measured on the 14/12 PC tierlist with the combo step simulated: owner gold 158/179 unchanged (no labelled pair moves); arammayhem gold 115 → 123/180 (bad in C- 13 → 21/27, good in A+ 102 unchanged: +1 from the borrowed cap C only reaches B). Circular, since the tags are that set's source. Holdout and builds unchanged: no export or build-list code changed.

## 2026-11-25 — Kit synergies K1-K34, priors vs situational rules

- Owner 25/11 approved the separation: rules that depend only on the champion (kit lists, role, resource, CC count) are priors and apply only when the augment's tier does not come from the champion's own games (role/global/borrowed); with champion games their effect is already in the ΔWR and adding it would count it twice. Rules on chosen augments, build, allies, spells or range stay situational inside the ±3 pp cap. Blocks always apply. An explicit `use` field wins; otherwise the condition keys decide.
- Added K1-K34 and 19 champion lists from research/SINERGIAS_KIT_AUGMENTS_2026-11-25.md (AramHex 16.23 + wiki). Corrections to S: S41 uses @SPIN (no Gwen), S44 Jayce/Nidalee/Elise/Amumu, S37 without Dashing, S6 uses @MYSTIC_PUNCH, Rengar gets range augments (S51r), S43/S45 back to "por confirmar", Goredrink out of S23, Critical Healing out of S30. K rules with data evidence may be "certo" even with champion lists.
- Vamp decision of 24/11 corrected by data: Goredrink and Siphon no longer gain on champions whose sustain comes only from a vamp build; Warlock Juicebox on Akali still does.

## 2026-11-24 — Popular, slightly negative augments no longer sink

- Owner 24/11: ARAM is played for performance and fun, win rate alone can mislead (players stall games to scale). Until damage data exists (MayhemMeta permission or LCU history), the base stays on win rate with one exception: an augment in the top 20% of the champion's games within its rarity and with effect in [-1.0, 0) pp ranks as neutral (effect 0). Thresholds decided by the owner 24/11 (adjustable after the match test), as are the situational item thresholds and the situational weights.
- Measured: out-of-sample 16.22→16.23 Spearman 0.915 → 0.914, top-10 ΔWR unchanged (+4.73 pp); in the 16.23 list 677 augments move up, 10.5 positions on average. Clearly negative popular augments (e.g. Trusty Weapon on Ezreal, −2.4 pp) still sink.
- `effect_pp` in the export is the ranking effect, so the in-match situational score uses the same scale as the list.

## 2026-11-24 — Champion tiers pool the previous patch

- Owner decision 24/11 ("16.22 nos campeões, augments iguais"): the champion tier list sums the champion games of the newest older patch from the same source with the current patch. Measured against OP.GG's champion order (analysis only, nothing copied): Spearman 0.838 → 0.855 over 173 champions. Augment tiers, leverage and potential stay on the current patch only (export identical).
- Owner follow-up 24/11: the current patch keeps at least 50% of the champion games (older games scaled down; 16.22 has ~12x the games of 16.23). OP.GG Spearman 0.851 instead of 0.855 at plain sums: we do not chase OP.GG. The scale is recorded as `champion_pool_scale`.
- `update` and `ingest-aramhex` also ingest the previous normal-rules AramHex patch once (best effort; event, pre-hotfix and PBE datasets skipped). The run records the pooled snapshots in `thresholds_json.champion_pool`.

## 2026-11-24 — Situational augment score (continuous, capped)

- Owner decisions 24/11: (1) continuous situational score capped at about two tiers (±3 pp of win rate); (2) hand weights first, recalibrated with the owner's own games; (3) recalibration only with ≥200 own games AND a better temporal holdout (latest 30%) than the hand weights.
- The export now keeps `effect_pp` per champion/augment (blended posterior ΔWR, logit ×25, in pp). It is used locally to place a situationally adjusted augment inside the champion's own list; it is never shown and never leaves the provider (the offer payload keys stay an explicit list).
- `context_adjust.context_votes()` returns the per-signal votes (-1..1) with reasons; `backend/tierdb/situational_score.py` turns them into a capped pp delta with `data/augments/situational_weights.json` (status Proposta), finds the new list position and maps it to the tier bands. Blocking signals still force E; borrowed (no champion games) rows keep the legacy shift.
- Synergy rules that depend on allies feed the "allies" weight; the rest feed "synergy". Impact weight is 0 until calibrated.
- The overlay's best-pick ordering uses `adjusted_rank` when present.
- Recalibration (`backend/tierdb/situational_calibration.py`): rebuilds each stored player's votes from end-of-game data (champion + final items, other augments, enemy champions + final items, own healing, synergy rules with the allied champions; personal and impact left out), fits pp per vote by logistic regression around the hand weights (L2, 0-5 pp, per-augment ±3 pp cap) on the oldest 70% of games and compares log-loss with the hand weights on the newest 30%. Written to `~/.aram-oracle/situational_calibration.json` (counts and weights only); used only when games ≥ 200 and the holdout improves. Runs after each history sync; diagnostics feature `tierdb.situational_calibration`.
- Known limit: end-of-game items overstate what was known when the augment was picked, so build/enemy votes are slightly optimistic in the fit.

## 2026-11-24 — Owner test session (before 433b92a): window opened ~1 min late, builds incoherent

- Owner requirement: augments readable in under 5 s or the overlay is not used. The console showed the window OPENING over a minute after the cards were on screen at game start. The scan no longer depends only on the Live Client level: while a pick may be pending and no window is open, a colour probe of the card title bands (no OCR) opens it as soon as the cards are seen (`ocr_window` reason `cards_seen`, feature `augment.window_open`). When the level threshold arrives later, the reads already made are attached to that offer instead of being reset.
- PP-OCRv4 (in-process, ~16 ms per crop) is now used automatically when its verified model is installed (`python scripts/setup_ppocr_v4.py`, which also installs onnxruntime 1.20.1); Tesseract remains the fallback and `ARAM_ORACLE_OCR_ENGINE=tesseract` forces it. `ocr_tick` and the report show the engine in use.
- Build: the list with Owned / BUY NEXT / Planned is now the tier list plan (adapted build + context boots), so "Next" is always an item of the list shown. The plan follows purchases: owned finals first, and physical/crit purchases on a magic plan (or the reverse) refill the remaining slots with the best-ranked items of the player's archetype, preferring what owned components build into (AD crit Shaco was shown only AP items). Boots timing stays the engine's; which boots follows the enemy comp.
- Stat Anvil: Silver/Gold popups whose titles are all shared (no voucher edge) now show the Best fit without a tier instead of abstaining.
- Owner decision 24/11: the shown tier is the list position (OP = top 5, S = 6-15; proposal A 16-30, B 31-50, C 51-75, D 76-100, E after), for augments (per champion and rarity) and champions. Ranking order is unchanged; the score-based tier is kept as `score_tier`; evidence caps still apply (curated-only at most A).
- Champion tier list review (owner: "champion recommendation not reliable"): our 16.23 champion ranking matches AramHex's own (Spearman 0.997 over 173 champions; largest gap 16 positions, mid-table). The problem was the order: champion-select candidates were sorted by the legacy team-fit composite. They are now ordered by the tier list rank; team fit only breaks ties.
- Owner screenshots 24/11: Mayhem can show FOUR augment cards (same card pitch, centred, so cards sit where the three-card gaps are). Read through the three-card bands, each crop mixed two titles. A colour test of five narrow strips between/at the cards (no OCR) now tells three from four; four cards fail closed (`layout_four_unsupported`) until four-slot support exists. The Stat Anvil popup (phone photo only) uses bigger, left-shifted cards; its geometry needs a straight screenshot.
- Owner 24/11: "4/4 shown with picks still due, then no new offers". A new pick level now always opens the scan (the confirmed count only gates the respawn re-open and the first snapshot); seeing the cards opens it whatever the count; an earlier offer that vanished unconfirmed (`confirmation_pending`) no longer blocks the next window.
- Owner 24/11 "automatic pick never works": the OCR-free presence probe guarded only offers with all three titles read, and the cursor window was counted from the first absent probe, so the pick animation (cards half-visible for over a second) pushed the click sample out of it. The probe now guards any offer with one verified title, and the window is anchored on the last probe where the cards were still fully present.
- Audit 24/11 fixes: real augments carry `contribution`, not `stats`, so the ±1 tier context adjustment and the augment boost of the Anvil estimate never ran with real data (tests used fake augments with `stats`); both now read either. The Anvil popup shows the tier-list estimate (tier capped at A, labelled estimate) instead of the old model's x/10. Four-card offers still map to three slots: the four-card geometry needs one real screenshot.

## 2026-11-24 — Augment read latency (field report on 2ecd870: 13-17 s, one window never read)

- Cause 1: one animated card whose title reads as unknown kept a moving crop hash, so it never settled and the watcher withheld the whole snapshot (one window: 217 s in titles_verifying). Two unknown reads now settle a slot that has no accepted title as unknown (fail-closed); an accepted title still needs a stable image to be downgraded.
- Cause 2: every WGC miss (no fresh frame yet, a repeated callback) cost a poll cycle and suspended the C3 tracker, forcing all three slots to be read twice again (capture_invalid ~7 s per window). Transient misses (`invalid_frame`, `backend_unavailable`) are now retried in-tick (4 × 80 ms; the burst second frame waits for a newer callback) and then only skip the tick, keeping baselines and pending reads. Window change, minimise, occlusion and proof failures keep the full suspension.
- Cause 3: the Anvil watcher OCR'd the same cards in the same tick while augment titles were being confirmed, delaying the read and the recommendation drawn after it; it now waits while a pending read names an augment. Its scan stages no longer mix into the augment window timings.
- A degraded WGC session is retried after 5 s instead of staying dead until the offer ends.
- Diagnostics: new bounded `ocr_tick` event (stage, total/capture ms, attempts, miss reason and WGC sub-reason); the feature report shows ticks, median tick time and capture misses per augment window.

## 2026-11-23 — In-match context adjustment, patch recency, visible tier/rank

- Owner decision: in-match "context adjustment" (`backend/tierdb/context_adjust.py`). Base tier (measured ΔWR, list rank unchanged) moves at most one tier within its level cap, from fit with champion + adapted build stats (40), synergy with chosen augments (25), enemy comp (20) and the player's own synced games (15; k=30 shrinkage, ≥5 games). The overlay shows the adjusted tier with ↑/↓ and the reason, base tier kept. Diagnostic `tierdb.context_adjust`.
- Patch recency (holdout 16.21+16.22→16.23): adding the previous patch at weight 0.25 moves τ from 0.7499 to 0.7518 (+0.002); 0.5 → 0.7515; 1.0 → 0.7502. Too small to justify a second patch in the pipeline: not added.
- Owner request: tier and rank must be readable at a glance. Offers and champion select show a large coloured tier pill and the rank (#n/N) next to it; everything else is secondary text.

## 2026-11-23 — Fixes from the owner's Fiora match test (6e8074e)

- Tie groups chained: each item was compared only with its neighbour, so evenly spaced items became one group ("tied #32–#69"). Now an item is tied only if indistinguishable from the group's first (augments, champions, items). Real 16.23 Fiora: largest group 25–33 → 6–11.
- "Next: Bloodthirster" contradicted the measured reference (Ravenous Hydra first): the legacy engine ignored the tier list build. With a tier list build shown, Next is the first adapted item not owned (boots timing, full inventory and a finished build keep the engine choice). "(0g)" now reads "(ready to buy)" / "(Ng more)".
- Offer cards: with tiers on, the badge is the measured tier and the best tier is highlighted; the legacy composite moves to a "Fit x/10" detail line; unrated labels are muted (were green). Champion select leads with Mayhem strength; the composite is labelled "Team fit".
- Diagnosis vs a third-party overlay seen in the match (numbers not stored): divergences come from data and method, not shrinkage (Fiora median ~5.4k games per augment; k=300). Example from AramHex 16.23: Upgrade Sheen is picked in 5.6 % of Fiora games but wins 1.7 pp below her baseline; Soul Siphon 6.7 pp below. Our ranks are within rarity (/96 gold), theirs across all augments.
- Owner chose "measure popularity on the holdout first". Holdout 16.22→16.23, 22,293 champion×augment pairs, mean Kendall τ vs next-patch ΔWR: ΔWR only 0.750; 90/10 0.745; 80/20 0.724; 70/30 0.687; popularity only 0.278. Popularity makes the prediction worse at every weight, so it is NOT added.

## 2026-11-23 — Stat Anvil estimates use the real 16.23 catalogue stats

- Merged #107 (real 16.23 catalogue: `statanvils.bin.json`, 34 offerable shards 13/13/8, pinned in `data/anvils/stat_anvils_16.23.json`). `rank_anvil_options` now ranks from each shard's canonical `stats` instead of guessing from the kind: raw `Min*` DataValues names map, hybrids (as+ah, ad+ap, armor+mr) score on both stats weighted by value against the pure shard of the same tier, side effects (size, ranged omnivamp) never score, heal/shield power added as a 14th stat. All 34 real shards are modelled (before: almost all "unmodelled"). `anvil_priorities.py` (#107) untouched.

## 2026-11-23 — Tier DB I2-I5: item tiers, reference builds, Stat Anvils, adaptation

- Merged the GPT P0 fix (#107) into the tier DB line; item eligibility/canonical IDs come from its verified pool (`recommendable_items`, `canonical_item_id`, exclusive groups). Its files untouched.
- `backend/tierdb/item_tiers.py`: per-champion finals and boots tiers (S = 10·(0.5 pct ΔWR + 0.3 pct core presence + 0.2 pct fit), Beta shrink k=300 to the champion's equipment baseline, Monte-Carlo tie groups, percentile tiers; unmeasured items heuristic, capped at A) and reference builds (best core slots 1-3, tiers 4-6, best boots).
- `backend/tierdb/anvil_stats.py`: heuristic Stat Anvil ranking (13-stat space; level "estimate", tier ≤A, no win rate). Shard kinds/values are game data from CommunityDragon decoded by the GPT catalog; the ARAM Mayhem Tracker's MIT licence covers its code only and its stats (aramkit) are not used.
- `backend/tierdb/build_adapt.py`: owner decision "more adaptation" (max 3 swaps, threshold 0.5, slot 1 locked).
- New tables `item_tier`, `reference_build`, `champion_stat_demand`; export adds `items` (tier/rank/tie group/level/confidence only, no scores). Overlay shows Reference vs Adapted with the reason of each swap and the top-3 Stat Anvil stats. Diagnostics: `items.reference_build`, `items.build_render`, `anvil.stat_estimate`.

## 2026-11-23 — Tier DB I1: AramHex equipment import

- New `item_observation`/`item_info` tables (separate from augment observations; per-value n and source). Importer reads the optional AramHex equipment tables when meta.json lists them, all SHA-256 checked: finished items per champion (+ recommendation denominator), Boots-typed holdings (+ equipment denominator), ordered first-three-legendary cores with pick, Weapon of Fate (augment 3081) first-legendary references. Unmapped champions quarantined; snapshots ingested by older builds get items once.
- Real 16.23/normal: 17,733 champion×item, 1,383 champion×boots, 510 cores, 504 Weapon of Fate rows in 0.8 s. Item IDs kept raw; canonical mapping and eligibility come from the GPT fix (I2).

## 2026-11-23 — Per-feature diagnostics for a single end-to-end test

- Owner wants one final in-game test instead of one per sub-phase. Added a feature registry (`backend/feature_registry.py`), `feature_diagnostics.record()` on the existing whitelisted journal (per-feature dedup), `session_start` marker, overlay `feature_ack` for rendered UI, and the report (`python -m backend.feature_diagnostics`, `GET /api/diagnostics/features`). Tier list features instrumented. Pattern and checklist: `docs/plans/FEATURE_DIAGNOSTICS.md`, `docs/plans/SINGLE_MATCH_TEST_CHECKLIST.md`.

## 2026-11-23 — Tier DB wired to the overlay (TDB-UI1/UI2/UI3)

- Offers: each L/C/R card gets one line `Tier S · #3/70 (tied #3–#7) · champion data` (levels: champion/class/global data, estimate) or `No tier data for this champion`. Only visible augment ids are sent; payload carries tier/rank/rank_total/tie span/level/confidence/rarity, never wins/games/n/win rate.
- Champion select: `Mayhem strength: S · #4/172 (tied #3–#5) · Potential: very high`; no line when the champion has no data or the switch is off.
- Settings → Build Preferences: "Mayhem tier lists" card with live switch (PUT /api/tierlist, StrictBool, reverts on failure), sources/attribution, "Update now" (POST /api/tierlist/update, one background run at a time).
- `backend/tierdb/service.py`: download latest AramHex dataset → ingest → build → export; auto-update at startup when the export is missing or older than 72 h (`ARAM_ORACLE_TIERLIST_AUTO_UPDATE=0` disables; tests disable it). Failures are reported in status, never raised.
- Linux: 2,098 Python PASS / 48 SKIP; 92 JS PASS. Windows CI pending at write time.

## 2026-11-23 — Tier DB: champion strength + potential (owner decision)

- Owner decision (ARAM is for fun): champion list shows two fields. **Strength** = tier from WR 50 / absolute leverage 23 (best-of-3 offer) / combat 19 / consistency 8. **Potential** = relative augment gain over the champion's own baseline, five quintile levels (very_low..very_high), never a number. Relative gain also orders champions inside a statistical tie group; it never moves tiers or groups.
- Holdout 16.22→16.23: champion rank τ 0.844 without tie-break, 0.839 with the potential tie-break (WR-only 0.860). Potential bands 35/34/35/34/35 champions.


## 2026-11-23 — Tier DB F0–F7 (branch `feat/tierdb-augment-champion-tiers`, on #103)

- F0: verified the real AramHex layout on `czgreat/aramhex-data` 16.22/16.23 `normal` (meta.json maps file → SHA-256; heroes/hero_augments keyed by Riot numeric champion key; 237 augments with rarity; `excluded_augments`; ~5M valid games per patch, median ~3,900 games per champion+augment pair).
- F1 store, F2 importer, F3/F4 augment tiers, F5 champion tiers, F6 pipeline/export/runtime switch/CLI: each as RED test commit then GREEN code commit. 54 tier DB tests; full Linux suite 2,086 PASS / 48 SKIP. Windows Actions NOT yet verified.
- F7 `scripts/validate_tierdb_holdout.py` (aggregate metrics only; run locally): train 16.22 → test 16.23, mean per champion×rarity Kendall τ: raw ΔWR 0.750, shrunk k=300 0.750 (k barely matters at these n), composite 0.749 on the same pairs; pairs ranked only by fallback levels ≈ 0 (uninformative); tiers same-or-adjacent 97.8 %. Champions: WR-only 0.860, composite with relative leverage 0.644, with absolute leverage (E[max of 3 offers] of shrunk logit WR) 0.844 → absolute is the default, owner decision pending.
- Not done: Settings toggle and overlay/champ-select display of tiers, arammayhem.com pick-rate and LCU local-history importers, combat/participation/duration/consistency metrics (no legal data source at scale), multi-source fusion.
## 2026-11-23 — Field fixes after the owner's Fiora match (Claude)

Evidence: owner's `events.jsonl`, backend console and `feature_diagnostics` report (HEAD 6e8074e of the combined branch). Private photos/logs are NOT in the repo.
- **Anvil never read (PROVEN cause):** the popup appeared with **no voucher edge** (`anvil.voucher_purchase skipped/no_edge`) and while the augment scan window was still open (opened 19:31:34, closed only at match end); `_anvil_popup_tick` required both the voucher window and a closed scan. At 19:44:10 the augment watcher read the shard cards as three blank titles. Fix: the Anvil check runs all match long (own watcher), skipped only while the augment watcher is reading augment titles; it looks when those titles come back blank. The voucher is now only a tier hint. RED→GREEN in `tests/test_p0_stat_anvil_popup_server.py`.
- **Pick never recognised (PROVEN cause):** production had no disappearance signal (absence gate needs an approved calibration), so offers stayed `awaiting_confirm` and Alt+1/2/3 kept showing. Fix (owner request 23/11): `backend/collectors/card_presence.py` — while a verified offer (augments or shards) is on screen, an OCR-free probe every 0.3 s reads the card-background cue (downsampled title bands) and the cursor **position** (`GetCursorPos`, read-only; no button state, no input). Two absent probes after `present` = cards gone; the pick is the ONE card under the cursor in the last 1 s before vanishing, else abstain (Alt+N / stat-delta path unchanged). Pick source `cursor_inferred`, always correctable by Alt+N, never overrides a manual pick. New ids `augment.pick_inferred`, `anvil.pick_inferred` (`ok/cursor_slot`, `skipped/cursor_ambiguous`). Tests `tests/test_p0_card_presence_pick.py`.
- **Latency (SUSPECTED → fixed, native NOT TESTED):** ~10 s per OCR tick, 33 s to first read. The three title slots are now OCR'd concurrently (same two-read gate, results applied in slot order), and production watchers skip Tesseract when no card background is in any title band (`cards_absent` stage). Tests `tests/test_p0_ocr_latency.py`.
- **`inventory_unknown` (PROVEN cause):** DD 16.23.1 omits `from` on all 26 base items (Long Sword 1036, Doran's, Tear…); CDragon has `from: []`; `sources_agree` treated the omission as a conflict → class `unknown` → build blocked. Omitted `from` now means empty (only matches an empty CD recipe). Policy `item_pool_v5` forces cache rebuild. Tests `tests/test_p0_item_basic_components.py`.
- Not here (TierDB thread / #108): Bloodthirster rush on Fiora, augment tiers vs OP.GG photos, champ-select rank visibility, "no model" ratings.
- Still NOT TESTED natively: probe cue on Anvil cards, cursor mapping at the owner's resolution/DPI, value-line OCR for Silver/Gold ambiguous offers (the photo offer Might/Attack Damage/Unbreakable is title-ambiguous and needs values).


## 2026-11-23 — Real 16.23 Stat Anvil source found; catalogue, popup gate and scores (Claude)

- **P0-A PROVEN (real data):** patch 16.23 Stat Anvils live in `game/maps/modespecificdata/statanvils.bin.json` (CommunityDragon named the 16.22 hash file; `game/unknown/507cdd64276919f5.bin.json` 404 is explained). Fetched 2026-11-23 via the owner's desktop built-in browser (cloud proxy blocks CDragon), Last-Modified `Mon, 23 Nov 2026 18:11:48 GMT`, sha256 `494f603d…94c2`. **37 `AnvilData`** (raw 14 Silver / 14 Gold / 8 Prismatic / 1 mixed), every `RootSpell.mSpell.DataValues` resolved; **34 offerable = 13/13/8** (`Random` x2 and `Pristine` are `Enabled=false`, rejected generically). Titles from same-patch `lol.stringtable.json` (60 keys, 0 missing). Unmodified bin + allowlisted string extract pinned in `tests/fixtures/anvils/`.
- **P0-B GREEN:** `backend/static_data/stat_anvil_catalog.py` + `scripts/build_stat_anvil_catalog.py` → `data/anvils/stat_anvils_16.23.json` (exact source path + sha256, canonical stats e.g. Gold AS 35%, Silver HP 110, Prismatic HP 15% + size). `StaticData` loads shards ONLY when the Data Dragon patch matches (`anvil.catalog_source` ok/verified_catalog, skipped/catalog_patch_mismatch, failed/catalog_invalid). Legacy kBronze rows no longer count as shards. Public report tries the named path first.
- **P0-C code GREEN, native NOT TESTED:** dedicated `ScreenWatcher` (`backend/collectors/anvil_popup.py`, own two-read gate) reads card titles against shard titles while a voucher is held or just spent and the augment scan is closed. Offer exists only from titles (`backend/engine/stat_anvil_offer.py`): tier = title intersection → OCR values (pure path ready) → spent/held voucher tier → else `tier_ambiguous`. Silver/Gold share all titles except Critical (Shard vs Strike Shard), so ~77% of Silver/Gold offers rely on the voucher hint **[Suposição: 220008 Anvil Voucher = Silver]**. 3- and 4-card resolve structurally; live watcher is 3-slot. Augment OCR no longer matches shard titles. `220010 Prismatic Stat Voucher` added (public items.json). Card position = augment card frame per MIT tracker docs **[Provável]**.
- **P0-D GREEN:** `rate_stat_anvil_offer` own 0.0–10.0 (fit vs best shard of that tier for the champion; augment stat model + confirmed augments + owned items; armor/MR/tenacity from visible enemy damage/CC). No OP.GG grades, no win rate. Overlay `#section-anvil` shows only `Best fit: <shard> · x/10` + reason; others behind "Other options". ACK `anvil.offer_render` fenced to anvil epoch + real card count. New ids: `anvil.catalog_source`, `anvil.offer_rating`; `anvil.offer_detected` adds `tier_ambiguous`/`mixed_tiers`/`incomplete_offer`.
- **Still open (P0-E):** value-line OCR live (MIT tracker layout: value lines at 0.465/0.497 H, h 0.022 H; our ROI ends at 0.50 H → needs a real popup crop first), native popup timing/geometry, shop #49, and ONE owner-controlled Mayhem match; Anvil checks not fired = NOT FIRED, never PASS. #108 TierDB `anvil_stat_for_kind` cannot map real `Min*` names — flagged to coordinator, not touched here.


## 2026-11-23 — Exact 16.23 hashed Anvil bin 404 despite historical 16.22 references

- User pointed to `game/unknown/507cdd64276919f5.bin.json` and historical 16.22 totals 37 (14/14/8 + 1 mixed). Created public-only `scripts/anvil_source_exact_probe.py` plus `tests/test_p0_anvil_source_exact_probe.py`; output reports source status, raw `AnvilData` and raw singleton/mixed rarity, strict parsed counts, with same-patch index lookup after 404. No League access, player data, game screenshots or writes.
- Actual real public network probe from Windows GitHub Actions [#45228414820](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45228414820) at SHA `5b88846d0630c1d0b96410bfab6db990d5227413`: **HTTP 404** for exact 16.23 URL. Fallback `https://raw.communitydragon.org/json/16.23/game/unknown/` index `checked` but `exact_filename_in_index=false`, matching candidate filenames empty. No actual 16.23 records from that path, all tiers 0, `source_verified=false`. Not evidence Mayhem removed Anvils, only that source path is absent from this public patch.
- All audit SHA Windows jobs SUCCESS despite the probe step being explicitly *non-gating* and warning on 404: 2,115 Python PASS/27 SKIP, 89 JS PASS/0 FAIL, 35 real pinned PP-OCRv4 PASS. Temporary public-only workflow audit step removed afterwards; final code/docs HEAD needs exact-head Actions GREEN.
- Earlier owner indexed scan saw 471 plausible bins, only 80 inspected; two keyword hits proved unrelated TFT UI material or DustToDiamonds AnvilsGranted. Next session should find relocated actual current-patch source, possibly use tested paged bin scanner (80..279 then 280..470), while respecting candidate ordering/limits and not treating keyword matches as AnvilData. The normal parser must not point to guessed or old patch data.
- P0 still OPEN: real source `total>0` with Silver/Gold/Prismatic each>0 and exact source filename, safe OCR of actual popup/title+numeric values/3-4 choices, own contextual 0–10 recommendation + UI ack, native shop #49, a single final user-controlled Mayhem match with per-feature diagnostic evidence and final Windows CI. Preserve draft #107 base #103, no main/TierDB merge. User explicitly requests a P0-continuation next-chat prompt even while blocked; provide it without declaring completion.

## 2026-11-23 — 80/471 public bin scan produces 2 keyword-only leads; targeted investigation

- Owner Windows safely updated P0 #107 to `47fa24b` and ran actual `--public-patch 16.23 --discover --json`: 471 indexed bin candidates, 80 inspected, 21 dirs, 2,039,856 bytes, zero index/source errors; `scan_complete=false`, source_paths empty, `total=0`, Silver/Gold/Prismatic=0. Two keyword paths `game/gameplay.bin.json` and `game/maps/modespecificdata/cherry.bin.json`. These are text hints only, not `AnvilData` source or permission to rank.
- Test-first RED `d6dd7c061432e80c7a19cb681071888552629a01`: `tests/test_p0_stat_anvil_keyword_probe.py`. GREEN public-only structural probe `scripts.stat_anvil_catalog_report --public-patch 16.23 --probe-keyword-paths` inspects only those two files with bounded traversal, JSON paths/value summaries and top-level/nested AnvilData counts. No file writes/game/OCR/private data; probe always catalogue_verified=false. Code HEAD `96a8f0b` [Windows #45224141982](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45224141982) passed exact Python/JS/pinned OCR jobs. This latest documentation HEAD requires a separate CI check.
- Next owner step is targeted public probe after safe fast-forward, then investigate any referenced current patch path; only broaden original scan if targeted sources inconclusive. Real 16.23 source requires total>0 with Silver/Gold/Prismatic >0 and precise path, followed by independent popup/3-or-4 choices, OCR values and contextual 0–10. Final user-controlled Mayhem one-match gate and live shop #49 are still open; no main, TierDB, merge or P1.
## 2026-11-23 — ARAM Mayhem Tracker bin history rechecked; 16.23 source zero, index scanner added

- Owner's real Windows patch 16.23 public report on `9d3b29f`: `bins=['map12.bin.json'] total=0` and every tier zero. The old 16.22 hash was not returned, so no validated current public AnvilData. The source scanner correctly abstained; mocked fixtures from 16.19/16.22 do not establish patch 16.23 validity.
- Reopened independent MIT tracker `service/src/upstream/documents.ts`: it tries `game/data/maps/shipping/map12/map12.bin.json` and `game/unknown/507cdd64276919f5.bin.json`. Its public tests/fixtures use older 16.19 sources. CommunityDragon documents JSON directory listing via `https://raw.communitydragon.org/json/<patch>/...`. Current 16.23 map/mode/bin relocation still unknown.
- Tests-only RED `85beca18c45d8f5e8d3e46b6d4ac58df6f57a9e3` for public index and `9655d711d51033081aa2ac09f71971a0678c7b63` for scanned alternative bin. GREEN `bfe0dd8702493253f38ff377252c345dc5f8df9a` public index, `a0b5f7bea089c529525bd8a704a5dc3b2e732928` bounded selected directory/actual-bin content scan, `4a199e632016e4195175f8fb33e20c504601a345` CLI entry point; `6354cbed335bec24ab40dd4493516ca194335553` adds bounded retry args and explicit no-proof warnings. These are mocked tests and public-only discovery code, **not** actual current-patch source proof.
- [Windows #45220848233](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45220848233) both jobs SUCCESS for scanner code HEAD `4a199e6`: 2,102 Python PASS/27 SKIP, 89 JS PASS/0 FAIL, 35 real pinned OCR PASS. New latest docs/CLI HEAD needs exact Actions verification before calling GREEN.
- Owner next: after safe fast-forward, game/Oracle closed, `py -3.11 -m scripts.stat_anvil_catalog_report --public-patch 16.23 --discover --json`; optionally expand `--discovery-bins 200 --discovery-dirs 100`. Public output only. Require verified source_paths and total>0 with Silver, Gold and Prismatic each>0. Only then point parser to confirmed file; current native shop, Anvil OCR/rank and one end-of-batch custom match remain unverified. Keep PR #107 draft, main/TierDB untouched.
## 2026-11-23 — P0 Stat Anvil competitor benchmark → public source decoder

- Owner reported OP.GG overlay assigns Stat Anvil scores; treat as user-reported functional benchmark, not public formula or licence. Reviewed separate MIT open-source [Sygnano/aram-mayhem-tracker](https://github.com/Sygnano/aram-mayhem-tracker) README, `crates/mayhem-vision/src/anvil.rs`, `crates/mayhem-core/src/anvils.rs`, `service/src/domain/anvils.ts`, and `service/src/upstream/documents.ts`. Its public research distinguishes `AnvilData` game bins and per-locale string table from cherry augment list; titles identify stats but values disambiguate tier; Riot 25.23 publicly introduced three shard tiers. No proprietary or borrowed ratings/assets/screen samples committed.
- Tests-only RED `183cc38c65278ffcb98d0813db834478bbb04daa`, synthetic public source shapes + strict 3-card same-tier identity; GREEN pure decoder `c5bb99967a6720a0dceb3361e161080a66503fa7`. Added opt-in patch-pinned CDragon source report `fe43ea61b46b8103b7c7f226af6d658bcd724537`, source URL/unsafe patch tests `dcd443e43cf5ef44f984e9d62dca0d6089c20e23`, corrected public-patch regex/output formatting in `da61de788e9af69715294e0249b6e8caf0a32149`. These reports make no writes or game/API contacts; network public-only when explicitly requested, optional ~31 MB locale stringtable.
- Before the public-source commits, `3650c9bc6710a68ca3fa21bc9a616c273ca7da94` [Windows #45213893695](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45213893695) both jobs SUCCESS: 2,084 Python, 27 skip, 89 JS, three syntax and 35 real pinned OCR tests. **New exact final HEAD Actions not yet verified**. The generic feature diagnostics include parser/cache, next-item decision and render ACK, voucher edge/popup-unverified; no independent live Stat Anvil option detection or 0–10 scoring integration yet.
- Owner offline current `item_pool_v4`: verified two public sources, 104 final/7 tier2 boots/111 recommendable; no need to repeat. Real shop/native still not tested. Patch-specific Stat Anvil IDs/titles, source extraction, real three/four geometry, visible OCR values, UI rank and single controlled match remain P0 blockers. Maintain draft #107 on draft #103, never touch TierDB or main, no prompt without phase acceptance.
## 2026-11-23 — Owner verifies item pool v4: 104 finals recovered / PR #107 still P0

- Owner Windows fast-forwarded to P0 code HEAD `a4ccd15c57c28b9430f5459007839382874f1efa`, backed up old v3 cache, ran existing public-source `_load_items()` on patch 16.23.1 and offline report. **v4, verified_two_source, source=network, valid/current=True, total 863, final 104, boots_tier2 7, recommendable 111, unknown 26, mode_variant 152**; no warnings. This independently confirms the concrete zero-final repair on owner device; no private report, raw OCR or game data was saved.
- Confirmed exact code HEAD [Windows Actions #45209892347](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45209892347): test + v4-real-model jobs SUCCESS; Python 2,076 PASS / 27 SKIP, JS 87 PASS / 0 FAIL, three syntax PASS, 35 pinned PP-OCRv4 PASS.
- **Scope:** classifications from patch-matched DD/CD do not prove live Mayhem shop items. #49 native still OPEN. Remaining P0 include feature diagnostic IDs and genuine render acks, stat Anvil option source/popup/3-or-4 layout + OCR/render, one owner-controlled final Mayhem validation and post-change exact-head CI. Do not prematurely close P0, auto-handoff or P1.
- Updated continuity docs only; this NEW documentation HEAD needs its own exact-head Windows CI. PR #107 remains draft on #103; no merge, main, TierDB, changes to product code, or user's untracked local requirements file.
## 2026-11-23 — Real v3 terminal-DD field discrepancy fixed in P0 #107 (Windows GREEN pending)

- Owner Windows v3 cache genuinely network-backed with two current public sources, 863 items/0 final/7 boots; additional owner public-source comparison found **104 terminal candidates** with DD missing `into` and CD explicit `to=[]`, causing all 104 to fail strict `sources_agree`. Same-patch examples IDs 3031, 3089, 3074. No private personal data uploaded or committed.
- **RED-only** `2ceae72faa9ab5450f3b18daed8dceeb52883a26`, [Windows #45207926899](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45207926899): 4 FAIL new (one extraneous str/int component test assertion corrected in GREEN), 2,069 older Python PASS/27 SKIP, independent real pinned v4 model job PASS.
- **Core code** `c640d3774e165acbea7b05301d5eb25f9dd9798b`: normalize absent DD `into` to [] only where CommunityDragon confirms explicit empty `to`; DD `from`, CD field, price and all exclusions remain strict. Bump policy `item_pool_v3`→`item_pool_v4`, leaving JSON cache schema 5; adjust tests, add prior-policy cache invalidation and fail-closed cases.
- **Feature diagnostics** `aadea1ecd875232d72968cb9a30a5bdcff45337d`: add only the generic registry/journal/report CLI from same owner's sibling #106 pattern, not TierDB business logic; `build.item_pool` records ok/final_items, failed/no_final_items or skipped/unverified (count only), session start in ASGI lifespan. Non-rendered decision needs no UI ack. Registry/journal union with #106 is a future integration gate; all other P0 feature IDs remain pending.
- New documentation-only continuation checkpoint creates new HEAD; verify exact code+docs Windows Actions before asserting GREEN. Owner local version v4/Mayhem shop and Stat Anvil UI NOT TESTED; #49/P0 remain open. No branch merges, main/TierDB/data changes; keep local untracked `funcionalidades.md` untouched.
## 2026-11-23 — Owner: per-feature P0 diagnosis + observed Windows checkout (documentation only)

- Read owner-approved `docs/plans/GPT_BRIEF_TIERDB_2026-11-23.md` on separate docs branch and the working reference `docs/plans/FEATURE_DIAGNOSTICS.md`, `backend/feature_registry.py` and `docs/plans/SINGLE_MATCH_TEST_CHECKLIST.md` on sibling draft #106. The owner's rule is **id per P0 feature + exact diagnostic tuple test + checklist row + single final end-to-end Mayhem match**. In #107 those generic modules were not present, so this commit only records the rule and planned IDs/tests; no false claim of an event journal, server ack, or native acceptance. Preserve TierDB isolation and reconcile shared code before implementing.
- Owner Windows screenshots located the actual checkout in child `aram-oracle` beneath a non-repo workspace. `origin` matched this repo and `upstream` was the separate league-aram-builder. The local branch was the F3 parent and `funcionalidades.md` was untracked; it must not be cleaned/overwritten/committed. No user P0 branch switch or v3 aggregate output confirmed.
- Prior #107 HEAD `e7a4cd017a8a64f4e2b50e0c608847e5ad865d5b` had both [Windows jobs #45195144349](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45195144349) SUCCESS. New documentation HEAD must be rechecked separately. No product code, main, TierDB or other draft PR changed; native gates and P0 remain OPEN.

## 2026-11-23 — Owner policy fix: stop premature conversation handoffs (docs only)

- The owner clarified that the assistant must provide a **next-session prompt automatically only when the current phase is fully completed**, not after a documentation checkpoint or passing CI. When mandatory acceptance is still open, remain in this phase and give blockers and ordered instructions to resolve them. Explicit owner-requested transfers may produce a same-phase prompt.
- Updated the authoritative policy in `AGENTS.md` and `.agents/skills/continue-aram-oracle/SKILL.md`; marked historical prompt-every-subphase rules as superseded. Synced state/TODO/phases. No product code, TierDB, item eligibility or Anvil mechanics changed, and no native tests were run.
- Before this docs-only update, draft #107 HEAD `e90e85b5acb93f2734d0a9af4360fe39ec56d2b6` passed exact [Windows #45192060535](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45192060535) (2,068 Python/27 skip, 87 JS, three syntax, 35 pinned v4). The new documentation commit will require a new exact-head CI check. Current P0 remains incomplete: owner local v3 cache report missing, #49 native item gate open, Anvil real option vocabulary/geometry and custom Mayhem not tested. No merge, main or TierDB changes.

## 2026-11-23 — P0 follow-up evidence checkpoint, no product code change

- Read `AGENTS.md`, the continuation skill, current state/TODO/log/phases, P0 offline report, and the independent audit from the separate documentation #105 branch without incorporating TierDB work.
- Independently rechecked draft/unmerged #107 directly on #103 and exact HEAD `6c84c823b453443ce7862d104c881a611ddf7245`. Windows [#45189586795](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45189586795) two jobs SUCCESS, with logs showing 2,068 Python PASS / 27 SKIP, 87 JS PASS, three JS syntax checks and 35 pinned-model PASS. Workflow checked PR merge ref `c7c8bce964283cb5c45b5ab9c98a75954173f0a8`, not an in-game session.
- Source inspection: `scripts/item_pool_report.py` reads only saved cache classifications and cannot retrieve original DD/CD disagreement details; `item_policy.py:sources_agree` enforces exact prices and direct recipe lists. Owner PC current-policy v3 output is unavailable, so no source-agreement correction or production-code RED/GREEN was justified. Historical cache v2 and test fixtures do not prove #49 resolved. Voucher observer only returns local positive-stack signals; Anvil popup/option corpus/geometry and custom-game validation remain blocked/not tested.
- Added a sanitized evidence and blocker note to draft #107 conversation (no personal data). This record is a documentation-only handoff and creates a NEW commit/SHA requiring independent post-commit Windows CI. Remain in the same P0 subphase; preserve main, stacked drafts and TierDB branch/plans/database/tier lists. No merge.

## 2026-11-23 — P0 independent-audit repairs, isolated draft #107\n\n- Parent is draft #103 at `e0772f44d8b854aa0eef0808e83fb2e1250bf92f`; independent audit text was read from #105 without bringing TierDB commits into the product branch. Main, TierDB code/database/plans and all upstream drafts remain untouched.\n- Parser tests-only `cafc0a24`: [Windows RED #45187742193](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45187742193) had four expected new assertion failures (MR pen/shield, MS HP, mixed stats, old schema), independent pinned v4 job passed. Updated parser to fail closed for unmodelled MR/MS rather than rewrite meaning; bump augment cache v4→v5 and align old fixture tests.\n- Offline item cache reporter tests-only `ce91deef`: [Windows RED #45187968989](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45187968989) failed on expected missing module; reporter added without network, game, cache refresh or personal data. It counts saved `item_pool_v2` and `v3` separately but cannot attribute source conflicts from cached classes. User-device v3 truth **NOT TESTED**; classification rules unchanged.\n- LCDA Anvil Voucher tests-only `3e742012`: [Windows RED #45188190601](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45188190601) failed on expected missing module; code now observes active-player-only voucher `220008/220009` positive stack edges and records a pending internal trigger, never a verified visual offer or picked stat. No catalogue fabricated; real popup geometry/identity **BLOCKED**.\n- New synthetic source-to-poll tests; exact final code+docs Windows Actions **PENDING**, real League/Windows user validation **NOT TESTED**. This is not a claim that #49 or native Anvil scoring is fixed. Next collect v3 PC aggregate report and an approved native voucher/popup sample under private/local safety protocol; do not merge.\n\n
## 2026-11-22 — V1.2c exact-head CI evidence verified, native gate unchanged

- [Draft #83](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/83) still OPEN/DRAFT, direct base #80 (on #78→#76); repo intentionally PUBLIC; `main` and research branches unchanged. Exact before-checkpoint HEAD `a8ab76876f2e16d5aa08d714a9032905aaa79d78` independently checked against [Windows #45025052086](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45025052086): standard test job 1,977 Python PASS / 27 SKIP, 78 JS PASS, three syntax; v4 pinned-model product job 35 PASS. Job logs reviewed, both SUCCESS. No code changed or new RED/GREEN cycle required; the historical F1 concurrency timeout cause remains unknown.
- Native user-controlled Windows/League tests V12-N00..N10, custom mode feasibility, OP.GG/CPU/RSS/FPS/latency, independent holdout and F1.3 remain **NOT TESTED**. Original N1 user-reported functional FAIL remains, root-cause BLOCKED. Validated protocol is prepared, not executed; if custom Mayhem unsupported, mark BLOCKED, do not replace with a competitive match.
- This update is documentation-only. Recheck the new final commit Windows Actions before closing its CI gate. All protection/fallback/default and draft/no-merge rules remain intact; public issue/PR must never receive private screenshots, logs, player identifiers or paths.


## 2026-11-22 — OCR V1.2c controlled native Windows protocol prepared, not executed

- Reverified GitHub branch `feat/ocr-v12-ppocrv4-optin-20261122`, #83 OPEN/DRAFT directly on #80 OPEN/DRAFT; exact pre-change HEAD `aa4dfcf555a10ced305346134d77d858e6289b4b`. [Windows #45022549306](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45022549306) two jobs SUCCESS on this SHA after a rerun: 1,977 Python / 78 JS / three syntax; 35 pinned-v4 real-model tests. Initial F1 async timeout cause remains unproven and a rerun does not establish stability.
- Read AGENTS, state, TODO, log, V1.2 plan, continuation skill, source OCR entrypoint, model provisioner and prior F1.3 protocol. No additional code change justified without native evidence.
- Added [V1.2c controlled Windows protocol](plans/ARAM_OCR_V12_NATIVE_WINDOWS_PROTOCOL.md), explicit no-collection preflight and V12-N00–N10 native matrix for three physical titles, individual rerolls, two-line/Silver, negative scenes, epochs/Alt+Tab, OP.GG coexistence, CPU/RSS/FPS, six-second target, independent holdout and safe rollback. Settings pregame selector and installer described only as post-native work, no implementation.
- **Native user Windows/League/OP.GG = NOT TESTED**; no new performance or recognition rates, no new tests/RED→GREEN because this is a documentation-only preparation. Original user N1 functional FAIL and F1.3 acceptance still open. Tesseract default/ppocrv4 opt-in and strict 90/8 unchanged; main, draft PR dependency branches and research untouched.
- This documentation-only commit creates a new SHA requiring independent exact-head Windows CI verification; do not reuse previous run for a new commit.


## 2026-11-22 — V1.2 real pinned-model CI RED → GREEN, code-head verified

- Initial actual v4 Windows job [#45022162667](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45022162667) failed 19/19 original positive-card checks safely (None, not wrong IDs); pinned model file/install verification passed. The code emitted a bounded `ValueError` availability status: startup shape validation was too strict for model symbolic input axes. This was *not* an intrinsic 19/19 recognition-quality failure.
- Updated adapter to validate concrete numeric ONNX axes while permitting model-provided symbolic axes, and added direct real-model bootstrap test to distinguish startup from OCR quality. **Exact code-head** `b9639d9b817587d0f5945693c642206a6df17db6` [Windows #45022363459](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45022363459) SUCCESS: full 1,977 Python pass / 27 skip / 53 warnings, 78 JS pass / 0 failures / three syntax, separate real pinned-model job 35 tests pass / 2 warnings, original 19/19 title identities and 7/7 safe negatives. This does not prove independent accuracy or actual Windows League performance.
- Documentation now records this verified code HEAD; final documentation HEAD CI will be checked separately. No merges, no game run, no screen capture; experimental opt-in only.


## 2026-11-22 — OCR V1.2 experimental direct PP-OCRv4 implementation (draft #83)

- User authorized starting implementation following independent V1.1c research; explicit confirmation that GitHub repository visibility **PUBLIC** is intended. Updated `AGENTS.md`; still forbid private screenshots, player data, source logs and secrets.
- Created `feat/ocr-v12-ppocrv4-optin-20261122` from the then-current F1 #80 head `5cd9e0389a653598d0ecd4ef0eff1099e32667f4`. Opened [draft #83](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/83). Main, F1 #80 and separate OCR research #72/#74/#75/#77/#79/#81 not edited or merged.
- Added tests-first `tests/test_ocr_v12_ppocrv4.py` RED contract code, then `backend/collectors/ppocr_v4.py` direct fixed 48×448 ONNX CPU/CTC engine, default-off `slot_title_ocr` routing, verified local model installer, optional `onnxruntime` dependency, 26 original real-model product-entrypoint tests and a separate Windows Actions job.
- Exact model SHA256 `48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b`; fixed RGB/PIL and line splitting from V1.1. Strict 90/8, capture WGC, physical slot geometry, temporal and epoch safety preserved. Tesseract still default, v4 opt-in, absent/unavailable model falls back.
- At documentation checkpoint, no complete exact-final-head Windows CI evidence has been verified; no claims of RED test execution, real user Windows/game performance or independent holdout. Research V1.1c historical 19/19 title + 7/7 negative success is separate evidence. Next: inspect Windows Actions, fix measured failures, native custom validation.


## 2026-11-22 — F1.3 native controlled test prepared (draft #80, no gameplay run)

- Reverified #80 OPEN/DRAFT/UNMERGED at prior `50138b091ec897c62b84d82cabbffe2878626379` directly on #78 `45f2c9e28eeed7e137c0f52237acda63398e409f`; #78 directly on #76; independent OCR drafts #72/#74/#75 open. No merges or main changes.
- Confirmed Windows RED #44981614324 / #44981718994 / #44982274846 at their exact failing SHAs, code GREEN #44982379970, and [full prior code+docs #44982404803](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44982404803) SUCCESS (1,969 Python, 78 JS, three syntax) at `50138b091ec897c62b84d82cabbffe2878626379`.
- Prepared [F1.3 user-controlled native protocol](plans/F1_3_CONTROLLED_NATIVE_VALIDATION_2026-11-22.md) from existing F1 matrix plus Riot's patch 25.22 custom Mayhem announcement. Privacy-safe F1-N00–F1-N06 fields require no screenshots, usernames or Riot IDs. Actual client custom lobby and all native observations NOT TESTED, original N1 wrong current user-observed FAIL/root cause BLOCKED. Code unchanged; docs-only HEAD requires a new exact-SHA Windows gate. No F2 work or new bug-fix RED/GREEN claimed.


## 2026-11-22 — F1 Champion Select local identity + frontend revision fencing (draft #80)

- Verified F0 direct parent [draft #78](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/78) still OPEN/DRAFT/UNMERGED at `45f2c9e28eeed7e137c0f52237acda63398e409f`, [Windows #44981004892](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44981004892) SUCCESS (1,963 Python / 75 JS / 3 syntax). Draft #76 is open upstream. Created `fix/f1-champion-select-identity-20261122` and direct stacked [draft #80](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/80). No `main` change or merge.
- F1.1: source code exposed a mismatch between already-existing F0 duplicate-local-cell rejection and production summarizer which could use the final of multiple same-cell rows as `current`. Tests-only `7e769a4b3f74d4d8f1db8553f2588aae117b1ff6` had **expected [Windows RED #44981614324](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44981614324)** (4 newly failed status/alias/swap assertions, 1,963 prior Python PASS). Bounded code changes apply F0 identity classification to the actual summarizer, reject bool/malformed cell and champion IDs, emit confirmed/unresolved/current alias while preserving independent bench and existing 0–10 ranking. This proves a source boundary defect, not the cause of user's unrecorded match.
- F1.2: old frontend used `candidate.current` unconditionally and had no champion-select revision guard. Tests-only `bd6b0baf2801f9e92a1262800a8fc25c757c0dc4` generated expected [Windows RED #44981718994](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44981718994) (2 new JS FAIL / 75 older JS PASS). Production backend now issues monotonic revisions before LCU fetch; browser accepts only strictly newer revisions and a single confirmed/cross-checked current alias. History sync uses the same handler, LCU loss sends explicit unresolved state. Original F0 fixture adapted to new provenance envelope.
- F1.3: `backend/workflow/f1_replay.py` injects sanitized synthetic LCU draft, executes the production `server._read_champ_select_payload` and `server.poll_tick`, and gives actual WebSocket JSON to Node's real `frontend/app.js` DOM/WS harness. Tests cover self, better-scored bench, swap, ambiguous cell, outdated WS packet and LCU unavailable. An intermediate Windows run [#44981855571](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44981855571) exposed a **new test expectation error**: genuine UI renders an empty-state placeholder DOM node when there are no candidates; expectation corrected without deleting the useful placeholder. This is **not final GREEN**. Final code+docs SHA still needs independent Windows Actions SUCCESS.
- Recorded [F1 evidence matrix](audits/F1_CHAMPION_SELECT_2026-11-22.md), N1 native acceptance (controlled custom game NOT TESTED), TODO, phases, state and updated the continuation skill with an **automatic complete prompt after every future phase/subphase**, with exact live GitHub head and same-phase resumption on failed/unknown gate. Original user-reported N1 functional failure remains FAIL; root cause BLOCKED; no fresh normal ARAM match requested. No OCR #72/#74/#75 modifications, WGC/90-8/epoch, build/HUD/item scoring, game input or main edit.

## 2026-11-22 — F0 evidence-only source audit and opt-in diagnostics (draft #78)

- Verified [draft #76](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/76) head `d806a9791b18fab07e52a70a78b56f52144f5b8d` stacked on N1 #73 and [Windows Actions #44979248775](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44979248775) SUCCESS (1,947 Python/73 JS/3 syntax). Open OCR #72/#74/#75 and N1 dependencies inspected; no merge or main edit.
- Created `audit/f0-functional-lineage-20261122` directly on #76 and [draft #78](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/78). Source-audited LCU local cell/bench/numeric aliases → API/current badge; permitted League capture and physical L/C/R → Tesseract strict 90/8 → temporal/epoch/offer ledger/UI; LCDA champion/confirmed augments/owned slots/verified two-source item pool/context scoring → build UI. Recorded provenance, missing freshness/abstention reasons and fault tree in [F0 lineage](audits/F0_FUNCTIONAL_LINEAGE_2026-11-22.md).
- Tests-first `tests/test_f0_trace.py` at `2aab52d42e2d46af7462b20f343eb4c98b8e551c` received expected [Windows RED #44979696326](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44979696326) import failure of missing `backend.workflow.f0_trace` (collection-time; older tests not executed). Added bounded `f0_trace` whitelist to existing `backend/diagnostic_events.py`, read-only `backend/workflow/f0_trace.py` classifiers and strictly opt-in `ARAM_ORACLE_F0_TRACE=1` emitter, with source-stage instrumentation at champion-select API read, watcher three-slot results/epoch transitions and build-input/next-item pipeline. No new logger, screenshots, raw OCR, names, player IDs, credentials, paths or automated game actions.
- Added `backend/workflow/f0_replay.py` with deterministic sanitized contract scenarios (self-vs-bench, missing cell, synthetic three-slot reroll/stale epoch, explicit unconfirmed pick, item reward/owned/verified pool), Python negative tests, and Node DOM test of actual current badge + build next item. [F0 triage](audits/F0_DIAGNOSIS_2026-11-22.md) distinguishes PROVEN (by code/contracts only), SUSPECTED, BLOCKED and NOT TESTED and queues small F1/F2/F3/F4 PRs. Real-match symptoms remain user-observed FAIL; no root-cause proof.
- Follow-on tests-first RED on [Windows #44980100416](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44980100416) proved absent per-slot matcher `trace_slot` signature (2 expected TypeErrors); [Windows #44980137682](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44980137682) proved missing build-slot candidate-exclusion trace (1 expected assertion failure). Added optional per-slot strict 90/8 matching outcome codes with fuzzy similarity 0–100 (**not calibrated OCR correctness**), bounded observed card-identity changes (not assumed reroll), and sampled maximum-12 build slot inclusion/exclusion codes (**not shop proof**). Previously verified [Windows #44979947667](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44979947667) SUCCESS: **1,955 Python/75 JavaScript/3 syntax** on an intermediate SHA before these additions; final HEAD still requires its own independent GREEN. No gameplay changes.\n- Native coordinate trace added within the existing A3-proven watcher only after successful client-relative cropping. Separate opt-in `f0_geometry` allowlist records three physical L/C/R crop bounds plus client dimensions, but never desktop origin, HWND, frame or OCR text. Its synthetic positive/negative tests enforce bounds/field sanitization; it is not proof calibration matches the live user's game. Every F0-only tracer is disabled absent `ARAM_ORACLE_F0_TRACE=1`.
- [Windows #44980568574](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44980568574) SUCCESS (1,961 Python / 75 JS / 3 syntax) at an intermediate after-geometry/epoch-fix SHA, not the final ID-privacy update. Added only numeric validated **public catalog** ID evidence (LCU current champion and OCR accepted augment) behind the F0 opt-in; adversarial tests reject names, PUUID/riotId, credentials, malformed IDs and screenshots. The actual player's identity, LCU local cell and desktop origin are never emitted. Exact final-run GREEN still required.
- **Gate at this documentation checkpoint:** [Windows #44980777980](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44980777980) SUCCESS on full offline F0 code+docs SHA `c665f1eb49c03fb8d2acbb45a65beed6f8ec9430`: **1,963 Python / 75 JS / 3 syntax**, replay CLI covered by subprocess tests, 51 nonblocking warnings. F0.6 marked complete in checklist-only final documentation commit; its exact SHA Windows Actions must still pass. User-controlled custom ARAM is NOT TESTED, real-match root cause BLOCKED. This status is not N1 functional acceptance. Production OCR Tesseract, 90/8, WGC, stale/epoch/confirmed picks, item ranking and other phases untouched; no main merge.


## 2026-11-22 — User-reported real-match N1 failure and documented F0–F4 recovery

- Device preflight on #73 `0c51de315c4a30bde636369b7d1ed5bcef03a571` showed that the desktop and Settings **opened autonomously**, a narrow cold-start PASS with valid existing local cache. User then played a **normal ARAM match** without screenshots or logs because capturing competitive gameplay would interfere with play. They reported: bench champions at the top were recognized while the actual local champion was not; augment identity appeared only intermittently and sometimes apparently unrelated to on-screen choices; recommended build/item felt arbitrary; no visible recommendation was judged useful. **N1 in-game functional acceptance FAIL, root causes still unproven**. No invented measured OCR false-positive rate, build quality score, or exact slot claims.
- User approved an evidence-first recovery plan, not an immediate full rewrite: **F0 source-to-UI lineage/opt-in local privacy-safe diagnostic contract/sanitized offline replay and root-cause triage → F1 local champ identity → F2 offer/L-C-R/reroll/epoch/strict OCR → F3 item provenance, verified eligibility and explainable builds → F4 contextual HUD**. Source and negative tests first; unknown inputs abstain. Record controlled custom Windows game after offline validation; no obligation to capture further normal matches. See [plan](plans/ARAM_FUNCTIONAL_RECOVERY_2026-11-22.md), [TODO](TODO.md), [N1 ledger](N1_NATIVE_ACCEPTANCE.md).
- Checked live independent OCR research: [#72](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/72), measured [#74](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/74) (19 original positive title crops + 2 dialogs + 5 no-offer: **Tesseract and split v4 each 26/26** with production matching; unsplit v4 11/26; v4 faster on hosted Linux, not user Windows) and [#75](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/75) (next **V1.1b** independent holdout/Windows readiness, V1.2 promotion not authorized). Neither the 1,456 derived/engine records nor zero wrong IDs there refute the live user observation; no unseen native sample available yet.
- Created documentation-only branch `docs/n1-functional-recovery-roadmap-20261122` stacked on latest N1 [draft #73](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/73) (head `0c51de315c4a30bde636369b7d1ed5bcef03a571`), opened [draft #76](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/76). Wrote phased recovery plan and synchronized TODO, state, phases, native ledger and continuation skill. No production code/tests/fixtures changed here; no merge or `main` edit, no interference with OCR branches. Exact final docs-only SHA Windows Actions verification is required before F0 implementation.


## 2026-11-21 — N1 cold-start item cache-first repair (draft #73)

- After native Qt and browser JS fixes, user checked #71 `7624b27c1d025c4183c2a78aa11609dda45ecf71` on Windows. Warm-API Settings opened quickly; Alt+H showed overlay; no old `TypeError` or `loadBuildPreference` ReferenceError in terminal. After safely quitting managed Qt and stopping independent API, 8765 had no listener; standalone managed desktop failed its unchanged 15s readiness deadline, returning around 23s. Separate PowerShell probe `API_READY=False` at 90.87s; later logs contained startup completion with no trustworthy elapsed duration.
- A diagnostic repeated Python faulthandler dump at 15s identified `backend/api/server.py:349` in ASGI lifespan → `StaticData.load()` → `_load_items()` `backend/static_data/loader.py:972` waiting in `requests.get`/urllib3 TCP connection to patch-specific CDragon item catalog. Subsequent dumps showing event-loop polling are not evidence of continued stall. Production item loader fetched DD/CDragon items **before** consulting its exact-version/two-source checked cache, despite prior successful user API/data load.
- User approved N1-only repair. Created direct child `fix/n1-cold-start-verified-cache`, [draft PR #73](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/73) based on #71 verified CI final `7624b27c1d025c4183c2a78aa11609dda45ecf71`; #72 V1 documentation/research remained independent.
- Added deterministic cache-fast and corrupted-metadata fail-closed tests under `tests/test_item_pool_b1.py`. Tests-only `4e076624593631e72fd5588f2ce48bb253d3670b`, [Windows RED #44959410686](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44959410686): expected one failure when matching verified cache nevertheless fetched DD items, **1,946 other Python PASS**. Minimal `_load_items` early call to existing `_verified_cached_items`, before any DD/CDragon item-body fetch; `cc9ac27fbcfaa0232422d79eb4c20bf06e0ca732`, [code GREEN #44959582650](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44959582650) **1,947 Python / 73 JS / 3 syntax PASS**, 51 warnings. Policy, version, overrides, two-source proof, fail-closed unknown shop, explicit forced refresh and all other loader paths preserved.
- Explicit limitation: with no matching valid cache (new install, patch bump, invalid proof) the current synchronous network path and 15s managed readiness limit may still fail; test-user native proof not yet collected. No API background hydration or arbitrary timeout raise was implemented. No OCR/V1, WGC, HUD, scoring, League changes, merge or main edit. Final docs/skill SHA Windows CI to verify.


## 2026-11-21 — N1 frontend bootstrap recovered in stacked draft #71

- The user re-launched the corrected PyQt6 desktop from draft #70 with a warm API: Settings appeared promptly and Alt+H revealed the overlay. Sparse pre-game `Live game data temporarily unavailable` was not itself classified as a defect. Qt JS console reported `ReferenceError: loadBuildPreference is not defined` at `frontend/app.js:70`. Code inspection confirmed `init()` still awaited an obsolete function removed when build-style selection moved to Settings, thereby aborting before binding Qt native window controls.
- User authorized a minimal N1 fix, with no OCR, HUD, build scoring, WGC, input or policy changes. Branched `fix/n1-js-bootstrap` from PR #70 final `0ab434eefe9f2e74b24b7fc235e3fc8825dd36b2`; opened [draft PR #71](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/71) stacked on #70 (#70→#69→#68, no merges/main edit).
- Regression expands Node DOM/WS harness to execute **actual browser startup** as opposed to only isolated exported methods, verifying WebSocket, keyboard, message and native Qt hide/quit bindings. The first tests-only CI attempt [#44955076665](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44955076665) failed due to a malformed regex in the *test*, fixed. The next [#44955293039](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44955293039) failed in an unrelated pre-existing Python async timing test before JS ran, so it was not accepted as RED evidence. The following CRLF-safe test-only commit `2c631fa5d8c1eb0d21de84af17c8d7c70854454f` [Windows RED #44955660838](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44955660838) failed exactly one intended `loadBuildPreference` JS browser-init case; 72 older JS and 1,945 Python passed.
- Production changed one line only: remove `await loadBuildPreference();` in `frontend/app.js` (backend pre-game Settings already owns preference). Code SHA `f7801669580b6557f5104c2fcdd0335e3f316b11` [Windows GREEN #44955851710](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44955851710) SUCCESS: 1,945 Python (51 warnings), **73 JS**, 3 syntax. Final documentation/skill-head Windows run must still pass. Native fix retest NOT TESTED, existing cold API 15s timeout cause unresolved, no League Mayhem validation, OCR V1 research only and not implemented.


## 2026-11-21 — N1 native preflight: Qt console crash reproduced and code fixed (draft #70)

- User Windows evidence (no screenshots committed): Tesseract `eng` and WGC Python package present; API separately launched and later served `/health` 200 (`data_loaded=true`, 172 champions, 328 augments, 863 items), `/settings` 200 and `/api/ocr/status` 200. First managed desktop cold start failed with 15s API readiness timeout. Warm API permitted Qt Settings to open but it closed spontaneously with traceback `backend/overlay/window.py:102` in `javaScriptConsoleMessage`: `TypeError` comparing PyQt6 `JavaScriptConsoleMessageLevel` enums using `>=`.
- User explicitly approved scoped N1 PyQt6 correction and timeout investigation. Created branch `fix/n1-qt-console-crash` directly from N1 documentation draft #69 SHA `885acd22c071c84ce92791f1977b7ea45d3db707`, opened stacked [draft #70](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/70); `main` and parent PRs unchanged.
- Added headless test that extracts and executes the **actual** Qt callback using a non-orderable Enum stub. Tests-only `d3417ebc6c8e693c57e014810317e80218df82cf` [Windows #44953828531](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44953828531) was deliberately RED with exact `TypeError` and one FAIL/1,944 previous Python PASS. Minimal production change uses `level.value >= ...ErrorMessageLevel.value` instead of enum ordering. Code SHA `34e60d789a7e0985dad5f845a0a1b4ce6f8cc324` [Windows #44953995394](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44953995394) SUCCESS: **1,945 Python / 72 JavaScript / 3 JS syntax**, 51 non-blocking Python warnings.
- Cold-start timeout investigation: `ManagedApi.start(timeout=15.0)` starts ASGI lifespan, which synchronously calls `StaticData.load()`; loaders can fetch network data. No measured elapsed timestamp from the user's manual API start proves this exact cause; no timeout/migration/fallback change. No native post-fix Windows or League run yet; N1 acceptance OPEN, Riot distribution BLOCKED. Only one source line and a regression test changed; all remaining changes are documentation. Final documentation SHA needs independent CI.


## 2026-11-21 — N1 v3 evidence-first native validation preparation (no source-code change)

- Confirmed directly through GitHub: D2 [draft #68](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/68), directly based on D1 [draft #67](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/67), exact D2 HEAD `14ed84be8045403bfea9ccb3cad89cf14bf4d494`, no merges, `main` untouched. Exact-head [Windows #44841552493](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44841552493) completed SUCCESS; fetched job logs confirm **1,944 Python passed (51 warnings), 72 JavaScript passed (0 failures) and three JS syntax-check steps success**.
- Read `AGENTS.md`, continuation skill, state/TODO/log/phases, archived v3 index/audit/global rules, and the N1 acceptance section of M-D. Prepared [N1 ledger and one custom borderless Mayhem playbook](N1_NATIVE_ACCEPTANCE.md) on child branch `test/n1-native-acceptance-v3`, no code changes. All native N1 cases remain NOT TESTED; native access to League/Vanguard/WGC/HUD requires the user's Windows PC. Prior 2026-11-20 gameplay failures are a historical baseline, not re-tested failures on D2.
- Rechecked official Riot League and general developer policies: augmentation win-rate displays and apps that dictate decisions are disallowed; public product registration/audit is required; dynamic per-game recommendation approval is unresolved. GitHub repository metadata reports **public** visibility; no sensitive user evidence is stored in GitHub and visibility was not changed. C1 shadow-only, 90/8, epoch/stale safety, WGC fallback, no League input and confirmed-only builds preserved.
- N1 status: **preparation done, native acceptance OPEN**. Minimal N1 fixes only if reproduced with evidence and separately authorized; no S1/C3, installer, gameplay features, Alt+S rebinding or merge. No new tests executed locally; pre-existing verified Windows runner evidence is explicitly CI-only.


## 2026-11-21 — D2 v3 unified AUGMENTS/compact BUILD/Settings OCR (draft PR #68, code GREEN)

- **Verified code-head GREEN:** [Windows #44841262409](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44841262409), `53e1e7cf9097bd81c46cf9117a1d3e1bc421721e`: 1,944 Python, 72 JavaScript, all three JavaScript syntax checks SUCCESS. Final docs-only HEAD CI remains a separate mandatory check. The latest D2 regressions cover manual Alt+S due recovery even without OCR, awaited-confirm unknown-slot identity without pick, and newest-due-over-older-awaiting priority.
- Explicit due-offer recovery now broadcasts an epoch-fenced `offer_recovered` event to the UI so Qt Alt+S supports inline manual identity with OCR unavailable. Unknown slots remain identifiable even in `awaiting_confirm`; manual identity never confirms a pick. Newest ledger entry wins over old awaiting rows. Read-only LCDA `is_dead` field is verified in the existing snapshot model/collector.
- Verified D1 [draft #67](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/67), HEAD `64980f7098efeaa9bb128d4df8aff877857d4d9d`, and [Windows #44836316922](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44836316922) SUCCESS. Created `fix/d2-unified-augment-overlay` from exact parent SHA; [draft #68](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/68) directly targets #67, no merge, main unchanged.
- RED-first `3115cae57b22f2368f78b439fe6c205120eed7ea` [Windows #44839445847](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44839445847): 57 pre-existing JavaScript tests passed, all six new D2 expectations failed; Python 1,944 and three syntax checks passed. Correctly proved absent D2 behavior before implementation.
- Removed duplicate in-game DETECT AUGMENTS and HUD champion/time/gold; C2 ledger drives single AUGMENTS panel. Due offers stay collapsed with a small Alt+S hint; verified/recovered/awaiting offers show left/centre/right identity, explicit Pick, candidate-only likely note, and inline voluntary Alt+O search for unknown slots. 409/422 conflicts show one message and refresh, with no retries or guessed picks. One next-item line remains; detailed build (including existing optional boot-swap metadata) appears only while dead or pinned by local Alt+B. Enemies collapsed unless manually opened while interactive. OCR enable/scan/phase/foreground/last proven capture backend and shortcut information are in desktop Settings.
- Necessary read-only integration outside principal UI allowlist: `backend/api/server.py` serializes existing `snapshot.is_dead` for death-only build presentation and exposes the last verified capture backend; `backend/collectors/screen_ocr.py` holds a read-only, reset-on-failure capture-backend diagnostic. Neither changes A3 capture proof, WGC fallback, OCR thresholds, temporal validation, C1 shadow cue, C2 confirmation or gameplay decisions. Qt Alt+S recovers an eligible due offer before current guarded OCR; Alt+B only posts a WebView presentation event.
- Reconciled old M2/M5/A5/F4 tests against verified C2 offers and Settings-only OCR; added tagged identify/confirm/conflict plus Settings scan/toggle tests. One pre-D2 Python UI-source assertion was migrated to the new per-slot fallback. **Exact final documentation-head Windows CI is a mandatory final verification; N1 native acceptance and Riot approval remain open. Never claim live OCR/UI success.** No C3/S1, installer, Settings Alt+S remapping, gameplay additions, League session or merges.


Append-only timeline. Entries are factual snapshots, not future promises. For the latest task plan, read [`PROJECT_STATE.md`](PROJECT_STATE.md).

## 2026-11-20 — D1 v3 HUD geometry (draft PR #67, offline code GREEN)

- C2 [draft #66](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/66) was independently verified at exact 4a42db787e727b964d8c0c0f8004508d91a620b8, [Windows #44831989333](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44831989333) SUCCESS. Created child fix/d1-hud-exclusion-geometry and draft #67 directly on C2, leaving main and upstream PRs untouched.
- Tests-only 58777f7901deb5168e8026bc9b65cd0d3722a3b3 [RED #44835365969](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44835365969) failed on expected missing backend.overlay.hud_zones module. A transient intermediate Git tree based on the pre-test tree omitted the new test; it was restored before the full GREEN gate. The earlier incomplete-tree CI is not used as D1 test acceptance.
- Added backend/overlay/hud_zones.py and hud_zones_v1.json (seven provisional versioned HUD rectangles), backend/overlay/league_config.py (read-only game.cfg and HWND-to-executable), safe placement in backend/overlay/layout.py, and Qt DPR/monitor integration exclusively within window.py _apply_overlay_layout. Full/compact/hidden bounds avoid HUD intersections; the pure hidden mode has zero height while Qt hides its web view and retains a one-pixel transparent shell. No OCR, WGC fallback, gameplay or other phase changes.
- Added tests/test_hud_zones_d1.py: 1,152 resolution/origin/DPR/HUD-scale/anchor-offset parameterizations plus goldens, config defaults, and safe compact/hidden behavior. Updated only positional assertions in existing D4b cases while retaining their inputs. The full code/test tree at 0fa409004634bea456d2e60d919428a316f9bd3e passed [Windows #44835852054](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44835852054): **1,944 Python, 57 JS and three JS syntax checks**, 51 non-blocking warnings.
- Remaining gates: exact final documentation-head Windows SUCCESS; N1 real HUD measurements, mixed DPI/negative monitor, Vanguard/OP.GG/focus and Riot distribution approval. D2, S1/C3, new gameplay, installer, Settings Alt+S rebinding and merges remain unauthorized; do not request a League session.

## 2026-11-20 — C2 v3 offer identity vs confirmed pick (draft PR #66; final CI gate pending)

- Base C1 draft [#65](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/65) exact `7d93cd1aeae388dfb84ab54470d8ecaf141edde0` and [Windows #44829680693](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44829680693) SUCCESS. Created `fix/c2-explicit-offer-confirmation` and [draft PR #66](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/66) directly on #65; no merge, main unchanged.
- RED-first `93515f8ec65bac83ea8a57d5e386668564f84243`, [Windows #44830372777](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44830372777) failed exactly on missing ledger import, as intended. First post-implementation [Windows #44830901590](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44830901590) found 9 historical assertions to reconcile (previous arbitrary WS picks, old OCR names incorrectly cleared, double watcher reset, simulated direct chosen lists and hint metadata); this was not a GREEN claim. Regression adjustments preserve A5 historical OCR data and replace unsupported manual assumptions with identified/explicitly confirmed offers.
- C2 adds pure `OfferLedger` (per-level due/visible/awaiting_confirm/confirmed, epoch-fenced identities and optional disabled click candidates), local `identify`, `confirm`, `confirm-slot`, `recover` routes, and Qt edge-triggered Alt+1/2/3 local POST. Manual identify and stat-delta guesses are not picks. B4 consumes only **confirmed real augments**; explicitly confirmed stat anvils remain separate. Confirming an older waiting offer must never change the latest, and stale epochs fail closed. The in-game frontend tags confirmations by offer_id and epoch and adds a voluntary left-to-right manual identification control (not a confirmation). Duplicate confirmations cannot rewrite picked IDs, and only privacy-safe slot metadata is logged for OCR overrides. Tests cover pure ledger, disabled mouse hints, API and WS guards plus legacy regression compatibility.
- **Pending:** complete the suite with `python -m pytest -q`, `node --test tests/js/*.cjs` and all three JS syntax checks on the exact final docs HEAD; final commit SHA and Windows run must be independently verified. C3 reconcile/S1, D1/D2, new gameplay/installer, hotkey Settings persistence, Riot public distribution and native N1 remain blocked; no League request or merge.


## 2026-11-20 — C1 v3 shadow-only offer background cue (draft PR #65, offline code GREEN)

- Confirmed A6 [draft #64](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/64) exact `6e5fcb15dccd961be2ca4f846a84de0f9a504ef5` and [Windows #44821136982](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44821136982) SUCCESS. Branched `fix/c1-shadow-card-background-cue` from exactly that SHA and created [draft PR #65](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/65) directly on #64. No merge or main change.
- **RED first:** `235cb73c86883e0f01333bad173d2cb03480dce0`, [Windows #44828904193](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44828904193): seven expected C1 failures, 750 pre-existing passes, plus one unrelated intermittent 100 ms F1 async timeout. **Code GREEN:** `c84f59c5b4f642b92a5579820bfb139338392fcc`, [Windows #44829027418](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44829027418) SUCCESS: **758 Python / 57 JavaScript / all three syntax checks** (250 nonblocking Python warnings, including image-access deprecation). Later source/test fixture and handoff changes require their own exact-final-HEAD Windows CI verification.
- `backend/collectors/offer_visibility.py` adds pure `card_teal_fraction` and strict three-slot `card_background_cue`; calibration `card_bg_v2`, RGB (3,16,18), ±12, present ≥0.50 each, absent ≤0.05 each, otherwise mixed; `CARD_BG_SHADOW_MODE=True`. `backend/collectors/screen_ocr.py` only computes cues from A3-proven League-window title crops (second independently proven capture if A4 took it), resets the transition cache on source loss, and emits events on changes; `backend/diagnostic_events.py` whitelists only the enumerated `offer_cue` fields. Existing C4b `VerifiedAbsenceGate` is neither wired to this observer nor given an approved calibration.
- `tests/test_card_background_c1.py` covers the 21 approved card title crops including two dialogue covers; five original reviewed no-offer title PNGs now stored under `tests/fixtures/ocr_titles/no_offer/`, hash-checked against the v3 manifest; present/absent/mixed sets, precise RGB channel bounds, privacy-safe schema, fail-closed A3 proof, and five consecutive absent ticks with no offer/action changes. No synthetic negatives were substituted for real evidence.
- Only C1 implementation files, C1 tests/fixtures and required project handoff documents changed. No OCR thresholds, capture backend/degradation/fallback, existing safety logic, API/gameplay state, League keyboard or mouse input, Settings Alt+S, C2/D1/D2, installer or features. Native N1 validation for Silver, animations/rerolls, death, Tab, shop/four-card offers, focus, Vanguard/OP.GG and policy approval remains OPEN; no new League launch requested. **Do not authorize C2 until Windows Actions SUCCESS at the exact final documentation/test SHA.**

## 2026-11-20 — A6 non-activating Qt overlay (draft PR #64, offline code GREEN)

- Confirmed A5 [draft #63](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/63) exact `6751617078573a07eb606a7aa5d76ba856516db2` with [Windows Actions #44816676279](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44816676279) SUCCESS; created `fix/a6-nonactivating-qt-overlay` and [draft #64](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/64) directly on A5. No merge, main unchanged.
- Tests FIRST: `cda2a70ac08f9f8de50db52e07b5a5ee26fc88ce` [RED Windows #44820451313](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44820451313): four expected missing-A6 failures / 746 passes. Code `1968634328d189b6dc52dd2d07ed0e54634d721e` [GREEN Windows #44820657661](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44820657661): **750 Python / 57 JS / three syntax checks**, 51 nonblocking warnings.
- `backend/overlay/window.py` uses Qt WindowDoesNotAcceptFocus + WA_ShowWithoutActivating and Win32 WS_EX_NOACTIVATE in click-through mode, reverses these on interactive Alt+O and restores them with a deferred timer on exit. Alt+H uses show without focus activation. SetWindowDisplayAffinity(0x11) is verified through GetWindowDisplayAffinity after native creation and Qt flag changes; it is best-effort only, and A3 continues to include our window as an occluder. Typed unsupported-only `overlay_capture_exclusion` event required a narrow `backend/diagnostic_events.py` schema entry outside A6's two listed files; other collectors, OCR and gameplay code were untouched.
- This documentation checkpoint adds a static regression that prevents display affinity from becoming a bypass for A3 z-order checks. Its exact final SHA needs independent Windows Actions confirmation before C1. Native Windows/Vanguard Qt focus and affinity, real hotkey behavior/collisions, Mayhem OCR, and Riot approval remain OPEN to N1. Alt+S is not rebindable in Settings; no Settings changes or out-of-phase implementation. Current GitHub repository visibility reports public, no changes requested/made.

## 2026-11-20 — A5 honest OCR phases, stale recovery, and Alt+S (draft PR #63, offline)

- Verified A4 [draft #62](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/62) HEAD `e06cfb37b4966d3f8dad6494ac46852028d74f83`, [Windows #44809261412](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44809261412) SUCCESS; created `fix/a5-honest-ocr-status-recovery` and [directly stacked draft PR #63](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/63), without merge or main edits.
- Tests FIRST: `6e54cede1b149c03b047f93ef7eaf97112b192cd`, `10829cbe6628f4bcbc088c27801878c75e7747c6` [RED Windows #44814636339](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44814636339): 7 expected A5 failures/733 prior Python passes. Production: nine exact OCR phases in WS/REST/update; foreground only diagnostic, no focus gate; state stale_since_epoch; reverified only after two fresh proven full three-slot observations on a resumed tracker, or independently proven offer closure. Cannot clear stale on no_offer/unchanged/blank/single observation. Verified/manual scan remains generation-fenced and shares the A3/A4 temporal gate even when stat/confirmation is pending. Global Alt+S uses edge detection and a daemon local POST thread, without League input or Qt focus changes. Manual capture failures publish their actual phase. Historical unproven/focus assumptions were narrowly corrected with offline regressions. Additional explicit source metadata in `backend/collectors/screen_ocr.py` is needed to safely report the capture foreground and stage without changing capture logic.
- **Pending gate:** run `python -m pytest -q`, `node --test tests/js/*.cjs`, all three JS syntax checks and independently verify final documentation HEAD Windows Actions SUCCESS. Native N1/WGC/Vanguard/Alt+S collision, Riot review, and Settings hotkey rebinding (file list intentionally excludes Settings persistence/UI) remain OPEN. No A6, C/D, gameplay, installer, merge or main change. Next ONLY A6 after exact HEAD CI SUCCESS and review of stated limitations.

## 2026-11-20 — A4 independently proven two-read OCR burst (draft PR #62, offline code GREEN)

- Verified A3 [draft #61](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/61), final `5d4f38ded7661538ed37a9fdbf71a68b9c6a11d0` [Windows #44805137998](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44805137998) SUCCESS; branched `fix/a4-two-verified-reads-per-tick` and created directly stacked draft [#62](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/62). No merges; `main` untouched.
- Tests first at `f704e84e8203a78535c0692b394b457ad3ce1450` [RED #44807626736](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44807626736), nine expected A4 failures and 721 baseline Python passes. Added an injectable 0.5-second synchronous worker-thread delay, one extra source-proven League-window capture only for pending temporal slots, and fresh second slot crops/OCR. Source proof must be from the same HWND/client rectangle, with a timestamp strictly newer than the first capture. A3 invalid/occluded/window changed/unproven outcomes discard pending reads and preserve the prior conservative actions, including WGC degradation and explicit-only screen-copy fallback. Physical left/centre/right per-slot temporal verification and C2 OCR thresholds remain unchanged; no focus gating.
- The first code runs failed older synthetic tests with fixed capture timestamp 10.0 and different-tick expectations; four historical test modules were narrowly updated to model independent frames in the same tick. [Code GREEN Windows #44808731574](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44808731574) at `86f46980befdcb7e0422e82a68a693348a36a1eb`: **730 Python, 54 JavaScript, all three JS syntax checks** (51 non-blocking warnings). Final documentation checkpoint additionally tests second-window change and approved first-frame dialogue occlusion; this must have its own Windows Actions SUCCESS on the exact final SHA.
- **Next ONLY A5 after exact final-doc-head CI green.** N1 on-device Windows/Vanguard/WGC/OP.GG overlay, title recognition, Riot registration/distribution are unverified/open. No League launch requested, no new UI, gameplay, installer, A5/A6/C/D, merge or changes to `main`.

## 2026-11-20 — A3 verified League-window capture (draft PR #61; offline code GREEN)

- Verified B5 [draft #60](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/60) remains unmerged on exact `d7acd2289d72ac31f177a633acda8bc79772af48`, [Windows #44797141608](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44797141608) SUCCESS. Branched `fix/a3-validated-window-capture` from that SHA, opened draft [PR #61](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/61) directly against B5. No `main` writes or merges.
- Tests FIRST `195ff71f74a91723e8372a5bfebbd9662b5d3c24`: [RED Windows #44803280635](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44803280635) failed at test import because the A3 window-capture module did not exist. Added WGC capture, Win32 DWM/z-order identity, proof-gated OCR/diagnostics, no desktop fallback without z-order proof, persistent adapter degradation, fake tests and conservative screenshot provenance. [Code Windows #44804657919](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44804657919) **SUCCESS** at `29ff3ba05d73f42a33f5d5f13e169839386e8b7a`: **721 Python passed, 54 JS passed, 3 JS syntax checks passed; 51 warnings**. Earlier intermediate code run [#44804349588](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44804349588) failed only on pre-existing unrelated 100 ms F1 async timeout after 719 Python passes; no F1 implementation was modified.
- A3 offline capture proof requires no League session. WGC captures the verified League HWND (BGRA callback copy, monotonic freshness, DWM client crop and non-uniform ROI). The MSS client-rect fallback runs only when WGC startup is unavailable or when degraded WGC has a user opt-in; both pre- and post-z-order checks include transparent/layered and own overlays. Invalid frames never trigger automatic fallback; after one session restart the invalid streak degrades to safe capture_unavailable. Foreground is diagnostic only. Diagnostic events remain enum-only, and screenshots require a typed source proof. No thresholds, new UI, A4–A6/C/D, gameplay, installer or main changes. Deviations: `backend/config.py` must accept/persist the default-off explicit `allow_screen_copy_fallback` option; the changed proof API required small updates to historical B2/C1/C2/C3/P0/privacy test fixtures outside the blueprint's two-test list. These changes do not alter gameplay, scoring, OCR thresholds, GUI or installer.
- **Not proven by offline fakes:** actual native WGC behind Vanguard, injected OP.GG content inside League swapchain, focus/DPI/z-order modes and end-to-end Mayhem OCR; only N1 can validate these later. Riot registration/distribution review also remains OPEN. **A4 NEXT ONLY** after this documentation HEAD's Windows Actions succeeds, in a new directly stacked draft branch; no A4 work during A3.

## 2026-11-20 — B5 source-derived enemy reaction (draft PR #60, offline only)

- Verified B4 [draft #59](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/59) exact `edcde371d30ae2d39434e1706ef624764935cda5`, [final B4 Windows #44792530893](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44792530893) SUCCESS, no merge. Created `fix/b5-verified-enemy-reaction` from that SHA and direct child [draft PR #60](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/60). `main` unchanged.
- Tests-first `f5eea97a9323f58b3f28b10674ed75fd7653decb` failed as expected on [RED #44795483481](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44795483481), missing B5 scoring constant. Production `84b9ed794512f3ff9e42df70ddae967f3bfe47e6` added HTML-stripped verified item properties, visible-enemy counters and bounded additive reaction. First [code Windows #44796267393](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44796267393) attempt: 700 Python passes and one unrelated F1 async heartbeat 100 ms timeout; identical-SHA rerun **SUCCESS: 701 Python / 54 JavaScript / 3 JS syntax checks**, 51 non-blocking warnings. Final documentation-head CI must still be independently verified.
- All 181 versioned fixture items are exercised, including seven anti-heal IDs. The archived details fixture omits raw DD descriptions, so text inputs were reconstructed from the expected mapping; independent real-text HTML/boundary cases and a synthetic two-source loader-to-verified-cache regression cover the extraction path. Do not claim independent real raw-description coverage. **Necessary deviation:** B5 blueprint requests item cache schema 4, already used by B3, so B5 increments to **5**, rejects old/missing property cache records and preserves patch provenance.
- The per-tick pipeline reuses `EnemyThreatProfile` without new persisted match state; B5 +0.15 per matching observed signal, max +0.30 only for final items with analyzed enemies. Existing B4 one selected-style `full_build`, empty `alternatives`, B3 next-unowned purchase, legal shop/recipe/boots/unique-passive constraints and unknown-source failure are unchanged. Minimal integration beyond named files: loader/cache, existing B1 schema assertions and team-context property fixtures.
- **Next only A3**, after the B5 exact final SHA Windows SUCCESS; new stacked draft PR, RED→GREEN, M-A A3 window-only capture adapter/fakes. No UI, capture, Qt, installer, gameplay or other phases in B5. N1 Mayhem shop/OCR/HUD acceptance and Riot registration/distribution approvals remain OPEN.

## 2026-11-20 — B4 one selected-style adaptive build (draft PR #59; offline code GREEN)

- Confirmed B3 [draft #58](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/58) head `7f586e5dc92b37f2f1d20bfc9d456953f1df2873`, unmerged and based on B2; [final B3 Windows #44788182891](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44788182891) SUCCESS. Created `fix/b4-single-adaptive-build` from that SHA and directly stacked [draft #59](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/59) on #58; `main` untouched.
- Tests FIRST at `82055e0a3069d81ca6961f58a13e903f54e60718`: isolated selected-style ranking, empty alternatives compatibility, reversible synthetic AP-driven full-build change, stable item-ID tie-break and DOM removal of legacy alternative paths with boot replacement preserved. [RED Windows #44791296881](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44791296881): **four expected failures / 675 Python passes**; JavaScript step was not reached after failing pytest.
- Code at `272dc11246f909b03348e797c1077918b6e37f9a`: replace four separate rankings with one selected-style rank and fill; return `alternatives={}`; remove only the `Other paths` block of `frontend/app.js`. Adjust only blueprint-listed assertions to compare separately requested styles or the single `full_build`. [Code GREEN Windows #44791866496](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44791866496): **679 Python passed / 54 JavaScript passed / 3 JS syntax checks**, 51 non-blocking warnings.
- One additional scoped regression in the documentation checkpoint exercises the actual `Pipeline` with an offered-but-unchosen augment, a chosen augment and its removal, and checks that the serialized HTTP/WS payload retains `alternatives == {}`. Source remains `GameSnapshot.chosen_augments` until C2; no new confirmation ledger. Existing B3 inventory, feasibility, cost, boot-swap, Settings preference and stable `(-score, item.id)` sort are unchanged. No deviation outside B4's listed files plus mandatory project continuity documents.
- The exact documentation-and-additional-regression HEAD Windows CI requires separate verification. This is OFFLINE evidence, not proof of Mayhem live shop eligibility, OCR, HUD placement or Riot endorsement/distribution. **B5 only is next**, after the exact final B4 SHA passes CI. No League request or merge.

## 2026-11-20 — B3 feasible next purchase, exclusive passives and verified boot swaps (draft PR #58, offline GREEN code)

- Verified B2 draft [#57](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/57) exact `f1993029b1d7863a5a5bd4da155be8db39c0321c` with successful [Windows #44782308814](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44782308814); branched `fix/b3-feasible-next-purchase` from that SHA and created directly stacked [draft #58](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/58). No parent PR merged; `main` untouched.
- Added B3 tests FIRST at `e8c803dd14bb2d37e32015604fe857acfc57cda9`; [RED Windows #44785358058](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44785358058) failed as expected on missing `backend.static_data.item_groups`. Subsequent `backend/static_data/item_groups.py` derives exclusive families from named DD HTML passives after removing colons, excludes NON_EXCLUSIVE_EFFECTS and aliases Awe→Manaflow. Verified fixture gives exactly Spellblade, Lifeline, Cleave, Manaflow, Immolate and Annul. `_fill_slots` keeps owned final order, disallows repeat IDs/names, incompatible passives or extra tier-2 boots and reserves a basic-boot upgrade.
- `suggest_build` now uses the first unowned build item regardless of available gold; B2 recursive `remaining_cost` consumes owned recipe components once and feeds `next_item_gold_needed`, `gold_to_next` and `slot_blocked`. The pipeline supplies the physical inventory and verified catalog/group metadata; the API serializes the new fields. Unknown inventory/recipe or missing verified catalog prevents unsupported precision. `_boot_replacement` requires six known slots, verifiable structured DD movement speed, final recommendable candidate, compatible owned groups and net contextual improvement, considering only supplied chosen/confirmed augments plus the current enemy/ally profiles. No automatic purchases or selections.
- Narrow necessary deviations to B3's implementation file list: `backend/static_data/loader.py` persists passive metadata in schema-4 cache and reads numeric DD movement stats; `backend/models.py` adds state fields; `backend/workflow/pipeline.py` forwards proven data; `backend/api/server.py` serializes the contractual payload; `tests/test_boot_replacement.py` sets explicit synthetic item classes/verification; `tests/test_item_pool_b1.py` adjusts hard-coded cache version assertions. No B4/B5, frontend, capture, Qt, installer or gameplay work.
- An intermediate Windows run [#44786250633](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44786250633) found three fixture/test-version mistakes (B1 synthetic descriptions empty, second Cleave item with a higher score, hard-coded schema 3 path); corrected test fixtures and assertions without relaxing production requirements. [code GREEN Windows #44786778642](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44786778642) at `b81587506d59ccbee6fa3b29074ffdbc6423ab84` succeeded with **673 Python passed / 53 JavaScript passed / 3 syntax checks**, 51 non-blocking warnings. A final small additional regression and continuity documentation commit requires its own exact-final-SHA Windows CI. N1 native Mayhem test and Riot distribution policy remain OPEN; next permitted phase is **B4 only** after final-head success.

## 2026-11-20 — B2 canonical inventory and recursive recipes (draft PR #57, offline implementation)

- Confirmed B1 [draft PR #56](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/56) exact HEAD `92543bb32c3830cb97af75fad209921b639f9b94` and final [Windows Actions #44771247072](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44771247072) SUCCESS (637 Python, 53 JS, 3 syntax checks). Opened `fix/b2-canonical-inventory-recipes` and direct child [draft PR #57](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/57). No merge; `main` untouched.
- Tests-only `03b1d740a01991d001cb643df15cdc8d2aca610c` introduced `tests/test_inventory_b2.py`, demonstrating [expected RED #44781088897](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44781088897): `ModuleNotFoundError: backend.engine.inventory`. Tests use 16.23.1 checked fixture prices, not hard-coded Hydra gold constants. Separate owned Tiamat/Long Sword and duplicate component branches, alias resolution, cache round-trip, B1 safe unknown state, pipeline and full-build tests.
- Code `2250f28669a34653878e5f99eeaf6007e2a0765f`: `ItemData` stores direct DD `from_ids`/`into_ids` and `final` class; the verified schema-3 cache preserves recipes and patch-matched CD `specialRecipe` aliases. `canonical_item_id` checks verified pool IDs, recipe relations, then exact names (four-digit preference). `backend/engine/inventory.py` separates six physical slots from completed final build items; recursive `remaining_cost` uses a copy of a Counter and consumes each matching subtree once. Pipeline canonicalizes enemy item IDs and forwards Inventory; `_fill_slots` counts only final/boots-tier2 IDs. Existing positional calls remain valid.
- First code [Windows #44781472776](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44781472776) had **656 Python passes, 1 failed new assertion**, because the test incorrectly expected an owned second Long Sword to remain unused despite being consumed in a different Ravenous Hydra recipe branch (Caulfield's Warhammer). Test-only correction `8a0e931c` aligns with fixture while production stays unchanged. Subsequent full and final-documentation SHA Windows CI must be independently verified; do not infer success from partial runs.
- **Scoped deviation:** B2 blueprint names `build_suggester.py` as `_fill_slots`-only yet explicitly requires `Pipeline.suggest_build(..., inventory=inventory)`. Added optional trailing `inventory` parameter and only minimal `owned_finals` selection/routing in `suggest_build`; deferred next-item cost, exclusivity, boots-tiers and smart swap to B3 as required. B1 patch gating, no-unverified-build, numeric telemetry and Riot safeguards unchanged. No frontend, capture, installer or native game validation.

## 2026-11-20 — B1 two-source patch-proven Mayhem item pool (draft PR #56, offline code GREEN)

- Confirmed PG [draft #55](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/55) at exact `54c6c45522a6521e3d6bb3bc69664b22efb454b8`, draft and unmerged; its final [Windows #44764167513](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44764167513) succeeded (603 Python, 53 JavaScript). Branched `fix/b1-patch-proven-item-pool` directly from that commit and opened child [draft PR #56](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/56); no merge or main changes.
- Tests first: `292a32aec5a418d5d2900ba311ad78a3f582943a` adds `tests/test_item_pool_b1.py` and five byte-identical audited fixture JSONs in `tests/fixtures/items/`; [RED Windows #44768580968](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44768580968) recorded expected missing `backend.static_data.item_policy` import (RED collection failure). Expected fixture validates all 480 Data Dragon rows and 181 pool / 111 final candidates.
- Production `56cffe5164e33c92aa844df3b4e3a3b5eb5ac2f6` adds pure `item_pool_v2` classifier, reviewed override file, DD + CDragon pinned metadata and content SHA, explicit shop eligibility, 3rd-gen source-aware cache, item-level contradictions downgraded to `unknown`, and safe zero-build fallback with names retained for observed items. `StaticData.recommendable_items()` exposes only verified final items and tier-2 boots. `BuildState` and API carry patch/provenance/reason without new UI. Read-only LCDA telemetry logs numeric outside-pool IDs once per match, no identities.
- [first code Windows #44769914611](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44769914611) ran **633 passed / 1 failed**: B1 blueprint's example calls item `3340` a `consumable_trinket`, but the independently supplied 480-class expected fixture and the blueprint's own map-first precedence mark it `not_on_aram_map`. Kept the ordered classification and changed only this contradictory test assertion; no source code change was made to force a wrong classification. Added end-to-end unknown-build serialization and telemetry privacy tests at `f5b434b868883f94c7d3fb0bf3724df4b07cccf4`, [code Windows #44770373187](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44770373187) **636 Python / 53 JavaScript GREEN**.
- Further `b855456e59a5b25fe8b00115711c7891515e5d5d` preserves legacy `items_{'version'}`.json recognition without ever treating rows as recommendable; [code Windows #44770556069](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44770556069) **637 Python passed (51 warnings), 53 JavaScript passed, 3 JavaScript syntax checks passed** at exact code HEAD. No skips used for the new B1 tests. A separate final documentation-head CI remains required.
- **Scoped departures and limitations:** minimal `backend/workflow/pipeline.py` B1 change not listed in the blueprint's file list is essential to empty entire `full_build` (including pre-owned items) for unknown sources; no B2 recipes/canonicalization were implemented. `item_outside_pool` uses observed numeric IDs, not guessed B2 canonical IDs. New `build_unavailable_reason` is serialized but no forbidden new interface was added. DD map 12 + two-source evidence is not proof of the live Mayhem shop. Existing N1 native failure, Riot review/registration/distribution, future phases and grouped game acceptance remain OPEN; no League launches requested.
- **Next B2 ONLY:** canonical item variants and inventory recipe accounting in a fresh child draft PR from B1's final documentation-head green SHA. Never merge or change `main`.

## 2026-11-20 — PG Riot policy guardrails (draft PR #55, offline code GREEN)

- Verified existing A2 draft #54 at exact `19e8e02ad643d5bc464f48e413f9beb93a0cd20f`, with final [Windows #44760163004](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44760163004) SUCCESS, 594 Python/53 JavaScript. Created `fix/pg-riot-policy-guardrails` from that SHA and [child draft #55](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/55) directly targeting A2. No merges or `main` writes.
- First `tests/test_policy_p1.py` only commit `55d20092e4803faed6400ae5b076f8520250a564`: [RED Windows #44762530373](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44762530373) 596 Python passed / 7 failed, including six policy regressions and one WS harness setup error. The harness entered ASGI lifespan and replaced the mock pipeline; fixed by using the existing no-lifespan TestClient pattern, without relaxing the output assertions.
- Production commit `c1b0e6c8f45e90400cc2deb589b2b7c90789f370`: recursive stripping of forbidden augment `win_rate`/`winrate`/`wins`/`wr` keys in outgoing pipeline serialization, LCU history import 403 unless `lcu_history_enabled` is explicitly true (default false), `PICK_CLICK_HINTS_ENABLED=False` with no VK_LBUTTON polling, changed manual UI wording from imperative `Choose this` to `Mark as chosen`, README and Settings About Riot non-endorsement notice, retained upstream MIT/third-party attribution and corrected policy claim. No input sent to League; no gameplay/capture/Qt/score/build behavior changed.
- The first code run [Windows #44762958043](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44762958043) gave 602 Python passes / 1 test-only WS harness failure. Test correction `dfcf58f95b6f9898760616db2bb3554278c17e45` yielded [code GREEN Windows #44763116832](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44763116832): **603 Python passed, 51 warnings, 53 JavaScript passed, three JavaScript syntax checks successful**. New PG policy matrix and this handoff document prohibited vs permitted examples vs unresolved use cases with official sources. Separate final docs-HEAD CI verification is required at the resulting branch SHA.
- This is an offline, test-supported safeguard, **not a Riot audit or authorization**. Live Windows Mayhem OCR/manual scan, item eligibility and HUD findings remain FAILED until grouped N1; release/Developer Portal registration, dynamic guidance, OCR and LCU review remain open. **Next B1 only** in another fresh stacked branch/PR after exact current documentation-head CI. No League launch or future features in PG.


## 2026-11-20 — A2 original real-title OCR regressions (draft PR #54, offline GREEN)

- Verified base: draft #53 `fix/a1-mayhem-catalog-dedup` exact parent `5c025107595fa83146e4478c6c1ee8ee30f2a90a`, final-parent Windows [#44753669927](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44753669927) SUCCESS (571 Python, 53 JS). Created child branch `fix/a2-real-title-ocr-regressions` and [draft #54](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/54) directly targeting #53; no merges or `main` changes.
- Before importing binary test fixtures, individually reviewed all 21 archived v3 title-only PNGs visually. Each contained only League card title text or one of two League system-dialogue negatives; no user names, HUD, chat, desktop or external-app content. Imported the *exact unchanged files* with ZIP integrity/dimensions checked and original `ground_truth.json` into `tests/fixtures/ocr_titles/1440p/` (13, 11 named, 2 None) and `snips/` (8 named, including two wrapped titles). Snips are never used as client geometry evidence.
- Added `tests/test_real_title_crops_a2.py`: parametrized 21 real `recognize_title_slot` calls (source slot or centre for snips) against the independent A1 expected 328-entry catalog, plus two Tesseract-free tests for once-only Mayhem names using all 600 source records and MANIFEST image/name/negative counts. Original expected results and C2 `MATCH_THRESHOLD=90` / `MIN_MARGIN=8` unchanged; no production changes.
- Added `tests/conftest.py::require_tesseract_or_skip`, requiring a running Tesseract executable and `eng` traineddata, with `pytest.fail` when `ARAM_REQUIRE_TESSERACT=1`, local skip otherwise. Windows workflow installs/prints `choco` Tesseract and language list before running all Python and JavaScript tests.
- Tests-first [RED Windows #44758665910](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44758665910) at `093f583a32438695691d042f57efb13b55521b26`: **22 expected failures / 572 passed** due exclusively to absent 21 PNGs and expected MANIFEST count mismatch. Tesseract and English steps succeeded. Added 21 PNGs as single commit `eb58f92a4986ac92d0d21a7b7e9a6974508d89c6`; [code GREEN Windows #44759179882](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44759179882): **594 Python pass (51 warnings), 53 JavaScript pass**, and three syntax checks success. Tesseract Windows version **5.5.3.20260724**, `eng` and `osd` available: differs from source plan's Tesseract 5.3.4, but all 21 case results match, so no OCR-specific divergence or threshold/fixture adjustment.
- This record describes offline evidence only: **native Mayhem custom-game failure is still OPEN** and no game was launched/requested. Item/build, Qt, capture, interface, policy and future features unmodified. Final documentation-HEAD Windows Actions is a separate outstanding gate until observed on exact SHA. After it passes, the next **independent** draft phase is **PG** in the v3 sequence, not A3 or new features.



## 2026-11-20 — A1 Mayhem title catalog dedup (draft PR #53, offline code GREEN)

- Base verified: [draft PR #52](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/52) `docs/blueprints-v3-corrections-feature-backlog-20261120` at exact `e1436d338f6daf4c4c1d7866d50c89b418cc94fc`; new `fix/a1-mayhem-catalog-dedup` branch, [draft #53](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/53) targets #52 branch. No merge; `main` not modified.
- Tests first: imported the exact JSON references into `tests/fixtures/`; wrote `tests/test_mayhem_catalog_a1.py`, including source selection, preferred IDs, negative titles, full 600-row ambiguity, distinct-name confidence, cache v4, shared manual/watcher catalog and real loader cache persistence; changed only the specified duplicate-name assertion in `tests/test_slot_ocr_c2.py`. Tests-only SHA `80b98a52598821aa83a468e013d0cd3e0dc34314` [RED Windows Actions 44752350728](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44752350728): **12 failed / 558 passed** (missing matcher/catalog/schema/helper contract).
- Production changes: `backend/static_data/loader.py` selects only Mayhem-range or Kiwi-marked rows, discards short/invalid normalized names, deduplicates with Mayhem ID then lowest ID, sorts by ID, and invalidates prior augment caches via schema 4. `backend/collectors/slot_title_ocr.py` compares distinct normalized titles, choosing the Mayhem ID for ties without changing **MATCH_THRESHOLD=90 / MIN_MARGIN=8**. `backend/api/server.py` supplies one `_ocr_title_catalog()` to both manual and watcher scans (real augment IDs win over stat anvils).
- **Narrow documented deviation from blueprint file list:** Older `tests/test_augment_provenance_m2_e2.py`, `tests/test_catalog_parsing_m2_e1.py` and `tests/test_ocr_catalog_cache_p0.py` created synthetic source rows with legacy `name` but no `nameTRA`; some lower numeric test IDs also lacked the required Mayhem Kiwi marker. Their five original assertions failed under the required Mayhem-only filter, not because of live catalog evidence. Added `nameTRA` and a synthetic Kiwi path where required, keeping all IDs, names and assertions unchanged; did **not** permit missing source metadata in production. First corrected attempt [Windows Actions 44752640749](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44752640749) had those five fixture-only failures. No new runtime dependencies.
- Verified code gate: [Windows Actions 44752971421](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44752971421) **570 Python / 53 JS passed**, then final code commit `f9a33b007d72d1c797c1cbf1143146dffff3d124` [Windows Actions 44753095349](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44753095349) **571 Python / 53 JS passed** after adding explicit actual-loader persistence regression. Three JavaScript syntax steps also passed.
- No UI, capture, build, OCR thresholds, temporal slot dedup, offer lifecycle, Qt, gameplay interactions or feature roadmap changes. Actual native Windows Mayhem recognition remains **FAILED/OPEN** from the previous custom game; no gameplay test requested. After final docs-head Actions, **A2 only**: privacy-review source title-only crops, Windows Tesseract English required, 21 OCR regression crops and 5 negative cases per blueprint; no user game before N1.


## 2026-11-20 — Imported Claude v3 correction and future-feature blueprints (DOCUMENTATION ONLY)

- Reviewed the user's 2026-11-20 v3 corrections against all six prior critical contract gaps. V3 separates offered identity/candidate/confirmed pick, gates two-source versioned item availability, preserves a verified boots→MS swap, names a pinned WGC adapter and fail-closed capture proof, distinguishes OCR states, and adds Riot-policy PG. A1 can be implemented entirely offline. This review does NOT prove Riot authorization, game accuracy, hardware WGC success or Mayhem shop ground truth.
- User separately supplied feature blueprint `ARAM_features_GPT_2026-11-20.zip` and explicitly prioritised corrections before new features. Archived exact original correction and future-feature ZIPs, readable Markdown phase plans, JSON evidence and fixture manifest under [`docs/plans/ARAM_2026-11-20/`](plans/ARAM_2026-11-20/README.md); source PNGs are in the v3 ZIP and not installed as public test fixtures yet.
- Created a standalone **docs-only child draft** based on `fix/p0-ocr-prerequisite-recovery` (#48); updated canonical TODO, implementation order, project state and continuation skill. No backend/frontend production code modified; no merge. New feature phases V/K/X/H/L/I are explicitly deferred until corrected N1 acceptance and a separate user go-ahead.
- Next: on the exact documentation PR HEAD after final CI, create a new stacked draft branch for A1, write RED tests before code, and implement only Mayhem catalog dedup / strict distinct normalized titles / cache schema and shared OCR title catalog. User must not need to launch League for A1.

## 2026-11-20 — Real custom-game regression FAILED; approved product changes documented (docs only)

- User switched local checkout from `docs/m5-c1-evidence-gate` `a7a6c20` to tested [draft PR #48](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/48) `fix/p0-ocr-prerequisite-recovery` `a796e7f`, preserved untracked `funcionalidades.md`; native pregame API confirmed English OCR and Mayhem catalog available, then actual League custom test reached in-game build/augment sections but OCR failed to identify actual **Goliath / Back To Basics / Biggest Snowball Ever** L/C/R.
- Observed Qt manual `Scan Screen` disabled while `DETECT AUGMENTS` said `NOT FOCUSED`; source review established conflated stale/unavailable/focus UI status, not yet proven Win32 focus root cause. OP.GG displayed on screenshots was a separate comparison app. No League in-game screenshots/player data stored on public GitHub. Native acceptance FAILED, no additional games requested.
- Observed **Ultra Hydra** recommended despite user having no qualifying augment, and build input currently admits broadly Data Dragon-purchasable items without specific Mayhem quest/augment eligibility. User additionally requested one truly contextual adaptive build (chosen augments, existing purchases, enemy itemization and team); no displayed alternatives.
- User explicitly approved merging `AUGMENT PICK` and `DETECT AUGMENTS` into one contextual AUGMENTS panel; pregame OCR configuration only, compact fallback; UI must not cover native LoL score/timer/gold and must not show persistent build/enemy/debug panels in combat/augment selection.
- Recorded full test facts/acceptance in [`docs/PLAYTEST_FINDINGS_2026-11-20.md`](PLAYTEST_FINDINGS_2026-11-20.md), TODO P0/P1-PLAY-01…07, ledger PL-16…22; issues [#46](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/issues/46), [#49](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/issues/49), [#50](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/issues/50). This was **documentation only**; no gameplay fixes or native certification claimed. Branch PR #48 remains draft, no `main` merge.

## 2026-11-20 — First user-supplied Windows structured log, historical OCR triage

- Analyzed the exact uploaded `events.jsonl`: 653 valid events across four match sessions, ending 2026-11-20 00:27 UTC. For 592 `ocr_recognition` events: 347 not-focused, 242 detected, 2 no-augments, 1 unavailable. Of the 242 `detected`, 208 reported confidence under the current strict C2 threshold 90; recorded match counts for 3/2/1 cards were 153/37/52. Four level-3 OCR windows closed only with `reset` at match end. No confirmed augment selections or `ocr_scan_stage` events in the historical file.
- Provenance gate: corrected #47 OCR-stage code `14ebfbf8` was committed 00:37:59 UTC (later than the log's last event), and #48 after 01:13 UTC. Missing stage codes therefore reflect old logs, not necessarily a stale currently installed app; no Windows local git/executable SHA was supplied. Do not claim current native C2/C3 recognition or tune algorithm from this file.
- Preserved privacy by posting **only aggregates** to [Issue #46](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/issues/46#issuecomment-7030845241) without adding the raw log to GitHub. P0-LOG-01 evidence triage complete; P0-BUILD-01 version/launch-origin identification and a single grouped Windows acceptance remain open. No code change or `main` merge.


## 2026-11-18 — Project setup and original overlay

- Project goal: League of Legends ARAM Mayhem companion with in-game augment recommendations, Champion Select ranking, prior augment synergies, build adaptation and enemy team context; custom 0.0–10.0 scores, not win-rate display.
- Local Windows clone identified as `D:\Overlay ARAM\aram-oracle`. GitHub private repo created: `francisco-fuzeiro/aram-mayhem-overlay`. This chat connects through GitHub API and cannot directly write to Windows D drive.
- User installed Python dependencies and ran tests on their local machine; earlier iterations showed 108 and then 114 passing tests.
- The desktop overlay launches on Windows. Earlier screenshot showed a rudimentary interface (`Waiting for game...` when no match); the user wants functionality before appearance.

## 2026-11-18 — PR #1: base safety and stability

- Branch `fix/overlay-backend-stability`, based on `main`.
- Avoided a nested asyncio lock during WebSocket broadcasts; bound desktop server to loopback; ensured SQLite database is initialized through application startup.
- Added regression tests and created draft PR #1. Local user test passed; do not assume this is merged.

## 2026-11-18 — PR #2: Champion Select

- Branch `feat/champion-select-companion`, based on PR #1 branch.
- Added read-only League Client API champion-select snapshot, numeric champion ID mapping, own champion/bench options and initial role-fit heuristic panel.
- Created local diagnostic endpoint `/api/champ-select/status`; added tests. User ran 114 tests successfully and launched the app. Actual champion selection behavior still requires observed in-game validation.

## 2026-11-18 — PR #3: permitted reuse and own-match evidence

- Branch `feat/reuse-mayhem-core`, based on PR #2 branch.
- Adapted portions of MIT-declared Mayhem Overlay (lockfile discovery, multiline OCR matching); documented attribution in `THIRD_PARTY_NOTICES.md`.
- Implemented composite champion rating 0.0–10.0: kit synergy and team context with sample-confident optional personal performance, using local history records.
- Added optional local ARAM Mayhem match-history importer, user-triggered sync button, idempotent game recording, tests and a Windows CI workflow.
- Initial CI failed 1 assertion because composite score happened to equal a transformed win rate; changed the test to verify that context changes the output when empirical evidence is constant.
- **Verified latest PR #3 CI: 138 passed** on Windows GitHub Actions.

## 2026-11-18 — PR #4: augment score normalization

- Branch `feat/augment-composite-rating`, based on PR #3 branch.
- Added absolute augment scoring on 0.0–10.0, with chosen-augment and enemy context, confidence and optional empirical history; no automatic best-of-three 10.0 normalization.
- Kept `experimental_augment_evidence` disabled by default while Riot compliance is separately evaluated. Added tests and provisional reroll threshold.
- **Verified latest PR #4 CI: 145 passed, 1 warning** on Windows GitHub Actions.

## 2026-11-18 — PR #5: dynamic team threats and build choices

- Branch `feat/dynamic-team-threats`, based on PR #4 branch.
- Added `EnemyState` to the game snapshot and read-only extraction of visible enemy champions, item IDs, kills and deaths, plus known allied champions.
- Introduced an original `backend/engine/team_context.py`: ally role coverage and enemy threat indicators for tanks, CC, burst, sustain, defensive item stacking and high-kill enemies. Signals are heuristic, not actual observed damage shares.
- Integrated these profiles into both augment context and the build planner so a visible change in the opposing team can affect both.
- Expanded build planning to Balanced, Damage, Survival and Utility paths; respects owned items and limits duplicate boots. Paths are currently display-only, without user style selection.
- Added simple English presentation of enemy pressure and alternate builds; added Windows CI JavaScript syntax check.
- Added focused tests `tests/test_team_context.py` and `tests/test_dynamic_team_pipeline.py`.
- Opened [draft PR #5](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/5).
- **Verified CI** for commit `dc96f3647cbd85e471ef4dd1090a788f415c84cf` succeeded. A subsequent commit `8c8109838c9de03076078a90a480462427accbce` added an end-to-end pipeline test; its run 44312737054 was pending at the time this log entry was composed. Re-check latest CI.

## 2026-11-18 — Cross-chat continuity requested

- The user explicitly requested a durable work log and a copy/paste handoff prompt, because this long conversation will be replaced by another chat inside the same project.
- Created `docs/PROJECT_STATE.md` (current state, responsibilities, safety/licensing decisions, PR dependency graph, remaining work, future-chat checklist).
- Created this `docs/DEVELOPMENT_LOG.md` as an append-only record. **Update both after meaningful future changes**.
- User's `funcionalidades.md` is the feature specification, supplied as a ChatGPT project upload. Future sessions should use it alongside these two GitHub documents.

## 2026-11-18 — Verification and continuity completion

- **Verified** PR #5 functional test commit `8c8109838c9de03076078a90a480462427accbce`: Windows GitHub Actions run **44312737054 succeeded**, **153 passed, 1 warning**; `node --check frontend/app.js` also succeeded.
- Created durable `docs/PROJECT_STATE.md` (current snapshot) and this append-only `docs/DEVELOPMENT_LOG.md`.
- Added root `AGENTS.md` instructing coding agents to read handoff documents, honor license and game-policy constraints, and keep logs updated after future work.
- Subsequent documentation-only commits do not themselves prove end-to-end Windows in-game behavior; recheck GitHub Actions on the latest head.
## Rule for every future entry

Use a date/time in Europe/Lisbon, branch/PR, files changed, why, test command and result (or `not run`), outstanding risks, and next step. Do not silently claim tests passed or functionality is integrated into main until verified.

## 2026-11-18 13:27 Europe/Lisbon — Enemy/ally catalog coverage (PR #6)

- Branch `feat/team-threat-coverage`, based on `feat/dynamic-team-threats` (draft PR #5). Changes remain isolated from `main`.
- Changed `backend/engine/team_context.py` to count visible enemy items even when champion metadata is missing, surface unresolved item IDs, and avoid high confidence for incomplete catalog coverage.
- Changed `backend/workflow/pipeline.py` to include the current champion once in allied role analysis.
- Added regressions in `tests/test_team_context.py` and `tests/test_dynamic_team_pipeline.py`.
- Tests: `python -m pytest -q` and `node --check frontend/app.js` **not run** at the time of this entry; Windows GitHub Actions is required.
- Next: verify CI, then tackle item feasibility and purchase recommendations separately. Real LCDA samples and Riot policy review remain open.


## 2026-11-18 — PR #6 CI regression and fix

- Windows GitHub Actions run [44314745431](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44314745431) **failed**: 154 passed, 1 failed, 1 warning. The failure proved that observed armor metadata was discarded when no enemy champion was recognized.
- Fixed `backend/engine/team_context.py` zero-champion return to preserve recognized armor and magic-resist item counts in commit `9954041`.
- Full suite for this follow-up commit: **not run** at time of entry; awaiting new Windows Actions result.
- No actual Windows in-game LCDA evidence yet.


## 2026-11-18 — PR #6 final automated validation

- Windows GitHub Actions run [44315513781](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44315513781) completed successfully at head `1c7da85`.
- `python -m pytest -q`: **155 passed, 1 warning**.
- `node --check frontend/app.js`: **passed**.
- In-game LCDA capture, actual enemy items and Riot policy: **not run / not resolved**. Keep the PR draft.

## 2026-11-18 — Selectable build paths (PR #7)

- Branch `feat/selectable-build-paths` stacked on `feat/team-threat-coverage` (draft PR #6).
- Changed `backend/engine/build_suggester.py`, `backend/models.py`, `backend/workflow/pipeline.py`: four selected build styles are recomputed from chosen augments, visible teams and owned items; next affordable item is constrained to the selected path and an inventory of six items does not suggest a seventh.
- Changed `backend/api/server.py`: validated local WebSocket build-style selection, live snapshot propagation and serialization; no purchase automation.
- Changed `frontend/index.html` and `frontend/app.js`: lightweight style selector with local browser preference persistence and path alternatives. This is functional UI, not a cosmetic overhaul.
- Added style, inventory, next-item and protocol tests in `tests/test_build_suggester.py` and `tests/test_build_style_contract.py`.
- Includes the PR #6 zero-champion observed resistance fix in the stacked branch.
- Validation: `python -m pytest -q` and `node --check frontend/app.js` **not run** at time of entry; CI must verify. Local Windows in-game choice synchronization and item purchase availability remain untested.
- Decision: style selection changes recommendations only; it never buys/equips items. Player preferences can influence ordering but must not replace the contextual rules.


## 2026-11-18 — PR #7 automated validation

- Windows GitHub Actions run [44315895591](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44315895591) **succeeded** on feature merge commit `c4f8ba25`.
- `python -m pytest -q`: **163 passed, 1 warning**; `node --check frontend/app.js`: **passed**.
- The branch was reconciled with PR #6's fix without modifying `main`; the development log remains append-only.
- Outstanding: Mayhem shop eligibility, purchased-component paths, item exclusivity and real in-game player preference check on Windows.


## 2026-11-18 — PR #8 optional late-game boot replacement

- Branch `feat/late-game-boots-replacement`, stacked on PR #7. All PRs remain draft and `main` is untouched.
- Updated `backend/models.py` with optional item movement speed metadata and a separate boot replacement advice model.
- Updated `backend/static_data/loader.py` to extract unconditional movement speed from structured item stats and the DataDragon `<stats>` description; conditional passives are intentionally ignored. Movement-aware cache v2 requires refreshed item data; legacy cache fallback retains regular offline builds.
- Updated `backend/engine/build_suggester.py` to identify a positive-value, non-boot replacement when six slots are occupied and boots are recognized. Item value responds to selected style, champion, augments and the observed team context. It factors in an estimated lost-mobility penalty.
- Updated `backend/api/server.py` and `frontend/app.js` to show a dedicated **optional swap** with a caution about approximate movement and unverified Mayhem shop availability; not a seventh purchase or automated action.
- Added deterministic tests in `tests/test_boot_replacement.py` for a full inventory, style, catalog confidence, fallback safety, move-speed extraction, repeatability and API serialization.
- Validation at entry: `python -m pytest -q` **not run**; `node --check frontend/app.js` **not run**; Windows Actions pending PR creation.
- Pending: sample actual item records and Mayhem shop eligibility, special augments that modify boots, active movement effects, purchases/components and Windows in-game checks.


## 2026-11-18 — PR #8 Windows CI verification

- Verified [GitHub Actions run 44318127647](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44318127647) at head `280e7659`: **success**.
- `python -m pytest -q`: **171 passed, 1 warning**.
- `node --check frontend/app.js`: **passed**.
- No actual Windows in-game item swap test has been observed. Keep PR #8 in draft until Mayhem item availability and purchase behavior are checked.
- The original six-slot restriction is preserved: swap advice is separate from `next_item_id` and no item is sold/purchased by the app.

## 2026-11-18 — PR #9: Windows white overlay background and HWND investigation

- User provided an actual Windows desktop screenshot: `pytest` **163 passed, 2 warnings** at 13:55; process launched `python -m backend.overlay` with pywebview, rendered a persistent white region under the "Waiting for game..." panel, and logged `Could not find overlay HWND — click-through not set`.
- The `163` local tests identify an older PR #7 checkout versus PR #8's `171` CI tests. No match was running or verified, so "Waiting for game..." alone is not a game-state bug.
- WebView2/pywebview Windows transparency has independently reported rendering issues; changing CSS only is not a reliable native fix.
- Branch `fix/windows-overlay-transparency-fallback`, stacked on PR #8; `main` unchanged.
- Implemented explicit `python -m backend.overlay --renderer qt` alternate backend, preserving pywebview default/override; missing optional Qt dependencies report exact install command.
- Fixed pywebview native HWND discovery to prefer the actual window handle and retry before relying on the potentially changed window title.
- Added Qt Alt+O interaction toggle for mouse-transparent controls, targeted launcher/HWND regressions and README troubleshooting instructions.
- Verification: full Windows CI **not run yet** at this entry; user's **163 passed** are for earlier code, not proof of this fix. On-device Qt transparency **not yet tested**.
- Next: verify CI then request Windows screenshot of `--renderer qt`; if necessary inspect pywebview runtime version and GPU rendering issues.

## 2026-11-18 — PR #9 automated validation

- [Windows Actions run 44319789943](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44319789943) completed successfully at code/docs head `e93aad6b`.
- `python -m pytest -q`: **178 passed, 1 warning**. Includes 7 focused native handle and renderer tests.
- `node --check frontend/app.js`: **passed**.
- Transparency over Windows desktop/League and the Qt global Alt+O hotkey are **not yet verified in-game**. Only user-on-device visual feedback can confirm the compositor workaround.
- Recommended user command after fetching PR #9 branch: `python -m pip install -e ".[overlay]"` then `python -m backend.overlay --renderer qt` (stop the old overlay first). Do not merge draft PRs into `main` yet.

## 2026-11-18 — Windows desktop confirms Qt transparency fix

- User executed `python -m backend.overlay --renderer qt` on Windows, from `D:\Overlay ARAM\aram-oracle`.
- User screenshot confirms the previous large white rectangle is gone: unused Qt overlay area is transparent over the desktop; the "Waiting for game..." and header panels display legibly.
- Startup logs confirm `Using PyQt6 transparent overlay (explicit renderer)`, `Overlay window started` and `Click-through enabled (HWND=...)`.
- User's local test run: `pytest` **178 passed, 2 warnings**, confirming the current PR #9 test count. The warnings concern dependency deprecations, not test failures.
- The Qt DPI-awareness warning appeared in the terminal, but the desktop renderer started and displayed as expected.
- Verified scope: **Windows desktop transparency and startup click-through only**. Not yet confirmed: Qt overlay over League, actual key-toggle behavior, champion select / LCDA / OCR signals, builds and boot replacement in a match.
- The CLI default `--renderer auto` still prefers pywebview. Run `--renderer qt` explicitly for the confirmed working desktop renderer; do not claim default changed.
- Latest CI at the preceding documentation-only head `388fe862`: [Windows run 44320104470](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44320104470) **success**. Neither draft PR #9 nor prior PRs were merged to `main`.

## 2026-11-18 — PR #10: controllable Qt overlay window

- The user reported the frameless Qt overlay lacked buttons to open or close. Before changes, users could stop the process via terminal or toggle click-through with Alt+O; neither provided direct hide/show.
- New branch `feat/qt-overlay-window-controls`, stacked on PR #9. `main` unchanged.
- Added Qt-only header buttons: **− Hide** and **× Quit**. Commands are only accepted from the trusted local overlay origin and are not exposed as network endpoints. A fragment is cleared after Qt dispatch so the user can repeat the action.
- Added global **Alt+H** show/hide, persisted timer while window is hidden, and Qt system tray Show/Hide, Toggle interaction and Quit actions (double-click toggles).
- Preserved Alt+O for toggling click-through; must enable interaction to click controls. Browser-only UI hides native buttons.
- Added `tests/test_overlay_window_controls.py`, with valid/invalid local action URIs and UI contract tests. Updated README with how to hide, restore, and fully close.
- At writing: Windows Actions full suite and JS syntax check **not yet run**; actual Windows click-through and tray tests **pending**. No claim of real-game validation.

## 2026-11-18 — PR #10 Windows CI verification

- [Windows GitHub Actions run 44322346286](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44322346286) succeeded at PR #10 feature commit `5c0d82ed`.
- `python -m pytest -q`: **191 passed, 1 warning**; `node --check frontend/app.js`: **passed**.
- Added tests cover local control fragment origin, markup/JS hooks and Qt hotkey/tray lifecycle as code-level contracts. Actual Windows GUI clicks, Alt+H restore and tray actions are **not yet tested on user machine**.
- PR #10 remains draft, stacked on PR #9; `main` unchanged.

## 2026-11-18 — PR #11: first real ARAM Mayhem screenshot regressions

- The user shared a level-4 in-game Jinx screenshot showing three offered augments, `NO OCR`, an unscored AUGMENT PICK panel, an incorrectly owned Poro-Snax, a twice-recommended Phantom Dancer, and unscored visible enemy items. The champion/roster/gold read path is at least partially functional.
- The client Live Client Data API represents equipped items with a `slot`; slot 6 is for trinkets such as Poro-Snax (item ID 2052). `backend/collectors/lcda.py` now ignores those items in both own equipment planning and enemy equipment coverage; this does not assert unseen item data.
- `backend/engine/build_suggester.py` now excludes duplicate catalog names even when IDs differ (same item/mode variants) and does not suggest a same-named already-owned item as a late-game boot swap.
- `backend/api/server.py` now also starts scan windows on newly observed eligible levels, not exclusively on respawn. A separate pure decision helper prevents repeated same-level reopening. Per-game reset clears manually entered augments even with OCR missing.
- `frontend/app.js` no longer permanently hides manual augment entry in overlay mode. During eligible picks it opens the augment/manual panel and does not show "SCANNING" when OCR is unavailable; `frontend/index.html` has clear manual fallback text.
- Added regression suite `tests/test_live_mayhem_regressions.py` and install/troubleshooting instructions to README. Prior PR #10 tests were **191 passed** on Windows; this PR's modified tests have **not run yet**.
- Remaining: install/locate Tesseract on the actual user PC, confirm 3-card OCR results and positional cropping with another live image; validate Mayhem item metadata and real shop buyability, since current builds remain heuristic.

## 2026-11-18 — PR #11 Windows CI verification

- Verified [Windows Actions run 44325282457](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44325282457) **success**, at feature head `df2cf1ba`.
- `python -m pytest -q`: **200 passed, 1 warning**, zero failed; `node --check frontend/app.js`: **passed**.
- Includes nine new focused regression tests from the first actual Mayhem screenshot, plus the pre-existing 191. This is CI evidence, **not proof** of automatic three-card OCR, real shop item availability or live equip behavior.
- Required Windows follow-up: verify `Test-Path 'C:\Program Files\Tesseract-OCR\tesseract.exe'`, install via `winget install --id UB-Mannheim.TesseractOCR --exact` if needed, fetch PR #11 branch, restart `python -m backend.overlay --renderer qt`, inspect AUGMENT PICK and DETECT AUGMENTS in a match, confirm Poro-Snax does not occupy a build slot and Phantom Dancer is not repeated.
- Remaining Mayhem-specific considerations: actual augment name variants, OC R region calibration, eligible levels, item patch/mode availability and enemy catalog provenance.



## 2026-11-18 Europe/Lisbon — PR #12: pre-game Settings and local feedback (implementation)

- Branch `feat/pregame-settings-feedback` based on `fix/live-augment-detection-item-duplicates` (PR #11); earlier draft PRs and `main` remain untouched.
- Audited the seven partial commits already present: local preference persistence, API `/settings`, `GET/PUT /api/preferences`, Settings HTML/CSS/JS and display-only in-game build style.
- Added Qt **Open Settings** tray action via default browser, without altering Qt transparency, Alt+O, Alt+H or click-through flags.
- Removed dead frontend feedback button/handlers; retained a post-game explanation pointing to Settings. Manual augment search remains available during eligible picks.
- Fixed diagnostics so user text is actually stored in the local JSON report. Server now emits HTTP 429 for cooldown and 500 for an unsuccessful local save; cooldown is only consumed after a successful file write. Settings displays these errors and preserves unsent text.
- Added `tests/test_pregame_settings.py`, `tests/js/settings.test.cjs`, and Windows Actions checks for `frontend/settings.js` syntax and browserless Settings interactions. Updated README.
- Validation: `python -m pytest -q`, `node --check frontend/app.js`, `node --check frontend/settings.js`, `node --test tests/js/settings.test.cjs` **not run at entry**; new PR/CI to be checked. No Windows on-device Settings/feedback/OCR test yet.
- Pending: create draft PR #12 targeting PR #11 branch, verify Actions and fix failures; afterwards request only necessary real Windows tests.


## 2026-11-18 15:04 Europe/Lisbon — PR #12 Windows CI validation

- Opened [draft PR #12](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/12) with head `feat/pregame-settings-feedback`, targeting PR #11 branch `fix/live-augment-detection-item-duplicates`. No merge to `main`.
- First Windows Actions run [44330933993](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44330933993) **failed**: **214 passed, 1 failed, 1 warning**. The sole failure was in the newly created `test_runtime_pipeline_uses_updated_style_on_next_poll`: its mocked `GameSnapshot` omitted six mandatory constructor fields. Fixed the test fixture at commit `d8dd7c5`; application code was not implicated by this failure.
- Second Windows Actions run [44331056654](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44331056654) **succeeded** on feature commit `d8dd7c5`. Results: **215 Python tests passed, 1 warning**, `node --check frontend/app.js` **passed**, `node --check frontend/settings.js` **passed**, and `node --test tests/js/settings.test.cjs` **4 passed, 0 failed**.
- These are automated Windows-runner results, not evidence of actual Qt tray/browsers, saved preferences after a user's reboot, live in-match build changes, local Tesseract/OCR or Mayhem shop eligibility.
- Next: recheck Actions at this later documentation-only head, keep PR #12 draft, then ask the user only for necessary on-device checks.


## 2026-11-18 Europe/Lisbon — UX audit backlog recovered and persisted

- User requested importing conclusions from the separate **Auditoria UX — ARAM Oracle** project conversation into a permanent checklist and crossing off completed items. The recovered conversation summary describes a contextual/event-driven companion (augment offers > verified shop > optional scoreboard), quiet combat UI, compact choices and validation at 1080p/1440p.
- Created `docs/TODO.md` with stable UX task IDs, P0/P1/P2 priorities, explicit criteria, known UI-state proposals, existing completed **code-level** milestones, and a separate Windows/live-validation backlog. This is a synthesis of the conversation summary, not a verbatim transcript.
- Cross-checked historical completion claims against PRs #9–#12 and [Windows Actions run 44331470781](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44331470781) (**215 Python passed, 1 warning; 4 Node tests passed; both JS syntax checks passed**). None of this proves live UX outside the already confirmed Qt desktop transparency and visible LCDA screenshot fields.
- Updated `AGENTS.md` session startup and end-of-work instructions and `docs/PROJECT_STATE.md` to make this backlog mandatory for future development continuity.
- This commit changes **documentation only**; no Python or JavaScript tests were run locally for these edits. Check the latest Windows CI triggered by the updated PR #12 head. The branch and PR remain draft; `main` is untouched.

## 2026-11-18 Europe/Lisbon — Desktop app and intuitive installer roadmap

- User shared OP.GG Settings and overlay screenshots as a usability reference and proposed a proper Windows installer plus desktop application for ARAM Oracle.
- Added proposed tasks `UX-D01` through `UX-D10` to `docs/TODO.md`: native Qt Settings window, navigation, overlay preview/configuration, single engine/tray lifecycle, Windows packaging/uninstall, OCR onboarding, distribution safeguards, updates, real Windows acceptance matrix and original branding/licensing.
- Architecture direction: keep the existing Python/FastAPI engine and two purposeful Qt surfaces (standard desktop window + transparent click-through overlay). Preserve Riot/licensing guardrails; no OP.GG source/assets are reused.
- Documentation-only change; installer and desktop shell **not implemented**. Do not mark these tasks complete. Source code tests for this change **not run locally**; verify Actions at the updated branch head.
- PR #12 remains draft targeting PR #11; `main` unchanged.

## 2026-11-18 Europe/Lisbon — Approved desktop architecture, granular phases and continuity skill

- The user approved an intuitive Windows installer, a dedicated desktop Settings/control app and a separate contextual Qt game overlay inspired by the usability of OP.GG (not its source/assets).
- Added `docs/DESKTOP_ARCHITECTURE.md`: single existing FastAPI/scoring/OCR engine, normal focusable Qt Settings window and separate transparent click-through Qt overlay, configuration/data ownership and safeguards, pending installer/lifecycle gates.
- Added `docs/IMPLEMENTATION_PHASES.md`: baseline G0, first small implementation D1 desktop Settings shell, separate D2 lifecycle, D3 navigation, D4 preferences/preview, D5 OCR, D6–D8 contextual overlay, and D9–D11 packaging/release. Each phase has a narrow scope, acceptance gates and dependencies.
- Added `PH-G0.*` and `PH-D1.*` through `PH-D11.*` unchecked task items to `docs/TODO.md`, preserving existing UX-D tasks and completed milestones.
- Added repository-local skill `.agents/skills/continue-aram-oracle/SKILL.md` and `docs/CONTINUE_PROJECT.md` prompt to restart development from GitHub in another ChatGPT project conversation; documented that repository skill is not an automatically installed ChatGPT skill.
- Updated `AGENTS.md` and `docs/PROJECT_STATE.md` to require reading these plans in future sessions.
- This is a **documentation/plan-only** change: no application code implemented, no Windows device tests performed, and no local Python/JS suite run. The prior PR #12 head `b09f736b` passed Windows CI run `44333213842`; verify Actions at the **new documentation head** separately.
- Remain on draft PR #12 (`feat/pregame-settings-feedback` targeting PR #11), never merge to `main` without user approval. Next development action is **D1** in a new stacked draft feature branch.

## 2026-11-18 Europe/Lisbon — PR #13 D1 native desktop Settings shell

- Confirmed live PR #12 `feat/pregame-settings-feedback` is draft against PR #11 `fix/live-augment-detection-item-duplicates` at head `590e2348`. Its Windows run `44334884227` succeeded. Created `feat/desktop-settings-shell` from that branch, then opened [draft PR #13](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/13) **targeting PR #12 branch**. `main` remains untouched.
- Implemented `backend/desktop/__main__.py`, `backend/desktop/runtime.py`, and `backend/desktop/window.py`. The entrypoint `python -m backend.desktop` checks for PyQt6 WebEngine, then reuses an already compatible loopback FastAPI instance or starts the **existing** FastAPI launcher on 127.0.0.1:8765. Unexpected port occupants, server startup failures/timeouts and Settings page load failures produce actionable diagnostics. Qt hosts the already-existing `/settings` page in a normal, resizable `QMainWindow` / `QWebEngineView`.
- Left `frontend/settings.html`, `frontend/settings.js`, `frontend/settings.css`, all preference/bug-report APIs and the complete `backend/overlay` renderer code untouched. In particular the explicit `python -m backend.overlay --renderer qt`, Qt transparency, click-through, Alt+O/Alt+H and tray/browser behavior are unchanged. The native Settings shell and legacy overlay can connect to the same compatible API. Unified instance/tray ownership is **D2, not D1**.
- Added `tests/test_desktop_shell.py` (19 new headless Python tests) for API signature/URL, healthy server reuse, unrelated port listener, startup and missing Qt failure, and Qt-vs-overlay source contracts. Updated README with independent Windows dev launch and D1 boundaries.
- **Verified GitHub Actions:** [run 44336280007](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44336280007) at code+README head `d5aff632`: **234 Python tests passed, 1 warning**, `node --check frontend/app.js` passed, `node --check frontend/settings.js` passed, `node --test tests/js/settings.test.cjs`: **4 passed, 0 failed**. No local Windows Qt GUI smoke test was performed. A subsequent docs-only HEAD may trigger another Actions run.
- As requested, recorded future source-reuse research in `docs/REUSE_CANDIDATES.md`: `smiteless` and `ez-lol-spell-tracker` appear MIT-licensed, while `mayhem-advisor` is not generally licensed for copying; other candidate licenses need exact verification. **No third-party app source was imported in this phase.** Only code with a verified applicable license, attribution, tests and appropriate permitted data sources may be reused in future phases.
- Updated `docs/TODO.md`: G0 and D1 code/CI gate items marked complete; **PH-D1.5 and broad UX-D01/UX-D04 remain unchecked**. `docs/PROJECT_STATE.md` reflects current PR #13. User-device Windows Qt focus/resize, preference persistence/feedback and legacy in-game overlay tests remain outstanding. No installer, updater or Settings redesign attempted.

## 2026-11-18 Europe/Lisbon — D1 Windows observations, OCR dependency ready and chat handoff

- User checked out `feat/desktop-settings-shell` on `D:\\Overlay ARAM\\aram-oracle` and started `python -m backend.desktop`. Screenshot shows a normally framed Settings window with the existing Preferences and Feedback navigation and loaded `Balanced` style. Terminal shows API started, Settings window opened and Settings loaded. This does **not** prove modified preference persistence, feedback submission, or actual resizability/focus interaction.
- User separately confirmed the **Qt overlay transparency, Alt+O interaction toggling and Alt+H show/hide** on the Windows desktop; log confirms toggling. `KeyboardInterrupt` was observed after stopping the process; the earlier Qt DPI warning did not prevent the window opening.
- The Settings page initially showed `OCR unavailable`; user verified the default Tesseract executable path was absent. They invoked `winget install --id UB-Mannheim.TesseractOCR --exact` and subsequently reported the OCR readiness indicator is now **green**. This confirms the external OCR dependency can be found according to the Settings status, **not** that OCR recognizes actual Mayhem augment cards or rerolls. Next in-game OCR fixture/calibration checks remain separate and must not involve abandoning a matchmaking game.
- User approved **one phase per conversation, branch and draft PR**, with a repository skill + handoff prompt: D2 is the next chat on a fresh stacked draft branch, targeting PR #13. Future sessions must reread live GitHub state and license-reuse register; no repeated settled investigations.
- `PH-D1.5` remains open for native resize/focus, saved style across restart and local feedback testing; `PH-D2.*`, live OCR and reroll accuracy also remain open. No application code changed in this documentation update. Automated regression tests **not run locally** for this record; previously verified Windows Actions [44337928614](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44337928614) succeeded at `52a96563` (234 Python, 1 warning; 4 JS). Reconfirm any CI triggered by new doc commits.

## 2026-11-18 Europe/Lisbon — Explicit chat rotation and resume triggers

- Confirmed the repository-local continuity skill `.agents/skills/continue-aram-oracle/SKILL.md` existed and the D1 -> D2 handoff had already been recorded in `docs/CONTINUE_PROJECT.md`.
- Added two documented user phrase conventions: `ARAM Oracle: preparar passagem` closes/checkpoints the current unit with verified live GitHub PR/CI, TODO, state, log, and a next-chat prompt; `ARAM Oracle: continuar` starts the next manually opened ChatGPT project conversation by fetching the skill and current state from the connected private GitHub repository.
- Documented the same conventions in `AGENTS.md` and `docs/CONTINUE_PROJECT.md`, including that they are **not registered slash commands, background jobs or an automatic chat creator**.
- If context rotation occurs while a phase is unfinished, stay on its current branch/PR and preserve the unchecked acceptance gates. One new branch/PR is created only on beginning the **next phase**.
- This entry is documentation-only; no source code or tests were changed for the trigger convention. Verify CI separately on the latest PR #13 head.

## 2026-11-18 Europe/Lisbon — PR #14 D2 unified process, API and tray lifecycle

- Created `feat/desktop-single-instance-tray` from the originally inspected D1 code head; opened [draft PR #14](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/14) targeting `feat/desktop-settings-shell` (draft PR #13). The D1 base subsequently received five documentation-only commits, which are reflected in the updated D2 handoff documents; do not modify `main`.
- Added an OS-held per-user lock, authenticated loopback activation queue and stale-descriptor recovery in `backend/desktop/instance.py`; duplicate Qt launches activate the existing owner and do not start a second tray or API.
- Added `backend/desktop/service.py` to manage the existing FastAPI/uvicorn server with explicit `should_exit` and bounded join at Quit, without killing compatible external server processes. Unknown port 8765 listeners are refused.
- Unified Settings and transparent overlay surfaces under one Qt event loop and one tray in `backend/desktop/window.py`; the Qt overlay's tray is disabled only in managed mode while its original Windows transparent/click-through flags and Alt+O/Alt+H polling are retained. Both `python -m backend.desktop` and `python -m backend.overlay --renderer qt` activate the managed owner. The explicit legacy `--renderer webview` remains outside the unified Qt tray path.
- Added 17 headless process/activation/cleanup/launcher tests in `tests/test_desktop_lifecycle.py` and adjusted D1 launcher mocks. Tests are structural and headless; they do not prove Windows tray focus or in-game OCR.
- **At this checkpoint:** local Python/Node tests not run in the GitHub connector. GitHub Actions final head status must be checked and recorded in a follow-up log entry. No user Windows acceptance test for D2 has been performed.
- `PH-D1.5`, `PH-D2.3`, `UX-D04` and in-game three-card/reroll OCR remain open until their separate evidence gates. No third-party source was copied (reviewed `docs/REUSE_CANDIDATES.md`); D3 navigation remains the next bounded phase.

## 2026-11-18 Europe/Lisbon — PR #14 D2 verified Windows CI

- Confirmed [Windows Actions run 44345555542](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44345555542) succeeded on stacked D2 merge head `0b4a563b861dac7f44bd50f057e53f085c86e52a` (including the latest PR #13 documentation). `python -m pytest -q`: **253 passed, 1 warning**; `node --check frontend/app.js` and `node --check frontend/settings.js`: **passed**; `node --test tests/js/settings.test.cjs`: **4 passed, 0 failed**.
- The new D2 tests cover exclusive lock, authenticated duplicate activation, stale startup recovery, safe failure on conflicting services, managed uvicorn stop and port-bind failure, Qt entrypoint continuity and headless source contracts.
- No native Qt GUI, in-game overlay, OCR card/reroll detection, preference persistence or feedback submission was actually performed on the user's Windows device as part of D2. Keep `PH-D2.3`, `PH-D1.5`, `UX-D04` and other game-context gates unchecked. Draft PR #14 remains stacked on draft PR #13; `main` remains unchanged.
- These are verified tests at the stated head; subsequent documentation-only handoff commits should be checked independently and not portrayed as a separate live Windows acceptance.

## 2026-11-18 Europe/Lisbon — D2 real Windows tray and single-instance observations

- User checked out D2 `feat/desktop-single-instance-tray` on Windows and started `python -m backend.desktop`; terminal logged `Managed ARAM Oracle Qt application opened`, `Desktop Settings loaded`, and after pressing the Settings X `Settings hidden to notification area`.
- The user confirmed that after the X the application **remains in the Windows notification area under `^`**, rather than displaying a persistent taskbar icon. They then explicitly confirmed right-click tray actions **Open Settings**, **Show/Hide Overlay** and **Quit** successfully perform their advertised actions.
- Screenshot of a second invocation `python -m backend.desktop` logged `Activated existing ARAM Oracle settings window`, demonstrating the visible activation pathway rather than opening another normal Settings window. This alone does not measure process counts or prove the absence of duplicate servers.
- In a deliberate port-conflict scenario, user started `python -m http.server 8765 --bind 127.0.0.1`; the Qt overlay invocation logged `Port 8765 is occupied by an incompatible service`, as intended. The HTTP server returning 404 for `/health` is consistent with the test. A separate earlier terminal showed `KeyboardInterrupt` after the owner process had logged Settings hide; it should not be mistaken for a crash caused by closing Settings.
- **Acceptance status: partial.** Still unverified specifically on the D2 unified launcher: Alt+O interaction toggle, Alt+H overlay restoration, post-Quit owned API port 8765 release and orphan-process check, Settings focus/resize, saved preference after restart, feedback report, in-game transparency, and real three-card/reroll OCR. Keep `PH-D2.3`, `PH-D1.5`, `UX-D04` and `UX-D09` open until their remaining criteria have evidence. Earlier D1 Qt shortcut tests are historical evidence, not D2 validation.
- Documentation-only update in [draft PR #14](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/14); no application code changed and Python/Node suites were not run for this entry. Last known code CI: [Windows run 44346046844](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44346046844), reportedly successful at pre-update head `3070b32e`; verify the latest run if triggered by docs changes. No merges to `main`.

## 2026-11-18 Europe/Lisbon — D2 on-device shortcut and Quit acceptance completed

- Follow-up screenshot of the D2 Windows desktop runtime logs `Qt overlay shown`, `Click-through enabled`, `Qt overlay hidden (Alt+H or tray to restore)`, `Qt click-through OFF`, and `Qt overlay shown`. These corroborate hide/restore and interaction toggling through Alt+H/Alt+O in the unified D2 Qt launcher.
- After using Quit (confirmed in the prior user report), user ran `Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue` and received **no output**. The port was no longer listening and available for reuse; this command alone does not prove all OS processes/threads are gone.
- With previous on-device Settings X -> notification area, right-click tray Open Settings/Show-Hide Overlay/Quit, duplicate activation, and incompatible foreign 8765 port handling, this satisfies the **D2 lifecycle/tray acceptance** for `PH-D2.3` and `UX-D04`. Marked both checkboxes in `docs/TODO.md` and updated `docs/PROJECT_STATE.md`.
- **Not validated:** D1 Settings focus/resize, preference save across restart and local feedback; in-game League borderless behavior and OCR three-card/reroll recognition; broader `UX-D09` smoke matrix. Do not mark them done. Proceed to separate **D3 Settings navigation** phase through a new branch/draft PR stacked on PR #14; `main` unchanged.
- Documentation-only commits; no Python/JavaScript source edits or new local test runs. The preceding [Windows GitHub Actions run 44349582275](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44349582275) completed with **success** at prior documentation head `be878f1d`; the final documentation-head run needs separate verification.

## 2026-11-18 Europe/Lisbon — Scheduled Claude UI audit after D5

- User approved a **new design-closure milestone after all desktop interface phases D3, D4a/D4b, D5a/D5b**, before D6. Added **D5c — Claude-led UX/UI audit and bounded desktop design improvements** to `docs/IMPLEMENTATION_PHASES.md`, `docs/TODO.md`, `docs/DESKTOP_ARCHITECTURE.md` and `docs/PROJECT_STATE.md`.
- D5c requires an **actual Claude audit** of real Windows Settings/preview/OCR flows and screenshots, a P0/P1/P2 defect log, bounded fixes with regression tests and a Windows verification gate. Claude has **not** reviewed the UI yet; review and implementation tasks are unchecked.
- Future D7/D8 in-game contextual panels still need separate real League UX validation. The existing D6–D11 work is retained: context reducer, augment/shop panels, Windows package, installer and release/privacy/licensing/update gates. No proprietary competitor assets or third-party source imported.
- **Documentation-only scope:** no Python, JavaScript or Qt behavior changed; no local tests run. Working draft PR #14 `feat/desktop-single-instance-tray` is not merged and `main` remains untouched. Recheck GitHub Actions at the latest documentation head.

 
## 2026-11-18 Europe/Lisbon — D3 draft PR #15 and Windows CI validation

- Read repository agent/continuity skill, all mandated state/TODO/phases/architecture/log/reuse/handoff files and project UX audit; verified D2 [draft PR #14](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/14) and D2 on-device lifecycle/tray evidence. The D3 branch was started from the current D2 feature branch and updated to retain concurrent D2 documentation changes.
- Created `feat/desktop-settings-navigation`, opened [draft PR #15](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/15) **targeting D2 branch** (not `main`), implemented General, Overlay, Build Preferences, OCR, Diagnostics, Feedback and About in the existing frontend. Added roving ARIA keyboard tabs, loading/save/error/retry states, diagnostics using current endpoint results, and clear labels for planned but unavailable features. No API/backend/Qt/overlay/game algorithm/hotkey/tray change.
- Added `tests/test_desktop_settings_navigation.py` (2 structural tests) and expanded `tests/js/settings.test.cjs` from 4 to 8 tests. **Verified [Windows Actions run 44352298709](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44352298709) at D3 code head `346998a843b8690255f8acacd0b958b2cfb67532`: 255 Python passed, 1 warning; 8 Node tests passed, no failures; `node --check` for overlay and Settings JavaScript passed.** No local Windows Qt GUI or League test performed in this session.
- `PH-D3.1`/`PH-D3.2` code/test completed; `PH-D3.3`, `PH-D1.5`, `UX-D02`, `UX-D09` remain pending real Windows navigation, resize/focus, persistence and feedback. Tesseract green remains dependency-readiness only, not three-card/reroll OCR proof. Next bounded phase after D3 user acceptance is D4a validated overlay preferences/model (D4b Qt apply/preview separately). Documentation-head CI to be checked separately.

 
## 2026-11-18 Europe/Lisbon — D3 Windows user acceptance recorded; D4a development independent

- Rechecked live GitHub draft PR #15 `feat/desktop-settings-navigation` targeting the D2 PR #14 branch. PR #15 code and seven Settings sections, test files, architectural documents and continuity skill are present. Verified its **final documentation-head Windows Actions [run 44353064467](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44353064467) completed successfully** at `1748d6e4`. The preceding D3 code run `44352298709` passed **255 Python (1 warning), 8 Node and both JavaScript syntax checks**.
- User subsequently posted a Windows screenshot of the D3 OCR section showing **Local API reachable** and **Tesseract detected** after pressing Recheck. They explicitly reported having tested everything else from the manual D3 checklist. Record this as **user-reported overall Windows acceptance** of Settings navigation, keyboard/focus/resize, changed build preference persistence and feedback, plus previously verified D2 tray/hotkeys. No independent per-step screenshots or console logs were supplied for all tests. Mark `PH-D3.3`, `PH-D1.5` and `UX-D02` accepted from user confirmation; reopen a checkbox if the user clarifies a subtest was not performed.
- Recheck confirms **OCR dependency readiness only**. Real automatic detection of the three Mayhem augment cards, rerolls, confidence and in-game UI mapping was **not** tested and remains an explicit P0/D5b/D7 validation gate. Keep `UX-D09` League borderless and 1080p/1440p/Alt+Tab matrix open.
- User reports D4a implementation is underway in a separate chat. No D4a branch/PR was yet visible in the connected GitHub snapshot; do not claim it is absent locally or start duplicate work. This log entry is **documentation only**, no Python/frontend/Qt changes and no fresh manual tests by this assistant; recheck Actions at this documentation commit's head.

## 2026-11-18 Europe/Lisbon — D4a PR #16: persisted versioned overlay preferences

- Re-read the repository-local continuation skill, agent instructions, state/TODO/phases/architecture/reuse/handoff documents and checked the live D3 draft PR #15. Its final earlier documentation-head Windows Actions [44353064467](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44353064467) passed at `1748d6e4`. The D3 base subsequently received a user-acceptance documentation commit: reported navigation, focus/resize, preference save/restart and feedback were checked by the user; individual subtest logs were not all provided. Retained that evidence rather than reverting it.
- Created `feat/desktop-overlay-preferences-d4a` and [draft PR #16](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/16) targeting `feat/desktop-settings-navigation` (PR #15), not `main`. No merge to `main`.
- Added schema v1 (`schema_version`, `build_style`, `overlay`), four named corners, bounded integer offsets, finite opacity/scale, safe defaults, per-field saved-value sanitization, legacy v0 migration on successful write, atomic file replace and refusal to overwrite unknown future versions. Both build-style and overlay writes preserve the other preference family across restarts.
- Reused `backend.api.server` / FastAPI and the existing preferences file. `GET /api/preferences` now includes schema and overlay; `PUT /api/preferences/overlay` validates strict full objects and returns appropriate 422/409/500 errors; legacy `PUT /api/preferences` remains compatible. Startup loads both settings. Added a pure, currently unmounted frontend JavaScript model to prepare future D4b UI integration; no preview and no Qt geometry/opacity changes.
- Added `tests/test_overlay_preferences_d4a.py` with invalid-value, migration, atomic failure, persistence and server lifespan restart cases; updated legacy Python assertion and expanded the existing JS Settings suite with migration, boundary, round-trip and D3 compatibility checks. Windows Actions [44355601388](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44355601388) at D4a code head `8ef17b81`: **292 Python passed, 1 warning; 13 Node tests passed**, existing JS syntax checks passed. Added an extra syntax check for `frontend/overlay-preferences.js` in CI after that code-head run. Recheck final code/docs/ancestry-head CI before claiming complete branch validation.
- Marked `PH-D4a.1` and `PH-D4a.2` code/test gates complete. Separate D3 user-reported acceptance is retained; `UX-D09`, actual League borderless at varied resolutions and three-card/reroll OCR remain unverified. D4b will own appearance controls, preview and safe Qt apply; never infer they work from this data-only phase.



## 2026-11-18 Europe/Lisbon — D4b stacked draft PR #17, code/checkpoint

- Verified D4a [final Windows Actions 44356926105](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44356926105) completed successfully at `0bc9535a7ba58858ccbc4352d318bd5c3b971cc1`: **292 Python passed (1 warning), 13 JavaScript passed**; syntax checks passed. D4a draft PR #16 remains based on #15, no merge to `main`.
- Created `feat/desktop-overlay-preview-apply-d4b` and [draft PR #17](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/17), targeting the D4a branch, not `main`. Implemented Overlay-section anchor, signed offset, opacity and scale inputs; an explicitly simulated/static preview with form validation, API save and retry; no live game data. D4a schema v1, API and JS helper are reused.
- Added pure, bounds-clamped Qt logical-coordinate geometry calculator for four anchors, negative screen origins, scaling, taskbar-available regions and small screens. Existing Qt transparent window reloads sanitized persisted preferences every 800 ms, adjusts WebEngine zoom and window opacity and watches monitor geometry, DPI, hotplug and resizing. Win32 click-through state and Alt+O/Alt+H/tray ownership are preserved in source; they are **not** yet verified again on the user's Windows device.
- Added `tests/test_overlay_layout_d4b.py` and five JavaScript Settings tests for form, sample preview, invalid values, retry and persisted API payload. No actual Qt/League instance was launched in this connected GitHub session. Initial Actions [44360223711](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44360223711) was **in progress** when this entry was written; a final-head check is required and will be recorded separately.
- On-device acceptance remains open: `PH-D4b.2`, `UX-D09` (1080p/1440p, DPI 100/125/150%, multi-monitor, click-through/transparency, Alt+Tab and League borderless). Real augment detection/rerolls remain D5b/D7; OCR and scoring were not modified. Next phase D5a is dependency-readiness guidance only.


## 2026-11-18 Europe/Lisbon — D4b automated Windows CI succeeded

- Repaired the initial tiny-screen geometry test failure by ensuring a usable minimum content-height target before clamping the overlay to the available display; corrected a malformed JavaScript regression-test regex and retained API-save error messages in the form. The final code/test-head [Windows Actions run 44361461870](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44361461870) **succeeded** at `9520057c6da6228c4ff7772ec43310060e736d37`: **303 Python passed, 1 warning; 18 JavaScript passed, 0 failed; syntax checks passed**.
- `PH-D4b.1` completed based on implemented controls/preview/Qt apply and successful headless regression tests. **No native Windows Qt, game, display-DPI or Alt+Tab validation performed here**. Leave `PH-D4b.2` and `UX-D09` unchecked, plus separate OCR three-card/reroll and shop detection requirements. PR #17 remains draft, based on #16, with `main` untouched.
- This entry is documentation-only; after this commit, check latest CI again to validate the final documentation head. Next scoped work is D5a OCR executable/path readiness and first-run guidance (a different draft PR).

## 2026-11-18 Europe/Lisbon — D4b Settings real Windows partial acceptance (user report)

- On the active stacked [draft PR #17](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/17), user reported **6/6 PASS** for the native Windows Settings checklist: Overlay section and appearance controls; all four anchor options (top/bottom, left/right); opacity 60% and 100%; scale 75%, 100%, 150%; simulated preview responds and retains clear `SIMULATED` label; saved preferences persist after closing/reopening the desktop app. Treat these as **user-reported device observations**, not independent screenshots/diagnostic logs.
- This validates the D4b Settings form, preview and persistence subset. It **does not** confirm that the live transparent Qt overlay actually repositions/scales/changes opacity after save or that transparency, Alt+O/Alt+H, mouse click-through, Alt+Tab, League borderless, 1080p/1440p, DPI variations and multi-monitor/hotplug behave correctly. `PH-D4b.2` and `UX-D09` remain **unchecked** until their broader acceptance matrix has evidence.
- Documentation-only checkpoint on `feat/desktop-overlay-preview-apply-d4b`; no app code/test changes or new local test run. Prior confirmed final-head Windows Actions [44362005497](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44362005497) at `4eb821f` succeeded (303 Python, 1 warning; 18 JavaScript). A documentation commit may trigger a new workflow, whose result must be verified separately. PR #17 stays draft, based on #16; `main` unchanged.

## 2026-11-18 Europe/Lisbon — User Windows Mayhem functional regressions; Claude code audit checkpoint

- User explicitly declared D4b **development/Settings phase finished** after 6/6 on-device Settings acceptance; they want **a Claude source-code and functionality audit before further interface development**. This does **not** mean D4b full Windows display matrix or gameplay correctness was accepted. `PH-D4b.2`, `UX-D09` and P0 in-game tasks remain unchecked.
- Screenshots from a permitted custom Mayhem session: Champion Select recognized, initial in-game state `Waiting for game` despite visible augment cards, followed by correct active-game Neeko context; actual **Impassable / Upgrade Stormsurge / Tooth Fairy** differed from overlay **escAPAde / Restart / Mercy**. One-card reroll required **Alt+O → Scan Screen** instead of automatic re-identification. Many offered augments displayed **2.1/10** with reroll advice. After leaving game, overlay retained **Neeko, prior time and gold**. User also requested eventual **small scores above each League augment card**, not a large right-side permanent panel.
- Registered `F-AUD-01`–`F-AUD-07` and `A-FUNC.1`–`A-FUNC.4` with severity, code-inspection leads and pass/fail evidence in `docs/TODO.md`, `docs/PROJECT_STATE.md`, `docs/IMPLEMENTATION_PHASES.md`, `docs/DESKTOP_ARCHITECTURE.md` and new `docs/FUNCTIONAL_AUDIT_HANDOFF_2026-11-18.md`. Updated `docs/CONTINUE_PROJECT.md` and continuation skill with Claude audit prompt. Real screenshots remain in ChatGPT and have not been attached to GitHub, nor reviewed by Claude.
- Code review only: OCR fuzzy matcher lacks left/center/right card mapping; full-crop hash threshold and `unchanged` fallback may miss one-card rerolls; **(0.35 * 0 + 0.25 * 5) / 0.60 = 2.1** for zero-contribution augments is not an evidence-based low rating; frontend game-end/no-game events do not clear champion/time/gold. Root cause of intermittent custom-match waiting is not established; the game did subsequently connect.
- **Important unverified WIP:** before user requested audit-only, a separate branch `fix/postgame-stale-match-state` was created with preliminary frontend/backend code edits and `tests/test_game_end_state.py`. No pull request, CI or device validation for that branch; it is excluded from canonical D4b PR #17. Do not mark stale-state regression fixed or merge WIP automatically.
- **This checkpoint changes documentation only on the canonical D4b branch**; no new code changes, local test execution or external Claude audit. Before audit, latest confirmed D4b code regression was 303 Python and 18 Node tests in [Windows Actions 44362005497](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44362005497); latest pre-audit documentation checkpoint [44364164792](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44364164792) passed. Recheck new workflow at audit documentation head rather than claiming success early.
- Next: Claude A-FUNC audit and prioritized P0 correction plan, then small follow-up repair PRs/Windows evidence. **D5a** remains the next previously planned implementation after the audit intake/triage; **D5c** later desktop visual UX audit remains distinct. `main` untouched; PR #17 remains draft stacked on #16.


## 2026-11-18 Europe/Lisbon — M1/P0.1 poll-loop regression harness (draft PR #20)

- Branch `test/m1-p01-poll-tick-harness` was created from the approved D4b baseline `9832fb0`, targeting `feat/desktop-overlay-preview-apply-d4b`; draft [PR #20](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/20). The separate documentation-only draft PR #18 stays intact; main was not touched.
- `backend/api/server.py`: extracted a single `poll_tick(state, deps, now)`, injecting LCDA/LCU, OCR watcher, broadcast, serializer and monotonic clock while preserving existing polling behavior. `tests/test_poll_tick_m1.py`: 3 ordinary deterministic tests plus `xfail(strict=True)` for AUD-03a (level-up falsely treated as augment pick), AUD-07 (one transient LCDA miss ends game), AUD-03d (damage closes OCR window). These xfails are observed defects, NOT fixes.
- First headless Windows Actions run [44393987021](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44393987021) failed during collection due a malformed nested OCR `except` in the initial refactor; repaired extraction and expanded the level-up fixture to include the complete inference tick sequence.
- Verified corrected code/test SHA `646161378a1b742074fbe947ba8fb510f13b95ca`: [Windows Actions 44394538148](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44394538148) succeeded: `python -m pytest -q` **306 passed, 3 xfailed, 1 warning**; Node **18 passed, 0 failed**, all configured syntax checks passed. Documentation-head CI follows separately.
- Real League session, screen OCR, native Qt and device matrix: **not executed**. Next: P0.2 only after P0.1 documentation-head gate; never confuse CI Windows runner with actual gameplay evidence.


## 2026-11-18 Europe/Lisbon — M1/P0.2 frontend DOM/WebSocket regression harness (draft PR #21)

- Branch `test/m1-p02-frontend-message-harness`, stacked on P0.1 PR #20; draft [PR #21](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/21). `frontend/app.js` now exposes its existing message and renderer callbacks only for CommonJS testing, avoiding a production boot during VM tests. Added `tests/js/overlay-messages.test.cjs` (DOM and WebSocket mocks) and the CI command to run it.
- Targeted checks verify message paths for game end, no game, disconnect/reconnect, fresh champion updates and OCR rendering without a browser. Four executed `TODO` tests demonstrate desired future behavior still missing: clearing header and old snapshot on game end/no game, disconnect stale-state invalidation and clearing old augment confirmation on champion change (AUD-05, AUD-06). No F1–F5 application fixes.
- [Actions 44395754449](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44395754449) on `f736e14be7b6b53cb4fc59619c3408535b78af42`: **306 Python passed + 3 strict xfailed (1 warning); 24 JS passed, 4 TODO, 0 failed**; syntax checks passed. CI headless Windows runner, not real League Windows playtest. Verify final documentation commit separately. No merge.


## 2026-11-18 Europe/Lisbon — M1/P0.3 structured diagnostics (draft PR #22)

- Branch `feat/m1-p03-structured-diagnostics` from P0.2 final documentation head; [draft PR #22](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/22) targets P0.2 branch. `main` and docs-only draft PR #18 untouched.
- Added `backend/diagnostic_events.py` for strictly whitelisted JSONL events (LCDA status/error class, OCR windows/results/confidence, augment inference/confirmation and match phases). `emit` enqueues with `put_nowait`; separate daemon handles rotating-file writes, capped at 256 KiB/file + three backups, default queue 256, under Windows LOCALAPPDATA or per-user state. Unknown keys, raw OCR text, player names, IDs, screenshots and custom messages are omitted. Emission can drop events when the queue is full rather than block gameplay.
- Instrumented `backend/collectors/lcda.py` and `backend/api/server.py`, preserving API return values and gameplay decisions; made automatic OCR screenshot persistence explicitly false at runtime and default-false in `backend/collectors/screen_ocr.py`. No UI changes.
- Added `tests/test_structured_events_m1.py` (11 new Python tests for privacy, retention, queue saturation, real poll transitions, inference and no screenshots). First run [44397259218](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44397259218) had two test expectation errors (pytest-created `tmp_path`); repaired. Validated code/test SHA `be77b6c3db9e85adb6c1c764319584123181d4e6` in [Windows headless Actions 44398134318](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44398134318): **317 Python passed, 3 xfailed, 1 warning; 24 Node passed, 4 TODO**. No real Windows/League gameplay execution.
- M1 P0.1–P0.3 code work is complete; final documentation-head CI must be checked before moving to M2. G4 local API security is a release blocker; G1/G2 patch coverage gates M7 scoring; A3 manual selection fallback should be non-intrusive without inventing picks. Existing A-FUNC/A-FIX references remain historical, not renumbered.

## 2026-11-18 Europe/Lisbon — M2/A1 no passive stat-change picks (draft PR #23)

- Verified M1/P0.3 final documentation SHA `c2c639a93b874ed59c3a4b3f7de02278359e7878` on [Windows headless Actions 44398642390](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44398642390): completed/success. Recovered the approved full M1–M8 phase definitions from independent docs-only draft PR #19; no merge of PR #19 or historical A-FIX PR #18.
- Created `fix/m2-a1-no-stat-change-picks` directly from the verified M1 head, stacked [draft PR #23](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/23) against M1/P0.3 PR #22. Committed **tests first** at `31dca394`: removed the AUD-03a strict xfail marker and added level-up, item-change, death/respawn and explicit OCR disappearance-path tests.
- At `c8a41921`, removed the passive stat-change inference block in `poll_tick`. Augment matching still runs after the watcher reports disappearance (M2/A3 will replace auto-confirm with a guarded confirmation). Kept A2 health-close logic deliberately untouched, including its strict xfail; AUD-07 lifecycle xfail and Node TODO tests unchanged. No overlay UI/installer edits.
- **Automated gate:** tests-first run [44401637164](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44401637164) failed as expected with three regressions; subsequent code/test run [44401726776](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44401726776) succeeded with **321 Python passed, 2 xfailed, 1 warning; 24 JavaScript passed, 4 TODO**. Final documentation-head CI to be checked separately; no local Windows, League or desktop run in this session. This slice cannot establish positional OCR reliability or fix false scores, reroll advice and stale postgame state.
- Preserved M1 privacy-safe structured diagnostics, bounded rotation and the no-automatic-screenshot policy. G4 local API hardening, G1/G2 Mayhem patch coverage and A3 non-intrusive manual confirmation remain unresolved. Next phase, once A1 final-head CI is green: M2/A2 on a separate draft branch.

## 2026-11-18 Europe/Lisbon — M2/A2 remove health-triggered scan closure (draft PR #24)

- Verified previous A1 final head `e14589a91ef87e694571c5b9435828518d2cc75f` through successful [Windows Actions 44402650250](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44402650250). Created `fix/m2-a2-health-independent-ocr-window` directly from that head; [draft PR #24](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/24) targets A1 branch, not `main`.
- **Tests before code**: `d88f472c` removed AUD-03d strict xfail and asserted OCR stays open with 60% HP at level 7, survives later HP damage with three detected card IDs, and processes a watcher disappearance at low HP without an extra health-triggered prompt; `b1b60e91` updated the existing diagnostics regression to demand no `ocr_window:closed / damage` event. Test-first [Actions 44403425459](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44403425459) reproduced four explicit failures (321 otherwise passing, 1 xfailed); new diagnostic test was committed before the fix.
- **Fix** `c42625c9bf71318f052dd15a1614810023231e0b`: removed only `health_pct < 0.98` closure and associated unsolicited confirmation/event path in `poll_tick`. Keeps the OCR watcher, explicit disappearance inference, picked-state tracking, phase transitions and A1 unchanged. Does not introduce an invented pick or scores.
- **Verified code-head gate:** [Windows headless Actions 44403646160](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44403646160) completed/success: `python -m pytest -q` **325 passed, 1 xfailed, 1 warning**, JS **24 passed, 4 TODO**, syntax checks passed. **Final documentation-head Actions must still be checked**. No native Windows League/Qt capture test was performed.
- Existing JSONL event whitelist, nonblocking/bounded storage and screenshot-saving defaults remain untouched. Future A3 must remove automatic stat-based confirmation without in-combat intrusive interaction. G4 Origin/Host/auth and G1/G2 Mayhem source/catalog remain unresolved. AUD-07 xfail and Node TODOs preserved. Next gated implementation: **M2/A3**, independent stacked draft PR.


## 2026-11-18 Europe/Lisbon — M2/A3 deferred augment confirmation (draft PR #25)

- A2 final head `ebaac767719633f07b603fcfd85af3da77e3d33e` green on Windows [Actions 44404260509](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44404260509). Created `fix/m2-a3-confirm-not-infer-augment-picks`, [draft PR #25](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/25) stacked on A2.
- Tests were committed before the corresponding implementation: `86db6853` (high confidence false pick, level/inventory changes, missing baseline, no OCR IDs/whole catalog fallback, stat anvils), `e0b51feb` (offer disappearance and once-only pending confirmation), `1a509a5c` (diagnostic event must not report auto-selection). [Red Actions 44405833311](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44405833311) confirmed regressions. Code fix `9f729615` removed automatic stat selection and preserves only a guarded optional “likely” highlight; stores pre-offer level/inventory, pending offer state, resets it on explicit choice/clear/game reset, disallows catalog-wide fallback and closes scan after disappearance. Extended whitelisted diagnostic reason to `offer_disappeared`.
- [Windows Actions 44406157335](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44406157335) succeeded for backend: **334 Python passed, 1 strict xfailed (AUD-07), 1 warning; 24 JS passed, 4 TODO**.
- JS test first `b6e2e675` asserted no forced section expansion, and an honest empty OCR fallback; tiny UI fix `a653c1f2` met it. [Windows Actions 44406383857](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44406383857) succeeded: **334 Python passed, 1 xfailed; 26 JS passed, 4 TODO**. WebSocket manual acknowledgement/pending reset regression `f03a5d36` added; its CI and the final documentation-head CI must be verified.
- Scope only A3. No E1/E2/E3, M3, installer, broad UI redesign or `main` edits. Real Windows/League validation remains open; G4 local API security and G1/G2 Mayhem catalog are not solved. Continue with E1 only in the next session.


## 2026-11-18 — M2/E1 whole-word catalog hints and cache invalidation (draft PR #26)

- Branch `fix/m2-e1-augment-keyword-cache` stacked on M2/A3 PR #25 @ `a1d5322f`; draft [PR #26](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/26). No merge or `main` write.
- Tests-first commit `c3d5dbff`: [Windows Actions 44408360190](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44408360190) reproduced four errors (Upgrade/AD, Donation/HP, partial description keyword, legacy cache reuse): 335 Python passed, 4 failed, 1 AUD-07 xfailed.
- Fix commit `8e7c215b`: replace substring recognition with complete keyword boundaries; replace the legacy stem-only invulnerability/resistance keywords with their complete variants; remove Donation's unsupported name hint; add versioned augment cache v2 filename and align updater's cache detection with both augment/item cache schema versions.
- [Windows headless Actions 44408721703](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44408721703) green on code head: **339 Python passed, 1 AUD-07 strict xfailed, 1 warning; 26 JavaScript passed, 4 TODO, 0 failed**; syntax checks passed. This documentation commit's own CI must still be inspected before E2. No Windows/League manual validation or Mayhem patch/catalog authority verification.
- Next gated phase: E2 model coverage and contribution provenance, new stacked branch/draft PR only after final-head E1 CI green. Preserve diagnostic privacy caps, screenshots off and experimental augment evidence off; G1/G2, G4, AUD-07, A-FUNC.3 and Riot/licensing open.

## 2026-11-18 — M2/E2 augment coverage and provenance (draft PR #27)

- E2 branch `fix/m2-e2-augment-provenance-coverage` stacked on E1 draft PR #26 @ `cc34107b`. PR [#27](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/27) remains draft; `main` untouched.
- Tests-first commit `cb8b492c`: seven expected failures on [Windows Actions 44409504699](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44409504699), proving that known zero-signal augments and provenance/coverage fields were absent (339 other Python passing, 1 AUD-07 xfailed).
- Code commit `b9fab4f8`: per-augment `modelled` computed from an actual nonzero vector, provenance `override | name_hint | description_keywords | none`, correctly re-evaluated after overrides, retained on cache load with versioned augment cache v3. `StaticData.augment_coverage_report()` reports actual loaded real-augment total, modelled/unmodelled and origin counts, not Mayhem completeness. The real unknowns Impassable, Tooth Fairy, Shark Bait and Get Jinxed stay unmodelled without inventing features.
- [Windows headless code Actions 44409785611](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44409785611) passed **346 Python, 1 AUD-07 strict xfailed, 1 warning; 26 JS, 4 TODO, 0 failed**. Recheck final documentation-head CI separately before E3. No Windows custom match or verified patch-specific Mayhem data.
- Next gated work: M2/E3, a new branch and draft PR, tests first, null scores and no reroll when any option is absent or unmodelled. Preserve A1–A3 and E1, bounded diagnostics, default-disabled screenshots and empirical evidence. G1/G2, G4, AUD-07, A-FUNC.3, Riot/licences pending.

## 2026-11-18 — M2/E3 genuine unrated states + reroll safety (draft PR #28)

- E3 `fix/m2-e3-unrated-safe-rerolls` based on E2 draft PR #27 `a4432f69`. E1 docs-head [44409175703](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44409175703) and E2 docs-head [44410150004](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44410150004) **passed before stacking**; `main` was not modified.
- Red tests commit `a08bf259` (JS assertion adjustment `b6d1868`) proved on [Actions 44410844377](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44410844377) **6 Python failures**, including a real all-unmodelled offer scored `2.1/10`, false rerolls for 2/mixed/duplicate choices, and JSON/ordering errors.
- E3 fix `e4b8c3bd`: `CompositeRating.score` and `AugmentRecommendation.score` may be `None`; `rate_augment` does not fabricate ratings for unmodelled vectors. Numeric modelled scores retain existing calibration; known negative contribution is distinct from absence of a model. `rank_augments` sorts rated first; reroll needs exactly three distinct identified augments, all modelled with finite scores, or returns false. API returns `null`; UI shows `Not rated — insufficient data` without `NaN`/artificial 0 or 2.1, while hiding unsafe reroll copy.
- [Actions 44411173294](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44411173294) passed **354 Python + 1 AUD-07 xfail**, but the two new Node tests failed because the DOM harness did not model escaped `textContent` → `innerHTML`. Test-only correction `5efa3628` brought [full Windows code-head Actions 44411567599](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44411567599) to **354 Python passed, 1 xfailed, 1 warning, 28 JS passed, 4 TODO, 0 failures**.
- Final E3 docs-head CI is separately required after this entry. **M2/E1–E3 code done, not native accepted.** No actual Windows/League interaction, validated OCR offers, patch-specific Mayhem source or Riot compliance proof. G1/G2, G4, AUD-07, A-FUNC.3/V1 and Riot/licensing remain open. Privacy-safe capped logs, screenshots disabled and experimental_augment_evidence off remain unchanged.
- Next **M3/F1–F5** from E3's final green head, in *five separate* draft PRs with tests-first/CI after each; never merge into `main` or redesign UI/installers. Detailed prompt is in `docs/CONTINUE_PROJECT.md`.

## 2026-11-18 Europe/Lisbon — M3/F1 LCDA classification and async transport (draft PR #29)

- Branch `fix/m3-f1-classified-lcda-nonblocking`, stacked on E3 [draft PR #28](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/28) at final E3 SHA `659b20ed`; E3 final [Actions 44412288780](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44412288780) passed.
- Tests-first commit `157772d8`, [red Actions 44414416010](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44414416010): 13 failures reproduced the old return contract, invalid JSON handling and blocking LCDA call. Fix `a202f94f`; one Windows/POSIX errno portability regression [44414793727](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44414793727) corrected by `283c3f6a`. [Green full Actions 44415046195](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44415046195): **367 Python passed, 1 strict AUD-07 xfailed, 1 warning; 28 JS passed, 4 TODO; syntax checks passed.**
- `LCDAResult(status, payload)` now distinguishes ok/http_404/timeout/refused/bad_json/error, with safe fallback. `poll_tick` runs synchronous network I/O via injected `to_thread`. Structured diagnostics log only whitelisted status enums; no raw LCDA payload or player identifiers.
- The 300-second hold, lifecycle inference and transient LCDA false-end (AUD-07) intentionally remain for F2/F3. No native Windows/League playtest or Riot/licensing clearance. Check the latest documentation-head CI before starting F2; F2–F5 must each be separate stacked drafts.

## 2026-11-18 Europe/Lisbon — M3/F2 read-only Gameflow statuses (draft PR #30)

- Branch `fix/m3-f2-explicit-gameflow-status` stacked on verified F1 [PR #29](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/29) ([final Actions 44415361122](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44415361122) success).
- Tests-first `6fda1511`, [red Actions 44415699928](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44415699928): six expected regressions for Gameflow transitions, unknown champion, Riot ID and absent reader. Code `5c4df821` plus protocol-aware legacy test `0493fad2`: [green full Windows Actions 44416355903](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44416355903): **374 Python passed, 1 AUD-07 xfailed, 1 warning; 28 JS passed, 4 TODO; syntax checks passed**. No native League/Qt acceptance.
- LCU uses authenticated read-only GET phase and session, without emitting credentials or raw session. WebSocket sends seven explicit statuses; Riot ID matching precedes summonerName and a missing pipeline champion triggers champion_unresolved. No fabricated gameflow phases on unknown transport state.
- F3 owns authoritative/debounced end and match identity. Final documentation-head CI must pass before F3. Maintain strict AUD-07 xfail until fixed.

## 2026-11-18 Europe/Lisbon — M3/F3 debounced end and match identity (draft PR #31)

- Branch `fix/m3-f3-match-identity-debounced-end` stacked on F2 [PR #30](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/30), final [Actions 44416684750](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44416684750) passed at `39dae3a6`.
- Tests-first `3fb7128f`, [red Actions 44417070655](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44417070655) demonstrated 5 missing end/identity safeguards. Fix `90f30018` [green code Actions 44417583673](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44417583673): **385 Python passed, 0 xfail, 1 warning; 28 JS passed, 4 TODO; syntax checks green**.
- AUD-07 strict xfail promoted and passed normally. Authoritative LCU end or three consecutive LCDA misses spanning at least 6 seconds without active Gameflow now end the match; a single/brief interruption preserves confirmed picks. Match ID uses LCU session when available, else an opaque local session sequence guarded by champion, local player and gameTime regression. New identity invalidates old match-specific augment/OCR state immediately and no longer waits 300 seconds. State/status payloads contain match_id but diagnostic logs never contain account identifiers or raw LCDA.
- Next F4 frontend stale display cleanup in its own stacked draft after this final docs-head CI. Live Windows/League and Riot validation not attempted, F5 broadcast still pending.

## 2026-11-18 Europe/Lisbon — M3/F4 match-specific frontend cleanup (draft PR #32)

- Branch `fix/m3-f4-frontend-match-stale-clear` on verified F3 [PR #31](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/31) ([final Actions 44417912650](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44417912650) green).
- Tests-first `22e696ea`, [red Actions 44418231275](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44418231275) reproduced 9 JS failures, including four formerly TODO AUD-05/AUD-06 cases now active. Fix `3d2c4608`, [green Actions 44418575069](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44418575069): **385 Python, 37 JavaScript passed, 0 xfail, 0 TODO, 1 warning**.
- clearMatchDisplayState() invalidates old champion/time/gold, offers/augments/rerolls, build paths/alternatives, manual input and confirmation panel on game end, client idle, champion select or changed match_id. Live-unavailable and closed WebSocket mark the display stale and show useful state text; a reconnecting socket alone does not restore fresh state. Backend augment selections are not changed by frontend reconnect. No redesign/installer. No native Windows/League playtest.
- Next F5 after final docs-head Actions: prepare all WebSocket messages/snapshots under GameState.lock then send after releasing lock; preserve order and avoid blocking polls for slow clients.


## 2026-11-18 Europe/Lisbon — M3/F5 code and test checkpoint (draft PR #34)

- F4 [PR #32](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/32) final SHA `b6d1f32b` passed [CI 44418948857](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44418948857). F5 [draft PR #34](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/34), branch `fix/m3-f5-lockfree-ordered-websocket` stacked on F4, reuses an existing parallel branch. Its tests-first commit `b362e112` [failed as expected](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44419363819) with four F5 regressions and 387 Python passing. Implementation through `ac9a22a0`: OCR and stat-confirmation messages prepared without awaiting WebSockets inside `GameState.lock`, serialized polling, bounded ordered per-client WS sender queues including direct ACKs, and slow-client regressions. **F5 final code/docs CI unverified at this checkpoint; do not mark complete or start M4 until final-head CI is green.** Actual League/Windows behavior, G1/G2, G4 and Riot/licensing remain open.
- Existing F5 tests-first commit `b362e112`, [red Windows Actions 44419363819](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44419363819): four failed, 387 passed (Python). Implementation commits `2aa5354d`, `fb1a408f`; aligned obsolete synchronous WebSocket tests `54d8bf78`; added no-delay/ordering/bounded-queue regressions `ac9a22a0`. Tests and final-head CI results still need confirmation as recorded above.
- No merges, no `main` changes, no M4 or real League validation. Keep M3 device acceptance and policy/security/data gates open.


## 2026-11-18 Europe/Lisbon — M3/F5 final code gate passed, documentation gate next

- **2026-11-18 F5 code gate (CI validated):** Existing [draft PR #34](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/34), branch `fix/m3-f5-lockfree-ordered-websocket` stacked on F4 [PR #32](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/32) (final F4 [CI 44418948857](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44418948857) passed). F5 tests-first `b362e112` [red CI 44419363819](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44419363819): four failures. Final F5 code head `fff4ee7f` [Windows Actions 44423518242](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44423518242) succeeded: **395 Python passed, 37 JavaScript passed, zero xfail/TODO, one nonblocking warning**. OCR/confirmation payloads are serialized before broadcasts outside `GameState.lock`; polling serialized; bounded, ordered, asynchronous per-client WS queues handle slow/disconnected clients and direct ACKs; queue tasks terminate after draining. **Verify Actions on the new documentation head before commencing M4.** Native Windows/League game verification, G1/G2, G4 and Riot/licensing remain open.
- Native regression `test_sender_exits_after_draining_pending_messages` (test commit `9df2612b`) protects against orphaned client tasks; fix `fff4ee7f` drains a queue and exits instead of waiting forever. `8760f46f` and `bdea111c` preserve in-order awaited direct ACK delivery and queue payload tests. The full green [Windows workflow 44423518242](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44423518242) at `fff4ee7f` has 395 Python passing (one warning) and 37 Node passing with no TODO or xfail. Previous code-head workflows stalled in the regression step and must not be cited as successful. Final docs-head workflow still requires verification.
- F5 remains draft stacked on F4; no merges, no `main` changes, no M4 implementation or native gameplay claims. Confirm final docs-head Actions before starting B1.


## 2026-11-19 Europe/Lisbon — M4/B1 League locator tests-first and code CI

- **2026-11-19 M4/B1 — [draft PR #37](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/37)** on `fix/m4-b1-league-window-locator` stacked on F5 PR #34 (`0ba8d161`). Tests-first `7f759279` reproduced a missing module in [RED Windows CI 44425838372](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44425838372). Read-only Win32 process-identity/client-rect/focus selector `1799def5` passed [code CI 44426045251](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44426045251): **405 Python passed (one warning), 37 JS passed, zero failures/TODO/xfail**. Final documentation-head CI must be checked before B2. No native League/Windows capture acceptance yet; B2 focused capture and B3 privacy are not implemented. G1/G2, G4, A-FUNC.3/V1 and Riot/licensing remain open.
- B1 fake Win32 regressions: bordered window, borderless, signed secondary monitor coordinates, hidden/minimized/invalid, client-only process false positives and non-Windows fail-closed behavior. No live Win32/League game window was probed here. No edits to `main`, no merges. Next only B2 after final documentation-head CI is green.


## 2026-11-19 Europe/Lisbon — M4/B2 focused client capture (draft PR #38)

- **2026-11-19 M4/B2:** [draft PR #38](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/38), branch `fix/m4-b2-focused-league-capture`, stacked on final-green B1 [PR #37](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/37) @ `6746705d` ([CI 44426460134](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44426460134) success). B2 tests-first SHA `33524345` [RED CI 44426849243](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44426849243), 7 expected Python failures. B2 `screen_ocr`, state, diagnostics and frontend changes through `2ea0c63c` passed [code CI 44427808226](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44427808226) with **412 Python passing (one warning), 38 JavaScript passing, zero failures/TODO/xfail**. OCR now crops only the focused League client rectangle, not the selected display; `not_focused` preserves old slots as explicitly stale until fresh detection on refocus; auto/manual OCR fail closed on lost focus; frontend shows the stale indicator. Final documentation-head CI must pass before B3. No real League/Windows acceptance; G1/G2/G4, A-FUNC.3/V1 and Riot/licensing remain open.
- Observed B2 code CI attempts `ef8e8fb3` and `8c07941b` caught an OCR badge priority mismatch and duplicate old DOM rows under JavaScript tests; corrected both before green `2ea0c63c`. Screenshot persistence remains B3 and is not claimed fixed by B2. Native Windows/League window focus/cropping and actual augment detection are not yet verified. No merges; `main` unchanged.


## 2026-11-19 Europe/Lisbon — M4/B3 screenshot privacy (draft PR #39)

- **M4/B3 completed in code, pending real Windows/League acceptance (2026-11-19):** [draft PR #39](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/39), branch `fix/m4-b3-screenshot-card-privacy` stacked on B2 PR #38 @ `b6a2ab19` ([final B2 CI 44428061714](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44428061714) green). B3 tests-first `24063cd5` reproduced ten screenshot privacy defects in [RED CI 44428396349](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44428396349). Final code head `aaddfba5`, [GREEN Windows CI 44429328760](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44429328760): **424 Python passed (one warning), 38 JavaScript passed, zero failures/TODO/xfail**. Diagnostic screenshots are strictly opt-in via `ocr_debug_screenshots=false` default; save at most three narrow card title-band crops from a focused League augment region, never full game/desktop; reject untrusted sizes and invalid/out-of-client OCR overrides; retain at most 15 PNG files and at most 72 hours under per-user data. Manual REST/WS and auto scans use the same gate; screenshot HTTP access requires opt-in and only lists card crops from that directory. The three title-band positions are provisional, not real League validated. Documentation-head CI must still be checked. No merges or main edits; G1/G2, G4, A-FUNC.3/V1 and Riot/licensing remain open.
- The initial B3 code CI `ca43bd47` caught four module-config import failures; subsequent `15c71d3b` passed 422 Python + 38 JS. Additional focus/ROI hardening at `aaddfba5` passed 424 Python + 38 JS. The native Windows game, DPI, Riot authorization and G4 local endpoint threat model were not exercised by headless CI.
- Do not infer full-game OCR accuracy or that provisional card-band positions correspond to real cards without captured fixture calibration. Local legacy full-screen PNGs generated by older versions are outside the new directory and should be reviewed/purged manually if present; no automatic destructive migration is attempted.
- `main`, prior draft PR bases, Qt, transparency, click-through, Alt+O and Alt+H were not intentionally altered.


## 2026-11-19 Europe/Lisbon — M5/P0.4 offline redacted OCR fixture preparation

- **2026-11-19 M5/P0.4 — offline OCR fixture preparation:** [draft PR #40](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/40), branch `feat/m5-p04-redacted-ocr-fixture-prep`, stacked on B3 [PR #39](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/39) final `054fbc00` ([Windows CI 44429624951](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44429624951) passed). Tests-first `470fe7bc` produced [RED CI 44432045580](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44432045580) (missing module). Offline script `scripts/prepare_ocr_fixtures.py` and `tests/fixtures/ocr/README.md` through `37531ad2` passed [code CI 44432340456](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44432340456): **451 Python passing, one warning; 38 JavaScript passing, zero failures/TODO/xfail**. It accepts exactly three existing B3 title-band PNGs and explicit ID/null truth; rejects full screen/augment-strip sizes, path-traversal IDs/labels, bad PNGs, duplicates and overwrites, reencodes pixels without image metadata, and emits only three sanitized bands plus `{left, centre, right}` JSON. No screen capture/OCR or behavioral changes. **No real League 1080p/1440p samples were provided or calibrated; P0.4 on-device collection remains OPEN and C1–C4 remain BLOCKED by verified fixture geometry and truth.** This document commit requires its own final-head Windows CI. No merges/main edits; G1/G2, G4, A-FUNC.3/V1 and Riot/licensing remain open.
- Synthetic tests checked metadata stripping (including injected private text), exact three-slot labels, unknown `null`, small-image geometry/size guards, path traversal, malformed IDs/images, duplicate slots, non-destructive replay, CLI and offline-only behavior. These tests do **not** check actual League card-title position, OCR recognition, reroll detection or full-screen privacy during real gameplay.
- No fixture photos or truth labels from a real game were available. `tests/fixtures/ocr/` contains collection instructions only. C1 must not be marked complete or be calibrated on the script's generated synthetic test pixels. On-device M4 focus/DPI/Qt tests still open; prior full-screen files cannot be assumed deleted.
- Next requested work after PR #40 final documentation-head CI: user supplies verified redacted card-title triplets/truth for 1440p/1080p. Then a new C1-only stacked draft with TDD RED/GREEN and real geometry tests. No M5 C1–C4 code, merge, installer or redesign here.

## 2026-11-19 — M5/C1 evidence audit (blocked, documentation only)

- Inspected live draft chain PRs #37/#38/#39/#40: final heads `6746705d`, `b6a2ab19`, `054fbc00`, `e4179044`; all remain drafts and unmerged. Latest PR #40 Windows Actions [44432793973](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44432793973) completed successfully; `main` remains `ebc24c25`. The independent plan in PR #19 requires real P0.4 fixtures before M5/C1.
- Git tree at `e4179044` contains only `tests/fixtures/ocr/README.md` under OCR fixtures. No real sanitized three-title PNG sets, reviewed per-slot augment IDs, measured client-relative title bounding boxes, or native Windows acceptance evidence available in the repository. The audit's historical 1440p windowed screenshots contain unrelated personal desktop material and are excluded.
- B3 per-card screenshot extraction uses provisional slot thirds and vertical fractions; this is not C1 calibration. P0.4 strips metadata; the PNGs and IDs alone cannot establish their absolute or client-relative title origin. Added an evidence contract for manually measured client-relative rectangles, signed desktop offsets and review.
- This checkpoint modifies documentation only on `docs/m5-c1-evidence-gate` stacked on PR #40; no C1 implementation, tests-first RED, code GREEN or OCR correctness claim. Existing base CI: 451 Python passed and 38 JavaScript passed on P0.4; tests on this documentation head are **not yet verified at the time of this entry**. C1 code and on-device M4/M5 validation remain blocked; G1/G2/G4, A-FUNC.3/V1 and Riot/licensing remain open.

## 2026-11-19 — M5/C1 user-verified source geometry, tests-first RED/GREEN code

- Draft PR #41 on `docs/m5-c1-evidence-gate` stacked on #40; previous documentation-only checkpoint `7213a4f0`. User first confirmed the opt-in diagnostic directory and Tesseract on native Windows; 15 real B3 PNGs were inspected and found invalid (icon fragments, occasionally HUD). OCR's whole-strip matching did recognise visible names, but output was ordered by confidence, not card position. No per-card recognition claim.
- User supplied real League desktop client rectangle `(8,31,2552,1384)` (width `2544`, height `1353`) and full-screen game images, including the centre-card reroll. The three public visible titles after reroll were `Take'em Down Down Down`, `Ravenous Bind` and `Shrink Engine`; their numeric IDs were not independently verified. Source full-screen images remain outside the repo. The initial preview was too tight; after explicit user feedback, bands were padded and visually reviewed against two captures: `[643,490,340,90]`, `[1100,490,340,90]`, `[1567,490,340,90]` in client pixels. New screenshots and source truth still need native review.
- Tests-first `e96d0c59` added 13 C1 Python regressions for observed real viewport values, offset/negative origin, synthetic 1080p scaling, unsupported ratios, bounded PNG crop colors/order and OCR focus/privacy/custom-ROI rejection. [Windows RED 44443785774](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44443785774) failed as expected on missing `card_title_geometry` module.
- Code `6ed8d3d5` adds pure `backend/collectors/card_title_geometry.py` and replaces provisional thirds in `save_screenshot` with client-relative title boxes converted to the focused OCR region, rejecting unsupported geometries and incomplete custom crops before any directory/image write. Did not alter Tesseract matching, scoring, UI recommendation rank, reroll inference or game action. [Windows code GREEN 44443941406](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44443941406): **464 Python passed, 1 warning; 38 JavaScript passed, 0 failed/TODO**.
- Documentation checkpoint includes numeric evidence only, with no real game/window image checked into Git history. Final documentation-head Actions not yet verified at the time of this log entry; real corrected Windows PNG crops, native 1080p, DPI, borderless, negative secondary monitor, Alt+Tab and 10 offers / 30 cards still pending. G1/G2/G4, A-FUNC.3/V1, Riot/licensing remain open; do not begin C2 before the C1 real Windows gate.

## 2026-11-19 — M5/C2 strict per-slot title OCR and physical UI ordering (native gate open)

- User reported real-game left-card reroll appearing to change another recommendation in overlay. Examined screenshot: League left `En Passant`, centre `Ravenous Bind`, right `It's Killing Time`, while overlay displayed them 1/3/2. Root cause verified in code: legacy `match_augments` sorted detected names by match confidence/name and `rank_augments` sorted recommendations by score; neither assigned physical slot. M5/C1 only fixed diagnostic screenshot geometry, not recognition.
- Created one stacked draft [PR #42](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/42) on `feat/m5-c2-slot-locked-ocr`, based on C1 [PR #41](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/41). Tests-first `01c120da` [RED Windows CI 44446773105](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44446773105) failed as intended due to missing `slot_title_ocr`. Early code CI found a DOM test stub that did not clear children on `innerHTML` assignment; fixed stub, preserving real-browser behaviour.
- Implemented `backend/collectors/slot_title_ocr.py` (per-card title-only crops; fuzzy full-name >=90, next-best margin >=8; guarded PSM7/PSM6 for wrapped titles; explicit unknown/null and duplicate fail-closed), `backend/collectors/screen_ocr.py` watcher and manual per-title scan, `backend/api/server.py` explicit slots/unknown across REST, WS, poll, persisted match state and resets, `frontend/app.js` physical-slot UI ordering independent of scoring rank. Synthetic and injected-Tesseract Python tests and Node DOM/WS reroll/unknown tests added. No full-window/desktop screenshot committed.
- [Windows code CI 44447689233](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44447689233) at `b31da976` passed **474 Python (17 warnings), 41 JS (0 failed/TODO)**. Further correctness follow-up `62d50fc1` ensures REST all-unknown resets old names, validates WS/poll partial offers and detects duplicate slot payloads; its CI and this final docs-head CI were pending at the moment of writing.
- Independently tested local Tesseract against user-supplied private sanitized title-band previews without adding raw images to Git: PSM7 recognises observed simple titles, while PSM7 can incorrectly flatten a wrapped long title; PSM6 detects its full two-line text. This is not an end-to-end Windows OCR acceptance. **Do not ask for another user playtest yet**: M5/C1 native crop validation, M5/C3 per-slot temporal stability, M5/C4 offer/obscuration lifecycle, approved IDs and 10 offers/30 cards remain open. G1/G2/G4, A-FUNC.3/V1 and Riot/licensing remain open. Main unchanged.

## 2026-11-19 — M5/C3 temporal per-slot rerolls (draft PR #43, native gate open)

- Verified PR #42 is draft/open/unmerged at `6fd745af` with final [Windows Actions 44448258244](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44448258244) successful; PR #41 is still draft. Created `feat/m5-c3-temporal-slot-rerolls` from #42 and [draft PR #43](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/43), targeting #42, without editing or merging `main`.
- Tests-first commit `7df82abe` introduced synthetic identity/reroll/focus regressions; [RED Windows CI 44450326654](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44450326654) failed on the intentionally missing `backend.collectors.slot_temporal` module. Implemented slot-temporal state machine, shared strict per-card reader, watcher state and manual/automatic synchronization; removed manual global-hash resets. Existing C2 and B2 tests were updated to require two readings; JS tests protect stable physical order on unknown and consecutive rerolls. Early intermediate CI failures revealed outdated mocks and non-hex synthetic hashes; both were corrected rather than reported as passes.
- First [GREEN Windows CI 44451255411](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44451255411) at `88a6c200`: **496 Python passed (16 warnings), 42 JavaScript passed (0 failures/TODO)**. Added follow-up bounded same-hash retry for unknown titles and increased per-title hash density from 16x16 to 32x32 after synthetic differences showed that 16x16 could miss small title changes. Additional synthetic hash/retry regressions committed; [latest code CI 44451774631](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44451774631) at `655fbbcf` passed **498 Python (18 warnings) and 42 JS (0 failed/TODO)**. Documentation-head Actions must still be checked independently before calling final C3 CI green.
- This is offline code only: actual League title detection, OCR accuracy, C1 native diagnostic bands, 1080p/1440p DPI/window origin, 10 offers/30 cards, C4 presence/dialogue lifecycle, G1/G2/G4, A-FUNC.3/V1, Riot/licensing and final user-device acceptance remain OPEN. No full-game or private screenshots committed and no game actions automated. Do not request gameplay testing before C4 has a successful offline gate and a targeted final check plan.

## 2026-11-19 — Persistent cross-chat defect ledger (documentation only)

- User explicitly requested that **all previously observed errors be recorded permanently** so context changes do not erase them. Added `docs/OBSERVED_ISSUES_2026-11-19.md`: 14 PL observed gameplay/correctness issues, 10 UXL audit/UX/data issues, 4 OPS branch/config/test-process failures, release and native-device gates, with precise status per item. Entries preserve originally observed wrong offers, single-card reroll not updated, wrong physical slot order, B3 icon/HUD debug images, clipped C1 letters, wrapped OCR titles, initial false 2.1/10/reroll, stale Neeko/time/gold, `Not rated` catalog gap and user-approved quiet overlay requirement.
- Linked the ledger in `docs/TODO.md`, `docs/PROJECT_STATE.md`, `docs/CONTINUE_PROJECT.md`, `docs/IMPLEMENTATION_PHASES.md` and `.agents/skills/continue-aram-oracle/SKILL.md`; added explicit unchecked OBS-GATE-01…04. No gameplay source modification and no independent Windows acceptance claim. Current C2 draft PR #42 at `6fd745af` had final successful [Windows Actions 44448258244](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44448258244): 478 Python and 41 JS. This documentation commit needs its own final-head CI check.
- Preserve the user's instruction: do **not** request a new League session merely to test a partially corrected phase; complete C3/C4 and offline/CI gates first, then one scoped native test. Keep main unchanged.

## 2026-11-19 — C3 stacked PR merge-conflict reconciliation

- GitHub showed PR #43 in `mergeable_state: dirty`, because C3 diverged from the later C2 documentation-only `0f9a9d00` commit. Earlier C3 code CI [44451774631](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44451774631) passed at `655fbbcf`; neither the last C3 test/doc HEAD nor the empty checkpoint had a green run.
- Reconciled six shared handoff/backlog documents by retaining every C3 file and inserting the exact additional C2 ledger sections; incorporated the original `docs/OBSERVED_ISSUES_2026-11-19.md` blob unchanged. The integration commit has both C3 and C2 heads as parents; no OCR, watcher, API, JS, scoring, installer or `main` changes.
- **Validation at write time:** new documentation+test HEAD Windows Actions **pending**. Require a green workflow for the exact merge HEAD, and separately preserve the native Windows/League acceptance gate. C4 must be a new stacked draft phase only after this gate.

## 2026-11-19 — GitHub Actions runner recovery; M5/C4 read-only lifecycle in draft PR #44

- User identified exhausted GitHub Actions for the private repository and made the repository **public**. GitHub metadata confirmed public visibility. Re-ran C3 final HEAD `1759ddfa`: [Windows Actions 44457497062 attempt 3](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44457497062) assigned a runner and passed **499 Python (18 warnings), 42 JavaScript**. Earlier attempts had no steps/runner and did not test code.
- Created `feat/m5-c4-offer-lifecycle` from verified C3 HEAD; [draft PR #44](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/44) targets #43. Tests-first `7e655a2b`, [RED Windows 44519427451](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44519427451), failed as expected on missing `backend.collectors.offer_lifecycle`.
- Implementation `9bf60baf` adds pure offer lifecycle, REST/WS/poll `offer_state`, context-gated frontend panels and poll/DOM regressions. [GREEN Windows 44520166708](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44520166708): **513 Python (18 warnings), 44 JavaScript (0 failed/TODO)**, plus syntax checks. No automatic game input, scoring, native screenshots, installer or `main` changes.
- **C4b explicitly OPEN.** C3 title recognition provides positive visibility only. Absent/unreadable/occluded cards are ambiguous without independently verified negative/dialogue evidence. The watcher never emits `disappeared`; the server's compatibility path requires a trusted independently verified action and does not select a card. Await permissioned real negative/occlusion fixtures before implementing genuine automatic gone/dialogue classification. Full C1/M4 on-device, 1080p/DPI/negative screen origin, ten offers/thirty cards, source/privacy/security/Riot acceptance and final docs-head CI are still open.

## 2026-11-19 — M5/C4b continuation: provisional-frame safety and disabled calibrated absence gate

- Resumed existing [draft PR #44](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/44) on `feat/m5-c4-offer-lifecycle`, base C3 PR #43 (unchanged). Initial exact head `2a848bdb` had [Windows CI 44521112487](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44521112487): **513 Python, 44 JavaScript GREEN**.
- Tests-first `fb114f69`: added independent negative-evidence gate, multi-slot and animation/provisional-frame watcher, focus, window identity, backend transition and UI-collapse regressions (synthetic only). [Expected RED 44591814617](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44591814617) failed importing missing `backend.collectors.offer_visibility`.
- Code `193b3b15`: added pure `IndependentCue` / `VerifiedAbsenceGate`, per-slot pending state, watcher `transition` status and code-disabled independent visual hook, backend `offer_state` transition WS event and frontend immediate panel collapse. Initial [Windows Actions 44592581924](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44592581924) ran 526 passing Python tests but found one M4/B2 regression: focus recovery with no prior confirmed cards returned `unchanged` rather than `no_augments`. Corrected without weakening the B2 assertion.
- Fix `3d3386bb`, [Windows Actions 44592916994](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44592916994): **527 Python passed (18 warnings), 45 JS passed**, syntax checks passed. No game input or scorer/installer/main modification. Two additional calibrated dialogue/rejected-cue watcher tests and final docs-head CI must be verified separately.
- **Remain BLOCKED on native evidence:** No permissioned, privacy-reviewed independent absence/dialogue/animation marker or calibrated viewport is available. Production explicitly configures no observer/calibration; no automatic `disappeared` action, no inferred chosen card. Added `tests/fixtures/offer_visibility/README.md` as a contract with placeholder-only metadata, NOT fixture evidence. C4b full detection, M4/C1 real PNG accuracy, 1080p/DPI/negative origin, ten offers/thirty cards, Riot/licensing and security remain OPEN. Request no partial League playtest; one controlled native session after offline preparation. Keep PR draft and `main` untouched.

## 2026-11-19 — M5/C4c offer-session fencing, WS/REST and stale recommendation suppression

- User requested finishing C4b and C4c before any further **real League playtesting**. C4c was not previously a named subphase; defined narrowly as the offline end-to-end reliability/ordering gate in existing draft [PR #44](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/44), stacked on C3 #43. No new branch, no `main` merge.
- RED [Windows Actions 44597707446](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44597707446) at `53449d78`: seven Python failures for absent session-epoch methods and OCR-unavailable handling. Code `61f7b6fb` [GREEN 44598697737](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44598697737): **536 Python, 49 JS**.
- `GameState.offer_epoch` is incremented on match reset, new offer and confirmed closing/toggles; `set_ocr_enabled` resets previous watcher verification, `accept_manual_ocr` rejects inactive, disabled, pending-confirmation, mismatched generation/match and incomplete physical slot payloads. WS manual scan captures epoch before asynchronous OCR and checks again after it finishes; settings toggle broadcasts current `ocr_result` and ack to connected overlays.
- When Tesseract/OCR is unavailable during an eligible scan, the poller now explicitly emits `offer_state: suspended` rather than preserving `present`. WS and live updates carry match/offer generation; the frontend rejects late OCR packets, refuses ranked rows on uncertain/suspended/gone offers, clears old advice on provisional transitions, and never expands solely because level is due.
- RED [44599120576](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44599120576) at `3d8d84a0`: two synthetic tests proved that an in-flight automatic OCR read could repopulate the closed/toggled offer after the user changed state. Fixed with match + epoch recheck at the **end** of the blocking watcher call (`9b69f7ca`), [GREEN 44599437780](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44599437780): **538 Python, 49 JS**.
- RED [44599890225](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44599890225): four tests required REST manual scan to be a guarded async worker, rejecting off-window/stale captures without modifying picks and retaining C2 all-unknown slot truth. Code `cbe11922` implemented the async endpoint; [445? first REST code run 44600215688](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44600215688) ran **540 passing / 1 failing** because legacy M4/B3 privacy test still called the endpoint synchronously, without awaiting it. Updated only that test at `e6df3949`, preserving debug screenshot opt-in assertions and explicitly opening a mock offer before scanning. [Windows code GREEN 44600588843](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44600588843) at `e6df3949` then passed **541 Python/49 JavaScript (18 warnings, zero test failures)**. Final documentation-HEAD CI still required.
- **Native/end-of-development gates remain OPEN:** no approved independent non-title offer absence/dialogue marker in C4b, no real 1080p/DPI/focus/windowed/borderless/negative-origin matrix or ten offers/thirty cards ID truth. Added `docs/M5_FINAL_WINDOWS_ACCEPTANCE.md` as a single grouped campaign plan (not executed). Source/privacy/Riot release review remains open. No automatic augment/game action or speculative `disappeared`, no images committed.

## 2026-11-19 — D5a OCR dependency preflight (stacked draft PR #45)

- Confirmed C4 PR #44 remains draft, mergeable and based on C3 #43 at exact HEAD `41cb266f`. Its final-HEAD Windows [Actions 44601384009](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44601384009) passed. Branch `feat/d5a-ocr-readiness-preflight` is stacked directly on #44; `main` remains unchanged.
- Added D5a Python/Node tests FIRST at `f8a36a8f`: missing OCR Python dependencies, missing Tesseract executable, invalid `TESSERACT_PATH`, successful binary probe, bounded REST response, missing/reduced older status UI. [Expected RED 44639937927](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44639937927): five new Python failures on missing `readiness_status`; 541 existing Python tests still passed.
- Code `9b9fb570` adds `readiness_status()` to the existing OCR collector, preserves boolean `is_available()`, extends `GET /api/ocr/status` with fixed `reason` and `next_step`, and adds actionable setup text in existing pre-game Settings. Never exposes environment values, error messages or absolute paths in status responses; never downloads/installs anything.
- [GREEN code Actions 44640112417](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44640112417) at `9b9fb570`: **546 Python passed, 18 warnings; 51 JavaScript passed, zero failed; JS syntax checks passed**. Final documentation-HEAD Actions still requires a separate exact-SHA check.
- Only D5a **code/CI** is complete. D5a on-device install/configuration checks, D5b manual capture/diagnostics, D5c external desktop UX audit, D6 state controller, D7/D8 display/shop, native M4/M5 10 offers/30 cards, C4b independent negative marker calibration, release/privacy/Riot gates are OPEN. No League test requested, no automatic game actions, no `main` merge.

## 2026-11-20 — P0 user report: OCR installed but visible Mayhem augments not recognized

- User confirmed the desktop OCR dependency check succeeds, but actual League Augment offers remain unrecognized. This is **real on-device evidence of failure**, not of a known specific root cause. The tested local checkout SHA and current client screenshots/diagnostics are not available. Open [issue #46](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/issues/46) and PL-15. Avoid asking for more interim League matches.
- Branch `fix/p0-ocr-scan-stage-observability` on D5a #45, [draft PR #47](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/47). First tests-only commit `3d17e19e` [RED 44646740586](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44646740586) requires bounded stages from OCR dependency through focus/client capture, title geometry and C3 recognized/unidentified/verification states. Added two Node Settings diagnostic cases, no League capture.
- Initial implementation `40f4098c` had incorrectly placed stage assignments and did not pass CI. Repair `6ead14dd` exposed an existing-contract regression: treating empty injected OCR catalogs as no result blocked ten C3/B2 mocked watcher tests ([Windows failure 44647153397](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44647153397)). Correction `14ebfbf8` removed that behavioral guard; catalog state remains read-only on the status endpoint. [GREEN code Windows Actions 44647421372](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44647421372) passed **551 Python / 53 JavaScript** and syntax checks, with 30 nonblocking warnings.
- Bounded `last_scan_stage` and `ocr_scan_stage` event transitions include only enumerated codes. Existing `GET /api/ocr/status` gains safe fields `scan_window_open`, `scan_stage`, `catalog_available`; desktop Settings explains the last recorded stage, never displays arbitrary backend error text or captures private pixels. All original strict C2/C3 three physical slots, offer lifecycle, focus privacy, and C4c match/offer epoch fences remain unchanged.
- **IMPORTANT:** These diagnostics are not an OCR recognition fix or real Windows acceptance. Next use already-recorded local privacy-safe events and confirm the actual Windows branch/commit before applying further isolated fixes. Correct titles/positions and independent negative/dialogue markers still require future grouped native evidence. Final docs-head CI check pending; no `main` changes, no automatic game actions.

## 2026-11-20 — P0 offline prerequisite recovery (draft PR #48)

- Read the live `AGENTS.md`, continuity skill, project state/TODO/log/phases, issue ledger, native acceptance plan, issue #46 and draft PRs #44/#45/#47. Verified #47 final HEAD `77989a28e81e84be38b7beba9e505bf240524064` and [Actions 44647789526](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44647789526) succeeded (551 Python / 53 JavaScript). Repository is currently public. No `main` edits.
- A deterministic inspection found that `_load_augments()` returned a cached empty dict forever after source failure or an empty Mayhem response; an earlier build could have written `{}` for an unavailable patch. Added four synthetic-source tests in `tests/test_ocr_catalog_cache_p0.py`, then repaired the cache read/write in `backend/static_data/loader.py`. First code HEAD [Windows Actions 44651838770](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44651838770) SUCCESS. This is a confirmed code-path defect, not confirmed root cause of the user's Windows symptom.
- Independently, Settings preflight previously checked only the Tesseract executable. Added two deterministic tests for missing `eng` traineddata and language-probe failure, verified tests-only [RED Actions 44651963811](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44651963811). `backend/collectors/screen_ocr.py` now probes English language availability and emits only fixed safe reason/help; `frontend/settings.js` handles those codes. [GREEN code Actions 44652017201](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/44652017201) succeeded including Python regression, JavaScript interaction and syntax steps. Exact final docs-HEAD CI still pending at this documentation checkpoint.
- Existing per-slot C2 whole-title match threshold/margin, C3 two stable reads/reroll identity, C4 epoch/offer lifecycle, disabled independent absence observer, client-only/focused capture and screenshot opt-in remain unchanged. The local Windows checkout, `%LOCALAPPDATA%\\ARAMOracle\\logs\\events.jsonl`, actual scanned `eng` output, OCR crops, current patch IDs and layout evidence cannot be read from GitHub. Issue #46/PL-15 remains real device failure OPEN. Patch 26.23 may provide Maestro Headliner four-option offers, which MUST NOT use guessed three-slot geometry. No game was launched, no images/text persisted, no gameplay input, no native pass claim.

## 2026-11-22 — V1.2c native reroll failure / UI race RED→candidate GREEN / score lineage audit

- User-operated PP-OCRv4 preflight V12-N00 passed. One V12-N01 3-card offer was reportedly 3/3 physically correct and stable within six seconds. V12-N02 user confirmed **wrong named augment on first reroll**; centre and last rerolls reportedly read correctly. Initial offer displayed `Not Rated`. User decided to retain PP-OCRv4 as selected experimental OCR, with Tesseract fallback kept; no default promotion or merge.
- Source audit revealed a demonstrable **OCR message / OfferLedger update UI race**: after a verified reroll, `ocr_result` can precede full `update` with new ledger and rankings, and the frontend reused old `currentOffers` while phase already said detected.
- Created synthetic tests-only RED in `tests/js/overlay-messages.test.cjs` at `a1d55486e220e5931d29c95693a553694ad25902`, [Windows Actions #45066399248](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45066399248): 1 new JS regression FAIL expected, 78 existing JS PASS, 1,977 Python PASS / 27 SKIP, real PP-OCRv4 job PASS. New case requires hiding stale identity until current verified OCR and ledger agree, then reopening with fresh authoritative snapshot.
- Narrow frontend-only guard committed at `0b32d229ad6a2e12e3e7da12f715a4808521a0e5`; **GREEN status must be checked from exact Windows Actions**. No matcher threshold, OCR model, screenshot policy, temporal double-read, offer epoch, scoring, or League input changes. The observed native wrong-identity *root cause* remains UNPROVEN even if this race is fixed.
- Completed read-only [Mayhem scoring data audit](audits/MAYHEM_SCORE_DATA_AUDIT_2026-11-22.md), opened [scoring issue #84](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/issues/84). Champion model uses 172 hand-curated Data Dragon role-based profiles and 25 custom synergies; no measured global Mayhem strength. Augment models rely on CommunityDragon titles, Arena descriptions and limited keywords/overrides, 27 scaling IDs; score=None for unmodelled augments, and `Not Rated` conflates missing model and UI verification. Nominal 40/35/25 reweights to 58.3/41.7 with no empirical data. User's separate build symptom filed in #49 for later.
- After documentation edits, verify **both Windows Jobs on the exact final #83 SHA**, keep all PRs DRAFT and public privacy safe, no merge to main, no private screenshots/logs. V12-N02 original native FAIL and V12-N03..N10 remain open; no further gameplay requested before the offline gate.

## 2026-11-22 — V1.2c S1 — cross-offer stale OCR source candidates (draft #83)

- **User report:** second Gold offer displayed three wrong identities transiently before correcting; rerolls on that offer reportedly worked. Prismatic recognition >6s, widespread `Not Rated`, unconfirmed chosen augment (manual Alt+3), and repeated Berserker's Greaves -> `Unavailable` remain separately open. Device/game evidence shared only in conversation; no private photos, player info, OCR transcripts or local logs added to PUBLIC GitHub.
- **Source trace:** when `poll_tick` sees a *new* level-due offer while `scan_window_open` from the preceding unconfirmed offer remains true, the prior candidate lists and verified physical slot IDs were not cleared and C3 watcher wasn't reset. Previous `OfferLedger` entry stays awaiting manual confirmation, and this cannot safely be treated as an automatic pick.
- **Tests-only RED** `fbdb6b139cf6e8071657a971a66f9089af7565e5`: [Windows #45069484008](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45069484008) FAILED the expected test at `state.augment_choices == []` for new offer; 1,977 existing Python passed / 27 skipped, real PP-OCRv4 job passed.
- **First code candidate** `2f4bbaac237694da0cff4c847fd52e34f1a86204`: [Windows #45069782902](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45069782902) 2 unrelated regressions (first-offer occlusion / transition mocks) while 1,976 Python passed / 27 skipped; model job PASS. Repaired scope: **only when `prior_count > 0`** are previous OCR slots/candidates invalidated and active temporal watcher reset, preserving original first-offer recovery semantics; refined code SHA `bbd7d94679b5a85e542c46f02af27705039048bb`.
- **Pending gate:** verify all jobs and exact new final docs SHA. Even after synthetic GREEN, don't claim user-observed native new-Gold correction: old physical titles can still be re-read until independently distinguished. No changes to PP-OCRv4, title matcher 90/8, frame/focus, double-read, Riot score engine, auto-pick, item eligibility or `main`; draft stack and user-selected v4 opt-in retained. Future work remains #82 cross-offer native gate, #86 picked augment auto-capture, #84 scores, #49 builds and #85 four-card abstention.

## 2026-11-22 — V12-S1 next-due triple replay RED and bounded candidate (draft #83)

- Continued same V1.2c phase directly through connected GitHub, PR #83 stacked on #80→#78→#76. User requested completion here rather than a new chat. Private screenshots, player IDs, Windows paths and OCR strings stayed outside PUBLIC repository; `main` and all draft dependencies unchanged.
- Source repro: newly due level 7 can arrive while previous level 3 cards remain visible. Even after last code's candidate-list clearing and watcher reset, new independent C3 reads can reaccept the old triple. Added tests-only RED `2815896547568905338ef075503dbfafbac16eca`, observed [Windows #45070758546](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45070758546): 1 expected failed test due `offer_state='present'`, 1,978 earlier Python PASS/27 SKIP, independent pinned v4 job SUCCESS.
- Added a source-only match/offer-local **previous complete triple fence** in `backend/api/server.py`, rejecting identical/reordered old cards or incomplete fresh verification after a later due offer; include the manual OCR application path, preserve previous ledger and accepted picks, reset guard on match reset. Successful *distinct* full three-card OCR reads are still not proof of offer disappearance/new boundary, which remains open.
- First correction `0c0823cc1a0b099189bb1717b6d764e79fb7876e` failed [Windows #45071023594](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45071023594) due legacy first-offer synthetic packets without slots and a stale detected phase after suppressing an old triple. Added manual/reordered/partial synthetic regressions at `9f347b9a01d7b1c9e37898bc5607729446433c34`, then refined backend code at `38b91d704cbe47045c8e576c314e6d311b548556` to apply the fence only with a complete previous triple and downgrade suppressed output to `verifying`.
- **Refined code GREEN confirmed** on `38b91d704cbe47045c8e576c314e6d311b548556`: [Windows Actions #45071263478](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45071263478), 1,980 Python PASS / 27 SKIP, 79 JS PASS / 0 FAIL, all 3 syntax checks PASS, separate pinned real PP-OCRv4 job PASS. **Final complete code+docs SHA Windows Actions must still be verified** after these documentation edits; a code-only pass is not a final documentation pass. The last native user observation remains a FAIL (three transient wrong Gold names), repeat native acceptance not yet executed. PP-OCRv4 user-selected experimental opt-in, no matcher/temporal/focus/geometry/scoring/build/pick/release changes. Other P0 and policy gates remain #85/#86/#84/#49. No merge or `main` edits.

## 2026-11-22 — V1.2c distinct late-reroll offer-boundary guard (draft PR #83)

- User requested continuing in this chat. Inspected `AGENTS.md`, continuation skill, current state/TODO/log/architecture and live current PR #83 at `7ccec3653e8c97e79ff20a9436f110f5049d2d9e`; the complete #76→#78→#80→#83 stack remains DRAFT and unmerged. Source found the production offer absence detector deliberately disabled; title-crop teal hue shadow-only and **not** independent visual disappearance evidence. A new level means only due/eligibility, even if C3 two-read OCR yields three different card titles.
- Added tests-only RED `ad50e6c83b78418b852f185afeb865e89da17061`, [Windows #45073811287](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45073811287) one expected fail: a changed triple was incorrectly accepted as level-7 `present` while prior level-3 offer was still `awaiting_confirm`; 1,980 earlier Python PASS / 27 SKIP. Source-level repro is **not** proof that this was the exact cause of the user's prior transient wrong Gold names.
- Backend-only fix `636fbbd70df2a581875fb3b89980e62dd2c586fb` protects `accept_new_due_slot_identity`: for any second/later offer, no OCR candidate may attach while any earlier ledger offer remains unresolved. This also covers manual scan and previous triple/no-known-triple cases; a late authentic prior confirmation allows continued later-offer recognition. Regression adjustment `39cc1edd7ccfc42cc9042639b7d04ac11ec5c02d` tests prior-late confirmation and new different triple. [Windows code GREEN #45074067687](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45074067687): **1,981 Python PASS / 27 SKIP, 79 JS PASS / 0 FAIL, 3 syntax checks, independent real PP-OCRv4 SUCCESS**.
- Created [boundary source/acceptance protocol](plans/ARAM_OCR_V12_BOUNDARY_EVIDENCE.md) and checkpointed TODO/state/log. **Final documentation HEAD** Windows Actions verification must still be observed. Source guard is a deliberate fail-closed interim with a serious functional drawback: since automatic actual picked-augment confirmation is not available, later offers can remain hidden pending #86. This is **not** a finished full overlay. Independent visual offer closure requires genuine local-only calibration and cannot be inferred from OCR hash/level/absence. No native retest performed. #82 STOP remains; #85 four-card, #84 score coverage, #49 item build remain OPEN.
- No change to PP-OCRv4 engine choice/90-8 matcher/two-read/title geometry/capture/match epoch/Riot-sensitive scoring, no user-input automation or unapproved data capture, no private screenshots/logs/player info in PUBLIC GitHub, no merge, no `main` modifications.

## 2026-11-22 — F5.1 provider-neutral verified picked augment contract (#86, draft #87)

- User requested advancing after V1.2c. Opened `feat/verified-picked-augment-contract-20261122` and [draft PR #87](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/87) directly above #83 (`234e93421c835db461177b73fe7fd76349913c59`) → #80 → #78 → #76; all drafts and unmerged. `main` unchanged. PUBLIC repo remains intentionally public; no private screenshots/raw OCR/player IDs/secret/local paths committed.
- Investigated official Overwolf GEP and Riot docs: ARAM Mayhem `picked_augment` and available `augments` are documented since GEP v299.0, but electron/native payload samples differ and match/offer/event ID, source timestamp and canonical catalog mapping are NOT verified in the user runtime. Riot LCDA has no documented equivalent picked event. OW requires full app approval and Riot compliance; no private/faceless OW bridges. No live Overwolf integration attempted.
- Created immutable `backend/workflow/picked_augment.py:PickedAugmentEvidence`, `OfferLedger.confirm_verified_external` with empty-by-default approved source allowlist, verified/source freshness/match/offer/epoch/catalog ID gates, duplicate event idempotence and rejection of replay/conflict or closed offers. `backend/api/server.py:_apply_approved_pick_evidence` is internal only (no HTTP/WS endpoint) and synchronizes confirmed augment IDs into existing build/synergy pipeline on the next normal poll; source is entirely synthetic in tests. Existing confirmed-latest lifecycle closes advice without granting the OCR permission to guess picks; method diagnostics use `automatic`, never raw event fields.
- Tests-only RED `40349a5888782e7a4ebc77aeb9c4cb3299e65454` [Windows #45075336902](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45075336902): 4 new expected failures (missing module), 1,981 old Python PASS/27 SKIP, real v4 PASS. First candidate `6c558ef16fccf1066a5953071668d80f38442493` [Windows #45075698805](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45075698805) found 2 errors only in synthetic fixture epoch argument and mock serialization (1,985 Python PASS, real v4 PASS); corrected in `60ccae3638b114a7e853620e2f9ec42881945c27`. [Windows CODE GREEN #45075894510](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45075894510): **1,987 Python PASS / 27 SKIP, 79 JavaScript PASS / 0 FAIL, three syntax checks and pinned real PP-OCRv4 job PASS**.
- Created [F5 source and architecture gate](plans/F5_VERIFIED_AUTO_PICK_SOURCE_2026-11-22.md), updated state/TODO/log. **Exact docs-final SHA Actions requires independent verification** after the final documentation commit. **No actual live event source exists** and no Windows game pick was automatically recorded: native/no-Alt+3 acceptance is BLOCKED; prioritize permitted provider approval/validation, then real adapter, replay guards and native tests. #82/#84/#85/#49 remain open and separate; PP-OCRv4 stays user-selected experimental, no default promotion, PR merge or main modifications.

## 2026-11-22 — F5.2 standalone shadow candidate (draft #88)

- User requested full continuation without asking for a game or new-chat prompt. Verified parent draft #87 exact SHA `24308e921a4ee82b04b43764a22a4b24941ef02c` and live Actions #45076278416 GREEN. Created `feat/standalone-pick-evidence-shadow-20261122` and [draft PR #88](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/88) directly on #87, preserving draft #83→#80→#78→#76 and `main`.
- Researched current Riot/Overwolf docs; ARAM Mayhem `picked_augment` GEP 299+ is real in an OW app, **not** a standalone Riot LCDA event. OW apps require Riot/OW approval and from **2026-11-01** ads/subscription monetization for distribution. Full OW migration is not automatically approved; private relay disallowed. Public MIT-declared `zp96-cmd/mayhem-overlay` infers picks from hover + 2 OCR misses; used **conceptually only**, no copied code; this evidence is too weak for reliable automatic pick. Native user-visible selected card and independently verified acquisition preferred, subject to calibration.
- Tests-only RED `fde947887b2109e461e73e09d95ddf572003079f`, [Windows #45077582489](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45077582489), expected missing module failure; old Python regression and real PP-OCRv4 job unaffected. Implemented standalone *unverified candidate-only* gate `backend/collectors/standalone_pick_candidate.py` `8b7457ad4e0f0a4c71ca4537ea951682249a6541`, corrected click-id regexp `97ef0da81f2e369ffacc76f9b679a2a8d18aa95c`. It requires a reviewed full-card click rectangle, a real permitted left-button press, independently calibrated 3-frame panel absence, three C3-verified slot IDs and current League foreground/window/match/epoch; rejects ambiguous/focus/expired/4-card paths; emits `verified=False` candidates that #87's OfferLedger refuses as proven picks. NO Windows mouse hook, screenshot capture, live provider, HTTP bridge or game input added.
- [Windows CODE GREEN #45077810931](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45077810931): 1,996 Python PASS / 27 SKIP, 79 JavaScript PASS / 0 FAIL, 3 syntax checks, separate real PP-OCRv4 job PASS. Updated [full F5.2 local calibration protocol](plans/F5_STANDALONE_PICK_CALIBRATION_2026-11-22.md) and F5 source plan. **Verify exact final docs HEAD Windows Actions after these commits** before final CI claim; no native League play or picked augment recorded.
- **BLOCKED / native NOT TESTED:** independent *positive acquired augment ID* evidence and reviewed real click/visual calibrations absent; no automatic confirmed augment or adapted build in real game yet, no normal no-Alt+3 flow. Keep native #82, scores #84, 4-card #85 and boots build #49 open. All PRs drafts, `main` untouched, PUBLIC repo contains no private game images/OCR/mouse trails/identities.

## 2026-11-22 — F2/4C-01 independent card count proof contract (draft #92)

- Verified repo PUBLIC, draft parent #88 head `f7b857d36c8cac775fc06db073b0217646d67e9e`, [Windows #45078091608](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45078091608) SUCCESS; all parent #87/#83/#80/#78/#76 remain open drafts. Created `fix/f2-card-count-proof-20261122` directly on #88 and [draft #92](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/92), without merges or main changes.
- Source-proven boundary: the existing `ScreenWatcher.check` uses fixed three-card physical title crops without an independent 3/4 layout count. New tests-only `ee31ee324288820f2be55f641e9464d1a1c23ea6` produced [expected RED #45083202170](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45083202170): import error for missing gate module; pinned model job PASS.
- Pure, disabled-until-approved `backend/collectors/offer_card_count.py` added at `ba938fa509018a6d5089fecf301bf94ec8590492` plus synthetic `tests/test_offer_card_count_f2.py`: a two-independent-frame 3-card proof, immediate 4-card abstention and reset on bad focus, replay, wrong source/calibration/window/match/offer epoch, time, invalid count. No Windows-specific hooks, raw captures, personal data, OCR text, gameplay input, runtime observer or selected-ID claim.
- First [candidate Windows #45083336616](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45083336616): **1 new fixture FAIL, 2,018 PASS / 27 SKIP**, PP-OCRv4 job PASS. The fixture incorrectly expected 3-card approval immediately after a duplicated/replayed frame; the correct safety contract resets and requires two fresh frames. Updated test-only expectation at `67438f1f5c9f0d473b22c645c24aaec6539243ca` and started [corrected retest #45083507832](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45083507832); outcome must be confirmed from live Actions.
- No real independent 3/4-card layout source is calibrated or wired into `ScreenWatcher`. Production wrong identity on actual four cards remains **UNRESOLVED / NATIVE NOT TESTED**; issue #85 P0 STOP. #82 wrong transient names, #86 verified automatic chosen-ID acquisition, #84 `Not Rated` / score coverage, #49 ineligible boots/build remain OPEN. PP-OCRv4 remains experimental opt-in. Do not ask for another League game until offline source and regression gates justify it.

## 2026-11-22 — F3/#84 scaling-only Mayhem model visibility (draft #93)

- Inspected live #84 source audit, `backend/engine/augment_rating.py`, `scoring.py`, `ranker.py`, `backend/static_data/loader.py` and `data/augments/scaling.json` (existing curated positive direct/alias effects); source-proven missing signal: `AugmentData.modelled` only considers its 12-stat vector, so scaling-only models were unreachable in real `rate_augment` and `AugmentRecommendation.modelled` despite valid model specs in `score_augment`. No proof this explains every user-observed Not Rated card.
- Created branch `fix/f3-scaling-only-augment-model-20261122` on exact current draft #92 docs HEAD `78dd788c0719aeaf885413996903c9a78c2ae644`, [draft PR #93](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/93), preserving all parent draft PRs and `main`.
- Test-only `813a8a00f94a466545ff85d7759fd4a6fa5763f6` [Windows RED #45083932235](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45083932235): three precise new failures (`None` rating for valid scaling-only, model count 1 not 2, missing scaling-only report); 2,021 previous Python passed/27 skipped; pinned PP-OCRv4 job passed. No real game samples used.
- Minimal four-file change at `10d904734d70aa4d04540f61288680fd38936910` adds a validated nonzero-scaling model predicate shared by rating, ranker and coverage report; reports Silver/Gold/Prismatic total/modelled/unmodelled and scaling_only, keeps old provenance totals and 0–10 heuristic/reroll constraints. Existing zero-vector cache field deliberately remains vector-only, distinguish from effective model evidence. [Windows CODE GREEN #45084119508](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45084119508): **2,024 Python PASS/27 SKIP, 79 JS PASS/0 FAIL, three JS syntax PASS, 35 real pinned-v4 PASS**.
- Still **NOT TESTED**: actual current-patch catalog coverage numbers, real user's card identities, validity of current heuristic rank vs external holdout/Mayhem balance, frontend distinct unavailable reasons, champion identity, native item eligibility, dynamic auto-pick, Riot distribution policy. Parent #92 has a pure 3/4-card evidence gate but NO approved producer/runtime wiring; real four-card issue #85 remains OPEN. No direct user Windows request while offline issues remain. New docs HEAD requires its own Actions SUCCESS; no merges or public personal data.

## 2026-11-22 — F3/#84 overlay unrated reason separation (draft #94)

- Starting from exact code+docs draft #93 head `af25dfa281a55c55f917c1b618fec67098d5d6fe` (Windows [#45084332957](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45084332957) SUCCESS, 2,024 Python/79 JS/35 pinned v4), created `fix/f3-unrated-reason-labels-20261122` and [draft #94](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/94), with all parent draft PRs and `main` untouched.
- Source-reviewed UI `frontend/app.js::renderRecommendations`: one generic `Not rated` string used for four materially different missing-score cases. App already suppresses offer advice during OCR stale/transition via existing `offerCanOpen`, so the fix does not weaken that gate or add new in-game noise. Test-only `27c2705d399bacdda390bf65de0725978088532c`, [Windows RED #45084452541](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45084452541): **new JS reason-label assertion fails as expected, 79 other JS pass; 2,024 Python pass/27 skip, real pinned-v4 job success**.
- Minimal two-file code/fixture commit `0677f25959f5f0a7514966565c2615f3c74f80fa` distinguishes: explicitly unmodelled known ID → `No model`; existing rec but nonfinite/missing score → `Rating unavailable`; known verified ID without rec → `No rating data`; unknown title → `Title unverified`. Existing numeric rating, offer visibility, score confidence and reroll logic unchanged. Code-head [Windows #45084634341](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45084634341) must be checked; separate final docs-head Actions mandatory.
- No real user game capture or Mayhem catalog benchmark was used. This fixes source-controlled error semantics, **NOT** confirmed historical user-specific Not Rated incidents, neither four-card visual calibration nor actual selected augment. #84/#85/#82/#86/#49 remain OPEN. PP-OCRv4 not promoted, no merges or public sensitive data.

## 2026-11-23 — F2/4C-02 watcher card-count gate (draft #95)

- Verified current PUBLIC repository, draft #94 head `6f2cb582ef1561995a7bfb76f449f6f36728b544` with [Windows #45084699766](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45084699766) successful on a re-run, and all nested parents draft/unmerged. Created `fix/f2-layout-gate-watcher-shadow-20261123` and [draft PR #95](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/95), directly based on #94. No `main` edits.
- Confirmed `ScreenWatcher.check` always called `crop_title_slots` on three fixed rectangles and on a second frame used C3 OCR without any card-count evidence. A separately approved pure count gate already existed in #92 but had no consumer. Added [tests-only RED #45104767842](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45104767842) at `609ad49cf06a93aa7e4fa7d6da7a62a890cbd4eb`: 7 expected new TypeError failures, 2,024 old Python pass/27 skip, independent real-v4 job passed.
- Implemented optional `card_count_observer` with approved calibration and explicit match/epoch scope in `backend/collectors/screen_ocr.py`. On injected, independently verified A3 frames: 3 requires positive count proof before OCR, a 4/unknown layout aborts OCR before publishing; second burst frame is rechecked to catch a mid-transition four-card panel. Capture and reset failures invalidate count. No new capture, mouse input, game memory, paths, raw OCR, screenshots or changed 90/8 matcher. The production `ScreenWatcher()` still has neither source nor approval and is NOT protected against real four-card offers.
- `8d5ab63004bcc561412ac76c6032e5e67c8ee4ea` [Windows #45105016900](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45105016900) succeeded: **2,031 Python / 27 skipped, 80 JS, 35 real pinned PP-OCRv4 passed**. Follow-up `5f614e823073c5bb4e067370070394a5f917db7f` clears accepted three-slot history upon layout ambiguity, resets then suspends temporal C3 to require fresh positive re-verification, and adds 3→4→3 replay test. [Windows #45105136869](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45105136869) first attempt: known intermittent F1 LCDA TimeoutError, 2,031 other Python pass/27 skip, real-v4 PASS; requested rerun of failed job on same SHA. Final result must be independently verified; no native user game/test was conducted.
- Remaining gates: independent calibrated source with real user-private evidence, four-slot title and reroll geometry, explicit match/epoch watcher wiring in production, auto-picked ID (#86), latency (#82), patch model quality (#84), verified Mayhem item and dynamic build (#49). No PP-OCRv4 default promotion, public private sample upload, or merge. Full documentation-head Actions remains a separate gate.

## 2026-11-23 — F3/I1 item shop eligibility policy, tests-first (draft #96)

- Confirmed parent draft #95, final `6b43b46cb3633f583186640aad172c4bc395dd9f` [Windows #45105476997](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45105476997) SUCCESS (2,032 Python pass, 27 skip, 80 JS pass, 35 pinned real PP-OCRv4 pass). Opened `fix/f3-item-eligibility-proof-20261123`, [draft #96](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/96) directly on #95. PUBLIC repository stays PUBLIC, `main` unchanged, no merges.
- Reviewed live #49 and archived full 480-item 16.23.1 two-source fixtures. Confirmed `226668` Ultra Hydra already classed `augment_reward` and excluded in current code; cannot claim prior user's observed `Unavailable` case resolved or duplicated. Independently source-proven defect: `requiredBuffCurrencyCost` was not checked, allowing a synthetic value 1 with empty name to pass as normal final; exclusion-only override requirement was not enforced.
- RED `202d5fb37976ea64e83efc2f392f47ab457d6d52` [Windows #45113796229](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45113796229): 12 new expected FAIL, 2,033 earlier Python pass / 27 skip, pinned real-v4 model passed. Wrote fail-closed cost type/zero check and no-positive-override rule at `918715908cd31bdfc3905ced119afb2738a5b40b`. [Windows #45113996804](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45113996804) first code candidate: 1 existing B5 synthetic fixture failed because its manually generated CommunityDragon record omitted cost proof; 2,044 other Python PASS / 27 SKIP, real-v4 PASS.
- Added old cached-policy negative test and full `Pipeline` exclusion regression in `3d77750d531b24184610150432248de1ad15e7e7`; bumped policy from v2 to v3 at `a7cdfcbc08d7571e74d76616feedb02e72e4ed66`, preventing stale verified cache reuse; added explicit zero-cost CDragon B5 fixture field at `ee1a8f07d81dba9985412869781b91a2817a9702`. Subsequent Windows runs [#45114107172](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45114107172), [#45114127966](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45114127966), [#45114200935](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45114200935) need independent results verification before marking code GREEN.
- No native League session, private screenshots, player data or hidden APIs used. No automatic pick / build input inference / PP-OCRv4 promotion; remaining #49 game-mode-specific entitlement and actual per-patch shop verification, #85, #82, #86 and #84 are OPEN. Must verify this new docs-inclusive SHA on both Windows jobs.

### 2026-11-23 F3/I1 offline code GREEN verified

- Corrected both synthetic B5 fixtures to include current policy `item_pool_v3` and explicit zero currency prerequisite; no reduction of production fail-closed checks. `ee1a8f07d81dba9985412869781b91a2817a9702` [Windows #45114200935](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45114200935) first attempt had one remaining B5 cache fixture still tagged v2, **2,045** other Python PASS / 27 SKIP; real-v4 job PASS. Fixed last B5 cached-policy fixture at `add0cdab0820ca2a9571bc5840277bb544aec483`.
- [Windows #45114368288](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45114368288) at that exact code+previous-docs SHA **SUCCESS first attempt**: **2,046 Python PASS / 27 SKIP / 53 warnings; 80 JavaScript PASS / 0 FAIL; three syntax checks; 35 real pinned PP-OCRv4 PASS / 2 warnings**. The new final documentation SHA needs its own run, and no real Mayhem shop/quest validation has been performed. #49 remains OPEN; continue in small phases without merging.

## 2026-11-23 — F3/I2a blocked inventory UI, draft #97

- Reverified #96 `500ec4c0bd4a0066f1865e4002f86aeac72c8e35`, [Windows #45114592304](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45114592304) SUCCESS (2,046 Python/80 JS/35 pinned real-v4). Opened [draft #97](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/97) directly on #96, leaving `main` unchanged.
- Source-audited `backend/engine/build_suggester.py`, `backend/engine/inventory.py`, `backend/api/server.py::_serialize_result`, `frontend/app.js::renderBuild`, B3 test suite. The backend intentionally keeps a planned `next_item_id` even when `slot_blocked=true`, because the physical inventory has six unrelated components, with no verified recipe consumption; UI was still saying `BUY NEXT` and presenting impossible next-buy advice. This is a truthful presentation contract defect, not proof of native Mayhem item entitlement.
- Tests-only `6838a6c9eb1accd1dd80c3237b53cfe1bcb7a2af`, [Windows RED #45116128768](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45116128768): one new expected JS assertion FAIL (`Next: Synthetic Item (0g)` vs blocked), 80 old JS pass, 2,046 Python pass/27 skip, 35 pinned real-v4 pass. `frontend/app.js` minimal UI correction at `5bd3af9fe2a8bab27d5f079b713ffaf649378f53`, [Windows GREEN #45116384034](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45116384034) SUCCESS: 2,046 Python PASS / 27 SKIP, 81 JS PASS / 0 FAIL, 35 pinned real-v4 PASS. No backend rank, item pool or selected augment behavior changed.
- Final documentation-inclusive SHA requires a separate Windows run. No native user Windows playtest, no private images/logs or personal data in GitHub; Riot/PP-OCRv4 opt-in preserved. Next safe testable subphase F3/I2b checks mismatch between raw owned item IDs and canonical full-build IDs before adding any new shop inference. #49 remains OPEN, as do #82/#85/#86/#84.

## 2026-11-23 — F3/I2b actual acquired item name and canonical build occupancy (draft #98)

- Rechecked direct draft #97 final `e511e1fd21b504dccc6481f7ed578e43e671b065` and [Windows #45116666217](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45116666217) SUCCESS, 2,046 Python pass / 27 skip, 81 JS pass, pinned v4 35 pass. Opened [draft #98](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/98), preserving #97→#96→#95→#94→#93→#92→#88→#87→#83→#80→#78→#76 and unchanged `main`.
- Inspected `StaticData.canonical_item_id`, `build_inventory`, `suggest_build`, `_serialize_result` and real `frontend/app.js` DOM test harness. A patch-matched CDragon `specialRecipe` proves a synthetic source-backed `3040` Seraph's Embrace raw item is normalized as `3003` Archangel's Staff shop family; existing frontend purchased comparison was raw-ID-only while full build was canonical, causing an already acquired item to render `Planned`.
- Tests-only `72590122eda5d6710626dc51979187d5e15490d2`, [Windows RED #45116987946](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45116987946): B3 Python new expected `AttributeError` (`owned_build_ids` missing), 2,046 other Python PASS/27 SKIP, real-v4 PASS; JS new test was not reached before test job failed.
- Code `f708582b8d969604dd4a59d1eff454a8890b1256`: adds `owned_build_ids`/`owned_build_names` in data model, computes them from verified `Inventory.finals` and observed raw item data without new eligibility heuristics, serializes alongside original raw `purchased_items`, and shows genuine owned item display names in frontend when canonical ID is used. Legacy payload remains supported. [Windows GREEN #45117176569](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45117176569) SUCCESS: **2,047 Python PASS/27 SKIP; 82 JS PASS/0 FAIL; 3 syntax PASS; pinned real PP-OCRv4 35 PASS**.
- No native user Windows/League holdout, no private data in public repo, no item-shop or automatic augment entitlement inference, no PP-OCRv4 promotion. #49 remains open along with #82/#85/#86/#84. This docs-head requires its own exact-SHA Actions result before any phase closure.

## 2026-11-23 — F1/CI-01 Windows LCDA test reliability (draft #99)

- Verified #98 final `dcd7e9124c8656b721b379864456bead5194cfd0` and [Windows #45117471084](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45117471084) SUCCESS first attempt: 2,047 Python/27 skipped, 82 JS, pinned real-v4 35. Created direct stacked [draft #99](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/99) `test/f1-lcda-scheduler-independent-20261123` preserving all previous draft branches and `main`.
- Investigated repeat Windows LCDA F1 test-only race: `time.sleep(0.15)` in worker plus an async 20ms heartbeat with a strict 100ms `asyncio.wait_for` deadline. First runs of [#45105136869](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45105136869) and [#45084699766](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45084699766) had one LCDA `TimeoutError` then same-SHA rerun success. We cannot prove scheduler contention was their sole cause.
- Updated only `tests/test_match_lifecycle_f1.py` at `2fc26faa2278a57dfad51e1895f2b2ee50077563`: event-controlled blocking worker, assert different thread, wait for worker start, run independent async heartbeat while worker held, assert tick remains pending, release in `finally`, await completion. Removes arbitrary wall-clock performance race, retains deadlock bounds. No product data or runtime source changes; it does not measure real user client CPU/RSS/FPS responsiveness.
- [Windows code-head #45117811383](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45117811383) at this exact SHA **SUCCESS first attempt**: 2,047 Python PASS/27 SKIP, 82 JS PASS/0 FAIL, 3 syntax checks, pinned real-v4 35 PASS. New docs-inclusive SHA must independently pass both Windows jobs, with current status appended to PR after completion.
- Prior offline code PRs #96, #97, #98 are individually docs-head GREEN, but full product still blocked from native/release validation for four-card source #85, auto-pick #86, OCR V1.2c native #82, current Mayhem item entitlements/shop #49 and score quality/Riot #84. Preserve PUBLIC repo privacy and no merges.

## 2026-11-23 — F3/I2c truthful unavailable next-item causes (draft #100)

- Reverified parent #99 final `e0a7a4b7aef3abae09f58accd6c9baf255ab6107`, [Windows #45118105765](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45118105765) SUCCESS (2,047 Python PASS/27 SKIP, 82 JS PASS, 35 pinned real-v4). Created [draft #100](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/100) directly on #99, preserving all upstream drafts and unchanged `main`.
- Reviewed `Pipeline` and `build_suggester` fail-closed `build_unavailable_reason` values, their serializer and actual frontend `renderBuild`. Frontend previously collapsed a missing verified item catalog, unrecognized inventory and unresolved recipe into `Next: unavailable`; no proof these are shop-stock decisions. Added actual renderer fixture for supported reason codes plus unknown fallback, without hardcoding shop-open source or any unsupported title.
- Tests-only RED `496483fe0ce1e23390b8aeda03a06459f8649f81`, [Windows #45118467188](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45118467188): **one expected new JS FAIL** (`Next: unavailable` vs `Item catalog unverified`), 82 previous JS PASS, 2,047 Python PASS/27 SKIP, pinned v4 PASS.
- Code `bb11aa4b727bf97a829fe5885bd8ee668ecf7afb` restricts the displayed message to `item_availability_unknown`/`item_pool_unverified`, `inventory_unknown`, `item_recipe_unknown`; unknown codes must not be guessed. [Windows GREEN #45118510600](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45118510600) SUCCESS first attempt: **2,047 Python PASS / 27 SKIP, 83 JS PASS / 0 FAIL, 35 real pinned PP-OCRv4 PASS**, three JS syntax checks PASS.
- This final docs-inclusive SHA requires its own Windows Actions. The issue #49 native real game report remains unresolved; independent Mayhem shop, four-card detector, actual picked augment and current patch score evidence still blocked. PP-OCRv4 remains opt-in; no private captures/IDs/credentials or merges in PUBLIC repo.

## 2026-11-23 — F3/I2d completed-build wording, independently verified (draft #102)

- Read live draft chain #96–#100 and their CI evidence. Closed redundant new draft #101 without merge because #97 had already implemented slot-blocked UI correctly; preserved upstream branches and PUBLIC `main` (no merge). Created `fix/f3-completed-build-status-20261123`, draft [PR #102](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/102) directly on #100.
- Source audit: after an actually completed six-item build (including boots), no `next_item_id` was emitted and frontend printed misleading `Next: unavailable`. Added two JS DOM tests for **all six purchased** vs **partial**, **blocked**, **unverified inventory**, **short build**, and explicit canonical owned IDs. Tests-only `4b8b613804e2838fbd2b25a65c6427f4b8dd6dc3` [Windows #45170011854](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45170011854): one expected new JavaScript FAIL, 84 old JS PASS; 2,047 Python PASS /27 SKIP, 35 real pinned PP-OCRv4 PASS.
- Minimal `frontend/app.js::renderBuild` repair `ad7e2eae42c487719ecf39fa2f8a4c15bbe132de`: `Build complete` only when exactly six distinct planned final IDs have observed purchased/raw or supported canonical-owned evidence, no next/blocked/source-error. [Windows #45170378046](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45170378046) **SUCCESS first attempt**: 2,047 Python PASS /27 SKIP, 85 JS PASS /0 FAIL, JS syntax checks, 35 real pinned-v4 PASS. Documentation-head CI will be checked separately; code-green is not native Mayhem pass.
- Still blocked #49 quest-conditioned Mayhem item purchase and original user unavailable boots symptom, #85 independent 3/4 visual layout and 4-title geometry, #86 actual acquired augment source, #82 real current-patch OCR accuracy/performance, #84 source-calibrated Riot-safe scores, user Windows native tests and installer release. No player/private samples, credentials or gameplay automation committed.

## 2026-11-23 — Full build retains recommendations, Stat Anvil fit and new global tier-ranking request

- User clarified desired sequence: after six item slots remain helpful—consider evidenced boots replacement by movement speed if beneficial, then advise which stats are most advantageous in Stat Anvil choices; when the user **buys an Anvil** and its cards appear, use OCR to read *actual current choices*, score them like augments and highlight the best, disappearing after close. Additional decision: adaptive per-champion augment leaderboard of full modelled roster with numeric score 0–10, contextual OP/S/A/B/C/D/E grade and explicit comparable rank/denominator even if two scores round to same tenth; score confidence, tie and same-rarity comparability must be honest. Added pending scoped #84 tasks and riot/native gates in TODO. A static-only guide is not a substitute for actual popup detection.
- Draft [#103](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/103) child of [#102](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/pull/102); parent docs SHA `ba01f8fa81f399c59044959dfd384af936ef353d` [Windows #45170886169](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45170886169) **SUCCESS** with 2,047 Python /27 skip, 85 JS,35 real-v4. Intentionally PUBLIC repo, no merges.
- RED tests-only `88e4b2c49aac0eb62f302a57f910d8b11d862976` Windows [#45171774893](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45171774893): six new expected Python FAIL while 2,047 old Python PASS and 35 real-v4 PASS. Added pure conservative source-gated `anvil_priorities`, `BuildState` and `PipelineResult` fields, pipeline all-Stat-Anvil exact 3-candidate rating and ambiguity abstention, server serialization at `62cddb56263abf265986d809438bb8c5b9c2532a` Windows [#45172109282](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45172109282) SUCCESS: 2,053 Python PASS/27 SKIP, 85 JS PASS, 35 pinned real-v4 PASS.
- Extended Python and real frontend DOM tests-only `333bd91c8f818d72b703fd807411a0f8b08e4d6d` Windows [#45172429211](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45172429211): 2,054 Python PASS/27 SKIP; 2 expected new JS FAIL, 85 prior JS PASS; real-v4 PASS. UI implementation `6393cb6943479716aa33b0897ba6bd9e5f8b4322` Windows [#45172627390](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45172627390) **SUCCESS first attempt**: 2,054 Python PASS /27 SKIP, 87 JS PASS/0 FAIL, 35 real PP-OCRv4 PASS. Boot swap is displayed first and stat priorities second. All-Anvil three-slot ratings only when current ledger + OCR epoch is verified, stale/mixed never scored; no unverified purchased-popup detector.
- No real league game/Anvil screenshots, no new native per-purchase trigger or four-card layout, no real per-stat Anvil coverage proof, no acquired augment auto source; no latency/holdout or Riot app approval. Documentation commit requires independently checked Windows Actions before marked complete. #49/#82/#84/#85/#86 and installer/release remain OPEN.

## 2026-11-23 — Independent Claude audit briefing and full product contract captured

- User requests **saving all relevant requirements in GitHub** and a complete copy/paste Claude review prompt to audit software/score/math/data and deliver prioritized evidence-based fixes. Not a request to declare Claude already ran or to merge PRs. Existing #103 exact docs SHA `5c8d819ce6c14bff1b7ecf444c271b40fc2f7ce0` passed [Windows Actions #45173379783](https://github.com/francisco-fuzeiro/aram-mayhem-overlay/actions/runs/45173379783) first attempt (2,054 Python PASS/27 SKIP, 87 JS PASS, 35 real pinned-v4 PASS). Main `ebc24c25937e4eeeff4000ea8d08d71d54f00bd0` unchanged; #103 draft on #102 and earlier draft chain.
- Added `docs/plans/ADAPTIVE_SCORING_ANVILS_PRODUCT_CONTRACT_2026-11-23.md`: full roster per champion/context, numeric score + calibrated grade + meaningful tied ranking/denominator, patch/rarity/coverage/uncertainty; bought Stat Anvil popup at *any* inventory stage, actual OCR options only, full-build boots MS swap then stats; contextual, unobtrusive in-game display. New specs are **not equivalent to passing code**.
- Added `docs/audits/CLAUDE_FULL_REVIEW_BRIEF_2026-11-23.md` with scoped read-only source inspections, code paths/math, five open P0/P1 issues, Riot/data license and native Windows acceptance questions and structured report requirements. Added `docs/audits/UX_AUDIT_SOURCE_NOTES_2026-11-23.md` as text-only summary of project-provided historic screenshot audit, excluding private screen pixels and web media placeholders. No AI Claude review result exists yet.
- Linked documents from PROJECT_STATE/TODO and prepare pointer comment to #84 and #49. New audit docs-only commits require exact new final Windows gate; do not claim native popup triggered, OCR right, physical 4 cards supported, picked ID automatic or global tier/rank implemented.

## 2026-11-23 — Local 10-player Mayhem history and impact metric (draft #108)

- Owner approved importing local LCU Mayhem history for all 10 players. New local
  `participants` table (salted local game key, no names/PUUIDs/summoner/match IDs,
  never submitted); remakes skipped; existing own-game import unchanged.
- `backend/tierdb/impact.py`: per game z(damage/min) + z(heal+shield/min) against
  the champion's own baseline, summed, no role labels (owner refinement: full-AP
  Sona counts by damage). Shrunk by n, bounded to [-1, 1].
- `context_adjust` gains an `impact` vote with weight 0 (off). Gate:
  `scripts/validate_impact_holdout.py` must return `enable` on real local history.
- The LCU list returns at most 20 games per sync; ~1000 games at once would need
  Riot SGP (owner decision pending). Doc: `docs/plans/TIERDB_IMPACT_METRIC_2026-11-23.md`.
- Follow-up: the sync now pages the LCU match list (20 per page, up to 1000, 0.3 s
  pause) and stops when a page brings nothing new. Whether the client honours the
  indices beyond the newest 20 is unverified until run on a real client.
- Normal-ARAM (450) damage prior: offline Riot match-v5 collector, key only from
  RIOT_API_KEY, local per-champion aggregates only, blended into the impact
  baseline (20 pseudo-games). Aggregates stay out of the repo pending Riot policy.

## 2026-11-23 — Field test (Master Yi, e38fd2e) follow-ups (draft #108)

- Report: every always-expected feature OK. Pick inference fired twice (1 ok,
  1 ambiguous) for 4 offers; the player used Alt+1/2/3. `card_presence.infer_pick`
  now takes the card under the cursor last (within 1 s before the cards vanish)
  instead of abstaining when two cards were hovered; Alt+N still corrects.
- Master Yi build had no attack speed: AramHex 16.23 data (531k Yi games) ranks the
  crit/lethality core (Collector, IE, LDR) top in both play and win rate; Terminus is
  A-tier #6, just outside six slots. Not a code bug. Stat demand now blends what
  players build (games-weighted) with the tier order: Yi AS 5% -> 8%.
- Open: one offer produced no disappearance event at all; the level-18 offer had
  no OCR read before the game ended; no Stat Anvil purchase edge was seen.
- Second report (same app session): Stat Anvils bought, nothing shown. Cause
  [Provável]: the popup watcher returned early whenever an augment window was open
  but not yet read (level reached, cards not shown or pick postponed), which in
  Mayhem can last minutes. Now it is blocked only once augment titles were read.
  New always-expected diagnostic `anvil.popup_watch` says why each tick did or did
  not look (no_cards, titles_partial, augment_cards_read, ocr_off, ...).
- Owner: a Yi build with no attack speed is not acceptable. Reference builds now
  keep one attack-speed item when attack-speed items appear in >= 60% of the
  champion's games and the core is not AP: the last tier slot becomes the best-
  ranked AS item (source `stat`, core untouched). 16.23: Yi gets Terminus; 8 of 173
  champions affected. Tier DB schema migrates `reference_build.source`.
- Third report still showed the 20:56 session and no `anvil.popup_watch` row: the
  old app process was never restarted. The report now prints `Running code: <sha>`
  (from `session_start`), or `unknown` for a stale or packaged process. The Anvil
  watcher shares the poll tick with augment OCR, so while an augment window is open
  it now looks at most once every 3 s (`anvil.popup_watch skipped/throttled`).
- Kha'Zix field report: build rushed Death's Dance with no lethality. Cause: all three
  AramHex cores were < 5 % pick (spread builds), so no core qualified and slots 1-6
  came from item win rate alone (DD 53.9 % on 27k games vs Hubris 48.6 % on 174k).
  35/173 champions were in this state. Fallback: if no core reaches 5 % pick, use the
  source's top cores with >= 5,000 games. Now 172/173 champions start from a core;
  Kha'Zix: Hubris -> Voltaic Cyclosword -> Serylda's, then DD/Sterak's/Youmuu's.
- Owner batch before the next test match: (1) latency: polling every 1 s while an
  augment window is open and unread; report gains per-window "first read" time and
  time per OCR scan stage, plus `augment.read_latency` buckets. (2) Boots: default =
  most-played boots on the champion (Yi: Berserker's); live, with >= 3 analysed
  enemies, heavy CC -> Mercury's, heavy physical damage -> Plated Steelcaps, with the
  reason shown. (3) `enemy.detection` (always expected): enemies listed vs analysed.
  (4) Full Mayhem build + Stat Anvil estimate shown only when dead, in the first
  60 s, or pinned with Alt+B; otherwise only the next item (no shop-open signal in
  Live Client Data, so death/start is the proxy).
- Real match on 892f379: enemies detected (5/5). Time from cards on screen to first
  verified read: ~0 s, ~10 s, ~11 s, ~13 s (the rest of "first read" was the player
  opening the offer later). Causes in the stages: titles_verifying/transition and
  capture_invalid. Fixes: two consecutive reads naming the same augment now verify
  even if the crop hash moved (animated cards); a repeated capture frame gets one
  more fresh attempt in the same tick. Report adds "OCR after cards shown".
- Anvil watcher saw "no_cards" 30x: the augment card-background cue may not match
  the Stat Anvil popup. Every 4 s it now OCRs the titles regardless of the cue.
- Three reports in a row still came from 892f379 after "update and reopen": a new
  launch only re-activated the running instance, and the desktop host reuses any
  compatible API on port 8765. Now the instance descriptor and /health carry the
  code version: a launch with different code asks the old instance to quit and
  takes over, and an API running other code is refused with a clear message.
  (Instances older than this change cannot be asked to quit: close them by hand once.)

## 2026-11-24 — Next-item alternatives, Grievous Wounds, own sustain

- Owner request: with the shop open, show up to 3 alternatives to the next
  item, each with a reason (e.g. heavy enemy magic damage → magic resist).
- Grievous Wounds leads the alternatives when the enemy team heals a lot
  (sustain_pressure ≥ 0.35 or ≥ 3 healing items) and nothing anti-heal is
  planned or owned; pool = tier-list finals, else the recommendable shop pool.
- Own sustain (champion heal/shield power plus confirmed augment
  contributions) adds a bounded bonus to heal/shield power items.
- Alternatives respect the build archetype (AD/AP), skip boots, owned and
  conflicting items. Heuristic context over measured item ranks.
- Shop-open visual detection still pending a full-window screenshot.

## 2026-11-24 — Situational item rules from the itemization research

- New `backend/engine/situational_items.py`: rule table from
  REGRAS_ITEMIZACAO_SITUACIONAL (GW1-3, CC1-2, BU1, MR1-5, AR1-6, SH1-2,
  PEN1-2, HP1-2, OH1) over visible enemy champions, items and scores, our
  champion, items and confirmed augments (Grievous Venom, Fallen Aegis).
- Curated champion lists (healers, shielders, enchanters, burst, poke,
  on-hit, suppression) because repo `heal_power` is a stat weight.
- Items resolve by name against the available shop pool (fail closed).
  Never two Grievous Wounds; at most 2 situational alternatives.
- Priority-1 rules (heavy healing, suppression, fed assassin) replace Next,
  shown with its reason. All thresholds live in THRESHOLDS: proposals.
- Assumes normal ARAM; Mayhem item differences not verified.

## 2026-11-24 — Four-card augment offers; chained Stat Anvils

- Field report (7ddf862): a match with four-card offers (the whole match)
  read no augment for 3 minutes; of three Stat Anvils opened back to back
  only the first was shown.
- Four cards: `four_title_bands` (centres at +-0.5/+-1.5 pitch, checked on
  the owner's screenshots, not stored). The augment watcher reads the four
  titles with the same strict matcher, verifies with two reads (second a
  fresh capture) and exposes `four_offer`; the three-slot ledger path stays
  closed. Server keeps `state.four_offer`, shows it with tiers, infers the
  pick from the cursor over four card bodies (`four_card_cue`), Alt+1..4
  confirm (`OfferLedger.confirm_four`). A four-card row also opens the
  augment window through the OCR-free probe.
- Anvils: after a popup closes (and while vouchers are held) the Anvil
  watcher is not throttled for 15 s and the 0.3 s presence probe triggers
  it as soon as cards show, so chained popups picked in 1-2 s are read.

## 2026-11-24 — Shop-open detection (draggable shop)

- Owner: full build only while the shop is open; the shop can be dragged
  and keeps its position. `shop_detect.shop_frame_found` looks for the shop
  frame anywhere in the client: a gold top border >= 0.45 x client height
  with gold side borders at both ends (cards are 0.29 x height). Checked on
  the owner's screenshots (shop found; augment, four-card and Anvil screens
  not), ~55 ms per look, once per second, in memory only.
- Debounced (open on one sighting, closed after two misses), pushed to the
  overlay as `shop_state`; dead / first minute / Alt+B still show it too.

## 2026-11-24 — Alternatives always three, healing as a context axis, Tear

- Owner: always three options beside the plan (strongest item left + two
  alternatives), one item per reason (anti-heal, kills tanks, anti-burst,
  spell shield vs hooks/long-range CC, resistances, healing amp), with
  distinct fallbacks ("more survivability", "more damage") so the three
  reasons never repeat. New situational rule SS1 (Banshee's / Edge of Night
  vs >= 2 hook/engage champions); PEN rules now prefer BotRK / Liandry's.
- Healing: curated self-healers (Maokai and Zac moved to strong) or a build
  with lifesteal/omnivamp feed the augment ±1 adjustment ("sustain" vote,
  base tier untouched) and favour Spirit Visage (by name: its healing amp is
  passive text, not a Data Dragon stat). Two or more visible enemy Grievous
  Wounds items cancel/halve it. Fix: the "enemies cut healing" vote looked at
  enemy HEALING items; it now counts their anti-heal items
  (EnemyThreatProfile.anti_heal_items).
- Mana-stacking items: Tear of the Goddess becomes Next early while a Tear
  item is planned. Whispering Circlet (transform not buyable) is now a final
  item (policy item_pool_v6); Manamune/Archangel's/Winter's were already final.

## 2026-11-24 — Augment parser audit fixes and curated effects table

- Parser (fallback for augments without curated data): "armor" no longer
  maps to shield (armor stays unmodelled, like MR); "true damage" maps to
  penetration, not lethality; keywords match inflections (heal/heals/
  healing/healed; two-letter keywords stay exact); magnitude counts repeats
  (+0.3, then +0.1 per repeat, up to 3); when the Arena description is
  missing the CommunityDragon description/tooltip is cleaned and parsed.
- Curated effects table `data/augments/curated_effects.json` (~53 common
  Mayhem augments, 0–1 weights, hand-written from the in-game text). It wins
  over the parser and marks provenance "curated". Cache schema 7.
- PP-OCRv4 / RapidOCR Apache-2.0 notice in THIRD_PARTY_NOTICES.md; the
  settings About card credits AramHex (CC BY-NC 4.0) and PP-OCRv4.

## 2026-11-24 — Impact metric gated by the holdout; history import in Settings; title geometry by height

- `backend/tierdb/impact_gate.ImpactGate` re-runs the temporal holdout
  (`backend/tierdb/impact_holdout.evaluate`, moved out of the script) at
  startup and after every import. Only when the verdict is `enable` does the
  server pass `impact=` to `context_adjust`, with vote weight 0.20; otherwise
  nothing changes. Counts and verdict only, never champions or players.
- Settings > Tier lists: "Your match history (local)" switch (stored in
  ~/.aram-oracle/history_preferences.json, off by default) and an
  "Import recent games" button (200 games). `/api/history` GET/PUT; the
  import endpoint accepts the switch or the old config flag.
- Card title bands, layout strips and four-card bands scale with the client
  HEIGHT (offset from the centre in height units), as League's centred UI
  does. Unchanged at 2544x1353; 1080p boxes move a few pixels.

## 2026-11-24 — Augment descriptions: 258 of 480 were empty

- The loader matched CommunityDragon's Arena strings by display name only;
  Mayhem renames many augments, so 258 of 480 had no text and the parser
  had nothing to read. Now matched by `augmentNameId` (with/without the
  `ARAM_` prefix) against the Arena `apiName`, then by id (Arena-range ids
  only), then by name; `tooltip` is used when `desc` is empty. Cache
  schema 8. Not measured on live data from here (CommunityDragon is not
  reachable from the build container); check the count on the PC.

## 2026-11-24 — Augment synergies S1–S70 (Proposta)

- `data/augments/synergies.json` (96 rules from the research file, Part 2)
  and `backend/engine/augment_synergies.py`. Rules on game data (item tags,
  planned/owned items, hard-CC count of the kit, live attack range, resource
  type and summoner spells, augments already chosen) apply now. Rules on
  curated champion lists ("provavel") only count once the player's own
  history agrees (>= 30 games of that augment on that champion, win share
  on the rule's side of the champion's own). All switchable in the file.
- Blocks (Overflow / Mind to Matter without mana, Snowball augments without
  Mark, Flashy without Flash, Draw Your Sword on melee, Back To Basics with
  an ultimate augment) show the augment as tier E with the reason. Other
  rules join the ±1 context adjustment, total capped at ±1. Unknown data
  never fires a rule.
- Live Client snapshot now carries summoner spell names and resourceType.
- S70: Swindler's Orb / Chemtech Putrifier also suppress the Grievous
  Wounds rules, like Grievous Venom. The "Build:" parts of the research
  (raise specific items in the shop list) are not wired yet.

## 2026-11-24 — Post-game reconciliation of the chosen augments

- When a match ends and the history switch is on, the server waits for the
  client to publish the game (20/40/60 s), reads our own `playerAugmentN`
  from the local LCU match history and reconciles the match's offers:
  each offer whose titles include a taken augment becomes `reconciled`
  (pick source `postgame`); four-card offers, which keep no slot titles,
  match by pick or by order. Diagnostics `augment.postgame_reconcile`
  report agreed / corrected / unmatched counts only. The finished game is
  then imported and the impact holdout re-run.

## 2026-11-24 — First start after an update took minutes

- Field: the first start of 1202913 spent several minutes downloading the
  catalogs again (cache schema change) and the desktop gave up at 15 s, so
  the download never finished. Now the game data loads in a thread with a
  40 s budget: past it the API starts anyway and the data appears when the
  download ends; a stack dump of all threads prints at 25 s to show what is
  slow. Without CommunityDragon the newest older augment cache is used.
- Measured in the container: tiers + ±1 adjustment + synergies for 4 cards
  take ~1.3 ms per refresh, far inside the 5 s budget for augments.

## 2026-11-24 — Report of the acc6577 match: diagnostics for enemies and post-game

- Augments: OCR took 0.4–0.5 s after the cards were on screen; the rest of
  "first read" (4.4 s at level 3, 8.2 s at level 7) was `cards_absent`, i.e.
  the title bands showed no card background. Either the cards were not open
  yet or the presence cue missed them: asked the owner.
- `enemy.detection` now tells "Live Client listed no players" apart from
  "we were not found among the players" (`player_unidentified`), which is
  what hides the enemy team. `augment.postgame_reconcile` records
  `no_offers` when a match ends with nothing to reconcile.

## 2026-11-24 — Match feedback: Anvil options, vamp builders, champion strength label

- Stat Anvil: all shards are always listed (the "Other options" dropdown
  could not be opened in game: the overlay is click-through).
- Owner rule: champions whose usual build has life steal / omnivamp (Akali
  with Gunblade, Fiora...) gain from more vamp and healing, not only
  champions with healing abilities. `situational_items.VAMP_BUILDERS`
  (Proposta) or a planned vamp item raise the sustain level to 1.0; sustain
  joins the build demand, so Goredrink / Warlock Juicebox (curated) fit the
  build; vamp items get "more vamp for your sustain".
- Champion select: the strength line names the tier and rank explicitly.
- The badges above the cards with "x/222" are not ARAM Oracle's (another
  app); ours is the side panel.

## 2026-11-24 — One augment list per champion across all rarities

- Owner decision: a reroll can bring a card of another rarity, so augments
  are ranked in ONE list per champion (all rarities), ordered by the blended
  posterior-median ΔWR (same champion/role/global nesting as the score).
  `augment_tier.rank_all` (additive migration), exported as `rank_all`; the
  provider uses it as the rank and the tier is the position (OP 1–5, S 6–15,
  ...). Older exports keep the per-rarity ranks until the next update.
- Overlay label: "#n/N" of all augments; per-rarity exports say the rarity.

## 2026-11-24 — Augments without champion games rank last (tier E)

- A validation check against an external Mayhem tier list (analysis only, nothing imported) showed ~40% of each champion's top 30 augments had zero games on that champion: their score came from the class/global levels (Draw Your Sword on melee champions, Blue Barrier on manaless Rengar, enchanter augments on Akali).
- Owner decision 24/11: such augments rank after every augment with champion games, with tier E, and stay visible. New level `borrowed` (cap E, confidence low) in `backend/tierdb/augment_tiers.py`; applies to the per-rarity ranks and `rank_all`; overlay text "no games on this champion".
- Re-export needed on the PC: Settings › Tier lists › Update now.

## 2026-11-24 — Mayhem augment catalog from the League of Legends Wiki

- `data/augments/mayhem_catalog_wiki.json`: 244 names + rarities from wiki.leagueoflegends.com (CC BY-SA 3.0, confirmed via the wiki's siteinfo API), attribution in THIRD_PARTY_NOTICES. Validation reference only.
- Cross-check: AramHex 16.23 lists 237 augments; 4 rarity disagreements (Terror, BONK!, Pin Cushion, Flow of Spirit). 10 entries of `curated_effects.json` are not Mayhem augments on the wiki (Arena-only or removed): Fallen Aegis, Grievous Venom, Holy Fire, Lightning Strikes, Quantum Computing, Slow Cooker, Tormentor, Twice Thrice, Warmup Routine, Vampirism.

## 2026-12-13 — Field fixes after the owner match on a23ac74 (PR #110)

- Logs: four-card offers WERE read (`four_titles_detected`, `augment.four_cards ok/verified count=4`, `tierdb.offer_tiers` count 4) but the HUD got `offer: null`: `buildHudModel` required a three-slot ledger entry (`activeOffer()`), which a four-card offer never has, and the panel hides its own augment list while the HUD is alive, so nothing showed anywhere. Fix: a four-card `hudOffer` is gated by `fourOffer(data)` instead.
- Build drawer: beside the shop it still covered the shop; it now sits in the top-right corner (`drawerPosition` ignores the shop rect).
- Tests: new JS test (RED without the fix, GREEN with it); JS 110/110, HUD Python 1166 passed. Native: NOT TESTED.

## 2026-12-13 — Field: only the first offer showed (match on bea82d1, PR #110)

- Logs: offers 1 and 2 were read and picked by the cursor probe. At 20:52:59 cards appeared at level 10 (`ocr_window opened cards_seen`) with both ledger offers confirmed: the verified titles raised `offer_closed` inside `_ledger_verified_titles` (swallowed), so the page and HUD had no offer to show for the rest of that window. Fix: `OfferLedger.open_extra` gives off-schedule cards their own offer when no offer is open (takes the next scheduled slot); `_open_augment_scan` fences it to a new epoch and records `augment.extra_offer ok/cards_seen`.
- Offer 2 (level 7): a poll_tick + JS replay of detect, cursor pick, next-level detect shows it on its epoch and in the HUD model; its short visibility (3 s detected, then hover/verifying until the pick at 20:50:17) is NOT explained by the logs. NOT reproduced.
- Tests: 2 new Python (extra offer RED without the fix), 1 new JS; JS 111/111; Python 2487 passed, 7 failed that also fail without this change (boot/build/item pool/slot OCR, local environment).

## 2026-12-14 — Field review of the 13/12 evening matches (PR #110)

- All evening matches ran bea82d1 (one `session_start` at 21:07); e7077a5 (extra offers) never ran in a match. Scheduled offers were read (`titles_detected` / `four_titles_detected`) in almost every window; whether the page drew them is not observable (render acks are deduplicated), so `tierdb.offer_shown` now reports ok/rendered or the closed gate that hid an open offer (ocr_mismatch, not_visible, epoch_mismatch, stale, not_detected, no_named_slot).
- 23:25:15 cursor pick, same cards read 23:25:20: an extra offer over titles sharing two with the offer just closed is dropped (`_drop_replayed_extra`).
- HUD 20% smaller (`HUD_SCALE` 0.8, tag width 0.235 h), Buy next capsule below the top score bar (0.095 h), drawer below the top-right score strip (82 px at 1080p).
- Tier data check (16.24 export): Ethereal Weapon is E (#53 gold) on Ryze, OP #1 gold on Teemo and Katarina; Thread the Needle is C on Katarina; 90 of 328 Mayhem augments have no tier row.
- Tests: JS 112/112; Python 2488 passed, the same 7 local failures as before. Native: NOT TESTED.

## 2026-12-14 — Owner-approved proposals 1-3 and four-card detection (PR #110)

- Proposal 3 (b6733eb): against a team with magic or physical pressure >= 0.75 the first planned resistance item moves to the first open slot after slot 1 (`_defence_first`); Fiora vs full AP now plans Spirit Visage second.
- Proposal 1 (54b24b4): `LEVEL_CAP["borrowed"]` is A (was E). At load, an augment with no games on the champion is placed by its class/global effect in the champion's own list (`_place_borrowed`), so its tier follows that position, at most A; its rank stays after the champion rows. Synergy blocks still show E. Labels: "Few data on X" / "class/global estimate".
- Proposal 2 (ad0574a): `data/augments/affinities.json` (champion x stat groups, augment -> stats) and `backend/engine/augment_affinity.py`. An affinity raises the shown tier to one step above the list tier at any data level, never lowers it, never beats a block (`tierdb.affinity ok/raised|signal_only`). Starting lists are the owner's examples; the research catalogue replaces them.
- Four cards (logs 13/12): verified counts 4, 3, 2, 3, 2 over one offer and nothing after a reroll, because the whole four-card tuple had to read identically twice. Each card is now verified on its own (`_merge_four`): two agreeing reads accept a card, an unreadable read never erases it, a rerolled card replaces the old one after two agreeing reads. At 23:51 a four-card offer missed the gap colour test and the three bands read nothing for five minutes: after 3 such ticks the four bands are read once (`_four_titles_fallback`). `augment.four_slot_unread` reports which card (1-4) is still unread.
- Tests: JS 112/112; Python 2497 passed, the same 7 local failures. Native: NOT TESTED.

## 2026-12-14 — Owner overrides, popular floor 2 pp, owner gold set (PR #110)

- Miss Fortune + Vulnerability: 3rd most picked on MF (279k games), -1.2 pp in the model, outside the 24/11 popular floor (-1.0 pp). Holdout 16.23 -> 16.24 of six variants: floor 2 pp keeps next-patch top-10 ΔWR at +4.88 pp (rho 0.879 -> 0.876) and lifts it to A (#41); a pick-rate prior costs 0.7-1.8 pp of top-10 ΔWR and still leaves it at #13-#36. Owner chose option 3 (14/12).
- `popular_floor_pp` 2.0 (rebuilt locally as run 9; MF + Vulnerability A #40).
- `data/augments/owner_overrides.json`: owner tier per champion + augment id (MF + Vulnerability OP, Nidalee + Skilled Sniper S), applied at load (`data_tier` keeps the data), shown as "owner's pick"; only a synergy block still shows E (`tierdb.owner_pick ok/applied|blocked`).
- `data/augments/owner_gold.json` + `scripts/evaluate_owner_gold.py`: owner good/bad labels; the data tier agrees on 3/6 labelled pairs now (2/6 before the floor change). 16 pairs from the catalogue thread wait for labels.
- Tests: JS 112/112; Python 2501 passed, the same 7 local failures. Native: NOT TESTED.

## 2026-12-14 — Popularity term in the augment list (owner option 1, PR #110)

- `AugmentTierConfig.popularity_pp` 1.0 and `rare_penalty_pp` 3.0: list effect += pp * ln(games / champion median games), log clipped to +-3, the rare weight below the median (`_popularity`). Chosen by the owner after a side-by-side on the owner gold set (good>=A 116 -> 153 of 169, bad<=C 1 -> 5 of 10) and the 16.23 -> 16.24 holdout (top-10 ΔWR +4.88 -> +4.05 pp, rho 0.876 -> 0.745). This overrides the 24/11 decision not to weight popularity.
- Local rebuild run 10: gold agreement 121 -> 158 of 179; 3756 pairs changed tier on the 50 most played champions; Miss Fortune + Vulnerability data tier S (#19). Previous export kept as tierlist.before-popularity.json.
- Tests: Python 2502 passed, the same 7 local failures; JS 112/112.

## 2026-12-14 — Few-data augments capped at C (owner, second pass, PR #110)

- `LEVEL_CAP["borrowed"]` A -> C. Few-data = 0 games of the augment on the champion in ~15M AramHex matches; none of the 150 OP.GG top-3 augments of the 50 most played champions is few-data. They still rank after every measured augment; a kit affinity may lift one a single step past the cap (`_apply_affinity`). A 16.23 -> 16.24 check of the estimate found only 3 pairs that gained games, too few to calibrate.
- Local export unchanged (the cap applies at load): few-data tiers C 15509, D 1061, E 8.
- Tests: Python 2509 passed, the same 7 local failures; JS 112/112.

## 2026-12-14 — Four-card pitch and augment-driven items (PR #110)

- Owner: with four cards the left card stayed unread. `four_title_bands` now uses the measured four-card pitch (`_FOUR_PITCH`, 461.4 px at 1353 px client height) instead of the three-card one; the left band moved ~7 px and the outer bands now sit on the measured centres.
- Proposal 4 (owner yes): `backend/tierdb/augment_items.py` + `data/augments/augment_items.json` (catalogue rules AI1-AI20; AI3 folded into AI2, AI21 not implemented). A chosen augment pulls the best-ranked rule item to the first unbought slot (slot 2+, slot 1 for item-upgrade augments) when that item ranks in the top half of the champion's measured list; at most 2 pulls; `items.augment_pull` diagnostics; payload `augment_pulls`. Examples: Kai'Sa + Ethereal Weapon -> Nashor's Tooth 2nd; Jinx + Upgrade Infinity Edge -> IE 1st.
- Tests: Python 2514 passed, the same 7 local failures; JS 112/112.

## 2026-12-14 — Four-card mode holds for the whole offer (PR #110)

- Field (test match, code d2522e3): the offers at 13:27 and 13:44 were never read. The gap colour test passed on single frames only; the next tick fell back to the three-card path, which wiped the partial four-card reads (`_four_last`/`_four_offer`), and the fallback streak restarted at 0, so two agreeing reads never happened. `ScreenWatcher._four_sticky`: once an offer is seen as four cards it is read through the four bands (both reads of a tick) until the card cue says absent. Regression test fails without the change.
- Offers at 13:31 and 13:36 were read (four titles, tiers attached), but the journal cannot say whether the overlay drew them: render acks are de-duplicated per feature across the match. `feature_diagnostics.forget` now resets the offer read/render features each time a scan window opens.
- Tests: Python 2514 passed, the same 7 local failures; JS 112/112.

## 2026-12-14 — Reference build slots 4-6 follow the core damage kind (PR #110)

- Owner report "Rite of Ruin on Yasuo is an AP item": not a bug. It is the most bought Yasuo item in the AramHex data (16.24: 850,747 games, 63.7% held-item WR; Infinity Edge 566,459 games, 58.2%) and sits in the measured core. Augment rules did not add it.
- The check found a real mix-up elsewhere: slots 4-6 come from the overall item ranks, which blend build styles (Nasus: Blackfire/Liandry/Rylai core, then Shojin/Endless Hunger/Trinity). `reference_build(damage_kind=...)` + `damage_kind_from_tags` (SpellDamage vs Damage tags): with 2+ core items of one kind, tier and stat slots skip items of the other kind; core items are kept. Local run 11: 10 references changed (akali, ashe, ezreal, nasus, sylas, trundle, udyr, vladimir, volibear, warwick); gold agreement unchanged at 158/179. Previous export kept as tierlist.before-style.json.
- Tests: Python 2516 passed, the same 7 local failures; JS 112/112.

## 2026-12-14 — AD+AP hybrids may mix item kinds (PR #110)

- Owner: "Ezreal can mix, AP on abilities and AD on autos and Q". `data/items/hybrid_champions.json` (catalogue axis HYBRID_AD_AP final >= 2: corki, ezreal, jax, kaisa, katarina, kayle, kogmaw, shyvana, udyr, varus, volibear, warwick, yone) skips the damage-kind filter. Local run 12: ezreal, udyr, volibear, warwick back to their earlier references; akali, ashe, nasus, sylas, trundle, vladimir keep the filter.

## 2026-12-14 — Owner item exclusion: Rite of Ruin on Yasuo (PR #110)

- Owner (with an OP.GG 16.24 all-regions screenshot): Rite of Ruin only fits AP Yasuo. AramHex (CN) 16.24: in 73% of Yasuo games (850,747 of 1,160,766), 52% of Yone, 16% Sylas, 4% Tryndamere, <=2% everywhere else including AP mages; the three most played Yasuo cores pair it with Yun Tal Wildarrows and Death's Dance. Not an id mapping error (item_info tags match, the pattern is champion specific). Kept as an owner exception: `data/items/owner_item_exclusions.json` removes it from Yasuo's item tiers, cores and reference build (`_owner_item_exclusions`). Yone keeps it (not asked).
- Local run 14: Yasuo reference Phantom Dancer, Yun Tal, Death's Dance, Infinity Edge, Spirit Visage, Endless Hunger. Tests: Python 2518 passed, the same 7 local failures.

## 2026-12-14 — 30/11 style builds ported to this branch (PR #110)

- The coordinator's OP.GG check (14/12) found only 45% of our build items in the OP.GG top 6 (66% on 30/11). Cause confirmed: 5bb4ab2 (owner-approved changes 2-6 of 30/11: style by purchase share, slots 4-6 by share, Tear by cores, quest cap) lived only on feat/tierdb-items-builds-anvils and never reached this branch. Cherry-picked (8b6b912), conflicts resolved with the damage-kind filter, owner exclusions, popularity term and augment pulls; BUILD_VERSION 6.
- Local run 15, measured against the OP.GG 16.24 top 6 for the 50 most played champions (measure only, no OP.GG data in the product): 141/300 (47%) -> 181/300 (60%); first-choice boots 36/50 unchanged. Endless Hunger in references 20 -> 5, Rite of Ruin 3 -> 1 (Yone). Remaining gap is mostly CN purchase majorities: AP Ashe (Malignance 71% of CN games), AP Miss Fortune (Blackfire 76%), AP Kai'Sa, AP Ezreal, AP Maokai/Trundle.
- Tests: Python 2526 passed, the same 7 local failures; JS 112/112.

## 2026-12-14 — Mage boots, Endless Hunger in the match, Tear check

- Boots (`item_tiers.default_boots`): an AP build on a non-support defaults to Sorcerer's Shoes when it is played on the champion; Gluttonous Greaves is never the default (CN favourite). Enemy CC / physical rules still swap live. OP.GG first-boots match 36 -> 38 of 50 (Ryze, Lillia now Sorcerer's; Lucian Berserker's, Graves/Hecarim Mercury's, Zed Ionian).
- In-match choices follow purchase share: the export carries `by_share` (order only, no counts); adaptation strength, the follow-owned ranking and the first "next item" option use it ("most bought option left"). The tier rank's win-rate term lifted late items such as Endless Hunger.
- The "more vamp for your sustain" swap only uses vamp items in the champion's top 10 by share: Endless Hunger no longer replaces Collector on Darius or Hollow Radiance on Dr. Mundo before the match.
- Endless Hunger over the 50 OP.GG champions: references 5 (Yi, Corki, Hecarim, Zed, Lee Sin: 13-70% of CN games), adapted +Sett (17%), first "next item" option 4 (Graves, Gangplank, Jayce, Jarvan). Was 20 references on 13/12.
- Tear: the CN data barely buys it (Manamune on Smolder 1%, Corki 2%, Ezreal 7%); references keep Manamune on Varus, Jayce, Hecarim and Archangel's on Ryze. No change; owner decision pending.
- BUILD_VERSION 7. Tests: Python 2530 passed, same 7 local failures; JS 116/116.

## 2026-12-14 — AramMeta blended into the item data (owner approval 14/12)

- New `backend/tierdb/arammeta_blend.py`: each champion with a local AramMeta 16.24 snapshot gets its finals, boots and cores mixed as populations, AramMeta put on the AramHex scale of the champion and weighing 0.5 (global >= CN). Unlisted items count as zero in AramMeta; an unreadable file leaves the champion on AramHex. Off with `ARAM_ORACLE_ARAMMETA_BLEND=0`. Augments unchanged (AramHex only). "Data: AramMeta" already shows with the build and tiers.
- Snapshot: 50 champion files fetched once for patch 16.24 (2 s apart, the measured champions) plus the ones already played; 56 champions blended. Others still fetch when played (one file per champion per patch).
- OP.GG top-6 match (measure only), run 17: 181/300 (60%) -> 202/300 (67%); first-choice boots 38 -> 39 of 50. Tear family now in Ezreal (AD, Manamune), Corki (Manamune), Maokai (Winter's Approach) besides Varus, Jayce, Hecarim, Ryze. Ashe and Miss Fortune stay AP: AramMeta also has Malignance 60% / Imperial Mandate 54% on Ashe.
- BUILD_VERSION 8. Tests: Python 2532 passed, same 7 local failures; JS all pass.

## 2026-12-14 — Full inventory of components; boots slot late game

- Owner field report: with six slots of components the overlay said "Inventory full" although no item was finished. `slot_blocked` came from the legacy engine's next item; now `_align_next_with_mayhem_build` first looks for the first planned item (tier list build) that uses an owned component and makes it Next ("builds from your components", remaining cost after the components).
- Late game the boots slot takes a 6th finished item: with five finished items plus boots, `mayhem_build.boots_swap` names the most bought item on the champion (AramHex + AramMeta order) of the build's damage kind, preferring move speed; Next becomes "sell <boots>: move speed and more power". Ryze: Cosmic Drive; Lucian: Navori Flickerblade.
- Tests: tests/test_full_inventory_1412.py.

## 2026-12-14 — Poke and ultimate affinities; style switch and upgrade augments checked

- Owner field notes: `data/augments/affinities.json` gains `long_range_poke` (Skilled Sniper; LONG_RANGE_POKE >= 2 in research/CATALOGO_STATS_CAMPEOES_2026-12-14 plus Jayce, Ezreal: 21 champions) and `ultimate_key` (Can't Touch This, Ultimate Revolution, Ultimate Unstoppable, Fey Magic, It's Killing Time, Ultimate Recursion, Ultimate Awakening; ULT_FOCUS >= 2 or key ability R: 49 champions incl. Katarina). Runtime +1 tier (Skilled Sniper on Nidalee C -> B, Jayce D -> C).
- Checked: buying AP or tank first switches Maokai and Malphite between their AP and tank builds (both ways).
- Item-upgrade augments: with the item in the champion's build they sit mostly A/B (Upgrade IE A 12, B 11, C 11; Stormsurge S 7, A 15); low where the item is not built (borrowed, cap C). Time Warp: Heartsteel, Upgrade Hubris and Upgrade Thornmail have no AramHex 16.24 data, so no tier shows.
- Owner 14/12 ("Heartsteel quest on a Heartsteel champion is OP"): `owner_overrides.json` gains `item_rules`; `runtime._apply_item_rules` shows Steel Your Heart (1152) as the owner's OP pick on the 62 champions whose reference or style build has Heartsteel (data disagrees on Soraka, Hecarim). Time Warp: Heartsteel has no data, so no tier yet.
- Owner 14/12 ("mantém sim, pelo menos em A"): Soraka and Hecarim keep Steel Your Heart at OP; item-upgrade augments are at least A (owner's pick) where the item is in the champion's build: `item_rules` with `floor` for Upgrade Collector, Death's Dance, Infinity Edge, Ravenous Hydra, Sundered Sky, Stormsurge, Zhonya's, Hubris, Mikael's and Time Warp: Heartsteel. Upgrades without data get an owner entry at A where the item is built (Hubris 31 champions, Time Warp: Heartsteel 62). Better data tiers are kept.
- Owner 14/12 ("max HP damage is good for tanks, e.g. BotRK, Liandry's"): with >= 2 enemy tanks, Blade of The Ruined King and Liandry's Torment get a +1.5 match bonus in the adaptation and "next item" options ("max-health damage vs enemy tanks"; they already lead the anti-tank list), and the augments Magic Missile and Holy Fire (percent max-health damage) get the enemy vote +1 in the situational score.

## 2026-12-14 — Rerolls: the new card is read; a reroll hint now reaches the HUD

- Owner report "rerolls do not work / it does not appear". Last match log (19:27-19:47): 5 rerolls, each new card read 2-6 s after the reroll animation and the offer re-rendered with the ledger in agreement (`ocr_mismatch` then `rendered` in the same tick). During those seconds the old card stays hidden on purpose (no tier for a card that is gone).
- New JS test: a reroll (transition, verified read, ledger update) replaces the card name in the HUD model, not only in the side panel.
- Gap found: the only reroll hint (`ranker.should_reroll`) needs a legacy fit score on all three cards, which tier-list offers rarely have, and the HUD model never carried it. Now each HUD card with a shown tier C or worse gets a "Reroll" chip once every card on screen has a tier; the best card is never flagged (fallback). Four-card offers too; Stat Anvils excluded.

## 2026-12-15 — BONK! on Nasus: OCR misread of "!" (owner report)

- Owner: BONK! was not recommended on Nasus. The data is right: Nasus BONK! is OP, #2 of 164 (gold), and the in-match adjustment keeps it OP. The strict title matcher needed ratio >= 90; OCR often reads "!" as I, 1, l or |, and "bonki" vs "bonk" is 89, so the card was never identified and got no tier. Probable cause (the logs do not keep OCR text).
- `slot_title_ocr.strict_match_title`: a run of 1/l/| glued to an all-caps word is read as "!" letters, catalog titles with "!" get an "i" alias of the same augment, and the margin compares against the best other augment. Covers BONK!, BEES!!!, Stats!.
- Tests `tests/test_bang_titles_1512.py` (10). Python 2549 passed, same 7 local failures.

## 2026-12-15 — Augment packages (owner P1 after the YOUR.GG comparison)

- Comparison with YOUR.GG (50 champions, EUW, read on its public pages; nothing copied): augment top 10 overlap 6.8/10, owner gold list ties (ours 86/167 good pairs in the top 10, theirs 82). Their "best augment synergies" are global co-occurrence lists; only 2 of their 583 pairs existed as our chosen-augment rules.
- Owner chose P1: `synergies.json` gains `packages` (tank/HP, on-hit, crit, haste, mana, heal/shield, burn, AP scaling). Members come from the augment descriptions. `SynergyTable` expands each package into a situational rule: once one member is chosen, the others move +1 step (same cap; blocks still win; `settings.packages_enabled` switch).
- Tests: 2 new in `tests/test_augment_synergies.py`. Full suite: same 104 local failures/errors as before the change (network to ddragon/CDragon blocked here, missing local files), no new ones.
- Not validated on data: AramHex has no augment-pair counts, so the +1 cannot be measured on a holdout; it needs the owner's local history or a pair dataset. Native match NOT TESTED.
## 2026-12-15 — Ideas ported from Yhprum/mayhem-tracker (MIT): game by id, soak, queue 2400

- Owner approved P1–P3 after a comparison with Yhprum/mayhem-tracker (commit 06b7f71). Credit and MIT notice in `THIRD_PARTY_NOTICES.md`.
- P1: the LCU match list is cached for the whole client session, so the post-game reconcile could miss the game that just ended. `_finish_match` now passes the gameflow game id; `_postgame_reconcile` calls `history_import.import_game_by_id` (`/lol-match-history/v1/games/{id}`, stores all 10 players and our game) and only falls back to the list without an id. Retries 2/5/15/60/120/120 s (~5.5 min, was 20/40/60 s). A game without augment offers is still imported by id.
- P2: `participants` gains `damage_taken` (`totalDamageTaken`) and `damage_mitigated` (`damageSelfMitigated`); older databases get the columns on open. `impact.py` adds the owner's 14/12 third term z((taken + mitigated)/min), only for rows with both fields (older rows add 0). Metric id `z_damage_plus_heal_shield_plus_soak`. `damageSelfMitigated` in the LCU payload is not yet confirmed on a real game.
- P3: `history_import.is_mayhem` accepts queue 2400 only; the gameMode fallback applies only when the queue id is missing, so 2450 ("Mayhem Classic") stays out of the tiers.
- Tests: history import, participants (incl. old-database migration), post-game reconcile by id, impact soak term. Python 2534 passed, 48 skipped; 10 local errors in `test_bang_titles_1512.py` need the `augments_v8_16.24.1.json` cache (not in this checkout), unrelated.
- Next: one real game to confirm the by-id capture and that `damage_mitigated` is filled.

## 2026-12-15 — augment packages from the 12 categories (owner "sim")
- New packages from our own hand classification of the 245 Mayhem augments (research/categorias/): ally support (PK_HEAL_SHIELD, 20), AP (16), crit (13), AD (8), mana (6), immobilize trigger (6), burn (3). Broad categories (mechanic, damage amp, economy, wide on-hit/tank/haste/self-sustain) stay filters only.
- Fixed: 7 Arena-only names in packages (Slow Cooker, Twice Thrice, Lightning Strikes, Critical Missile, Holy Fire, Tormentor, Feel the Burn) and "Steel Your Heart" → "Quest: Steel Your Heart" (never matched). New test checks every package member against the Mayhem catalog.

## 2026-12-15 — Builds: hybrid / bruiser styles, core items, final forms (owner B1-B5, playaram.gg comparison)

- B4: AD / AP / tank split hybrid builds in three (Trundle, Xin Zhao, Sylas). Two archetypes are read from the most played cores: `hybrid` (a core item with AP plus attack speed, AD or crit, never mana regen) and `bruiser` (tank item without mana regen plus AD or AP). Each archetype with enough share gets a build: its top core, then finals of the core's own damage kind, never reactive items. The default style becomes the archetype when it is the most played kind of core. ap / ad / tank stay for in-match switching. Switch: `ItemTierConfig.archetypes`. style_build CHECK widened with a table migration.
- Measured on the 16.24 snapshot (playaram main builds for 50 champions are only a comparison, nothing copied): items equal 217 → 220/250; OP.GG top-6 195 → 200/300. 24/173 champions change default style (12 hybrid, 12 bruiser).
- B2: the export marks up to 2 core items per style. B3: Manamune, Archangel's Staff and Winter's Approach show "→ final form" (backend/tierdb/item_forms.py). B1: the Tier list tab shows up to 3 builds per champion with share rounded to 5 % (no win rate or game counts, decision 23/11).
- B5: no change. Thornmail is reactive by the 30/11 decision (situational against AD/healing), so Jak'Sho fills that slot in base builds.

## 2026-12-15 — DeepARAM knowledge behind a flag (owner "aprovo")

- New `scripts/import_deeparam.py` imports only DeepARAM's own MIT files (commit 2ffb6c3): 614 augment pairs (`augment_synergy_rules.json`, points in win-rate points), 99 hand-checked champion x augment kit interactions (57 confirmed), item slot counts per champion from the author's own 1,318-game archive. Nothing derived from AramHex or Tencent. Output `data/augments/deeparam.json`, `settings.enabled = false`.
- `backend/engine/deeparam_knowledge.py`: `pair_vote` (chosen augments, shares the synergy channel, stronger vote wins), `kit_step` (+1 tier like a stat affinity, confirmed only by default), `slot_share` (not wired into build order yet). Hooked in `server.py`; diagnostics `tierdb.deeparam_pair`, `tierdb.deeparam_kit`.
- Measured with `scripts/evaluate_deeparam_gold.py` on the owner's 16.24 export: owner gold 163/179 before and after (kit fires on 9, 13 with unverified; no tier crosses a label line); arammayhem.com tags 115/180 before and after. Of the 26 labelled kit interactions, 25 are labelled good. Pairs cannot be checked: no pair labels exist.
- Tests: `tests/test_deeparam_knowledge.py` 8 passed (incl. server with flag on and off); full suite 104 failures/errors identical before and after (network/env, ddragon/cdragon blocked in the container).
- Next: author's confirmation (issue text in the thread), owner switches the flag on, one match.
- 15/12 later: owner "é MIT license" → `settings.enabled = true` (pairs + kit interactions live; slots still not wired). README credit added; courtesy issue nicothomas02/DeepARAM#1403.

## 2026-12-15 — DeepARAM simulator prior (D2) on the augment list; D1 and D3 measured and left off

- `scripts/build_sim_prior.py` runs DeepARAM's MIT simulator on our reference builds with a neutral enemy pool (no Tencent statistics) and writes `data/augments/sim_prior.json` (172 champions, 19,438 champion x augment scores; 2 z(damage) + z(heal+shield) + z(taken+mitigated) within the champion, the 14/12 performance metric).
- `AugmentTierConfig.sim_pp_per_z = 0.25` (cap ±2 pp) adds it to the list effect of augments with games. Real rebuild from the owner's tierdb (16.24): owner gold 163/179 → 163/179, arammayhem tags 115/180 → 116/180. Holdout 16.23 → 16.24 (production-like effect): tau 0.619 → 0.621, top-5 next-patch lead 4.66 → 4.48 pp. Weights 0.5+ lower the gold (157, 153), so 0.25 it is.
- D1 (simulator for augments with no games on the champion): tau −0.12 against their 16.24 lead (169 pairs) → not used; the 14/12 cap C stays.
- D3 (DeepARAM slot counts to order slots 4-6): order agreement with playaram's main builds 23/29 → 19/29 pairs → not used.
- BUILD_VERSION 10 so the desktop rebuilds the list.

## 2026-12-15 — DeepARAM rest of the inventory, everything-together check, Anvils on 16.24

Branch `feat/overlay-redesign-v1` (draft PR #110). 91aa66c D4 stat-jump shard reader (port of anvil.rs, MIT). 18441cd Stat Anvil catalogue 16.24: owner PC log showed `anvil.catalog_source skipped catalog_patch_mismatch` in every 16.24 session; public 16.24 bin byte-identical to 16.23 (sha256 494f603d) and the 60 strings equal, checked from the owner's browser. e45863e `scripts/evaluate_all_together.py` (real tier path, planned build, leave-one-out). 3a81878 D11 augment-to-item rules. 194ca3b D9 skill order. ec1204a D7 shop extras. fd99152 D5 headliner (internal). Wiki modifiers and ability tags measured (heal/shield nerfs do not lower heal augments in AramHex; wiki lists cost 1-3 gold labels) and left out. Tests: new files pass; full suite 104 pre-existing offline failures, identical set before and after. Next: owner's one match (checklist rows added).


## 2026-12-15 — Brake on losing augments (owner Lux test)

Owner card "Sim, aplica o travão": an augment whose measured effect on the champion (blended ΔWR, before popularity) is <= -3 pp never ranks above B (`AugmentTierConfig.brake_pp`, export column `brake`). List only: holding it at B in the overlay too (after kit/affinity lifts) cost 3 owner-gold labels (Jayce/Katarina/Ezreal), so the overlay does not clamp. Measured with `scripts/evaluate_all_together.py`, 16.24 export: owner gold 164/179 -> 164, arammayhem 123/180 -> 123, holdout 16.23 -> 16.24 tau 0.609 -> 0.609, top-5 4.46 -> 4.46. Moves 10 list entries on 5 champions (Ryze Eureka 25 -> 41, Tahm Kench Apex Inventor 36 -> 47, ...); none on Lux.

## 2026-12-15 — Stat Anvil fixes from the owner's Lux match

Owner PC log (15:00-15:07 UTC): Silver offer read at 15:00:40, pick inferred from the cursor at 15:02:03 and confirmed by the stat jump; from 15:03 the same three titles were read again every ~6 s and reopened the closed offer (shown until level 12). Now the same shard set read after a recorded pick is skipped (`anvil.offer_detected skipped same_offer_after_pick`) until a different set shows. Scoring: Crit / Attack Speed / Magic Resist on Lux all scored ~0.2 and the shard id broke the tie (Attack Speed "best"); now sorted by the unrounded score, defensive stats keep a survival floor (0.3 of the top stat), off-build stats say so, and each shard of a stat already taken weighs 0.75x (diminishing returns). The verdict is drawn on the cards in the HUD with "Stat order for <champion>: ..." under them.

## 2026-12-15 — Lux build swaps and Jeweled Gauntlet crit shard

Owner Lux match: every swap took out Void Staff (the plan's only penetration item); Spirit Visage ("amplifies your healing and shields", her W shield as own sustain) and Kaenic Rookern ("allies lack frontline") were offered to an AP mage. Now a swap keeps the only pen item unless the alternative brings pen, and mages/marksmen/assassins get the heal-amp and frontline reasons only from items with their damage stat. In a custom game no enemy is known, so the "enemies stack resistances" pen rule cannot fire. Stat Anvils: Jeweled Gauntlet makes the Crit shard worth taking (owner: "a não ser que tenha Jeweled Gauntlet"), also in the stat order.

## 2026-12-15 — Augment fit uses items bought (owner Lux match)

Apex Inventor on Lux showed "your build does not use these stats" (cosine of a one-stat augment is just that stat's share; haste is 40 % of the top stat on Lux): a stat the build buys (>= 10 % of the top stat) is never called unused. Marksmage had no curated vector (AP parsed from its text, so "fits your build" on Lux): now attack speed 0.5 + AP 0.3. The fit demand adds the items bought, and Spellblade / on-hit items bought (Lich Bane, Nashor's...) make attack speed count, for augments and Stat Anvils. Full suite: no new failures.

## 2026-12-15 — Ominous Pact gains less from the AP package

Owner 15/12 (Lux): the AP package lifted Ominous Pact from C to B and "Best"; "reduz o impacto nele, só dá pouco". Packages accept `weights` (0-1 per member); Ominous Pact votes 0.4 of a step. Not measurable on the gold sets (no chosen augments there).

## 2026-12-15 — Scaling augments and flat AP (owner)

Owner 15/12: augments that keep growing (permanent stacks, % amps, quests) end up broken; flat static AP gains less. Rules SCALE_AP (Phenomenal Evil, ADAPt, No Mana No Problem, Wooglet's Witchcap; build with 3+ AP items), SCALE_HP (Tank Engine, Stay Resolute, Steel Your Heart; 2+ health items), SCALE_MANA (Double Time; a mana item), +1 situational step inside the cap. AP package: Witchful Thinking, Lich Brain and Heavy Is The Crown vote 0.5. Gold sets unchanged (owner 164/179, arammayhem 123/180, holdout tau 0.609, top-5 4.46): the 8 labelled pairs with these augments were already right.

## 2026-12-15 — Champion AP ratios, Back to Basics blocks every ultimate augment

`scripts/import_champion_ratios.py` -> `data/champions/scaling_ratios.json` (ability/passive scaling coefficients from DeepARAM's parse of Riot game data, MIT; China block dropped). AP_RATIO_HIGH list (AP share >= 0.8, per-cast AP ratio >= 2.0, 49 champions): SCALE_AP_HIGH gives the full step, other champions half (SCALE_AP vote 0.5). Stat Anvils: ratios add 0.25 of the top stat by scaling share, only to stats the build already uses. Back to Basics: M9/S44b now cover every augment whose wiki text names the ultimate (+ Ultimate Recursion, Arcane Axiom, Jeweled Bracelet, Mosh Monster, Pentakill: DOOM, RISE, Stuck in Here With Me). Gold sets and holdout unchanged (164/179, 123/180, 0.609, 4.46); full suite no new failures.

## 2026-12-15 — Key abilities and hybrids (owner examples Katarina, Teemo)

`data/champions/key_abilities.json` (per-cast damage share per slot from the same ratios; reference only: widening the "ultimate decides its fights" list with it cost holdout tau 0.609 -> 0.604/0.606 for +1 arammayhem label, so the owner's curated list stays). Ultimate affinity now also covers Arcane Axiom, Jeweled Bracelet, Mosh Monster, Pentakill: DOOM, RISE, Stuck in Here With Me. RESET_HASTE: basic-ability haste augments -1 on Katarina and Master Yi (takedown resets). Quest: Urf's Champion (Golden Spatula) joins the hybrid AD+AP affinity. Owner gold 164/179 -> 164, arammayhem 123 -> 123, holdout tau 0.609 -> 0.608, top-5 4.46 -> 4.46.

## 2026-12-17 — Weapon of Destiny picks the first legendary

Owner 17/12 ("avança"): Weapon of Destiny (3081) upgrades the first completed legendary on every takedown, so with the augment chosen and no legendary owned, Next becomes the best first legendary for the champion. `backend/tierdb/destiny_item.py`: AramMeta `destinyItem` (best + alt, positive win-rate gain only) from the local tier-list snapshot; AramHex first-legendary-with-augment list (`fate`) as fallback. Wired after augment pulls in `_mayhem_build_payload`; diagnostic `items.destiny_first`. Tests `tests/test_destiny_item.py` (8). Full suite: same 94 environment failures before and after (no fastapi/network/Windows in the container), no new ones. Not tested in game.
## 2026-12-15 — Windows installer + game sharing (branch feat/windows-installer, stacked on #110)

- `packaging/`: PyInstaller spec + launcher (log file, bundled Tesseract, `--self-test`), Inno Setup per-user installer with the pinned PP-OCRv4 model.
- `.github/workflows/windows-installer.yml`: manual build; `publish=true` creates release `v1.0.<run>`.
- `backend/build_info.py`: baked commit feeds "Running code" without Git; `backend/desktop/updater.py` offers newer releases at start-up (silent install + relaunch).
- `backend/storage/share.py` + Settings card: export/import of stored games between two installs (owner decision 15/12: file, no server). Cross-PC dedupe by duration+champions fingerprint; imported rows `source='shared'`, `is_self=0`.
- Tests: tests/test_updater.py, tests/test_history_share.py; full Linux suite 2632 passed / 58 skipped. Windows build and in-game use NOT TESTED.


## 2026-12-18 — Contextual UX planning and correction handoff

- Main aligned to distributed v1.0.13 (`33783436af3ed8be1eb3db61a2324a2eb8e6b4d3`) with owner approval; backup `backup/main-before-release-sync-20261218`. Existing feature branch `fix/contextual-ux-next-item-20261218`, pre-plan head `a464c85c`; five commits ahead/zero behind, no open PR found for it.
- Prior work: capsule decoupled from shop drawer, Ready color, strict numeric remaining-gold check, verified shop/manual pin detail gating. Current renderer still shows the capsule during shop/offers, which contradicts the owner's latest clarification on 18/12.
- Owner instructed: hide Next Item whenever shop, augment or Anvil selection is open; only show during ordinary active play. Owner then requested recording all UX corrections in implementation phases for a later session. Recorded [UX1–UX6 plan](plans/UX_IMPLEMENTATION_PHASES_2026-12-18.md), updated audit/TODO/phase index and project state; no new renderer change in this checkpoint.
- Tests: NOT RUN; exact-head Windows CI and owner native acceptance NOT TESTED. Next: same branch, UX1 tests-first context matrix and correction; do not merge/release before validation.
