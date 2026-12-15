"""Judge the exported tier list against the owner's good/bad labels.

Owner 14/12: win rate alone placed augments the owner knows are strong
(Miss Fortune + Vulnerability) far down. ``data/augments/owner_gold.json``
holds the owner's labels; this script reports how many the DATA tier (owner
overrides removed) gets right, so a weighting change can be compared before
and after. Labels: good = A or better, bad = C or worse.

    python scripts/evaluate_owner_gold.py [--export PATH] [--json]

Output is aggregate plus one line per labelled pair; no player data.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.tierdb.augment_tiers import TIER_ORDER  # noqa: E402
from backend.tierdb.runtime import DEFAULT_EXPORT_FILE, TierListProvider  # noqa: E402

GOLD_FILE = Path(__file__).resolve().parent.parent / "data" / "augments" / "owner_gold.json"
# Owner 15/12 (site matrix R1): second gold set from arammayhem.com combo tags.
SECOND_GOLD_FILE = GOLD_FILE.with_name("arammayhem_gold.json")
GOOD_AT_LEAST = "A"
BAD_AT_MOST = "C"


def verdict(label: str, tier: str | None) -> bool | None:
    if tier not in TIER_ORDER:
        return None
    i = TIER_ORDER.index(tier)
    if label == "good":
        return i <= TIER_ORDER.index(GOOD_AT_LEAST)
    if label == "bad":
        return i >= TIER_ORDER.index(BAD_AT_MOST)
    return None


def evaluate(export: Path, gold: Path = GOLD_FILE) -> dict:
    provider = TierListProvider(export_path=export, enabled=lambda: True)
    rows, hits, scored = [], 0, 0
    for pair in json.loads(gold.read_text(encoding="utf-8"))["pairs"]:
        entry = provider.augment_tier(pair["champion"], str(pair["augment_id"])) or {}
        tier = entry.get("data_tier") if entry.get("owner_pick") else entry.get("tier")
        ok = verdict(pair.get("label"), tier)
        if ok is not None:
            scored += 1
            hits += int(ok)
        rows.append({"champion": pair["champion"], "augment": pair["augment"],
                     "label": pair.get("label"), "data_tier": tier,
                     "rank": entry.get("rank"), "rank_total": entry.get("rank_total"), "ok": ok})
    return {"labelled": scored, "agree": hits, "rows": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path, default=DEFAULT_EXPORT_FILE)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--gold", type=Path, default=GOLD_FILE,
                        help="gold file (owner_gold.json or arammayhem_gold.json)")
    parser.add_argument("--both", action="store_true",
                        help="print the totals of the owner set and the arammayhem set")
    args = parser.parse_args(argv)
    if args.both:
        for gold in (GOLD_FILE, SECOND_GOLD_FILE):
            r = evaluate(args.export, gold)
            good = [x for x in r["rows"] if x["label"] == "good" and x["ok"] is not None]
            bad = [x for x in r["rows"] if x["label"] == "bad" and x["ok"] is not None]
            print(f"{gold.name}: agreed {r['agree']}/{r['labelled']} "
                  f"(good in A+ {sum(x['ok'] for x in good)}/{len(good)}, "
                  f"bad in C- {sum(x['ok'] for x in bad)}/{len(bad)})")
        return 0
    report = evaluate(args.export, args.gold)
    if args.json:
        print(json.dumps(report, indent=1))
        return 0
    print(f"owner labels agreed: {report['agree']}/{report['labelled']}")
    for r in report["rows"]:
        mark = {True: "ok ", False: "BAD", None: " - "}[r["ok"]]
        print(f"{mark} {r['champion']:12} {r['augment']:28} label={r['label']!s:5} "
              f"tier={r['data_tier']} #{r['rank']}/{r['rank_total']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
