"use strict";

/** Redesign 03/12: pure HUD geometry and copy (no DOM, no network). */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../../frontend/hud.js"), "utf8");
const module_ = {exports: {}};
vm.runInNewContext(source, {module: module_, console});
const hud = module_.exports;
// Values from another vm realm: compare as plain JSON.
const plain = (v) => JSON.parse(JSON.stringify(v));

test("card tags sit on the 3- and 4-card pitches, centred, scaled by height", () => {
    const three = hud.cardCentres(1920, 1080, 3);
    assert.equal(three[1], 960);
    assert.ok(Math.abs((three[2] - three[1]) - 1080 * 457 / 1353) < 1e-9);
    const four = hud.cardCentres(1920, 1080, 4);
    assert.ok(Math.abs((four[1] + four[2]) / 2 - 960) < 1e-9);
    const tags = hud.tagRects(2544, 1353, 3);
    for (let i = 1; i < tags.length; i++)
        assert.ok(tags[i].left > tags[i - 1].left + tags[i - 1].width, "tags never overlap");
});

test("the build drawer sits in the top-right corner, off the shop", () => {
    // Field 13/12: always the top-right corner, never beside or over the shop.
    // Field 14/12: 20 % smaller and below the top-right score strip (70 of 1080).
    const hd = hud.drawerPosition(1920, 1080);
    assert.ok(Math.abs(hd.left - (1920 - 340 * 0.8 - 12)) < 1e-9);
    assert.equal(hd.top, 82);
    assert.equal(hd.side, "corner");
    const qhd = hud.drawerPosition(2560, 1440);
    const u = 1440 / 1080;
    assert.ok(Math.abs(qhd.left + 340 * 0.8 * u + 12 * u - 2560) < 1e-9);
    assert.ok(qhd.top > 70 * u, "never over the score strip");
});

test("a reason gets the icon of the item or stat it names", () => {
    const model = {build: [{id: "3065", name: "Spirit Visage"}], alternatives: []};
    assert.deepEqual(plain(hud.reasonIcon("Spirit Visage boosts its lifesteal", model)), {kind: "item", key: "3065"});
    assert.deepEqual(plain(hud.reasonIcon("Your build has little haste", model)), {kind: "stat", key: "ah"});
    assert.equal(hud.reasonIcon("Strong late game", model), null);
});

test("tags speak the player's language, not the system's", () => {
    assert.deepEqual(plain(hud.baseLine({tier: "OP", rank: 5, rank_total: 237}, "Sett")),
        {text: "Top 2% on Sett", note: "#5 of 237"});
    assert.equal(hud.baseLine({tier: "D", rank: 200, rank_total: 237}, "Sett").text, "#200 of 237 on Sett");
    assert.equal(hud.baseLine({tier: "OP", rank: 67, rank_total: 153, owner_pick: true}, "Miss Fortune").text,
        "Owner's pick on Miss Fortune");
    assert.equal(hud.baseLine({tier: "E", level: "borrowed"}, "Sett").text, "Few data on Sett");
    assert.equal(hud.baseLine({tier: "A", level: "borrowed"}, "Sett").note, "class/global estimate");
    const html = hud.tagHtml({slot: "centre", id: "wh", name: "With Haste", tier: "D", base: "C",
        adjust: -1, reason: "Your build has little haste", rank: 106, rank_total: 237},
        {champion: {name: "Sett"}, build: [], alternatives: []});
    assert.match(html, /class="arr down"/);
    assert.match(html, /from C/);
    assert.match(html, /\/api\/icons\/augment\/wh/);
    assert.doesNotMatch(html, /OCR|unverified|No model/);
});

test("synergy arrows show even when the tier did not move, with the ability icon", () => {
    assert.deepEqual(plain(hud.synergyLine({adjust: 0, signal: 1, signal_reason: "your damage comes from Q"})),
        {dir: "up", text: "your damage comes from Q"});
    assert.deepEqual(plain(hud.synergyLine({adjust: -1, reason: "needs mana"})), {dir: "down", text: "needs mana"});
    assert.equal(hud.synergyLine({adjust: 0, signal: 0}), null);
    const model = {champion: {id: "Sett"}, build: [], alternatives: []};
    assert.deepEqual(plain(hud.reasonIcon("your W is the core of your kit", model)), {kind: "ability", key: "Sett_W"});
    assert.equal(hud.reasonIcon("needs mana", model), null);
});

test("Field 14/12: a flagged weak card shows a Reroll chip", () => {
    const html = hud.tagHtml({slot: "centre", id: "wh", name: "With Haste", tier: "D", base: "D",
        adjust: 0, best: false, reroll: true}, {champion: {name: "Sett"}});
    assert.match(html, /reroll-chip">Reroll</);
    const plain = hud.tagHtml({slot: "left", id: "ew", name: "Ew", tier: "A", base: "A",
        adjust: 0, best: true}, {champion: {name: "Sett"}});
    assert.doesNotMatch(plain, /reroll-chip/);
});

test("Owner 15/12 (B1): an alternative names the planned item it swaps", () => {
    const html = hud.drawerHtml({champion: {name: "Sett"}, build: [], next: null, anvils: [], enemies: [], threats: [],
        alternatives: [{id: "3075", name: "Thornmail", reason: "kills healers",
            replaces: {id: "3065", name: "Spirit Visage", slot: 5}}]});
    assert.match(html, /swap Spirit Visage \(item 5\)/);
});

test("UX1: actual HUD rendering excludes purchase capsule during decisions", () => {
    const nodes = new Map();
    function node() {
        const classes = new Set();
        return {style: {setProperty() {}}, dataset: {}, children: [],
            classList: {add: x => classes.add(x), remove: x => classes.delete(x), contains: x => classes.has(x)},
            replaceChildren() { this.children = []; }, appendChild(x) { this.children.push(x); },
            querySelectorAll() { return []; }};
    }
    const document = {documentElement: node(), createElement: node,
        getElementById(id) { if (!nodes.has(id)) nodes.set(id, node()); return nodes.get(id); }};
    const m = {exports: {}};
    vm.runInNewContext(source, {module: m, document, console});
    const base = {active: true, shop: {open: false}, next: {id: "1", name: "Item", gold: 0},
        build: [], alternatives: [], anvils: [], enemies: [], threats: []};
    const visible = id => !document.getElementById(id).classList.contains("hidden");
    const check = (patch, pill, drawer) => {
        m.exports.render({...base, ...patch}, 1920, 1080);
        assert.equal(visible("hud-pill"), pill);
        assert.equal(visible("hud-drawer"), drawer);
    };
    check({}, true, false);
    check({shop: {open: true}}, false, true);
    check({offer: {count: 3, slots: [{}]}}, false, false);
    check({anvil: {count: 4, cards: [{slot: 0}]}}, false, false);
    check({shop: {open: true}, offer: {count: 3, slots: [{}]}}, false, false);
    check({active: false}, false, false);
    check({next: null}, false, false);
    check({}, true, false);
});
