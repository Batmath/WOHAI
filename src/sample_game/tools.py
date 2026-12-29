"""
Small functions shared by the files of the sample game.

An effect made of ``Changes(impact, ...)`` can be read before it happens : the player is told what it does, and an AI can use it. So
almost every effect of the sample game is written like this, and ``special`` is only for what has no quantity.
"""
import copy

from environment.modifiers import Changes, Impact, stat_change
from environment.types import StatName


def collect(namespace:dict, kind:type) -> list:
    """Every object of a kind written in a file, in their order."""
    return [value for name, value in namespace.items() if isinstance(value, kind) and not name.startswith("_")]

def copies(*objects) -> list:
    """A copy of each object, for what a character starts with."""
    return [copy.deepcopy(obj) for obj in objects]

def has(state, name:str) -> bool:
    """Checks if the character has something with this name."""
    return any(obj.name == name for obj in state.character.owned())

def owns(name:str):
    """Condition : the character has something with this name."""
    return lambda state: has(state, name)

def can_pay(price:int):
    """Condition : the character has enough funds."""
    return lambda state: state.character.funds >= price

def in_fight(state) -> bool:
    return state.battle is not None

def change(amount:int, stat, source:str|None = None) -> Changes:
    """Effect changing a stat."""
    return Changes(stat_change(amount, stat, source))

def special(effect, name:str = "") -> Impact:
    """Impact for an effect without a quantity."""
    return Impact(lambda state, amount: effect(state), name=name)

def remember(flag:str, whole_run:bool = False) -> Impact:
    """Impact writing down something without telling the player, until the end of the mystery or of the run."""
    return special(lambda state: (state.flags if whole_run else state.mystery_flags).add(flag))

# --- Conditions of the rules on BEFORE_STAT_CHANGE ---

def hit_by_enemy(state) -> bool:
    return state.context.source == "combat" and state.context.stat in (StatName.STA, StatName.REA) and state.context.amount < 0

def resting(state) -> bool:
    return state.context.source == "rest" and state.context.stat in (StatName.STA, StatName.REA) and state.context.amount > 0

def casting(state) -> bool:
    return state.context.source == "spell" and state.context.stat is StatName.REA and state.context.amount < 0

def buying(state) -> bool:
    """Condition of the rules on BEFORE_PRICE."""
    return state.context.kind == "buy"
