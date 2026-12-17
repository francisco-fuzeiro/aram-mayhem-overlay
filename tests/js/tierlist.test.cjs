"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const tl = require("../../frontend/tierlist.js");

const champs = [
    {id: "kaisa", name: "Kai'Sa", tier: "OP"},
    {id: "ahri", name: "Ahri", tier: "S"},
    {id: "nunu", name: "Nunu & Willump", tier: "S"},
    {id: "x", name: "Odd", tier: "??"},
];

test("groups keep tier order and server order inside a tier", () => {
    const groups = tl.groupByTier(champs, "");
    assert.deepEqual(groups.map((g) => g.tier), ["OP", "S", "E"]);
    assert.deepEqual(groups[1].rows.map((r) => r.id), ["ahri", "nunu"]);
});

test("search ignores case, accents and punctuation", () => {
    assert.deepEqual(tl.groupByTier(champs, "KAISA")[0].rows.map((r) => r.id), ["kaisa"]);
    assert.deepEqual(tl.groupByTier(champs, "nunu &")[0].rows.map((r) => r.id), ["nunu"]);
    assert.equal(tl.groupByTier(champs, "zzz").length, 0);
});

test("credit links are https only and escaped", () => {
    const html = tl.creditHtml([
        {label: "AramMeta", url: "https://arammeta.com/en/champions/ahri/?ref=mayhem-overlay"},
        {label: "<b>x</b>", url: "javascript:alert(1)"},
    ]);
    assert.match(html, /^Data: <a href="https:\/\/arammeta\.com\/en\/champions\/ahri\/\?ref=mayhem-overlay"/);
    assert.ok(!html.includes("javascript:"));
    assert.ok(html.includes("&lt;b&gt;x&lt;/b&gt;"));
    assert.equal(tl.creditHtml([]), "");
});

test("augment rows show marks, never numbers", () => {
    const html = tl.augmentsHtml(tl.groupByTier([
        {id: "1", name: "Vulnerability", tier: "OP", rarity: "gold", owner_pick: true},
        {id: "2", name: "Rare One", tier: "A", rarity: "prismatic", few_data: true},
    ], ""));
    assert.ok(html.includes("Owner's pick") && html.includes("Few data"));
    assert.ok(!/%|games|win/i.test(html));
});

test("builds show share, core items and no win rate", () => {
    const html = tl.buildsHtml([
        {style: "bruiser", label: "Bruiser", share: 40, default: true,
         items: [{id: "3084", name: "Heartsteel", core: true},
                 {id: "3004", name: "Manamune → Muramana", core: false}],
         boots: {id: "3047", name: "Plated <Steelcaps>"}},
        {style: "ad", label: "AD", share: 35, default: false, items: [{id: "3153", name: "BotRK"}]},
    ]);
    assert.ok(html.includes("~40% of builds · most played"));
    assert.ok(html.includes('tl-build-item core'));
    assert.ok(html.includes("Manamune → Muramana"));
    assert.ok(html.includes("&lt;Steelcaps&gt;"));
    assert.ok(!/win/i.test(html));
    assert.equal(tl.buildsHtml([]), "");
});

test("arammayhem combo tags show as marks with the credit (owner 15/12)", () => {
    const html = tl.augmentsHtml(tl.groupByTier([
        {id: "1", name: "Infernal Conduit", tier: "OP", rarity: "prismatic", combo: "god"},
        {id: "2", name: "Minionmancer", tier: "B", rarity: "gold", combo: "trap"},
    ], ""));
    assert.ok(html.includes(">Combo<") && html.includes(">Trap combo<"));
    assert.ok(html.includes('title="Data: arammayhem.com"'));
});
