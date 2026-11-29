from environment.passives import Passive
from environment.status import Rule, Status, Usable
from environment.types import Condition, Effect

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
    """
    def __init__(self, severity:int, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True, passives:list[Passive]|None = None):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, passives=passives)
        self.severity = severity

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
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, discardable:bool = True, passives:list[Passive]|None = None):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, passives=passives)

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
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, use_condition:Condition|None = None, use_effect:Effect|None = None,
                 reason_cost:int=0, discardable:bool = True, passives:list[Passive]|None = None):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, use_condition=use_condition, use_effect=use_effect,
                         passives=passives)
        self.reason_cost = reason_cost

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

    :param use_condition: Condition that has to be met for the ally to be used. Defaults to None.
    :type use_condition: :data:`environment.types.Condition`, optional

    :param use_effect: Effect applied when the ally is used. Defaults to None.
    :type use_effect: :data:`environment.types.Effect`, optional

    :param discardable: Indicates if the ally can be dismissed at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the ally, which count for as long as the ally is with the character
        (see :mod:`environment.passives`). Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional
    """
    def __init__(self, name:str, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, use_condition:Condition|None = None, use_effect:Effect|None = None,
                 discardable:bool = True, passives:list[Passive]|None = None):
        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, use_condition=use_condition, use_effect=use_effect,
                         passives=passives)

class God():
    """
    A god of the game. Each god is attached to a curse.

    :param name: Name of the god.
    :type name: str

    :param curse: Curse attached to the god.
    :type curse: :class:`Curse`
    """
    def __init__(self, name, curse:Curse):
        self.name = name
        self.curse = curse
