from dataclasses import dataclass
from enum import Enum

class StatName(Enum):
    """
    Enumeration of the names of the character's stats.

    Use it whenever a stat has to be referenced instead of a raw string (e.g. ``StatName.REA`` rather
    than ``"REA"``), so that a typo raises an error immediately instead of silently targeting a stat
    that doesn't exist. It is used by :class:`environment.modifiers.Modifier` to indicate which stat is
    changed, and by :class:`environment.items.Weapon` to indicate which stat a weapon's damage depends on.

    Each member's value is the name of the matching field of :class:`environment.types.Stats`, so the
    stat's value can be read with ``getattr(stats, stat_name.value)``.

    Members : ``STR`` (Strength), ``DEX`` (Dexterity), ``PER`` (Perception), ``KNW`` (Knowledge),
    ``CHA`` (Charisma), ``REA`` (Reason), ``STA`` (Stamina), ``LCK`` (Luck) and ``DOOM``.
    """
    STR = "STR"
    DEX = "DEX"
    PER = "PER"
    KNW = "KNW"
    CHA = "CHA"
    REA = "REA"
    STA = "STA"
    LCK = "LCK"
    DOOM = "DOOM"

WEAPON_STATS = frozenset({StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA})
"""Stats a weapon's damage can depend on (Strength, Dexterity, Perception, Knowledge and Charisma)."""

@dataclass
class Stats:
    """
    Dataclass storing the player's stats in the game.

    :param STR: Integer count for the Strength stat. Strength is one of the six stats of the player. 
        It's used to determine physically demanding skill checks and the character's ability to 
        use strength based weapons. Other commands can be affected by the strength stat. Defaults to 0.
    :type STR: int, optional

    :param DEX: Integer count for the Dexterity stat. Dexterity is one of the six stats of the player. 
        It's used to determine agility based skill checks and the character's ability to use dexterity based weapons.
        Other actions can be affected by the dexterity stat. Defaults to 0.
    :type DEX: int, optional   

    :param PER: Integer count for the Perception stat. Perception is one of the six stats of the player.
        It's used for skill checks requiring observation as well as weapons based on perception 
        (firearms...). Defaults to 0.
    :type PER: int, optional

    :param KNW: Integer count for the Knowledge stat. Knwoledge is one of the six stats of the player. 
        It's used for skill checks requiring prior knowledge of the topic (e.g. occult symbols) 
        as well as few weapons. Defaults to 0.
    :type KNW: int, optional

    :param CHA: Integer count for the Charisma stat. Charisma is one of the six stats of the 
        player. It's used for skill checks requiring influencing people (e.g. talking to or recruiting them). 
        It's also used to scale the Order Allies to attack combat action. Defaults to 0.
    :type CHA: int, optional

    :param LCK: Integer count for the Luck stat. Luck is a stat hidden from the player. It's also used 
        for skill checks requiring to be lucky (unfortunately). Like Charisma it has no weapons 
        associated to it but it can still be increased. Defaults to 0.
    :type LCK: int, optional

    :param REA: Integer count for the Reason stat. Reason is a character stat represnting their ability
        to cope with the madness surrounding them. Defaults to 0.
    :type REA: int, optional

    :param STA: Integer count for the Stamina stat. Stamina is a character stat represnting their physical endurance.
        Defaults to 0.
    :type STA: int, optional

    """
    STR:int = 0
    DEX:int = 0
    PER:int = 0
    KNW:int = 0
    CHA:int = 0
    LCK:int = 0
    STA:int = 0
    REA:int = 0
    DOOM:int = 0