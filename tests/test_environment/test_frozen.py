import dataclasses

import pytest

from environment.enemies import Drop, EnemyAttack
from environment.items import Item
from environment.modifiers import exp_change, funds_change, object_change, stat_change
from environment.passives import InventoryBonus, MaxStatBonus, MaxStatPercentBonus, StatBonus
from environment.status import Rule
from environment.types import StatName, Trigger

# The descriptions of the game are shared between fights and games : they can't be modified once created
DESCRIPTIONS = [
    (stat_change(1, StatName.STR), "amount"),
    (exp_change(1), "amount"),
    (funds_change(1), "amount"),
    (object_change(Item("Key"), 1), "amount"),
    (StatBonus(1, StatName.STR), "amount"),
    (MaxStatBonus(-4, StatName.STA), "amount"),
    (MaxStatPercentBonus(-10, StatName.STA), "percent"),
    (InventoryBonus(2), "places"),
    (Rule(Trigger.END_TURN, lambda state: None), "trigger"),
    (EnemyAttack("hit", damage=2), "damage"),
    (Drop([]), "chance"),
]


@pytest.mark.parametrize("description, field", DESCRIPTIONS, ids=lambda x: type(x).__name__ if not isinstance(x, str) else x)
def test_description_cannot_be_modified(description, field):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(description, field, 5)

def test_variant_with_replace():
    bonus = StatBonus(1, StatName.STR)
    stronger = dataclasses.replace(bonus, amount=3)
    assert (bonus.amount, stronger.amount) == (1, 3)
