"""
Impacts : the changes a scene (or a cost) applies to the game.

An impact is a plain description of a change (ex : "+2 STR", "lose this curse"), not a function. Unlike an
:data:`environment.types.Effect`, it can be read : displayed to the player, observed by the AI agent, compared in
tests, or written in a data file.

Every impact follows the same interface, :class:`Impact` : it can describe itself (:meth:`Impact.describe`) and apply
itself to the game state (:meth:`Impact.apply`). The code using impacts (ex : :class:`environment.event.Scene`)
only calls these two methods, without checking which kind of impact it has. Adding a new kind of impact (money, Doom,
start a combat...) only means writing a new subclass of :class:`Impact` with these two methods.
"""
from dataclasses import dataclass

from environment.conditions import Ally, Curse, Injury, Spell
from environment.items import Item, Weapon
from environment.types import StatName

class Impact:
    """
    Base class of every kind of impact (ex : :class:`StatChange`, :class:`ObjectChange`).

    Every impact inherits from it and redefines :meth:`apply` and :meth:`describe`. If a subclass forgets one of
    them, calling it raises a NotImplementedError. ``isinstance(obj, Impact)`` tells if an object is an impact.
    """

    def apply(self, state) -> None:
        """Applies the impact to the game state. Each subclass redefines it.

        :param state: The current game state, which contains the character
        :type state: :class:`environment.gamestate.GameState`

        :raises NotImplementedError: If the subclass doesn't redefine it
        """
        raise NotImplementedError(f"{type(self).__name__} must define apply()")

    def describe(self) -> str:
        """Returns a readable description of the impact (ex : ``+2 STR``). Each subclass redefines it.

        :rtype: str

        :raises NotImplementedError: If the subclass doesn't redefine it
        """
        raise NotImplementedError(f"{type(self).__name__} must define describe()")

@dataclass(frozen=True)
class StatChange(Impact):
    """
    An impact that changes one of the character's stats.

    Ex : ``StatChange(2, StatName.STR)`` gives 2 Strength, ``StatChange(-4, StatName.REA)`` removes 4 Reason.

    :param amount: Amount added to the stat (negative to remove).
    :type amount: int

    :param stat: The stat changed.
    :type stat: :class:`environment.types.StatName`
    """
    amount:int
    stat:StatName

    def apply(self, state) -> None:
        """Changes the stat of the character contained in the game state.

        :param state: The current game state, which contains the character
        :type state: :class:`environment.gamestate.GameState`

        :raises NotImplementedError: Always, until the content of the game state is defined
        """
        # TODO : Implement once GameState holds the character (ex : change state.character.current_stats).
        raise NotImplementedError("StatChange.apply needs the content of GameState to be defined")

    def describe(self) -> str:
        """Returns the signed amount and the stat.

        :return: Ex : ``+2 STR``, ``-4 REA``
        :rtype: str
        """
        return "{:+d} {}".format(self.amount, self.stat.value)

@dataclass(frozen=True)
class ObjectChange(Impact):
    """
    An impact that gives or removes an object (item, ally, curse, injury, spell) to the character.

    Ex : ``ObjectChange(knife, 1)`` gives a knife, ``ObjectChange(curse, -1)`` removes the curse.

    :param obj: The object gained or lost.
    :type obj: :class:`environment.conditions.Injury` | :class:`environment.conditions.Ally` |
        :class:`environment.conditions.Curse` | :class:`environment.items.Item` | :class:`environment.items.Weapon` |
        :class:`environment.conditions.Spell`

    :param amount: Number of copies gained (positive) or lost (negative).
    :type amount: int
    """
    obj : Injury | Ally | Curse | Item | Weapon | Spell
    amount : int #Instead of storing the action ("add" or "remove" which will lead to more check-ups, just use the sign)

    def apply(self, state) -> None:
        """Gives or removes the object to the character contained in the game state.

        :param state: The current game state, which contains the character
        :type state: :class:`environment.gamestate.GameState`

        :raises NotImplementedError: Always, until the content of the game state is defined
        """
        # TODO : Implement once GameState holds the character (ex : state.character.add / remove). Give a copy
        #        of the object : a scene can be played several times, and each time needs an object of its own.
        raise NotImplementedError("ObjectChange.apply needs the content of GameState to be defined")

    def describe(self) -> str:
        """Returns whether the object is gained or lost, and its name.

        :return: Ex : ``Gain : Knife``, ``Lose : Knife``, ``Gain 3 x Knife``
        :rtype: str
        """
        # The sign of ``amount`` tells if the object is gained (positive) or lost (negative)
        action = "Gain" if self.amount > 0 else "Lose"
        count = abs(self.amount)
        name = getattr(self.obj, "name", type(self.obj).__name__)
        return "{} : {}".format(action, name) if count == 1 else "{} {} x {}".format(action, count, name)
