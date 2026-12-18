// ARAM Oracle HUD layer (redesign 03/12).
// Mirrors the overlay page's verified model; never reads the screen or
// decides anything itself. Positions follow the League client's height.

(function () {
    "use strict";

    // League's centred UI scales with the client HEIGHT. Card pitch and the
    // 3/4-card offsets come from backend/collectors/card_title_geometry.py;
    // the tag band (lower, empty part of the card) is measured on the owner's
    // 30/11 photo and awaits native validation.
    const PITCH = 457 / 1353;
    const TAG_WIDTH = 0.235;       // of the client height (field 14/12: smaller)
    // Card body ends at title centre (0.395) + 0.26 = 0.655 of the height
    // (pick_clicks.CARD_BODY_BOTTOM_H); the tag stays just inside it.
    const TAG_BOTTOM = 0.64;       // tag bottom edge, fraction of the height
    // Field 14/12: 0.062 sat on the lower half of the top score bar
    // (hud_zones top_center_score is 90 of 1080 tall); now clear of it.
    const PILL_TOP = 0.095;
    const DRAWER_WIDTH = 340;      // in 1080p pixels, before HUD_SCALE
    // Field 14/12: the owner wants the whole overlay smaller.
    const HUD_SCALE = 0.8;
    // Below the top-right stats/score strip (hud_zones top_right_stats, 70 of 1080).
    const DRAWER_TOP = 82;         // in 1080p pixels
    const GAP = 12;                // in 1080p pixels

    function cardCentres(width, height, count) {
        const offsets = count === 4 ? [-1.5, -0.5, 0.5, 1.5] : [-1, 0, 1];
        return offsets.map((k) => width / 2 + k * PITCH * height);
    }

    function tagRects(width, height, count) {
        const w = TAG_WIDTH * height;
        return cardCentres(width, height, count).map((cx) => ({
            left: cx - w / 2, width: w, bottom: height - TAG_BOTTOM * height,
        }));
    }

    // Field 13/12: placed beside the shop it still covered the shop in a
    // real match; the owner wants it in the corner. Top-right corner,
    // whatever the shop rect says.
    function drawerPosition(width, height) {
        const u = height / 1080;
        const gap = GAP * u;
        return {left: width - DRAWER_WIDTH * HUD_SCALE * u - gap, top: DRAWER_TOP * u, side: "corner"};
    }

    function reasonIcon(reason, model) {
        if (typeof reason !== "string" || !reason) return null;
        const text = reason.toLowerCase();
        for (const item of [...(model.build || []), ...(model.alternatives || [])]) {
            if (item && item.id && item.name && text.includes(String(item.name).toLowerCase()))
                return {kind: "item", key: item.id};
        }
        const champ = model.champion && model.champion.id;
        const ability = /(?:^|[^A-Za-z])([QWER])(?=$|[^A-Za-z])/.exec(reason);
        if (champ && ability && /^[A-Za-z0-9]+$/.test(String(champ)))
            return {kind: "ability", key: champ + "_" + ability[1].toUpperCase()};
        const stats = [["haste", "ah"], ["armor", "armor"], ["magic resist", "mr"],
            ["attack speed", "as"], ["health", "hp"], ["move speed", "ms"], ["tenacity", "tenacity"]];
        for (const [word, stat] of stats) if (text.includes(word)) return {kind: "stat", key: stat};
        return null;
    }

    // Up = synergy/compatibility, down = conflict; shown even when the tier
    // stayed put (e.g. already OP), as in the approved prototype (03/12).
    function synergyLine(slot) {
        if (slot.adjust && slot.reason) return {dir: slot.adjust > 0 ? "up" : "down", text: slot.reason};
        if ((slot.signal === 1 || slot.signal === -1) && slot.signal_reason)
            return {dir: slot.signal > 0 ? "up" : "down", text: slot.signal_reason};
        return null;
    }

    function baseLine(slot, champion) {
        const who = champion || "this champion";
        if (slot.owner_pick) return {text: "Owner's pick on " + who, note: null};
        if (slot.level === "borrowed" || slot.tier === "E" && !slot.rank)
            return {text: "Few data on " + who, note: slot.level === "borrowed" && slot.tier !== "E"
                ? "class/global estimate" : null};
        if (Number.isInteger(slot.rank) && Number.isInteger(slot.rank_total) && slot.rank_total > 0) {
            const pct = slot.rank / slot.rank_total;
            if (pct <= 0.5)
                return {text: "Top " + Math.max(1, Math.round(pct * 100)) + "% on " + who,
                    note: "#" + slot.rank + " of " + slot.rank_total};
            return {text: "#" + slot.rank + " of " + slot.rank_total + " on " + who, note: null};
        }
        return {text: "No tier data on " + who, note: null};
    }

    // -- Rendering --

    const ARROW = {
        up: '<svg class="arr up" viewBox="0 0 12 12" aria-label="Synergy"><path d="M6 1.5 11 10H1z"/></svg>',
        down: '<svg class="arr down" viewBox="0 0 12 12" aria-label="Conflict"><path d="M6 10.5 1 2h10z"/></svg>',
    };

    function esc(value) {
        return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => (
            {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
    }

    function iconUrl(kind, key) {
        return "/api/icons/" + kind + "/" + encodeURIComponent(String(key).replace(/[^A-Za-z0-9_]/g, ""));
    }

    function initials(name) {
        return esc(String(name || "?").split(/\s+/).map((w) => w[0] || "").join("").slice(0, 2).toUpperCase());
    }

    // A missing icon falls back to initials instead of a broken image.
    function icon(kind, key, cls, name) {
        if (!key) return '<span class="ph ' + cls + '">' + initials(name) + "</span>";
        return '<img class="' + cls + '" src="' + iconUrl(kind, key) + '" alt="" data-fallback="' +
            initials(name) + '">';
    }

    function bindFallbacks(root) {
        root.querySelectorAll("img[data-fallback]").forEach((img) => {
            img.addEventListener("error", () => {
                const span = document.createElement("span");
                span.className = "ph " + img.className;
                span.textContent = img.dataset.fallback;
                img.replaceWith(span);
            }, {once: true});
        });
    }

    function tagHtml(slot, model) {
        const champion = model.champion && model.champion.name;
        if (!slot.id) {
            return '<div class="tag-top"><span class="aug-ic">?</span><div class="tag-name">Reading card…</div></div>';
        }
        const rows = [];
        if (slot.tier) {
            const base = baseLine(slot, champion);
            rows.push('<div class="rs base"><span>' + esc(base.text) +
                (base.note ? " <em>" + esc(base.note) + "</em>" : "") + "</span></div>");
        } else {
            rows.push('<div class="rs base"><span>No tier data on ' + esc(champion || "this champion") + "</span></div>");
        }
        const why = synergyLine(slot);
        if (why) {
            const ri = reasonIcon(why.text, model);
            rows.push('<div class="rs ' + why.dir + '">' + ARROW[why.dir] +
                (ri ? icon(ri.kind, ri.key, "rs-ic", "") : "") + "<span>" + esc(why.text) + "</span></div>");
        }
        const moved = slot.adjust && slot.base && slot.base !== slot.tier;
        const tierBlock = slot.tier
            ? '<div class="tag-tier"><span class="tier ' + esc(slot.tier) + '">' + esc(slot.tier) + "</span>" +
              (moved ? '<span class="was">' + ARROW[slot.adjust > 0 ? "up" : "down"] + "from " + esc(slot.base) + "</span>" : "") +
              "</div>"
            : "";
        return '<div class="tag-top"><span class="aug-ic">' + icon("augment", slot.id, "", slot.name) + "</span>" +
            '<div class="tag-name">' + esc(slot.name) + (slot.best ? '<span class="best-chip">Best</span>' : "") +
            (slot.reroll ? '<span class="reroll-chip">Reroll</span>' : "") + "</div>" +
            tierBlock + "</div>" + rows.join("");
    }

    // Owner 15/12 (Lux): the Stat Anvil verdict sits on the cards like the
    // augment one, with the stat order for the champion below them.
    function anvilTagHtml(card) {
        const tier = typeof card.tier === "string" ? card.tier : null;
        return '<div class="tag-top"><span class="aug-ic">' + esc(initials(card.name || "?")) + "</span>" +
            '<div class="tag-name">' + esc(card.name || "Shard") + (card.best ? '<span class="best-chip">Best</span>' : "") + "</div>" +
            (tier ? '<div class="tag-tier"><span class="tier ' + esc(tier) + '">' + esc(tier) + "</span></div>" : "") +
            "</div>" + (card.reason ? '<div class="rs base"><span>' + esc(card.reason) + "</span></div>" : "");
    }

    function attributionHtml(model, prefix) {
        const a = model.attribution;
        if (!a) return "";
        return (prefix ? esc(prefix) + " " : "") + 'Data: <a href="' + esc(a.url) +
            '" rel="noopener">' + esc(a.label) + "</a>";
    }

    function render(model, width, height) {
        const root = document.documentElement;
        root.style.setProperty("--u", (HUD_SCALE * height / 1080) + "px");
        const tags = document.getElementById("hud-tags");
        const attr = document.getElementById("hud-attr");
        const pill = document.getElementById("hud-pill");
        const drawer = document.getElementById("hud-drawer");
        tags.replaceChildren();
        attr.classList.add("hidden");
        pill.classList.add("hidden");
        drawer.classList.add("hidden");
        if (!model || !model.active) return;

        const offer = model.offer;
        const shopOpen = Boolean(model.shop && model.shop.open);
        if (offer && Array.isArray(offer.slots) && offer.slots.length) {
            const rects = tagRects(width, height, offer.count === 4 ? 4 : 3);
            offer.slots.slice(0, rects.length).forEach((slot, i) => {
                const el = document.createElement("div");
                el.className = "tag" + (slot.rarity ? " " + slot.rarity : "") +
                    (slot.best ? " best" : "") + (slot.id ? "" : " reading");
                el.style.left = rects[i].left + "px";
                el.style.width = rects[i].width + "px";
                el.style.bottom = rects[i].bottom + "px";
                el.innerHTML = tagHtml(slot, model);
                tags.appendChild(el);
            });
            if (model.tiers_shown || offer.awaiting_confirm) {
                attr.innerHTML = (offer.awaiting_confirm
                    ? "Pick not seen: press Alt+" + (offer.count === 4 ? "1 to 4" : "1, 2 or 3") + ". " : "") +
                    (model.tiers_shown ? attributionHtml(model, (model.champion && model.champion.name ? model.champion.name + " tiers." : "")) : "");
                attr.style.left = width / 2 + "px";
                attr.style.top = (TAG_BOTTOM * height + 8 * height / 1080) + "px";
                attr.classList.remove("hidden");
            }
        }

        const anvil = model.anvil;
        if (!(offer && Array.isArray(offer.slots) && offer.slots.length) &&
                anvil && Array.isArray(anvil.cards) && anvil.cards.length) {
            const rects = tagRects(width, height, anvil.count === 4 ? 4 : 3);
            anvil.cards.forEach((card) => {
                const r = rects[card.slot];
                if (!r) return;
                const el = document.createElement("div");
                el.className = "tag anvil" + (card.best ? " best" : "");
                el.style.left = r.left + "px";
                el.style.width = r.width + "px";
                el.style.bottom = r.bottom + "px";
                el.innerHTML = anvilTagHtml(card);
                tags.appendChild(el);
            });
            if (Array.isArray(anvil.order) && anvil.order.length) {
                attr.textContent = "Stat order" + (model.champion && model.champion.name ? " for " + model.champion.name : "") +
                    ": " + anvil.order.join(" > ") + " (estimate)";
                attr.style.left = width / 2 + "px";
                attr.style.top = (TAG_BOTTOM * height + 8 * height / 1080) + "px";
                attr.classList.remove("hidden");
            }
        }

        if (shopOpen) {
            const pos = drawerPosition(width, height);
            drawer.innerHTML = drawerHtml(model);
            drawer.style.left = pos.left + "px";
            drawer.style.top = pos.top + "px";
            drawer.style.maxHeight = (height - pos.top - GAP * height / 1080) + "px";
            drawer.dataset.side = pos.side;
            drawer.classList.remove("hidden");
        }
        if (model.next) {
            pill.innerHTML = model.next.blocked
                ? '<span class="pill-item">Inventory full: free a slot</span>'
                : icon("item", model.next.id, "", model.next.name) +
                  '<span class="pill-lbl">Buy next</span><span class="pill-item">' + esc(model.next.name) + "</span>" +
                  (model.next.gold === 0 ? '<span class="gold ready">Ready</span>'
                      : Number.isFinite(model.next.gold) ? '<span class="gold">' + model.next.gold + "g</span>" : "");
            pill.style.left = width / 2 + "px";
            pill.style.top = PILL_TOP * height + "px";
            pill.classList.remove("hidden");
        }
        bindFallbacks(document.getElementById("hud"));
    }

    function drawerHtml(model) {
        const champ = model.champion || {};
        const parts = ['<div class="dh">' + icon("champion", champ.id, "", champ.name) +
            esc((champ.name || "Your") + " build") + "</div>"];
        if (model.build.length) {
            parts.push('<div class="inv">' + model.build.map((b) => '<div class="slot ' + esc(b.state) +
                '" title="' + esc(b.name) + '">' + icon("item", b.id, "", b.name) + "</div>").join("") + "</div>");
            parts.push('<div class="inv-cap">' + model.build.map((b) => b.state === "next" && model.next &&
                Number.isFinite(model.next.gold) ? '<span class="gold">' + model.next.gold + "g</span>" : "<span></span>").join("") + "</div>");
        }
        if (model.next && model.next.blocked) {
            parts.push('<div class="sm"><b>Inventory full:</b> free a slot before buying</div>');
        } else if (model.next) {
            parts.push('<div class="sm">Buy next: <b>' + esc(model.next.name) + "</b>" +
                (model.next.reason ? " (" + esc(model.next.reason) + ")" : "") + "</div>");
        }
        if (model.alternatives.length) {
            parts.push('<div class="sec">Or, against this team</div><div class="alts">' +
                model.alternatives.map((a) => '<div class="alt">' + icon("item", a.id, "", a.name) +
                    "<div><b>" + esc(a.name) + "</b>" + (a.reason ? "<span>" + esc(a.reason) + "</span>" : "") +
                    // Owner 15/12 (B1): which planned item the option swaps out.
                    (a.replaces ? '<span class="swap">swap ' + esc(a.replaces.name) +
                        (a.replaces.slot ? " (item " + a.replaces.slot + ")" : "") + "</span>" : "") +
                    "</div></div>").join("") + "</div>");
        }
        if (model.anvils.length) {
            parts.push('<div class="anv"><span class="sm">Stat Anvils</span>' + model.anvils.map((a) =>
                "<span>" + icon("stat", a.stat, "", a.label) + esc(a.label) + "</span>").join("") + "</div>");
        }
        if (model.enemies.length) {
            parts.push('<div class="sec">Enemies</div><div class="threats">' + model.enemies.map((e) =>
                '<div class="thr">' + icon("champion", e.id, "", e.name) + esc(e.name) + "</div>").join("") + "</div>");
            if (model.threats.length)
                parts.push('<div class="notes">' + model.threats.map(esc).join(". ") + "</div>");
        }
        parts.push('<div class="drawer-attr">' + attributionHtml(model, "") + "</div>");
        return parts.join("");
    }

    // -- Wiring --

    let model = null;
    function redraw() {
        render(model, window.innerWidth, window.innerHeight);
    }

    function start() {
        if (typeof BroadcastChannel === "undefined") return;
        const channel = new BroadcastChannel("aram-hud");
        channel.onmessage = (event) => {
            if (event && event.data && event.data.type === "model") {
                model = event.data.model;
                redraw();
            }
        };
        channel.postMessage({type: "hello"});
        setInterval(() => channel.postMessage({type: "alive"}), 2000);
        window.addEventListener("resize", redraw);
        window.addEventListener("aram-interaction-changed", redraw);
    }

    if (typeof module !== "undefined" && module.exports) {
        module.exports = Object.freeze({cardCentres, tagRects, drawerPosition, reasonIcon, synergyLine, baseLine, tagHtml, drawerHtml, anvilTagHtml});
    } else {
        start();
    }
})();
