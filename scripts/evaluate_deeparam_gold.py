"""Does DeepARAM's kit knowledge agree with the owner's labels? (owner 15/12)

Compares, on the labelled champion x augment pairs, the tier shown today
(data tier + champion x stat affinity) with the same plus DeepARAM's
hand-checked kit interactions (+1 tier at most). Labels: owner gold
(``data/augments/owner_gold.json``) and, optionally, arammayhem.com's editorial
combo tags (god/strong = good, trap = bad) given as ``--combos`` (a text file
with lines ``god=Champ:augment_key,...``) plus ``--names`` (augment id -> name
JSON) to resolve their augment keys.

    python scripts/evaluate_deeparam_gold.py --export ~/.aram-oracle/tierlist.json \
        [--combos FILE --names FILE] [--include-unverified]

Aggregates only; no player data.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.engine.augment_affinity import load_affinities  # noqa: E402
from backend.engine.augment_synergies import _norm  # noqa: E402
from backend.engine.deeparam_knowledge import load_knowledge  # noqa: E402
from backend.tierdb.context_adjust import shift_tier  # noqa: E402
from backend.tierdb.runtime import DEFAULT_EXPORT_FILE, TierListProvider  # noqa: E402
from scripts.evaluate_owner_gold import GOLD_FILE, verdict  # noqa: E402


def _raise(tier, level, step):
    if not step:
        return tier
    return shift_tier(tier, step, "champion" if level == "borrowed" else level)


def _labels(gold: Path, combos: Path | None, names: Path | None):
    out = [(p["champion"], str(p["augment_id"]), p.get("augment"), p.get("label"), "owner")
           for p in json.loads(gold.read_text(encoding="utf-8"))["pairs"]]
    if combos and names:
        # Arena augments reuse Mayhem names with ids under 1000; keep Mayhem's.
        by_name = {}
        for i, n in sorted(json.loads(names.read_text(encoding="utf-8")).items(),
                           key=lambda kv: int(kv[0]) >= 1000):
            by_name[_norm(n)] = i
        for line in combos.read_text(encoding="utf-8").splitlines():
            if "=" not in line or line.startswith("#"):
                continue
            tag, items = line.split("=", 1)
            label = {"god": "good", "strong": "good", "trap": "bad"}.get(tag.strip())
            for item in filter(None, items.split(",")):
                champ, key = item.split(":", 1)
                aid = by_name.get(_norm(key.replace("___", " - ")))
                if label and aid:
                    out.append((_norm(champ), aid, key, label, "arammayhem"))
    return out


def evaluate(export: Path, gold: Path = GOLD_FILE, combos=None, names=None,
             include_unverified=False) -> dict:
    provider = TierListProvider(export_path=export, enabled=lambda: True)
    aff = load_affinities()
    deep = load_knowledge(force_enabled=True)
    deep.settings["kit_only_confirmed"] = not include_unverified
    kit_by_id = {(_norm(k["champion"]), str(k.get("augment_id"))): k
                 for k in json.loads(Path(deep_file()).read_text(encoding="utf-8"))["kit"]}
    res = {}
    for champ, aid, aug, label, source in _labels(gold, combos, names):
        entry = provider.augment_tier(champ, aid) or {}
        tier = entry.get("data_tier") if entry.get("owner_pick") else entry.get("tier")
        level = entry.get("level")
        k = kit_by_id.get((_norm(champ), aid))
        name = k["augment"] if k else (aug or "")
        a_step, _ = aff.evaluate(name, champ)
        before = _raise(tier, level, a_step)
        d_step = 0 if a_step else deep.kit_step(name, champ)[0] if k else 0
        after = _raise(before, level, d_step)
        r = res.setdefault(source, {"scored": 0, "before": 0, "after": 0, "fired": 0,
                                    "fixed": [], "broke": []})
        vb, va = verdict(label, before), verdict(label, after)
        if vb is None:
            continue
        r["scored"] += 1
        r["before"] += int(vb)
        r["after"] += int(va)
        r["fired"] += int(bool(d_step))
        if va and not vb:
            r["fixed"].append(f"{champ}+{name} {before}->{after}")
        if vb and not va:
            r["broke"].append(f"{champ}+{name} {before}->{after}")
    return res


def deep_file():
    from backend.engine.deeparam_knowledge import DEEPARAM_FILE
    return DEEPARAM_FILE


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", type=Path, default=DEFAULT_EXPORT_FILE)
    ap.add_argument("--combos", type=Path)
    ap.add_argument("--names", type=Path)
    ap.add_argument("--include-unverified", action="store_true")
    args = ap.parse_args(argv)
    print(json.dumps(evaluate(args.export, GOLD_FILE, args.combos, args.names,
                              args.include_unverified), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
