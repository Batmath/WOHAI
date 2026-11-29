"""
Base classes of every element of the game that reacts to certain moments of the game.

For now :

- :class:`Rule` : one rule of an element, "at this moment of the game (see :class:`environment.types.Trigger`),
  if this condition is met, apply this effect".
- :class:`Triggerable` : an element that can be triggered. It owns any number of rules, sorted by trigger, and
  reacts to a moment of the game with :meth:`Triggerable.react_to`.
- :class:`Status` : a :class:`Triggerable` with a name (some things may be added down the line, but for now, Status).
- :class:`Usable` : a :class:`Status` that the player can use. Items, spells and allies are usable.
- Injuries are specific statuses with a severity (they can be healed).
- Curses are statuses (for now indistinguishable from statuses, but it may change).
- Spells are usable statuses (various effects such as damage on specific enemies, or healing properties).

At each important moment of the game (end of turn, hit...), the game state calls
``react_to(trigger, state)`` on every status of the character. Each status then applies only its own rules for
that trigger. The game state decides *when* and *who*, each status decides *what*.

The effects and conditions are typed with :data:`environment.types.Effect` and :data:`environment.types.Condition`,
which both take the game state as their only argument.
"""
from dataclasses import dataclass

from environment.passives import Passive
from environment.types import Condition, Effect, Trigger

class ConditionsUnmet(Exception):
    """Exception raised when an action is attempted while its conditions aren't met."""
    pass

@dataclass(frozen=True)
class Rule():
    """
    One rule of a :class:`Triggerable` : when the moment given by ``trigger`` happens, ``effect`` is applied
    if ``condition`` is met (or if there is no condition).

    Ex : ``Rule(Trigger.END_TURN, effect=lose_1_reason)`` or
    ``Rule(Trigger.END_TURN, effect=gain_1_doom, condition=is_night)``.

    :param trigger: Moment of the game that triggers the rule.
    :type trigger: :class:`environment.types.Trigger`

    :param effect: Effect applied when the rule is triggered and its condition is met.
    :type effect: :data:`environment.types.Effect`

    :param condition: Condition that has to be met for ``effect`` to be applied. None if the effect is always
        applied. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    It is a frozen dataclass : a rule can't be modified once created, since it is already sorted under its
    trigger in :attr:`Triggerable.rules_by_trigger` (changing its trigger would leave it under the wrong key).
    """
    trigger: Trigger
    effect: Effect
    condition: Condition|None = None

    def applies(self, state) -> bool:
        """Checks if the rule's condition is met.

        :param state: The current game state, given to :attr:`condition`
        :type state: :class:`environment.gamestate.GameState`

        :return: True if the rule has no condition or if its condition is met, False otherwise
        :rtype: bool
        """
        return self.condition is None or bool(self.condition(state))

class Triggerable():
    """
    Base class of the elements of the game that can be triggered (statuses, and anything else that has to
    react to the moments of the game).

    A triggerable element owns any number of :class:`Rule`. They are given as a list, and sorted once, at creation,
    in the dictionary :attr:`rules_by_trigger` : each key is a :class:`environment.types.Trigger`, and its value is the list of
    the element's rules for that trigger, in the order they were given. A trigger with no rule isn't a key.

    Ex : an element created with ``[Rule(ON_HIT, heal), Rule(END_TURN, lose_reason), Rule(END_TURN, gain_doom, is_night)]``
    has ``rules_by_trigger == {Trigger.ON_HIT: [heal rule], Trigger.END_TURN: [lose_reason rule, gain_doom rule]}``.

    When a moment of the game happens, :meth:`react_to` goes directly to the rules of that trigger, without looking
    at the other ones.

    Discarding works as follows : if ``discardable`` is False, the element can never be discarded. Otherwise, it can
    be discarded if ``discard_condition`` is met, or at any time if there is no discard condition.

    :param rules: Rules of the element. Defaults to a new empty list.
    :type rules: list[:class:`Rule`], optional

    :param discard_condition: Condition that has to be met for the element to be discarded. None if it can be
        discarded at any time. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the element is discarded. None if discarding has no effect.
        Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the element can be discarded at all. Defaults to True.
    :type discardable: bool, optional

    :raises TypeError: If ``rules`` is neither a list nor None
    """
    def __init__(self, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True):
        
        if rules is not None and not isinstance(rules, list):
            raise TypeError(f"Triggerable error : rules must be a list or None, not {type(rules).__name__}")
        
        self.rules_by_trigger:dict[Trigger, list[Rule]] = {}
        for rule in rules or []:
            # setdefault : creates the key with an empty list if the trigger has no rule yet, then adds the rule to it
            self.rules_by_trigger.setdefault(rule.trigger, []).append(rule)
        
        self.discard_condition = discard_condition
        self.discard_effect = discard_effect
        self.discardable = discardable

    def react_to(self, trigger:Trigger, state) -> None:
        """Applies the element's rules for the moment of the game ``trigger``.

        Only the rules stored under the key ``trigger`` in :attr:`rules_by_trigger` are checked : the rules of the other
        triggers are skipped without even checking their condition. Ex : ``react_to(Trigger.END_TURN, state)``
        only goes through ``rules_by_trigger[Trigger.END_TURN]``, and never looks at the ``Trigger.ON_HIT`` rules.

        Each of these rules is applied if its condition is met, in the order the rules were given. If the element
        has no rule for ``trigger``, nothing happens.

        It is meant to be called by the game state on every status of the character, at each moment of the game.

        :param trigger: The moment of the game that is happening
        :type trigger: :class:`environment.types.Trigger`

        :param state: The current game state, given to the conditions and effects of the rules
        :type state: :class:`environment.gamestate.GameState`
        """
        for rule in self.rules_by_trigger.get(trigger, []):
            if rule.applies(state):
                rule.effect(state)

class Status(Triggerable):
    """
    A :class:`Triggerable` with a name. It is the base class of the items, injuries, curses, spells and allies.

    The parameters inherited from :class:`Triggerable` are described there.

    :param name: Name of the status.
    :type name: str

    :param rules: Rules of the status (see :class:`Triggerable`). Defaults to a new empty list.
    :type rules: list[:class:`Rule`], optional

    :param discard_condition: Condition that has to be met for the status to be discarded. None if it can be
        discarded at any time. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the status is discarded. Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the status can be discarded at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the status, which count for the character for as long as it has the status
        (see :mod:`environment.passives`, ex : an injury lowering the maximum Stamina by 10%). For an item, they count
        only while it is equipped or carried (see :attr:`environment.items.Item.passive_scope`). Defaults to a new
        empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True, passives:list[Passive]|None = None) -> None:
        super().__init__(rules, discard_condition, discard_effect, discardable)
        self.name = name
        self.passives = passives if passives is not None else []

class Usable(Status):
    """
    A :class:`Status` that the player can use. It is the base class of the items, spells and allies
    (a basic status, such as an injury or a curse, can't be used).

    The parameters inherited from :class:`Status` are described there. Only the parameters specific to
    usable statuses are described below.

    :param use_condition: Condition that has to be met for the status to be used. None if it can be used
        at any time. Defaults to None.
    :type use_condition: :data:`environment.types.Condition`, optional

    :param use_effect: Effect applied when the status is used. Defaults to None.
    :type use_effect: :data:`environment.types.Effect`, optional
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True,
                 use_condition:Condition|None = None, use_effect:Effect|None = None,
                 passives:list[Passive]|None = None) -> None:

        super().__init__(name, rules, discard_condition, discard_effect, discardable, passives)
        
        self.use_condition = use_condition
        self.use_effect = use_effect

if __name__ == '__main__':
    print("a")
