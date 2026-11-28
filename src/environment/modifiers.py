from dataclasses import dataclass

from environment.conditions import Ally, Curse, Injury, Spell
from environment.items import Item, Weapon
from environment.types import StatName

@dataclass
class Modifier:
    amount:int
    stat:StatName 

@dataclass
class EffectModifier:
    obj : Injury | Ally | Curse | Item | Weapon | Spell
    amount : int #Instead of storing the action ("add" or "remove" which will lead to more check-ups, just use the sign)

