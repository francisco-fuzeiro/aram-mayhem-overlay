"""Everything on together, then each part off in turn (owner 15/12).

Runs the overlay's real tier path (``server._augment_tier_payload`` with the
in-match adjuster, no augments chosen yet, owner overrides removed) on:

* the owner's gold set and arammayhem.com's combo-tag gold set (good = A or
  better, bad = C or worse), on the current-patch export;
* the 16.23 -> 16.24 AramHex holdout: the tier shown with the 16.23 export
  ranks each champion's augments (ties broken by list rank) against the
  16.24 shrunk lead (Kendall tau, mean lead of the top 5).

Parts that can be switched: ``stat_affinity``, ``kit`` (DeepARAM kit),
``pairs`` (DeepARAM pairs), ``synergy_rules`` (S rules), ``packages``,
``combos`` (arammayhem tags), ``d2`` (sim prior: pass exports built with it
on and off), ``d1`` (sim tier for few-data augments), ``d14`` (official
style tags as a list term). Pairs and packages need augments already chosen,
which the gold labels do not have: they are reported as "not measurable".

    python scripts/evaluate_all_together.py --names augment-names.json \
        --gold-on EXP_24_ON --gold-off EXP_24_OFF \
        --hold-on EXP_23_ON --hold-off EXP_23_OFF --db tierdb.sqlite \
        [--sim sim_prior.json] [--tags tags.json]

Aggregates only; no player data.
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ALL = ("stat_affinity", "kit", "pairs", "synergy_rules", "packages", "combos", "d2", "d1", "d14")
SHIPPED = ("stat_affinity", "kit", "pairs", "synergy_rules", "packages", "combos", "d2")
CUTS = (("OP", .05), ("S", .15), ("A", .30), ("B", .50), ("C", .75), ("D", 1.01))


def _tier_of(p):
    return next(t for t, c in CUTS if p < c)


class Harness:
    def __init__(self, names: dict, sim: dict | None, tags: dict | None, items: dict | None = None):
        self.items = items or {}
        from backend.api import server
        self.server = server
        self.names = names
        self.sim = sim or {}
        self.tags = tags or {}

    # -- the export with D1 / D14 folded in ---------------------------------
    def _patched_export(self, export: dict, on: set) -> dict:
        if not ({"d1", "d14"} & on):
            return export
        cols = export["augment_columns"]
        out = json.loads(json.dumps(export))
        for champ, by_rarity in out["augments"].items():
            rows = [dict(zip(cols, r)) for rar in by_rarity.values() for r in rar]
            meas = [r for r in rows if r["level"] != "borrowed"]
            new = {}
            if "d14" in on and meas:
                style = self._styles(export, champ)
                score = {}
                for r in meas:
                    t = set(self.tags.get(r["augment_id"], []))
                    bonus = .5 if t & style else -.5 if t & {"ap", "ad", "crit", "onhit", "lethality"} else 0
                    score[r["augment_id"]] = (r["effect_pp"] or 0) + bonus
                order = sorted(score, key=lambda a: -score[a])
                new.update({a: _tier_of((i + .5) / len(order)) for i, a in enumerate(order)})
                shift = {a: score[a] - (r["effect_pp"] or 0) for a, r in
                         ((r["augment_id"], r) for r in meas)}
            if "d1" in on:
                s = self.sim.get(champ, {})
                ranked = sorted(s, key=lambda a: -s[a])
                pos = {a: (i + .5) / len(ranked) for i, a in enumerate(ranked)}
                for r in rows:
                    if r["level"] == "borrowed" and r["augment_id"] in pos:
                        t = _tier_of(pos[r["augment_id"]])
                        new[r["augment_id"]] = t if t not in ("OP", "S", "A") else "B"
            ti, ei = cols.index("tier"), cols.index("effect_pp")
            for rar in by_rarity.values():
                for r in rar:
                    if r[0] in new:
                        r[ti] = new[r[0]]
                    # the shown tier is re-placed from effect_pp: move it too
                    if "d14" in on and meas and r[ei] is not None:
                        r[ei] = r[ei] + shift.get(r[0], 0)
        return out

    @staticmethod
    def _styles(export, champ):
        it = (export.get("items") or {}).get(champ) or {}
        if isinstance(it, list):
            return set()
        st = {it.get("default_style")}
        sd = it.get("stat_demand") or {}
        if sd.get("crit", 0) > .15:
            st.add("crit")
        if sd.get("as", 0) > .1:
            st.add("onhit")
        if sd.get("lethality", 0) > .08:
            st.add("lethality")
        return st

    # -- the shown tier ------------------------------------------------------
    def shown(self, export_path: Path, pairs, on: set) -> dict:
        from backend.engine import augment_combos, augment_synergies, augment_affinity
        from backend.engine.deeparam_knowledge import load_knowledge
        from backend.tierdb.runtime import TierListProvider
        srv = self.server
        export = json.loads(Path(export_path).read_text(encoding="utf-8"))
        patched = self._patched_export(export, on)
        tmp = Path("/tmp/_eval_all_export.json")
        tmp.write_text(json.dumps(patched), encoding="utf-8")
        provider = TierListProvider(export_path=tmp, enabled=lambda: True)
        orig = provider.augment_tier

        def no_owner(champ, aid):   # judge the data, not the owner's overrides
            e = orig(champ, aid)
            if e and e.get("owner_pick"):
                e = dict(e, tier=e.get("data_tier") or e.get("tier"), owner_pick=False)
            return e
        provider.augment_tier = no_owner
        srv.tier_service.provider = provider
        srv.tier_service.enabled = lambda: True

        from backend.engine import deeparam_knowledge
        syn_data = augment_synergies._load(str(augment_synergies.SYNERGY_FILE))
        syn_data = dict(syn_data, settings=dict(syn_data.get("settings") or {},
                                                enabled="synergy_rules" in on,
                                                packages_enabled="packages" in on))
        syn = augment_synergies.SynergyTable(syn_data)
        deep = deeparam_knowledge.load_knowledge(force_enabled=True)
        deep.settings.update(kit_enabled="kit" in on, pairs_enabled="pairs" in on)
        aff = augment_affinity.load_affinities()
        aff.settings["enabled"] = "stat_affinity" in on
        combos = augment_combos.load_combos_table() if "combos" in on else augment_combos.ComboTable([])
        saved = (augment_synergies.load_table, deeparam_knowledge.load_knowledge,
                 augment_affinity.load_affinities, augment_combos.load_combos_table)
        augment_synergies.load_table = lambda *_a, **_k: syn
        deeparam_knowledge.load_knowledge = lambda *_a, **_k: deep
        augment_affinity.load_affinities = lambda *_a, **_k: aff
        augment_combos.load_combos_table = lambda *_a, **_k: combos
        sd = SimpleNamespace(
            get_champion=srv.static_data.get_champion,
            get_item=lambda i: self.items.get(str(i)),
            get_augment=lambda a: SimpleNamespace(name=self.names.get(str(a))) if str(a) in self.names else None,
        )
        out = {}
        try:
            by_champ = {}
            for champ, aid in pairs:
                by_champ.setdefault(champ, []).append(aid)
            for champ, aids in by_champ.items():
                ref = ((export.get("items") or {}).get(champ) or {}).get("reference") or []
                mayhem = {"adapted": [{"id": str(i)} for i in ref]}   # the planned build
                adjust = srv._offer_context_adjuster(champ, [], mayhem, None, sd)
                payload = srv._augment_tier_payload(champ, aids, adjust)
                for aid, t in payload["augment_tiers"].items():
                    out[(champ, aid)] = (t.get("adjusted_tier") or t.get("tier"), t.get("rank") or 999)
        finally:
            (augment_synergies.load_table, deeparam_knowledge.load_knowledge,
             augment_affinity.load_affinities, augment_combos.load_combos_table) = saved
            aff.settings["enabled"] = True
        return out


_TAGS = {"crit": "CriticalStrike", "as": "AttackSpeed", "ad": "Damage", "ap": "SpellDamage",
         "hp": "Health", "armor": "Armor", "mr": "SpellBlock", "ah": "AbilityHaste",
         "lifesteal": "LifeSteal", "omnivamp": "SpellVamp", "mana": "Mana",
         "lethality": "ArmorPenetration", "armor_pen": "ArmorPenetration",
         "magic_pen": "MagicPenetration", "magic_pen_pct": "MagicPenetration"}


def items_from_sim(path: Path) -> dict:
    """Item id -> object with DDragon-like tags, from DeepARAM's simulator items (MIT).
    Only for this offline check: the app reads DDragon's own tags."""
    out = {}
    for it in json.loads(path.read_text(encoding="utf-8"))["items"].values():
        tags = sorted({_TAGS[k] for k in (it.get("stats") or {}) if k in _TAGS})
        out[str(it.get("id"))] = SimpleNamespace(tags=tags, name=it.get("name"), id=str(it.get("id")))
    return out


def _gold_pairs(path: Path):
    return [(p["champion"], str(p["augment_id"]), p.get("label"), p.get("augment"))
            for p in json.loads(path.read_text(encoding="utf-8"))["pairs"]]


def gold_score(shown, gold):
    from scripts.evaluate_owner_gold import verdict
    hit = n = 0
    miss = []
    for champ, aid, label, name in gold:
        v = verdict(label, (shown.get((champ, aid)) or (None,))[0])
        if v is None:
            continue
        n += 1
        hit += int(v)
        if not v:
            miss.append(f"{champ}+{name} ({label}, {shown[(champ, aid)][0]})")
    return hit, n, miss


def holdout(db: Path):
    c = sqlite3.connect(db)

    def load(snap):
        ch = {r[0]: (r[1], r[2]) for r in c.execute(
            "select champion_id,wins,n from observation where snapshot_id=? and scope='champion'", (snap,))}
        pa = {(r[0], r[1]): (r[2], r[3]) for r in c.execute(
            "select champion_id,augment_id,wins,n from observation where snapshot_id=? and scope='champ_aug'", (snap,))}
        return ch, pa
    ch, pa = load(4)
    lead = {}
    for (cid, aid), (w, n) in pa.items():
        if n >= 200 and cid in ch:
            base = ch[cid][0] / ch[cid][1]
            lead[(cid, str(aid))] = ((w + 300 * base) / (n + 300) - base) * 100
    return lead


def _kendall(x, y):
    n = len(x)
    s = dx_n = dy_n = 0
    for i in range(n):
        for j in range(i + 1, n):
            a = (x[i] > x[j]) - (x[i] < x[j])
            b = (y[i] > y[j]) - (y[i] < y[j])
            s += a * b
            dx_n += a != 0
            dy_n += b != 0
    return s / math.sqrt(dx_n * dy_n) if dx_n and dy_n else None


def hold_score(shown, lead):
    from backend.tierdb.augment_tiers import TIER_ORDER
    by = {}
    for (champ, aid), (tier, rank) in shown.items():
        if (champ, aid) in lead and tier in TIER_ORDER:
            by.setdefault(champ, []).append((-(TIER_ORDER.index(tier) * 10000 + rank), lead[(champ, aid)]))
    taus, tops = [], []
    for rows in by.values():
        if len(rows) < 5:
            continue
        t = _kendall([r[0] for r in rows], [r[1] for r in rows])
        if t is not None:
            taus.append(t)
        rows.sort(key=lambda r: -r[0])
        tops.append(sum(r[1] for r in rows[:5]) / 5)
    return round(sum(taus) / len(taus), 3), round(sum(tops) / len(tops), 2)


def _n(s):
    return int(s.split("/")[0])


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("names", "gold-on", "gold-off", "hold-on", "hold-off", "db"):
        ap.add_argument("--" + k, type=Path, required=True)
    ap.add_argument("--sim", type=Path, default=Path("data/augments/sim_prior.json"))
    ap.add_argument("--tags", type=Path)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--items", type=Path, help="DeepARAM simulator/data/items.json (item tags offline)")
    ap.add_argument("--styles-export", type=Path, help="export whose items give D14 its styles")
    a = ap.parse_args(argv)
    names = json.loads(a.names.read_text(encoding="utf-8"))
    sim_doc = json.loads(a.sim.read_text(encoding="utf-8")) if a.sim.exists() else {}
    sim = sim_doc.get("champions", sim_doc)
    styles_src = json.loads(a.styles_export.read_text(encoding="utf-8")) if a.styles_export else None
    tags = json.loads(a.tags.read_text(encoding="utf-8")).get("augments", {}) if a.tags else {}
    h = Harness(names, sim, tags, items_from_sim(a.items) if a.items else None)
    root = Path(__file__).resolve().parent.parent / "data" / "augments"
    owner, amm = _gold_pairs(root / "owner_gold.json"), _gold_pairs(root / "arammayhem_gold.json")
    lead = holdout(a.db)
    gold_keys = [(c, i) for c, i, *_ in owner + amm]
    hold_keys = list(lead)

    def run(on):
        on = set(on)
        g = h.shown(a.gold_on if "d2" in on else a.gold_off, gold_keys, on)
        s = h.shown(a.hold_on if "d2" in on else a.hold_off, hold_keys, on)
        o, m = gold_score(g, owner), gold_score(g, amm)
        return {"owner": f"{o[0]}/{o[1]}", "arammayhem": f"{m[0]}/{m[1]}",
                "holdout_tau_top5": hold_score(s, lead), "owner_miss": o[2]}
    rows = {"none": run(()), "shipped": run(SHIPPED), "all": run(ALL)}
    for part in ALL:
        rows[f"only+{part}"] = run({part})
    for part in ALL:
        rows[f"all-{part}"] = run(set(ALL) - {part})
    best = set(ALL)
    while True:   # greedy: drop any part whose removal helps both gold sets without hurting the holdout
        base = run(best)
        gain = []
        for part in sorted(best):
            r = run(best - {part})
            d = (_n(r["owner"]) - _n(base["owner"]), _n(r["arammayhem"]) - _n(base["arammayhem"]),
                 r["holdout_tau_top5"][0] - base["holdout_tau_top5"][0])
            if d[0] >= 0 and d[1] >= 0 and d[2] >= -0.002 and (d[0] + d[1]) > 0:
                gain.append((d[0] + d[1], part))
        if not gain:
            break
        best.discard(max(gain)[1])
    rows["best"] = dict(run(best), parts=sorted(best))
    if a.json:
        print(json.dumps(rows, indent=1))
    else:
        for k, v in rows.items():
            print(f"{k:22} owner {v['owner']:8} arammayhem {v['arammayhem']:8} holdout {v['holdout_tau_top5']}")
        print("\nowner misses with everything on:")
        for x in rows["all"]["owner_miss"]:
            print("  ", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
