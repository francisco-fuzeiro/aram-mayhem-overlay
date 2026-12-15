"""Import DeepARAM's own (MIT) augment knowledge into ``data/augments/deeparam.json``.

Owner 15/12 approved (thread "Procurar mais fontes de dados com licença
aberta"): DeepARAM (github.com/nicothomas02/DeepARAM, MIT, Nico Thomas) is a
second source for augment synergies. Only files that are the author's own
work are read; anything derived from AramHex (CC BY-NC) or Tencent (no
licence) is NOT imported:

* ``data/estimates/augment_synergy_rules.json`` -> augment pairs (hand-written
  from augment text / wiki; points = win-rate points, 2 strong, 1 some,
  negative = clash).
* ``web/src/data/kit-interactions.json`` -> champion x augment interactions
  checked by hand against each kit.
* ``data/estimates/item_slots.json`` -> legendary slot (1st..6th) each item is
  first bought in, per champion, from the author's own archive of games.

    python scripts/import_deeparam.py PATH_TO_DEEPARAM_CLONE [--commit SHA]

The output keeps ``settings.enabled = false``: nothing changes in the overlay
until the owner switches it on after the gold check and the author's reply.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "augments" / "deeparam.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build(root: Path, commit: str | None = None) -> dict:
    sim_augs = _load(root / "simulator" / "data" / "augments.json")["augments"]
    key_name = {k: v.get("name") for k, v in sim_augs.items() if isinstance(v, dict)}
    id_name = _load(root / "web" / "src" / "data" / "augment-names.json")

    pairs, skipped = [], 0
    for p in _load(root / "data" / "estimates" / "augment_synergy_rules.json")["pairs"]:
        a, b = key_name.get(p.get("a")), key_name.get(p.get("b"))
        pts = p.get("points")
        if not a or not b or not isinstance(pts, (int, float)):
            skipped += 1          # unknown key or order-dependent pair
            continue
        pairs.append({"a": a, "b": b, "points": pts, "why": p.get("why")})

    kit = []
    for k in _load(root / "web" / "src" / "data" / "kit-interactions.json")["interactions"]:
        name = id_name.get(str(k.get("augment")))
        if not name or not k.get("champion"):
            continue
        kit.append({"champion": k["champion"], "augment": name,
                    "augment_id": str(k.get("augment")), "text": k.get("text"),
                    "confirmed": k.get("confirmed") is True})

    slots_raw = _load(root / "data" / "estimates" / "item_slots.json")
    slots = {"all": slots_raw.get("all"), "champions": slots_raw.get("champions")}

    return {
        "version": "deeparam_" + (commit or "unknown"),
        "source": "DeepARAM (https://github.com/nicothomas02/DeepARAM), MIT License, "
                  "Copyright (c) 2026 Nico Thomas. Only the author's own files: "
                  "augment_synergy_rules.json, kit-interactions.json, item_slots.json.",
        "license": "MIT",
        "status": "Approved 15/12 (owner) behind a flag: off until the gold check and "
                  "the author's confirmation that MIT covers these data files.",
        "settings": {"enabled": False, "kit_enabled": True, "pairs_enabled": True,
                     "kit_only_confirmed": True, "pair_points_per_vote": 2.0,
                     "slots_enabled": True},
        "pairs": pairs,
        "pairs_skipped": skipped,
        "kit": kit,
        "item_slots": slots,
        "item_slots_about": slots_raw.get("_about"),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--commit")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    data = build(args.root, args.commit)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"pairs={len(data['pairs'])} skipped={data['pairs_skipped']} kit={len(data['kit'])} "
          f"slot_champions={len(data['item_slots']['champions'] or {})}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
