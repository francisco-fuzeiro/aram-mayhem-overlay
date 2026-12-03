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

test("the build drawer docks to whichever side of the shop has room", () => {
    assert.equal(hud.drawerPosition(1920, 1080, [0.1, 0.1, 0.5, 0.7]).side, "right");
    const left = hud.drawerPosition(1920, 1080, [0.5, 0.2, 0.45, 0.7]);
    assert.equal(left.side, "left");
    assert.ok(left.left + 340 <= 0.5 * 1920);
    assert.ok(Math.abs(left.top - 0.2 * 1080) < 1e-9);
    assert.equal(hud.drawerPosition(1920, 1080, [0.02, 0.1, 0.96, 0.7]).side, "over");
    assert.equal(hud.drawerPosition(1920, 1080, null).side, "fallback");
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
    assert.equal(hud.baseLine({tier: "E", level: "borrowed"}, "Sett").text, "No games on Sett yet");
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
