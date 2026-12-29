"""
Base classes of every element of the game that reacts to certain moments of the game.

For now :

- :class:`Rule` : one rule of an element, "at this moment of the game (see :class:`environment.types.Trigger`),
  if this condition is met, apply this effect".
- :class:`Triggerable` : an element that can be triggered. It owns any number of rules, sorted by trigger, and
  reacts to a moment of the game with :meth:`Triggerable.react_to`.
- :class:`Status` : a :class:`Triggerable` with a name, that can be discarded and can have passive effects.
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

from environment.modifiers import Changes, add_changes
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
    Base class of everything that reacts to the moments of the game : statuses, but also elements without a name, like
    the rules of a mystery.

    A triggerable element owns any number of :class:`Rule`. They are given as a list, and sorted once, at creation, in
    the dictionary :attr:`rules_by_trigger` : each key is a :class:`environment.types.Trigger`, and its value is the
    list of the element's rules for that trigger, in the order they were given. A trigger with no rule isn't a key.

    Ex : an element created with ``[Rule(ON_HIT, heal), Rule(END_TURN, lose_reason), Rule(END_TURN, gain_doom, is_night)]``
    has ``rules_by_trigger == {Trigger.ON_HIT: [heal rule], Trigger.END_TURN: [lose_reason rule, gain_doom rule]}``.

    When a moment of the game happens, :meth:`react_to` goes directly to the rules of that trigger, without looking
    at the other ones.

    :param rules: Rules of the element. Defaults to a new empty list.
    :type rules: list[:class:`Rule`], optional

    :raises TypeError: If ``rules`` is neither a list nor None
    """
    def __init__(self, rules:list[Rule]|None = None):
        if rules is not None and not isinstance(rules, list):
            raise TypeError(f"Triggerable error : rules must be a list or None, not {type(rules).__name__}")
        self.rules_by_trigger:dict[Trigger, list[Rule]] = {}
        for rule in rules or []:
            # setdefault : creates the key with an empty list if the trigger has no rule yet, then adds the rule to it
            self.rules_by_trigger.setdefault(rule.trigger, []).append(rule)

    def react_to(self, trigger:Trigger, state) -> None:
        """Applies the element's rules for the moment of the game ``trigger``.

        Only the rules stored under the key ``trigger`` in :attr:`rules_by_trigger` are checked : the rules of the other
        triggers are skipped without even checking their condition. Ex : ``react_to(Trigger.END_TURN, state)``
        only goes through ``rules_by_trigger[Trigger.END_TURN]``, and never looks at the ``Trigger.ON_HIT`` rules.

        Each of these rules is applied if its condition is met, in the order the rules were given. If the element
        has no rule for ``trigger``, nothing happens.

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
    Base class of the items, injuries, curses, spells, allies and perks : a :class:`Triggerable` with a name, that can be
    discarded and can have passive effects.

    It can also be given directly to a character, when it is none of these : what a spell leaves for some time, a
    treatment received from a doctor... It then goes to the ``effects`` of the character.

    Discarding works as follows : if ``discardable`` is False, the status can never be discarded. Otherwise, it can
    be discarded if ``discard_condition`` is met, or at any time if there is no discard condition.

    :param name: Name of the status.
    :type name: str

    :param rules: Rules of the status (see :class:`Triggerable`). Defaults to a new empty list.
    :type rules: list[:class:`Rule`], optional

    :param discard_condition: Condition that has to be met for the status to be discarded. None if it can be
        discarded at any time. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the status is discarded. None if discarding has no effect.
        Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the status can be discarded at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the status, which count for the character for as long as it has the status
        (see :mod:`environment.passives`, ex : an injury lowering the maximum Stamina by 10%). For an item, they count
        only while it is equipped or carried (see :attr:`environment.items.Item.passive_scope`). Defaults to a new
        empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param tags: Labels of the status, that conditions can test (ex : ``{"HUMAN"}`` for an ally, read by a background
        removing every human ally). Defaults to a new empty set.
    :type tags: set[str], optional

    :param until_mystery_end: Indicates if the status disappears by itself at the end of the mystery. Defaults to False.
    :type until_mystery_end: bool, optional

    :param description: What the status does, in words, for the player. Defaults to an empty string.
    :type description: str, optional

    :raises TypeError: If ``rules`` is neither a list nor None
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True, passives:list[Passive]|None = None,
                 tags:set[str]|None = None, until_mystery_end:bool = False,
                 description:str = "") -> None:
        super().__init__(rules)
        self.tags = set(tags or ())
        self.name = name
        self.discard_condition = discard_condition
        self.discard_effect = discard_effect
        self.discardable = discardable
        self.until_mystery_end = until_mystery_end
        self.description = description
        self.passives = passives if passives is not None else []

    def details(self) -> str:
        """Returns what the status does, for the player : its description, its passive effects, and how long it lasts.

        :return: Ex : ``-10% max STA, until the end of the mystery``
        :rtype: str
        """
        details = ([self.description] if self.description else []) + [passive.describe() for passive in self.passives if passive.describe()]
        if self.until_mystery_end:
            details.append("until the end of the mystery")
        return ", ".join(details)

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

    :param consume_chance: Probability that the status is lost each time it is used : 0 never, 1 always (ex : a drink),
        0.2 for notes with 20% chance of being lost. Defaults to 0.
    :type consume_chance: float, optional

    :param consume_effect: Effect applied when the status is consumed by its use, once it is removed (ex : a bottle of water
        giving an empty bottle). None if nothing happens. Defaults to None.
    :type consume_effect: :data:`environment.types.Effect`, optional

    Ex : ``Item("Water", usable=True, use_effect=drink, consume_chance=1, consume_effect=object_change(bottle, 1).apply)``.

    :param description: What the status does, in words, for the player. Defaults to an empty string.
    :type description: str, optional

    :raises ValueError: If ``consume_chance`` isn't between 0 and 1
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True,
                 use_condition:Condition|None = None, use_effect:Effect|None = None,
                 passives:list[Passive]|None = None, tags:set[str]|None = None, consume_chance:float = 0,
                 consume_effect:Effect|None = None,
                 description:str = "") -> None:

        super().__init__(name, rules, discard_condition, discard_effect, discardable, passives, tags,
                         description=description)
        
        self.use_condition = use_condition
        self.use_effect = use_effect
        if not 0 <= consume_chance <= 1:
            raise ValueError(f"Usable error : consume_chance must be between 0 and 1, not {consume_chance}")
        self.consume_chance = consume_chance
        self.consume_effect = consume_effect

    def expected_changes(self, state) -> dict[str, float]:
        """Returns what using it is expected to change, without using it. Ex : ``{"STA": 3}``. If an amount is drawn, it is the
        mean of the possible ones.

        If ``use_effect`` is an ordinary function, it isn't read : only the effects made of impacts are (see
        :class:`environment.modifiers.Changes`). What the other statuses add when it is used is counted too (see
        :meth:`environment.gamestate.GameState.expected_on_use`).

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: dict[str, float]
        """
        changes = self.use_effect.expected(state) if isinstance(self.use_effect, Changes) else {}
        if self.use_effect is not None:
            add_changes(changes, state.expected_on_use(self))
        return changes

if __name__ == '__main__':
    print("a")
