"""Simulated performance prior per champion x augment (owner 15/12, DeepARAM D2).

Runs DeepARAM's MIT simulator (github.com/nicothomas02/DeepARAM, ``simulator/``,
build with ``make -C simulator``) on each champion's reference build from our
tier list export, alone and with every modeled augment of its Mayhem pool.
The enemy pool drops every Tencent statistic (pick weight, damage shares, win
rate, death time, CC rating, CN builds); enemies use our export's reference
builds and a CC level from our own champion data.

Score = performance metric decided 14/12, relative to the champion's own
augments: 2 x z(damage per fight) + z(healing + shielding) + z(damage taken +
mitigated). Writes ``data/augments/sim_prior.json``.

    python scripts/build_sim_prior.py DEEPARAM_DIR [--export ~/.aram-oracle/tierlist.json]
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "augments" / "sim_prior.json"
WEIGHTS = {"dmg": 2.0, "sus": 1.0, "tank": 1.0}


def norm(s) -> str:
    return "".join(c for c in str(s or "").lower() if c.isalnum())


def neutral_pool(pool: dict, export: dict, id2key: dict, champs: dict) -> dict:
    cc_of = {}
    for k, c in champs.items():
        r = (c.get("cc_profile") or {}).get("cc_uptime_rating")
        if isinstance(r, (int, float)):
            cc_of[norm(k)] = 1 if r < 0.1 else 2 if r < 0.25 else 3
    n = len(pool["enemies"])
    for e in pool["enemies"]:
        key = norm(e["id"])
        ref = (export["items"].get(key) or {}).get("reference") or []
        e["build"] = {"items": [id2key[i] for i in ref if i in id2key], "augments": []}
        e.update(weight=10.0 / n, damage_share=0.2, damage_taken_share=0.2, win_rate=0.5,
                 avg_death_time=0.0, cc=cc_of.get(key, 2))
        e.pop("name_cn", None)
    pool["meta"] = {"source": "neutral pool: Tencent statistics removed; enemy builds from "
                              "our tier list export", "level": 18}
    return pool


def terms(s: dict) -> dict:
    g = lambda k: float(s.get(k) or 0)  # noqa: E731
    return {"dmg": math.log(max(1.0, g("mean_dps") * g("time_alive"))),
            "sus": math.log(1 + g("healing") + g("shielding") + g("heal_shield_allies")),
            "tank": math.log(1 + g("damage_taken") + g("damage_mitigated"))}


def zscores(base: dict, rows: dict) -> dict:
    out = {a: 0.0 for a in rows}
    for t, w in WEIGHTS.items():
        v = [rows[a][t] - base[t] for a in rows]
        mean = sum(v) / len(v)
        sd = math.sqrt(sum((x - mean) ** 2 for x in v) / len(v)) or 1.0
        for a, x in zip(rows, v):
            out[a] += w * (x - mean) / sd
    return {a: round(z, 3) for a, z in out.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("deeparam", type=Path)
    ap.add_argument("--export", type=Path, default=Path.home() / ".aram-oracle" / "tierlist.json")
    ap.add_argument("--trials", type=int, default=300)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args(argv)
    sim_dir = args.deeparam / "simulator"
    exe = sim_dir / ("mayhem_sim.exe" if sys.platform == "win32" else "mayhem_sim")
    export = json.loads(args.export.read_text(encoding="utf-8"))
    champs = json.loads((ROOT / "data" / "champions" / "champions.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        shutil.copytree(sim_dir / "data", data)
        items = json.loads((data / "items.json").read_text(encoding="utf-8"))["items"]
        id2key = {str(v["id"]): k for k, v in items.items()}
        augs = json.loads((data / "augments.json").read_text(encoding="utf-8"))["augments"]
        modeled = {k for k, v in augs.items() if v.get("confidence") in ("verified", "approx")}
        pool = json.loads((data / "cn_enemy_pool.json").read_text(encoding="utf-8"))
        (data / "neutral_enemy_pool.json").write_text(json.dumps(
            neutral_pool(pool, export, id2key, champs)), encoding="utf-8")
        (data / "cn_enemy_pool.json").unlink()
        rules = data / "mayhem_rules.json"
        rules.write_text(rules.read_text(encoding="utf-8").replace(
            '"cn_enemy_pool.json"', '"neutral_enemy_pool.json"'), encoding="utf-8")
        base_cmd = [str(exe), "--rules", str(rules)]
        listing = json.loads(subprocess.run(base_cmd + ["--list", "--json"], capture_output=True,
                                            text=True, check=True).stdout)["champions"]

        def run(champ, build, aug):
            cmd = base_cmd + ["--champ", champ, "--items", ",".join(build), "--json",
                              "--trials", str(args.trials), "--threads", "1", "--seed", "7"]
            if aug:
                cmd += ["--augs", aug]
            r = subprocess.run(cmd, capture_output=True, text=True)
            try:
                return terms(json.loads(r.stdout)["builds"][0]["summary"])
            except (ValueError, KeyError, IndexError):
                return None

        def job(c):
            key = norm(c["id"])
            ref = export["items"].get(key) or {}
            build = [id2key[i] for i in [ref.get("boots_reference")] + (ref.get("reference") or [])
                     if i and i in id2key]
            base = run(c["id"], build, None) if build else None
            if not base:
                return key, None
            rows = {}
            for a in c["augments"]:
                if a in modeled:
                    t = run(c["id"], build, a)
                    if t:
                        rows[str(augs[a]["id"])] = t
            return key, zscores(base, rows) if len(rows) >= 5 else None

        with ThreadPoolExecutor(args.jobs) as ex:
            result = {k: v for k, v in ex.map(job, listing) if v}
    out = {"version": "sim_prior_" + str(export.get("patch")),
           "source": "DeepARAM simulator (MIT, Nico Thomas) with a neutral enemy pool and our "
                     "reference builds (AramHex CC BY-NC + AramMeta). Score = 2 z(damage) + "
                     "z(healing+shielding) + z(damage taken+mitigated) within the champion.",
           "weights": WEIGHTS, "champions": result}
    OUT.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"champions={len(result)} pairs={sum(len(v) for v in result.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
