"""Small functions shared by the files of the sample game."""
import copy

from environment.modifiers import Impact


def collect(namespace:dict, kind:type) -> list:
    """Every object of a kind written in a file, in their order."""
    return [value for name, value in namespace.items() if isinstance(value, kind) and not name.startswith("_")]

def copies(*objects) -> list:
    """A copy of each object, for what a character starts with."""
    return [copy.deepcopy(obj) for obj in objects]

def has(state, name:str) -> bool:
    """Checks if the character has something with this name."""
    return any(obj.name == name for obj in state.character.owned())

def change(amount:int, stat):
    """Effect changing a stat."""
    return lambda state: state.change_stat(stat, amount)

def remember(flag:str) -> Impact:
    """Impact writing down something until the end of the mystery, without telling the player."""
    return Impact(lambda state, amount: state.mystery_flags.add(flag))
