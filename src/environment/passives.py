"""
Passive effects : the effects that last as long as their owner is equipped (ex : an item in one of the slots).

A passive effect is never applied to the character : nothing is added when the item is equipped, and nothing has to be
undone when it is unequipped. Instead, the character computes the values that count when they are needed, from the
passive effects of what it has equipped (see :meth:`environment.character.Character.stat` and
:attr:`environment.character.Character.inventory_size`).

This is the difference with an :class:`environment.modifiers.Impact` : an impact is a one-off change applied once
(ex : +2 STR for good), a passive effect is an ongoing state (ex : +1 STR for as long as the ring is equipped).

Every kind of passive effect is a subclass of :class:`Passive`. Adding a new kind (damage, resistance...) only means
writing a new subclass, and reading it where it counts.
"""
from dataclasses import dataclass
from typing import TYPE_CHECKING

from environment.types import ActionCategory, StatName

if TYPE_CHECKING:
    # Only read by type checkers
    from environment.battle import CombatAction


class Passive:
    """
    Base class of every kind of passive effect (ex : :class:`StatBonus`, :class:`InventoryBonus`).

    Every passive effect inherits from it and redefines :meth:`describe`. ``isinstance(obj, Passive)`` tells if an
    object is a passive effect.
    """

    def describe(self) -> str:
        """Returns a readable description of the passive effect (ex : ``+1 STR``). Each subclass redefines it.

        :rtype: str

        :raises NotImplementedError: If the subclass doesn't redefine it
        """
        raise NotImplementedError(f"{type(self).__name__} must define describe()")


@dataclass(frozen=True)
class StatBonus(Passive):
    """
    A bonus (or a malus, if negative) to one of the character's stats, for as long as its owner is equipped.

    Ex : ``StatBonus(1, StatName.STR)`` gives +1 Strength, ``StatBonus(-2, StatName.DEX)`` removes 2 Dexterity.

    :param amount: Amount added to the stat (negative for a malus).
    :type amount: int

    :param stat: The stat concerned.
    :type stat: :class:`environment.types.StatName`
    """
    amount: int
    stat: StatName

    def describe(self) -> str:
        """Returns the signed amount and the stat.

        :return: Ex : ``+1 STR``, ``-2 DEX``
        :rtype: str
        """
        return "{:+d} {}".format(self.amount, self.stat.value)


@dataclass(frozen=True)
class MaxStatBonus(Passive):
    """
    A bonus (or a malus, if negative) to the maximum of one of the character's stats, for as long as its owner is
    equipped (ex : a ring lowering the maximum Reason).

    Ex : ``MaxStatBonus(-2, StatName.REA)`` lowers the maximum Reason by 2.

    :param amount: Amount added to the maximum of the stat (negative for a malus).
    :type amount: int

    :param stat: The stat concerned.
    :type stat: :class:`environment.types.StatName`
    """
    amount: int
    stat: StatName

    def describe(self) -> str:
        """Returns the signed amount and the stat whose maximum changes.

        :return: Ex : ``-2 max REA``
        :rtype: str
        """
        return "{:+d} max {}".format(self.amount, self.stat.value)


@dataclass(frozen=True)
class MaxStatPercentBonus(Passive):
    """
    A bonus (or a malus, if negative) in percent to the maximum of one of the character's stats, for as long as its
    owner counts (ex : an injury lowering the maximum Stamina by 10%). It is a percentage of the value
    at the start of the run (see :meth:`environment.character.Character.max_stat`).

    Ex : ``MaxStatPercentBonus(-10, StatName.STA)`` lowers the maximum Stamina by 10%.

    :param percent: Percentage added to the maximum of the stat (negative for a malus) : -10 means -10%.
    :type percent: int

    :param stat: The stat concerned.
    :type stat: :class:`environment.types.StatName`
    """
    percent: int
    stat: StatName

    def describe(self) -> str:
        """Returns the signed percentage and the stat whose maximum changes.

        :return: Ex : ``-10% max STA``
        :rtype: str
        """
        return "{:+d}% max {}".format(self.percent, self.stat.value)


@dataclass(frozen=True)
class MaxStatOverride(Passive):
    """
    Fixes the maximum of one of the character's stats, for as long as its owner counts : every other change of this
    maximum is ignored (see :meth:`environment.character.Character.max_stat`).

    Ex : ``MaxStatOverride(8, StatName.STA)`` fixes the maximum Stamina at 8, even with an injury lowering it by 10%.

    :param value: The maximum of the stat.
    :type value: int

    :param stat: The stat concerned.
    :type stat: :class:`environment.types.StatName`
    """
    value: int
    stat: StatName

    def describe(self) -> str:
        """Returns the stat and its fixed maximum.

        :return: Ex : ``max STA fixed at 8``
        :rtype: str
        """
        return f"max {self.stat.value} fixed at {self.value}"


@dataclass(frozen=True)
class InventoryBonus(Passive):
    """
    Additional places in the character's inventory, for as long as its owner is equipped (ex : a backpack).

    Ex : ``InventoryBonus(2)`` gives 2 more inventory places.

    :param places: Number of places added to the inventory.
    :type places: int
    """
    places: int

    def describe(self) -> str:
        """Returns the number of places added.

        :return: Ex : ``+2 inventory places``
        :rtype: str
        """
        return "{:+d} inventory places".format(self.places)


@dataclass(frozen=True)
class GrantedAction(Passive):
    """
    A combat action the character can use for as long as the owner of the passive effect counts (ex : a camera equipped, or
    the effect left by a spell until the end of the mystery).

    Ex : a spell giving an action : ::

        bitten = Status("Sharp teeth", passives=[GrantedAction(bite)], until_mystery_end=True)
        Spell("Teeth", use_effect=object_change(bitten, 1).apply)

    :param action: The action given.
    :type action: :class:`environment.battle.CombatAction`
    """
    action: "CombatAction"

    def describe(self) -> str:
        """Returns the name of the action.

        :return: Ex : ``Action : Bite``
        :rtype: str
        """
        return f"Action : {self.action.name}"


@dataclass(frozen=True)
class ActionTimeBonus(Passive):
    """
    Changes the time taken by the combat actions, in percent, for as long as its owner counts.

    Ex : ``ActionTimeBonus(-20, ActionCategory.SPIRITUAL)`` makes the spiritual actions 20% faster, ``ActionTimeBonus(10)``
    makes every action 10% slower.

    :param percent: Percentage added to the time (negative for faster actions).
    :type percent: int

    :param category: Category of the actions concerned. None for all of them. Defaults to None.
    :type category: :class:`environment.types.ActionCategory`, optional
    """
    percent: int
    category: ActionCategory|None = None

    def describe(self) -> str:
        """Returns the signed percentage and the category concerned.

        :return: Ex : ``-20% time (spiritual actions)``
        :rtype: str
        """
        concerned = f"{self.category.value} actions" if self.category is not None else "all actions"
        return f"{self.percent:+d}% time ({concerned})"


@dataclass(frozen=True)
class ThrowDamageBonus(Passive):
    """
    Damage added to every item thrown, for as long as its owner counts.

    Ex : ``ThrowDamageBonus(2)`` makes the items thrown deal 2 more damage.

    :param amount: Damage added.
    :type amount: int
    """
    amount: int

    def describe(self) -> str:
        """Returns the signed amount.

        :return: Ex : ``+2 throw damage``
        :rtype: str
        """
        return f"{self.amount:+d} throw damage"
