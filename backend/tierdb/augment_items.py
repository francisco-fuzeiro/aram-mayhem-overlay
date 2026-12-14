"""Chosen augments pull their items forward in the build plan (owner 14/12, proposal 4).

Rules live in data/augments/augment_items.json. For each chosen augment that
matches a rule, the best-ranked rule item for this champion moves to the first
slot the player has not bought yet (slot 2 or later; slot 1 for 'force' rules,
whose augment upgrades that item). An item outside the plan replaces the last
unowned slot. A rule item must rank in the top half of the champion's measured
item list, so Ethereal Weapon on a champion that never buys on-hit pulls
nothing. At most MAX_PULLS items move.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

RULES_FILE = Path(__file__).resolve().parents[2] / "data" / "augments" / "augment_items.json"
MAX_PULLS = 2


def _norm(text) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def load_rules(path: Path = RULES_FILE) -> list[dict]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rules = []
    for r in data.get("rules") or []:
        rules.append({"id": r.get("id"), "force": bool(r.get("force")),
                      "augments": {_norm(a) for a in r.get("augments") or []},
                      "items": [_norm(i) for i in r.get("items") or []],
                      "reason": r.get("reason") or ""})
    # A rule whose augment upgrades the item wins over a general stat rule.
    return sorted(rules, key=lambda r: not r["force"])


def pull_augment_items(plan, owned, augment_names, finals, item_ids_by_name,
                       conflicts=lambda a, b: False, rules=None):
    """Return (plan, pulls). pulls: [{augment, item, rule, reason}]."""
    rules = load_rules() if rules is None else rules
    plan = list(plan)
    if not plan or not rules:
        return plan, []
    total = len(finals or {})
    rank = {i: (e or {}).get("rank") for i, e in (finals or {}).items()}
    pulls = []
    for aug in augment_names:
        if len(pulls) >= MAX_PULLS:
            break
        key = _norm(aug)
        for rule in rules:
            if key not in rule["augments"]:
                continue
            candidates = []
            for nm in rule["items"]:
                iid = item_ids_by_name.get(nm)
                if not iid or iid in owned:
                    continue
                r = rank.get(iid)
                if not rule["force"] and (r is None or not total or r > total / 2):
                    continue
                candidates.append((r if r is not None else 10**6, iid))
            if any(item_ids_by_name.get(nm) in owned for nm in rule["items"]):
                break   # the player already built for this augment
            for _r, iid in sorted(candidates):
                if any(o != iid and conflicts(o, iid) for o in owned):
                    continue
                start = 0 if rule["force"] else 1
                first_open = next((i for i, x in enumerate(plan)
                                   if i >= start and x not in owned), None)
                if first_open is None:
                    break
                if iid in plan:
                    if plan.index(iid) <= first_open:
                        break   # already early enough
                    plan.pop(plan.index(iid))
                else:
                    clash = next((i for i, x in enumerate(plan)
                                  if x not in owned and conflicts(x, iid)), None)
                    drop = clash if clash is not None else max(
                        i for i, x in enumerate(plan) if x not in owned)
                    plan.pop(drop)
                    first_open = next((i for i, x in enumerate(plan)
                                       if i >= start and x not in owned), len(plan))
                plan.insert(first_open, iid)
                pulls.append({"augment": aug, "item": iid, "rule": rule["id"],
                              "reason": rule["reason"]})
                break
            break
    return plan, pulls
