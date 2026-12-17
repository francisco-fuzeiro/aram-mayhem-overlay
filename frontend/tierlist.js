// ARAM Oracle — desktop "Tier list" tab (owner 14/12).
// Read-only view of the tier list the app already builds: tiers, order and
// marks only. Never win rates or game counts (decision 23/11) and no export
// button (AramMeta terms 25/11); the data credit is always visible with links.
(function (root) {
    "use strict";

    const TIERS = ["OP", "S", "A", "B", "C", "D", "E"];
    const POTENTIAL = {very_low: "very low", low: "low", medium: "medium",
        high: "high", very_high: "very high"};

    function norm(text) {
        return String(text == null ? "" : text).normalize("NFD")
            .replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
    }

    function esc(value) {
        return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => (
            {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
    }

    function matches(row, query) {
        const q = norm(query);
        return !q || norm(row.name).includes(q) || norm(row.id).includes(q);
    }

    // Rows keep the server order inside each tier; unknown tiers go to E.
    function groupByTier(rows, query) {
        const groups = new Map(TIERS.map((t) => [t, []]));
        for (const row of rows || []) {
            if (!row || !matches(row, query)) continue;
            groups.get(TIERS.includes(row.tier) ? row.tier : "E").push(row);
        }
        return TIERS.filter((t) => groups.get(t).length)
            .map((t) => ({tier: t, rows: groups.get(t)}));
    }

    function iconUrl(kind, key) {
        return "/api/icons/" + kind + "/" +
            encodeURIComponent(String(key == null ? "" : key).replace(/[^A-Za-z0-9_]/g, ""));
    }

    function initials(name) {
        return esc(String(name || "?").split(/\s+/).map((w) => w[0] || "").join("")
            .slice(0, 2).toUpperCase());
    }

    function icon(kind, row) {
        return '<img class="tl-icon" alt="" data-src="' + iconUrl(kind, row.id) +
            '" data-initials="' + initials(row.name) + '">';
    }

    function safeUrl(url) {
        return /^https:\/\/[^\s"'<>]+$/.test(String(url || "")) ? String(url) : null;
    }

    function creditHtml(sources) {
        const links = (sources || []).filter((s) => s && s.label).map((s) => {
            const url = safeUrl(s.url);
            return url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener">' +
                esc(s.label) + "</a>" : esc(s.label);
        });
        return links.length ? "Data: " + links.join(" · ") +
            ". Not affiliated with Riot Games." : "";
    }

    function championsHtml(groups) {
        return groups.map((g) => '<div class="tl-group"><div class="tl-tier ' + g.tier + '">' +
            g.tier + '</div><div class="tl-items">' + g.rows.map((c) =>
                '<button type="button" class="tl-champ" data-champion="' + esc(c.id) + '">' +
                icon("champion", c) + esc(c.name) + "</button>").join("") +
            "</div></div>").join("");
    }

    function augmentRowHtml(a) {
        const marks = (a.owner_pick ? '<span class="tl-mark owner">Owner\'s pick</span>' : "") +
            (a.few_data && !a.owner_pick ? '<span class="tl-mark few">Few data</span>' : "") +
            // Owner 15/12: arammayhem.com combo tags (CC BY 4.0), credited below.
            (a.combo === "trap" ? '<span class="tl-mark trap" title="Data: arammayhem.com">Trap combo</span>'
                : (a.combo === "god" || a.combo === "strong")
                    ? '<span class="tl-mark combo" title="Data: arammayhem.com">Combo</span>' : "");
        const rarity = ["prismatic", "gold", "silver"].includes(a.rarity) ? a.rarity : "";
        return '<div class="tl-aug">' + icon("augment", a) +
            '<span class="tl-rarity ' + rarity + '" title="' + esc(rarity) + '"></span>' +
            '<span class="tl-aug-name">' + esc(a.name) + "</span>" + marks + "</div>";
    }

    function augmentsHtml(groups) {
        return groups.map((g) => '<div class="tl-group"><div class="tl-tier ' + g.tier + '">' +
            g.tier + '</div><div class="tl-list">' + g.rows.map(augmentRowHtml).join("") +
            "</div></div>").join("");
    }

    // Owner 15/12 (B1-B3): one full build per style, most played first, with
    // its rough share, the two core items marked and "Manamune → Muramana".
    function buildsHtml(builds) {
        if (!builds || !builds.length) return "";
        return '<div class="tl-builds">' + builds.map((b) => {
            const items = (b.items || []).map((i) => '<span class="tl-build-item' +
                (i.core ? " core" : "") + '" title="' + (i.core ? "Core item" : "") + '">' +
                icon("item", i) + esc(i.name) + "</span>").join("");
            const boots = b.boots ? '<span class="tl-build-item boots">' + icon("item", b.boots) +
                esc(b.boots.name) + "</span>" : "";
            return '<div class="tl-build' + (b.default ? " default" : "") + '">' +
                '<div class="tl-build-head"><strong>' + esc(b.label) + "</strong>" +
                '<span class="tl-potential">~' + esc(b.share) + "% of builds" +
                (b.default ? " · most played" : "") + "</span></div>" +
                '<div class="tl-build-items">' + items + boots + "</div></div>";
        }).join("") + "</div>";
    }

    const api = {TIERS, POTENTIAL, norm, esc, matches, groupByTier, creditHtml,
        championsHtml, augmentsHtml, buildsHtml, safeUrl};
    if (typeof module === "object" && module.exports) module.exports = api;
    root.ARAMTierList = api;

    const doc = root.document;
    if (!doc || typeof doc.getElementById !== "function" || !doc.getElementById("panel-tierlist")) return;

    const $ = (id) => doc.getElementById(id);
    const search = $("tl-search");
    const back = $("tl-back");
    const status = $("tl-status");
    const champBox = $("tl-champions");
    const augBox = $("tl-augments");
    const credit = $("tl-credit");
    const title = $("tl-title");
    const subtitle = $("tl-subtitle");
    const state = {champions: [], sources: [], current: null, loading: false};

    function setStatus(text, kind) {
        status.textContent = text || "";
        status.className = "form-status" + (kind ? " " + kind : "");
        status.hidden = !text;
    }

    // Icons load at most two at a time so a first run (icons not cached yet)
    // never takes every browser connection from the tier list API itself.
    // A missing icon falls back to initials instead of a broken image.
    const iconQueue = [];
    let iconsLoading = 0;

    function pumpIcons() {
        while (iconsLoading < 2 && iconQueue.length) {
            const img = iconQueue.shift();
            if (!img.isConnected) continue;
            iconsLoading += 1;
            const done = () => { iconsLoading -= 1; pumpIcons(); };
            img.addEventListener("load", done, {once: true});
            img.addEventListener("error", () => {
                const span = doc.createElement("span");
                span.className = "tl-icon";
                span.textContent = img.getAttribute("data-initials") || "?";
                img.replaceWith(span);
                done();
            }, {once: true});
            img.src = img.getAttribute("data-src");
        }
    }

    function wireIcons(box) {
        iconQueue.length = 0;
        box.querySelectorAll("img.tl-icon[data-src]").forEach((img) => iconQueue.push(img));
        pumpIcons();
    }

    async function getJson(url) {
        const response = await fetch(url, {cache: "no-store"});
        const body = await response.json().catch(() => null);
        if (!response.ok || !body) throw new Error((body && body.detail) || "local API unavailable");
        return body;
    }

    function renderChampions() {
        const groups = groupByTier(state.champions, search.value);
        champBox.innerHTML = championsHtml(groups);
        wireIcons(champBox);
        champBox.querySelectorAll(".tl-champ").forEach((b) =>
            b.addEventListener("click", () => openChampion(b.getAttribute("data-champion"))));
        if (state.champions.length && !groups.length) setStatus("No champion matches \"" + search.value + "\".");
        else if (state.champions.length) setStatus("");
        credit.innerHTML = creditHtml(state.sources);
    }

    function renderAugments() {
        const c = state.current;
        const groups = groupByTier(c.augments, search.value);
        augBox.innerHTML = (search.value ? "" : buildsHtml(c.builds)) + augmentsHtml(groups);
        wireIcons(augBox);
        setStatus(groups.length ? "" : c.augments.length
            ? "No augment matches \"" + search.value + "\"." : "No augments for this champion yet.");
        credit.innerHTML = creditHtml(c.sources);
    }

    function showList() {
        state.current = null;
        back.hidden = true;
        augBox.hidden = true;
        champBox.hidden = false;
        title.textContent = "Tier list";
        subtitle.textContent = "Pick a champion to see every augment in one list, best first.";
        search.placeholder = "Search champion";
        search.value = "";
        renderChampions();
    }

    async function openChampion(id) {
        setStatus("Loading…");
        try {
            const body = await getJson("/api/tierlist/browse/" + encodeURIComponent(id));
            if (!body.enabled) return load();
            state.current = {champion: body.champion, augments: body.augments || [],
                builds: body.builds || [], sources: body.sources || []};
        } catch (error) {
            setStatus("Could not load this champion: " + error.message, "error");
            return;
        }
        const c = state.current.champion;
        back.hidden = false;
        champBox.hidden = true;
        augBox.hidden = false;
        title.textContent = c.name + (c.tier ? " · Tier " + c.tier : "");
        subtitle.textContent = "All augments in one list, every rarity, best first." +
            (POTENTIAL[c.potential] ? " Augment potential: " + POTENTIAL[c.potential] + "." : "");
        search.placeholder = "Search augment";
        search.value = "";
        renderAugments();
        search.focus();
    }

    async function load() {
        if (state.loading) return;
        state.loading = true;
        try {
            const body = await getJson("/api/tierlist/browse");
            state.champions = body.champions || [];
            state.sources = body.sources || [];
            if (!body.enabled) setStatus("Tier lists are off. Turn them on under Build Preferences.");
            else if (!state.champions.length) setStatus("No tier list downloaded yet. Use Update under Build Preferences.");
            else setStatus("");
            if (!state.current) showList();
            if (body.patch) subtitle.textContent = subtitle.textContent.replace(/ Patch .*$/, "") +
                (state.current ? "" : " Patch " + body.patch + ".");
        } catch (error) {
            setStatus("Tier list unavailable: " + error.message, "error");
        } finally {
            state.loading = false;
        }
    }

    search.addEventListener("input", () => (state.current ? renderAugments() : renderChampions()));
    search.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !state.current) {
            const first = champBox.querySelector(".tl-champ");
            if (first) openChampion(first.getAttribute("data-champion"));
        } else if (event.key === "Escape" && state.current) {
            showList();
        }
    });
    back.addEventListener("click", () => { showList(); search.focus(); });
    const tab = $("tab-tierlist");
    if (tab) tab.addEventListener("click", () => { if (!state.current) load(); });
    load();
})(typeof globalThis !== "undefined" ? globalThis : this);
