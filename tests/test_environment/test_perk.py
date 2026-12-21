import copy

import pytest

from environment.character import Character
from environment.conditions import Curse, Perk
from environment.modifiers import stat_change
from environment.passives import InventoryBonus, StatBonus
from environment.status import Rule
from environment.types import StatName, Stats, Trigger


def test_generic_perk_offered_to_everyone():
    assert all(Perk("p").can_be_offered(Character(Stats(), id=i)) for i in (None, 1, 2))

def test_exclusive_perk():
    perk = Perk("p", specific_character=1)
    assert perk.can_be_offered(Character(Stats(), id=1))
    assert not perk.can_be_offered(Character(Stats(), id=2))
    assert not perk.can_be_offered(Character(Stats()))

def test_exclusive_perk_of_character_zero():
    perk = Perk("p", specific_character=0)
    assert perk.can_be_offered(Character(Stats(), id=0)) and not perk.can_be_offered(Character(Stats()))

def test_all_perks_option_lifts_exclusivity_only():
    perk, other = Perk("p", specific_character=1), Character(Stats(), id=2)
    assert perk.can_be_offered(other, all_perks=True)
    other.add(copy.deepcopy(perk))
    assert not perk.can_be_offered(other, all_perks=True)

def test_owned_perk_not_offered_again():
    perk, c = Perk("p"), Character(Stats())
    c.add(copy.deepcopy(perk))
    assert not perk.can_be_offered(c)

def test_instant_perk_is_never_stored_and_always_offered():
    perk, c = Perk("p", instant=True, gain_impacts=[stat_change(2, StatName.STA)]), Character(Stats())
    with pytest.raises(ValueError):
        c.add(perk)
    assert c.perks == [] and perk.can_be_offered(c)

@pytest.mark.parametrize("lasting", [dict(passives=[StatBonus(1, StatName.STR)]),
                                     dict(rules=[Rule(Trigger.END_TURN, lambda state: None)])])
def test_instant_perk_with_lasting_effects_refused(lasting):
    with pytest.raises(ValueError):
        Perk("p", instant=True, **lasting)

def test_perk_effects_count():
    c = Character(Stats(STR=7))
    c.add(Perk("p", passives=[StatBonus(1, StatName.STR), InventoryBonus(1)],
               gain_impacts=[stat_change(2, StatName.STA)]))
    assert c.stat(StatName.STR) == 8 and c.inventory_size == 5

def test_copied_character_is_independent_and_still_reacts():
    log = []
    original = Character(Stats(STR=7), curses=[Curse("x", passives=[StatBonus(-1, StatName.STR)],
                                                     rules=[Rule(Trigger.END_TURN, lambda state: log.append(state))])])
    clone = copy.deepcopy(original)
    clone.react_to(Trigger.END_TURN, "clone")
    assert log == ["clone"]
    clone.remove(clone.curses[0])
    assert clone.stat(StatName.STR) == 7 and original.stat(StatName.STR) == 6
    original.react_to(Trigger.END_TURN, "original")
    assert log == ["clone", "original"]
