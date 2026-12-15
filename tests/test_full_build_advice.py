"""Owner 15/12: components never make a build 'complete'; a full build keeps
getting advice (swap, Anvil stats); anti-heal tracks enemy heals."""
from types import SimpleNamespace

from backend.api import server
from backend.engine.situational_items import Facts, fire_rules, gather_facts

ITEMS = {
    "1": SimpleNamespace(name="A", final=True, boots=False, item_class="legendary", tags=[]),
    "2": SimpleNamespace(name="B", final=True, boots=False, item_class="legendary", tags=[]),
    "3": SimpleNamespace(name="C", final=True, boots=False, item_class="legendary", tags=[]),
    "4": SimpleNamespace(name="D", final=True, boots=False, item_class="legendary", tags=[]),
    "5": SimpleNamespace(name="E", final=True, boots=False, item_class="legendary", tags=[]),
    "6": SimpleNamespace(name="Boots", final=True, boots=True, item_class="boots_tier2", tags=[]),
    "7": SimpleNamespace(name="Off plan", final=True, boots=False, item_class="legendary", tags=[]),
    "8": SimpleNamespace(name="Planned", final=True, boots=False, item_class="legendary", tags=[]),
    "9": SimpleNamespace(name="Component", final=False, boots=False, item_class="component", tags=[]),
}
SD = SimpleNamespace(get_item=ITEMS.get)


def test_six_finished_items_swap_the_off_plan_one():
    owned = {"1", "2", "3", "4", "6", "7"}
    plan = ["1", "6", "2", "3", "4", "8"]
    assert server._full_inventory_sell(owned, plan, "8", None, SD) == "7"


def test_components_are_not_a_full_build():
    owned = {"1", "2", "3", "6", "9"}
    plan = ["1", "6", "2", "3", "4", "8"]
    assert server._full_inventory_sell(owned, plan, "4", None, SD) is None


def test_counter_sells_the_item_it_replaces():
    owned = {"1", "2", "3", "4", "5", "6"}
    plan = ["1", "6", "2", "3", "4", "5"]
    urgent = {"id": "8", "replaces": "5"}
    assert server._full_inventory_sell(owned, plan, "8", urgent, SD) == "5"


def test_anti_heal_counts_kits_and_items_and_says_so():
    def champ(name):
        return SimpleNamespace(name=name, role="mage", stats=SimpleNamespace(ap=1, ad=0))
    vamp = SimpleNamespace(name="Bloodthirster", tags=["LifeSteal", "Damage"], final=True, cost=3400)
    enemies = [SimpleNamespace(champion_id=n, item_ids=["x", "x"], kills=0, deaths=0)
               for n in ("Soraka", "Gragas", "Warwick")]
    f = gather_facts(None, enemies, {}, [], [], champ, lambda _i: vamp)
    assert f.heal_kits == 3 and f.heal_items == 6
    rules = [r for r in fire_rules(f) if r.rule.startswith("GW")]
    assert rules and "3 healing kits" in rules[0].reason and "6 healing items" in rules[0].reason
