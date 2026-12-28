import random

import pytest

from environment.character import BASE_INVENTORY_SIZE, Character, ItemError
from environment.conditions import Ally, Background, Curse, God, Injury, Perk, Spell
from environment.items import Item, Weapon
from environment.passives import InventoryBonus, MaxStatBonus, MaxStatPercentBonus, StatBonus
from environment.status import Rule, Status
from environment.types import STATS_WITH_MAXIMUM, DamageType, PassiveScope, StatName, Stats, Trigger

CARRIED = PassiveScope.CARRIED


@pytest.fixture
def c():
    return Character(Stats(STR=7, STA=20, REA=20))


def recording(log, name, *more):
    """A rule that writes ``name`` in ``log``, then does the other actions given."""
    def effect(state):
        log.append(name)
        for action in more:
            action()
    return Rule(Trigger.END_TURN, effect)


class TestGainAndLose:
    """Where each kind of object goes."""

    @pytest.mark.parametrize("obj, place", [
        (Injury(1, "i"), "injuries"), (Curse("c"), "curses"), (Spell("s"), "spells"), (Ally("a"), "allies"),
        (Perk("p"), "perks"), (Item("k"), "inventory"),
        (Weapon("w", 1, DamageType.BLUNT, StatName.STR, 1, 70, 100), "inventory"),
    ])
    def test_add_and_remove(self, c, obj, place):
        c.add(obj)
        assert getattr(c, place) == [obj] and c.has(obj)
        c.remove(obj)
        assert getattr(c, place) == [] and not c.has(obj)

    @pytest.mark.parametrize("obj", [Background("b"), God("g", Curse("c")), "text"])
    def test_unknown_kind_refused(self, c, obj):
        with pytest.raises(TypeError):
            c.add(obj)

    def test_same_object_twice_refused_but_identical_ones_accepted(self, c):
        curse, key = Curse("x"), Item("Key")
        c.add(curse)
        c.add(Curse("x"))
        c.add(key)
        for obj in (curse, key):
            with pytest.raises(ValueError):
                c.add(obj)
        assert len(c.curses) == 2

    def test_remove_absent_refused(self, c):
        for obj in (Curse("x"), Item("Key")):
            with pytest.raises(ValueError):
                c.remove(obj)

    def test_remove_equipped_and_stored_items(self, c):
        ring, key = Item("Ring", slot="C", passives=[StatBonus(1, StatName.STR)]), Item("Key")
        c.add(ring)
        c.equip(ring)
        c.add(key)
        c.send_storage(key)
        c.remove(ring)
        c.remove(key)
        assert c.slots["C"] is None and c.storage == [] and c.stat(StatName.STR) == 7

    def test_given_lists_are_copied(self):
        given = [Curse("x")]
        Character(Stats(), curses=given).add(Curse("y"))
        assert len(given) == 1

    def test_gaining_an_injury_lowers_current_stamina(self, c):
        injury = Injury(2, "Cut", passives=[MaxStatPercentBonus(-10, StatName.STA)])
        c.add(injury)
        assert c.current_stats.STA == 18
        c.remove(injury)
        assert c.max_stat(StatName.STA) == 20 and c.current_stats.STA == 18

    def test_losing_inventory_places_sends_overflow(self, c):
        perk = Perk("Bag", passives=[InventoryBonus(1)])
        c.add(perk)
        for i in range(5):
            c.add(Item(str(i)))
        c.remove(perk)
        assert len(c.inventory) == 4 and len(c.storage) == 1

    def test_perk_isnt_discardable_by_default(self):
        assert not Perk("p").discardable


class TestReactions:
    def test_only_active_objects_react(self, c):
        log = []
        worn, bagged = (Item(n, slot="A", rules=[recording(log, n)]) for n in ("worn", "bagged"))
        charm = Item("charm", passive_scope=CARRIED, rules=[recording(log, "charm")])
        for item in (worn, bagged, charm):
            c.add(item)
        c.equip(worn)
        c.react_to(Trigger.END_TURN, None)
        assert log == ["worn", "charm"]
        c.send_storage(charm)
        c.react_to(Trigger.END_TURN, None)
        assert log == ["worn", "charm", "worn"]

    def test_status_removing_itself_doesnt_skip_the_next(self, c):
        log = []
        ending = Curse("ending", rules=[recording(log, "ending", lambda: c.remove(ending))])
        c.add(ending)
        c.add(Curse("next", rules=[recording(log, "next")]))
        c.react_to(Trigger.END_TURN, None)
        assert log == ["ending", "next"]

    def test_status_removed_before_its_turn_doesnt_react(self, c):
        log = []
        victim = Curse("victim", rules=[recording(log, "victim")])
        c.add(Curse("killer", rules=[recording(log, "killer", lambda: c.remove(victim))]))
        c.add(victim)
        c.react_to(Trigger.END_TURN, None)
        assert log == ["killer"]

    def test_status_added_meanwhile_reacts_next_time(self, c):
        log = []
        new = Curse("new", rules=[recording(log, "new")])
        c.add(Curse("giver", rules=[recording(log, "giver", lambda: c.has(new) or c.add(new))]))
        c.react_to(Trigger.END_TURN, None)
        assert log == ["giver"]
        c.react_to(Trigger.END_TURN, None)
        assert log == ["giver", "giver", "new"]


def check(c):
    active = [i for i in c.slots.values() if i] + [i for i in c.inventory if i.passive_scope == CARRIED]
    active += c.injuries + c.curses + c.spells + c.allies + c.perks
    passives = [p for s in active for p in s.passives]
    total = lambda kind, stat: sum(getattr(p, "percent", getattr(p, "amount", 0)) for p in passives
                                   if type(p) is kind and p.stat == stat)
    for s in StatName:
        assert c.stat(s) == getattr(c.current_stats, s.value) + total(StatBonus, s)
    for s in STATS_WITH_MAXIMUM:
        start = getattr(c.brut_stats, s.value)
        percents = sum(int(start * p.percent / 100) for p in passives if type(p) is MaxStatPercentBonus and p.stat == s)
        assert c.max_stat(s) == start + total(MaxStatBonus, s) + percents
        assert getattr(c.current_stats, s.value) <= c.max_stat(s)
    assert c.inventory_size == BASE_INVENTORY_SIZE + sum(p.places for p in passives if type(p) is InventoryBonus)
    assert len(c.inventory) <= c.inventory_size
    assert {id(s) for s in c._reacting.get(Trigger.END_TURN, [])} == {id(s) for s in active if s.rules_by_trigger}


class TestStoredTotals:
    """The stored totals always equal a full computation."""

    @pytest.mark.parametrize("seed", range(20))
    def test_random_operations(self, seed):
        rng = random.Random(seed)
        c = Character(Stats(STR=7, STA=20, REA=20))
        owned = []

        def make():
            stat = rng.choice(list(STATS_WITH_MAXIMUM))
            passives = rng.sample([StatBonus(1, StatName.STR), StatBonus(-2, stat), MaxStatBonus(-3, stat),
                                   MaxStatPercentBonus(-10, stat), InventoryBonus(1)], rng.randint(0, 3))
            kw = dict(passives=passives, rules=rng.choice([None, [Rule(Trigger.END_TURN, lambda s: None)]]))
            kind = rng.choice([Curse, Spell, Ally, Perk, Injury, Item, Item, Item, Item])
            if kind is Injury:
                return Injury(1, "x", **kw)
            if kind is Item:
                kw.update(slot=rng.choice("ABC"), passive_scope=rng.choice(list(PassiveScope)))
            return kind("x", **kw)

        for _ in range(300):
            action = rng.choice(["add", "remove", "equip", "store", "take", "stat"])
            try:
                if action == "add" and len(owned) < 30:
                    obj = make(); c.add(obj); owned.append(obj)
                elif action == "remove" and owned:
                    c.remove(owned.pop(rng.randrange(len(owned))))
                elif action == "equip" and c.inventory:
                    c.equip(rng.choice(c.inventory))
                elif action == "store" and c.inventory:
                    c.send_storage(rng.choice(c.inventory))
                elif action == "take" and c.storage:
                    c.transfer_to_inventory(rng.choice(c.storage))
                elif action == "stat":
                    c.change_stat(rng.choice(list(STATS_WITH_MAXIMUM)), rng.randint(-5, 5))
            except ItemError:
                pass        # taking an item with a full inventory is refused
            check(c)
