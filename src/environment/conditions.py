from typing import TYPE_CHECKING

from environment.modifiers import add_changes
from environment.passives import Passive
from environment.status import Rule, Status, Usable
from environment.types import Condition, Effect, StatName

if TYPE_CHECKING:
    # Only read by type checkers : environment.modifiers already imports this module
    from environment.modifiers import Impact

class Injury(Status):
    """
    An injury the character is suffering from. It is a :class:`environment.status.Status` with a severity,
    that can be healed.

    Ex : ``Injury(2, "Deep cut", passives=[MaxStatPercentBonus(-10, StatName.STA)])`` lowers the maximum Stamina by 10%
    for as long as the character has the injury.

    The parameters inherited from :class:`environment.status.Status` are described there.

    :param severity: Severity of the injury.
    :type severity: int

    :param name: Name of the injury.
    :type name: str

    :param rules: Rules of the injury, each one giving a moment of the game, a condition and an effect
        (see :class:`environment.status.Rule`). Defaults to a new empty list.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param discard_condition: Condition that has to be met for the injury to be removed (ex : healed).
        Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the injury is removed. Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the injury can be removed at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the injury, which count for as long as the character has it
        (see :mod:`environment.passives`). Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param heal_price: Funds a doctor asks to heal the injury. None if
        a doctor can't heal it. Defaults to None.
    :type heal_price: int, optional

    :param until_mystery_end: Indicates if the injury disappears by itself at the end of the mystery. Defaults to False.
    :type until_mystery_end: bool, optional

    :param description: What the injury does, in words, for the player. Defaults to an empty string.
    :type description: str, optional

    :raises ValueError: If ``heal_price`` is negative
    """
    def __init__(self, severity:int, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True, passives:list[Passive]|None = None, tags:set[str]|None = None,
                 heal_price:int|None = None, until_mystery_end:bool = False,
                 description:str = ""):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, passives=passives, tags=tags,
                         until_mystery_end=until_mystery_end,
                         description=description)
        self.severity = severity
        if heal_price is not None and heal_price < 0:
            raise ValueError(f"Injury error : heal_price can't be negative, not {heal_price}")
        self.heal_price = heal_price

class Curse(Status):
    """
    A curse affecting the character : a mystic debuff. For now, it is a :class:`environment.status.Status`
    with no additional field, but it may change.

    The parameters inherited from :class:`environment.status.Status` are described there.

    :param name: Name of the curse.
    :type name: str

    :param rules: Rules of the curse, each one giving a moment of the game, a condition and an effect
        (see :class:`environment.status.Rule`). Defaults to a new empty list.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param discard_condition: Condition that has to be met for the curse to be removed. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the curse is removed. Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the curse can be removed at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the curse, which count for as long as the character has it
        (see :mod:`environment.passives`). Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param until_mystery_end: Indicates if the curse disappears by itself at the end of the mystery. Defaults to False.
    :type until_mystery_end: bool, optional

    :param description: What the curse does, in words, for the player. Defaults to an empty string.
    :type description: str, optional
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True, passives:list[Passive]|None = None, tags:set[str]|None = None,
                 until_mystery_end:bool = False,
                 description:str = ""):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, passives=passives, tags=tags,
                         until_mystery_end=until_mystery_end,
                         description=description)

class Spell(Usable):
    """
    A spell known by the character. It is a :class:`environment.status.Usable` (it can be cast) with a Reason cost
    (various effects, such as damage on specific enemies, or healing properties).

    The parameters inherited from :class:`environment.status.Usable` are described there.

    :param name: Name of the spell.
    :type name: str

    :param rules: Rules of the spell (its passive effects), each one giving a moment of the game, a condition
        and an effect (see :class:`environment.status.Rule`). Defaults to a new empty list.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param discard_condition: Condition that has to be met for the spell to be forgotten. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the spell is forgotten. Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param use_condition: Condition that has to be met for the spell to be cast. Defaults to None.
    :type use_condition: :data:`environment.types.Condition`, optional

    :param use_effect: Effect applied when the spell is cast. Defaults to None.
    :type use_effect: :data:`environment.types.Effect`, optional

    :param reason_cost: Amount of Reason the character loses when casting the spell. Defaults to 0.
    :type reason_cost: int, optional

    :param discardable: Indicates if the spell can be forgotten at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the spell, which count for as long as the character knows it
        (see :mod:`environment.passives`). Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param consume_chance: Probability of being lost at each use (see :class:`environment.status.Usable`). Defaults to 0.
    :type consume_chance: float, optional

    :param consume_effect: Effect applied when the status is consumed by its use, once it is removed (ex : a bottle of water
        giving an empty bottle). None if nothing happens. Defaults to None.
    :type consume_effect: :data:`environment.types.Effect`, optional

    :param description: What the spell does, in words, for the player. Defaults to an empty string.
    :type description: str, optional
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, use_condition:Condition|None = None, use_effect:Effect|None = None,
                 reason_cost:int=0, discardable:bool = True, passives:list[Passive]|None = None, tags:set[str]|None = None,
                 consume_chance:float = 0, consume_effect:Effect|None = None,
                 description:str = ""):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, use_condition=use_condition, use_effect=use_effect,
                         passives=passives, tags=tags, consume_chance=consume_chance,
                         consume_effect=consume_effect,
                         description=description)
        self.reason_cost = reason_cost

    def expected_changes(self, state) -> dict[str, float]:
        """Returns what casting the spell is expected to change (see :meth:`environment.status.Usable.expected_changes`), with its
        Reason cost.

        :rtype: dict[str, float]
        """
        changes = super().expected_changes(state)
        if self.reason_cost:
            add_changes(changes, state.expected_stat_change(StatName.REA, -self.reason_cost, "spell"))
        return changes

class Ally(Usable):
    """
    An ally of the character. It is a :class:`environment.status.Usable` : it can be used in combat or
    during investigations.

    The parameters inherited from :class:`environment.status.Usable` are described there.

    :param name: Name of the ally.
    :type name: str

    :param rules: Rules of the ally (its passive effects), each one giving a moment of the game, a condition
        and an effect (see :class:`environment.status.Rule`). Defaults to a new empty list.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param discard_condition: Condition that has to be met for the ally to leave. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the ally leaves. Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param kill_effect: Effect applied when the ally dies, instead of ``discard_effect`` (ex : an ally taking back the Stamina
        they gave). None if nothing happens. Defaults to None.
    :type kill_effect: :data:`environment.types.Effect`, optional

    :param use_condition: Condition that has to be met for the ally to be used. Defaults to None.
    :type use_condition: :data:`environment.types.Condition`, optional

    :param use_effect: Effect applied when the ally is used. Defaults to None.
    :type use_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the ally can be dismissed at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the ally, which count for as long as the ally is with the character
        (see :mod:`environment.passives`). Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param consume_chance: Probability of being lost at each use (see :class:`environment.status.Usable`). Defaults to 0.
    :type consume_chance: float, optional

    :param consume_effect: Effect applied when the status is consumed by its use, once it is removed (ex : a bottle of water
        giving an empty bottle). None if nothing happens. Defaults to None.
    :type consume_effect: :data:`environment.types.Effect`, optional

    :param description: What the ally does, in words, for the player. Defaults to an empty string.
    :type description: str, optional
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, use_condition:Condition|None = None, use_effect:Effect|None = None,
                 discardable:bool = True, passives:list[Passive]|None = None, tags:set[str]|None = None,
                 consume_chance:float = 0, consume_effect:Effect|None = None,
                 description:str = "", kill_effect:Effect|None = None):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, use_condition=use_condition, use_effect=use_effect,
                         passives=passives, tags=tags, consume_chance=consume_chance,
                         consume_effect=consume_effect,
                         description=description)
        self.kill_effect = kill_effect

class Perk(Status):
    """
    A perk of the character : a bonus chosen among three when leveling up.

    What distinguishes it from a simple :class:`environment.status.Status` :

    - it can be exclusive to a character (``specific_character``), or generic ;
    - it can change the character directly when it is chosen (``gain_impacts``, ex : restoring 2 Stamina and 2 Reason) ;
    - it can be ``instant`` : it then only does that, and is never stored in the character. It can therefore be offered
      again. Any other perk is stored, for its lasting effects (``passives`` and ``rules``) or simply because events can
      require it, and is offered only once.

    The other parameters are those of :class:`environment.status.Status`, except that a perk can't be discarded by
    default.

    Ex : ``Perk("Generic")`` or ``Perk("Exclusive", specific_character=3, passives=[InventoryBonus(1)])``.

    :param specific_character: ID of the character the perk is exclusive to. None if the perk is generic.
        Defaults to None.
    :type specific_character: int | str, optional

    :param instant: Indicates if the perk only applies its ``gain_impacts``, without being stored. Defaults to False.
    :type instant: bool, optional

    :param gain_impacts: Changes applied once, when the perk is chosen. Defaults to a new empty list.
    :type gain_impacts: list[:class:`environment.modifiers.Impact`], optional

    :param description: What the perk does, in words, for the player. Defaults to an empty string.
    :type description: str, optional

    :raises ValueError: If the perk is instant but has passives or rules, which would never count
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = False, passives:list[Passive]|None = None,
                 specific_character:int|str|None = None, instant:bool = False, gain_impacts:list["Impact"]|None = None, tags:set[str]|None = None,
                 description:str = ""):
        if instant and (passives or rules):
            raise ValueError(f"Perk error : \"{name}\" is instant, so it can't have passives or rules")
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, passives=passives, tags=tags,
                         description=description)
        self.specific_character = specific_character
        self.instant = instant
        self.gain_impacts = gain_impacts if gain_impacts is not None else []

    def can_be_offered(self, character, all_perks:bool = False) -> bool:
        """Checks if the perk can be offered to a character when leveling up : it is generic or exclusive to this
        character, and the character doesn't already have it (an instant perk is never stored, so it can always be).

        A perk the character has is recognized by its name, since each character has its own copy of it.

        :param character: The character leveling up
        :type character: :class:`environment.character.Character`

        :param all_perks: Option of the game that offers the exclusive perks to every character. Defaults to False.
        :type all_perks: bool, optional

        :rtype: bool
        """
        if self.specific_character is not None and not all_perks and self.specific_character != character.id:
            return False
        return all(perk.name != self.name for perk in character.perks)

class Background(Status):
    """
    The background of the character, chosen at the start of a run. It lasts the whole run and can't be discarded.

    A background is written as data, with what every status already has : ``passives`` for lasting changes (ex : +20
    maximum Stamina), ``rules`` for reactions, including to what is about to happen (ex : cancelling any recovery of
    Stamina and Reason, see :meth:`environment.gamestate.GameState.change_stat`), and ``start_impacts`` for what is
    given once, when the run starts (ex : +133 experience, double funds).

    The other parameters are those of :class:`environment.status.Status`.

    :param start_impacts: Changes applied once, when the run starts. Defaults to a new empty list.
    :type start_impacts: list[:class:`environment.modifiers.Impact`], optional

    :param description: What the background does, in words, for the player. Defaults to an empty string.
    :type description: str, optional
    """

    def __init__(self, name:str, rules:list[Rule]|None = None, passives:list[Passive]|None = None,
                 start_impacts:list["Impact"]|None = None, tags:set[str]|None = None,
                 description:str = ""):
        super().__init__(name, rules=rules, discardable=False, passives=passives, tags=tags,
                         description=description)
        self.start_impacts = list(start_impacts or [])

class God(Status):
    """
    The Old God of a run : it lasts the whole run, and its rule changes the game. Each god is attached to a curse.

    It is written as data, with what every status already has : ``rules`` for reactions (ex : each loss of Reason raises
    Doom), and ``tags`` for what conditions test (ex : a tag preventing the character from running away, see
    :meth:`environment.gamestate.GameState.has_tag`).

    :param name: Name of the god.
    :type name: str

    :param curse: Curse attached to the god. None if it has none. Defaults to None.
    :type curse: :class:`Curse`, optional

    :param start_impacts: Changes applied once, when the run starts (ex : a random spell). Defaults to a new empty list.
    :type start_impacts: list[:class:`environment.modifiers.Impact`], optional

    :param description: What the god does, in words, for the player. Defaults to an empty string.
    :type description: str, optional
    """
    def __init__(self, name:str, curse:Curse|None = None, rules:list[Rule]|None = None, tags:set[str]|None = None,
                 start_impacts:list["Impact"]|None = None,
                 description:str = ""):
        super().__init__(name, rules=rules, discardable=False, tags=tags,
                         description=description)
        self.curse = curse
        self.start_impacts = list(start_impacts or [])
