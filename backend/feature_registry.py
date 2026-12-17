"""Strict per-feature P0 diagnostics, compatible with the shared TierDB pattern.

Merge the UNION of P0 and TierDB IDs/reasons on eventual integration with
sibling PR #106. Never log champion/player identities, OCR text or paths.
"""
from __future__ import annotations

FEATURES: dict[str, tuple[bool, str]] = {
    "build.item_pool": (True, "Current-patch public item catalog has safe final items"),
    "augment.stats_parser": (False, "Conservative stat vector mapping on fresh catalog"),
    "augment.cache_schema": (True, "Augment cache was current, rejected or absent"),
    "build.next_item": (True, "Backend selected or abstained from next purchase"),
    "build.next_item_render": (False, "Overlay rendered next-item advice"),
    "anvil.catalog_source": (True, "Patch-pinned real Stat Anvil catalogue loaded or refused"),
    "anvil.voucher_purchase": (False, "Observed genuine local-player voucher stack edge"),
    "anvil.offer_detected": (False, "Independently verified Stat Anvil popup"),
    "anvil.offer_render": (False, "Overlay rendered verified Stat Anvil cards"),
    "enemy.detection": (True, "Enemy champions listed by live data and analysed"),
    "augment.window_open": (False, "Augment window opened because the cards were seen on screen"),
    "augment.extra_offer": (False, "Off-schedule cards opened their own offer"),
    "build.shop_open": (False, "Shop frame seen on screen (full build shown)"),
    "augment.four_cards": (False, "Four-card augment offer read"),
    "augment.read_latency": (False, "Seconds from augment window opening to first verified read"),
    "anvil.popup_watch": (True, "Stat Anvil popup watcher ran during the match"),
    # Tier list DB (PR #106)
    "tierdb.load": (True, "Tier list export read from disk"),
    "tierdb.update": (False, "Background download/build of the tier list"),
    "tierdb.switch": (True, "Tier list switch state at startup or after a change"),
    "tierdb.offer_tiers": (True, "Server attached tiers to the visible augment offer"),
    "tierdb.offer_render": (True, "Overlay drew tier lines on the offer cards"),
    "tierdb.offer_shown": (False, "Why the page drew or hid the open augment offer"),
    "tierdb.ui_error": (False, "Overlay page dropped or failed on a server message"),
    "augment.four_slot_unread": (False, "Which card (1-4) of a four-card offer is still unread"),
    "tierdb.owner_pick": (False, "Owner's own tier shown for an offered augment"),
    "items.augment_pull": (False, "Chosen augment pulls its items forward in the build"),
    "items.destiny_first": (False, "Weapon of Destiny puts the best first legendary in slot 1"),
    "tierdb.affinity": (False, "Champion x stat affinity raised an offered augment"),
    "tierdb.combo": (False, "arammayhem.com combo tag moved an offered augment"),
    "tierdb.deeparam_pair": (False, "DeepARAM augment pair moved an offered augment"),
    "tierdb.deeparam_kit": (False, "DeepARAM kit interaction raised an offered augment"),
    "tierdb.champselect_tiers": (True, "Server attached strength/potential in champ select"),
    "tierdb.champselect_render": (True, "Overlay drew strength/potential in champ select"),
    "items.reference_build": (True, "Server attached reference + adapted build"),
    "items.build_render": (True, "Overlay drew reference/adapted build and Anvil estimates"),
    "tierdb.context_adjust": (False, "In-match ±1 tier context adjustment of offered augments"),
    "build.champion_form": (False, "Champion form read from the items bought (Kayn)"),
    "tierdb.op_cap": (False, "Context-raised OP capped to S unless the list tier is OP"),
    "augment.postgame_reconcile": (False, "Live augment picks checked against the match history"),
    "tierdb.impact_holdout": (False, "Local-history holdout verdict for the impact metric"),
    "tierdb.situational_calibration": (False, "Own-games recalibration of the situational augment weights"),
    "anvil.stat_estimate": (True, "Heuristic Stat Anvil stat priorities attached"),
    "anvil.offer_rating": (False, "Own 0-10 heuristic scores for the visible shards"),
    "augment.pick_inferred": (False, "Cards vanished; pick read from the card under the cursor"),
    "anvil.pick_inferred": (False, "Shards vanished; pick read from the card under the cursor"),
    "anvil.shard_from_stats": (False, "Stat jump names the shard taken (DeepARAM D4)"),
    "build.skill_order": (False, "Most used skill max order shown for the build style (DeepARAM D9)"),
    "items.skill_order_render": (False, "Overlay drew the skill max order line"),
    "mayhem.headliner": (False, "Headliner read from Pentakill cards or Superfans level (internal)"),
    "build.full_swap": (False, "Full inventory of finished items: Next names the item to sell"),
    "build.shop_extra": (False, "Stat Bonus or elixir named after a complete build (DeepARAM D7)"),
    "augment.presence_probe": (False, "OCR-free card probe while an offer is read (cue changes)"),
    "augment.ocr_absence_close": (False, "Offer closed because OCR saw no cards for 3 ticks"),
    "augment.unread_window_close": (False, "Cards-seen window with no title read closed after the cards went away"),
    "anvil.offer_expired": (False, "Anvil offer closed: no full read of its cards for a few seconds"),
}
# Only actual browser/overlay rendering may ACK these IDs.
UI_FEATURES = frozenset(("build.next_item_render", "anvil.offer_render",
                         "tierdb.offer_render", "tierdb.champselect_render",
                         "items.build_render", "tierdb.offer_shown",
                         "items.skill_order_render", "tierdb.ui_error"))
STATUSES = ("ok", "failed", "skipped")
FEATURE_OUTCOMES: dict[str, frozenset[tuple[str, str]]] = {
    "build.item_pool": frozenset((
        ("ok", "final_items"), ("failed", "no_final_items"),
        ("skipped", "unverified"),
    )),
    "augment.stats_parser": frozenset((
        ("ok", "modelled"), ("skipped", "unmodelled"),
    )),
    "augment.cache_schema": frozenset((
        ("ok", "current"), ("skipped", "cache_missing"),
        ("failed", "cache_invalid"),
    )),
    "build.next_item": frozenset((
        ("ok", "ranked"), ("skipped", "unverified"),
        ("skipped", "slot_blocked"), ("skipped", "inventory_unknown"),
        ("skipped", "item_recipe_unknown"), ("skipped", "no_candidate"),
    )),
    "build.next_item_render": frozenset((("ok", "rendered"),)),
    "anvil.catalog_source": frozenset((
        ("ok", "verified_catalog"), ("skipped", "catalog_patch_mismatch"),
        ("failed", "catalog_invalid"),
    )),
    "anvil.voucher_purchase": frozenset((
        ("ok", "positive_edge"), ("skipped", "no_edge"),
        ("skipped", "source_unavailable"),
    )),
    "anvil.offer_detected": frozenset((
        ("ok", "verified_offer"), ("skipped", "popup_unverified"),
        ("skipped", "tier_ambiguous"), ("skipped", "mixed_tiers"),
        ("skipped", "incomplete_offer"), ("skipped", "same_offer_after_pick"),
    )),
    "anvil.offer_render": frozenset((("ok", "rendered"),)),
    "enemy.detection": frozenset((
        ("ok", "all_resolved"), ("ok", "partial"), ("failed", "none_resolved"),
        ("skipped", "no_enemies_listed"), ("failed", "player_unidentified"),
        ("skipped", "no_players_listed"),
    )),
    "augment.window_open": frozenset((("ok", "cards_seen"),)),
    "augment.extra_offer": frozenset((("ok", "cards_seen"),)),
    "build.shop_open": frozenset((("ok", "opened"), ("ok", "closed"))),
    "augment.four_cards": frozenset((("ok", "verified"),)),
    "augment.read_latency": frozenset((
        ("ok", "under_3s"), ("ok", "3_to_10s"), ("ok", "10_to_30s"), ("ok", "over_30s"),
    )),
    "anvil.popup_watch": frozenset((
        ("ok", "titles_matched"), ("skipped", "titles_partial"), ("skipped", "no_cards"),
        ("skipped", "unavailable"), ("skipped", "augment_cards_read"), ("skipped", "ocr_off"),
        ("skipped", "throttled"), ("skipped", "augment_verifying"),
    )),
    "tierdb.load": frozenset((
        ("ok", "loaded"), ("failed", "export_missing"), ("failed", "export_invalid"),
    )),
    "tierdb.update": frozenset((
        ("ok", "updated"), ("failed", "network"), ("failed", "bad_dataset"),
        ("failed", "license"), ("failed", "build_failed"), ("failed", "unexpected"),
        ("skipped", "already_running"), ("skipped", "fresh"),
        ("skipped", "auto_update_off"),
    )),
    "tierdb.switch": frozenset((
        ("ok", "enabled"), ("ok", "disabled"), ("failed", "save_error"),
    )),
    "tierdb.offer_tiers": frozenset((
        ("ok", "tiers_attached"), ("skipped", "tiers_off"), ("skipped", "no_champion"),
        ("skipped", "no_visible_augments"), ("failed", "export_missing"),
        ("failed", "champion_not_in_tierlist"),
    )),
    "tierdb.offer_render": frozenset((
        ("ok", "rendered"), ("skipped", "no_tier_data"), ("skipped", "tiers_off"),
    )),
    # Field 14/12: why an open ledger offer was (not) drawn by the page.
    "tierdb.offer_shown": frozenset((
        ("ok", "rendered"), ("skipped", "ocr_mismatch"), ("skipped", "not_visible"),
        ("skipped", "epoch_mismatch"), ("skipped", "stale"), ("skipped", "not_detected"),
        ("skipped", "no_named_slot"), ("skipped", "no_active_offer"),
    )),
    "tierdb.ui_error": frozenset((
        ("failed", "parse"), ("failed", "render"), ("failed", "hud"),
    )),
    # Owner 14/12 (proposal 2): champion x stat affinity table.
    "augment.four_slot_unread": frozenset((("skipped", "slot_unread"),)),
    "tierdb.owner_pick": frozenset((("ok", "applied"), ("ok", "blocked"))),
    "items.augment_pull": frozenset((("ok", "pulled"), ("skipped", "no_rule_item"))),
    "items.destiny_first": frozenset((("ok", "arammeta"), ("ok", "aramhex"))),
    "tierdb.affinity": frozenset((("ok", "raised"), ("ok", "signal_only"))),
    "tierdb.combo": frozenset((("ok", "raised"), ("ok", "lowered"))),
    "tierdb.deeparam_pair": frozenset((("ok", "raised"), ("ok", "lowered"))),
    "tierdb.deeparam_kit": frozenset((("ok", "raised"),)),
    "tierdb.champselect_tiers": frozenset((
        ("ok", "annotated"), ("skipped", "tiers_off"), ("skipped", "no_candidates"),
        ("failed", "export_missing"), ("failed", "no_candidate_in_tierlist"),
    )),
    "tierdb.champselect_render": frozenset((
        ("ok", "rendered"), ("skipped", "no_tier_data"),
    )),
    "items.reference_build": frozenset((
        ("ok", "attached"), ("skipped", "tiers_off"), ("skipped", "no_champion"),
        ("failed", "export_missing"), ("failed", "champion_not_in_tierlist"),
    )),
    "items.build_render": frozenset((("ok", "rendered"), ("skipped", "no_build"))),
    "tierdb.context_adjust": frozenset((
        ("ok", "adjusted"), ("ok", "unchanged"), ("skipped", "no_context"),
    )),
    "build.champion_form": frozenset((("ok", "form_from_items"),)),
    "tierdb.op_cap": frozenset((("ok", "context_op_capped"),)),
    "augment.postgame_reconcile": frozenset((
        ("ok", "agreed"), ("ok", "corrected"), ("ok", "unmatched"),
        ("skipped", "history_off"), ("skipped", "history_unavailable"),
        ("skipped", "no_offers"),
    )),
    "tierdb.impact_holdout": frozenset((
        ("ok", "enable"), ("ok", "keep_off"), ("skipped", "insufficient_data"),
        ("failed", "error"),
    )),
    "tierdb.situational_calibration": frozenset((
        ("ok", "better_holdout"), ("ok", "no_holdout_gain"),
        ("skipped", "insufficient_data"), ("failed", "error"),
    )),
    "anvil.stat_estimate": frozenset((
        ("ok", "estimated"), ("skipped", "tiers_off"), ("skipped", "no_demand"),
    )),
    "anvil.offer_rating": frozenset((
        ("ok", "scored"), ("skipped", "unmodelled"),
    )),
    "augment.pick_inferred": frozenset((
        ("ok", "cursor_slot"), ("skipped", "cursor_ambiguous"),
        ("ok", "swap_cursor_slot"), ("skipped", "swap_no_cursor"),
        ("skipped", "swap_unknown_card"),
    )),
    "anvil.pick_inferred": frozenset((
        ("ok", "cursor_slot"), ("skipped", "cursor_ambiguous"),
    )),
    "items.skill_order_render": frozenset((("ok", "rendered"),)),
    "mayhem.headliner": frozenset((("ok", "pentakill_cards"), ("ok", "superfans_level"),
                                   ("skipped", "not_seen"))),
    "build.full_swap": frozenset((("ok", "swap_named"),)),
    "build.shop_extra": frozenset((("ok", "named"), ("skipped", "nothing_worth"))),
    "build.skill_order": frozenset((
        ("ok", "style"), ("ok", "all_styles"), ("skipped", "no_data"),
    )),
    "anvil.shard_from_stats": frozenset((
        ("ok", "shop_anvil_bought"), ("ok", "matches_cursor"), ("ok", "corrected_cursor"),
        ("ok", "stats_only"), ("skipped", "elixir"), ("skipped", "no_catalog"),
    )),
    "augment.presence_probe": frozenset((
        ("ok", "present"), ("ok", "absent"), ("ok", "mixed"), ("ok", "faded"),
        ("skipped", "unavailable"),
    )),
    "augment.ocr_absence_close": frozenset((("ok", "cards_absent"),)),
    "augment.unread_window_close": frozenset((("ok", "cards_absent"),)),
    "anvil.offer_expired": frozenset((("ok", "no_full_read"),)),
}
REASONS = frozenset(reason for allowed in FEATURE_OUTCOMES.values()
                    for _, reason in allowed)


def allowed_outcome(feature: object, status: object, reason: object) -> bool:
    """Closed outcomes per ID; source-agnostic input never becomes journal text."""
    return (isinstance(feature, str) and isinstance(status, str)
            and isinstance(reason, str)
            and (status, reason) in FEATURE_OUTCOMES.get(feature, frozenset()))
