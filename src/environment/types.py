from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    # Only read by type checkers (mypy, IDE), never imported when the game runs avoiding the import loop
    # status -> gamestate -> character -> items -> status.
    from environment.gamestate import GameState

Effect = Callable[["GameState"], None]
"""Type of an effect : a function that takes the current game state and modifies it."""

Condition = Callable[["GameState"], bool]
"""Type of a condition : a function that takes the current game state and returns True if the condition is met."""

class StatName(Enum):
    """
    Enumeration of the names of the character's stats.

    Use it whenever a stat has to be referenced instead of a raw string (e.g. ``StatName.REA`` rather
    than ``"REA"``), so that a typo raises an error immediately instead of silently targeting a stat
    that doesn't exist. It is used by :func:`environment.modifiers.stat_change` to indicate which stat is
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

ILLICIT = "ILLICIT"
"""Tag of the items that can't be sold without a status that has the tag :data:`BLACK_MARKET`."""

NO_SPELLS = "NO SPELLS"
"""Tag of what prevents the character from casting spells (ex : an injury)."""

BLACK_MARKET = "BLACK MARKET"
"""Tag of the statuses (ex : a perk) that let the character see the hidden item of the shops and sell the
:data:`ILLICIT` items."""

SHOWS_CHECKS = "SHOWS CHECKS"
"""Tag of what tells the player which stat a choice checks (ex : a perk). Without it, the choice doesn't tell that there is a check."""

FAST_HANDS = "FAST HANDS"
"""Tag of what lets the character change its equipment during a fight (ex : a perk)."""

IGNORE_THREAT = "IGNORE THREAT"
"""Tag of what lets the character ignore the threat level of every location (see :class:`ThreatLevel`)."""

class ThreatLevel(IntEnum):
    """
    Enumeration of the threat levels of a location, from the safest to the most dangerous. They can be compared
    (``ThreatLevel.LOW < ThreatLevel.DOOMED``). What each one does is in :mod:`environment.gamestate` (see
    :meth:`environment.gamestate.GameState.threat`).

    Members : ``SAFE``, ``LOW``, ``DANGEROUS`` and ``DOOMED``.
    """
    SAFE = 0
    LOW = 1
    DANGEROUS = 2
    DOOMED = 3

class Trigger(Enum):
    """
    Enumeration of the moments of the game that can trigger an effect.

    Use it instead of a raw string (e.g. ``Trigger.ON_HIT`` rather than ``"on-hit"``), so that a typo raises
    an error immediately instead of silently creating a trigger that never fires. It is used by
    :class:`environment.status.Rule` to indicate when its effect is applied, and as the key of the rules of a
    :class:`environment.status.Triggerable` (see :meth:`environment.status.Triggerable.react_to`).

    Members :

    - ``END_TURN``, ``ON_INVESTIGATION``, and ``ON_VISIT`` : the character enters a place, investigated or not
      (``state.location``).
    - ``ON_ATTACK`` : the player attacks, whether it hits or not.
    - ``ON_HIT`` : an attack of the player hits an enemy (``state.battle.target``), before its damage. ``ON_DAMAGE`` : the
      attack of an enemy has hit the character.
    - ``ON_STAMINA_ZERO`` and ``ON_REASON_ZERO`` : the current Stamina or Reason falls to 0 or below, in or out of
      combat, whether or not the character dies from it.
    - Triggers announcing something about to happen, whose details are in ``state.context`` and can be modified by the
      rules before it is applied (see :mod:`environment.gamestate`) : ``BEFORE_STAT_CHANGE`` (a current stat is about to
      change), ``BEFORE_CHECK_RESOLVED`` (the result of an event skill check is about to be used) and ``ON_GAIN`` (an item
      or status was just gained, and can be taken back), ``BEFORE_PRICE`` (a price is about to be shown or paid),
      ``BEFORE_EXP_CHANGE`` (experience is about to be gained or lost).
    - ``AFTER_STAT_CHANGE`` : a current stat has just changed. ``state.context.amount`` is what really changed, after every rule and limit.
    - ``ON_USE`` and ``ON_DISCARD`` : an item, a spell, an ally... was just used or discarded by the player. It is in
      ``state.context.obj``.
    - ``ON_BUY`` : an item was just bought in a shop. It is in ``state.context.obj``.
    - ``ON_MYSTERY_END`` : the mystery in progress has just been solved, its ending is known.
    - ``ON_BATTLE_START`` and ``ON_BATTLE_END`` : a battle starts (the enemies are known), or was just won.
    """
    ON_ATTACK = "on-attack"
    ON_HIT = "on-hit"
    ON_DAMAGE = "on-damage"
    END_TURN = "end-turn"
    ON_INVESTIGATION = "on-investigation"
    ON_VISIT = "on-visit"
    ON_STAMINA_ZERO = "on-stamina-zero"
    ON_REASON_ZERO = "on-reason-zero"
    BEFORE_STAT_CHANGE = "before-stat-change"
    AFTER_STAT_CHANGE = "after-stat-change"
    BEFORE_CHECK_RESOLVED = "before-check-resolved"
    ON_GAIN = "on-gain"
    BEFORE_PRICE = "before-price"
    BEFORE_EXP_CHANGE = "before-exp-change"
    ON_USE = "on-use"
    ON_DISCARD = "on-discard"
    ON_MYSTERY_END = "on-mystery-end"
    ON_BATTLE_START = "on-battle-start"
    ON_BATTLE_END = "on-battle-end"
    ON_BUY = "on-buy"

class ActionCategory(Enum):
    """
    Enumeration of the categories of combat actions (see :class:`environment.battle.CombatAction`). Some statuses only
    concern one of them (ex : an item making the spiritual actions faster).
    """
    OFFENSIVE = "offensive"
    DEFENSIVE = "defensive"
    SUPPORT = "support"
    SPIRITUAL = "spiritual"

class DamageType(Enum):
    """
    Enumeration of the types of damage a weapon can deal.

    Use it instead of a raw string (e.g. ``DamageType.SHARP`` rather than ``"sharp"``), so that a typo raises an error
    immediately. It is used by :class:`environment.items.Weapon` to indicate the type of its damage.

    Members : ``SHARP`` (ex : a katana, an axe), ``BLUNT`` (ex : a bat, a shovel), ``FIREARM`` (ex : a rifle),
    ``FIRE`` and ``MAGIC``. An enemy can be weak to some of them (see :class:`environment.enemies.Enemy`).
    """
    SHARP = "sharp"
    BLUNT = "blunt"
    FIREARM = "firearm"
    FIRE = "fire"
    MAGIC = "magic"

class DamageTarget(Enum):
    """
    Enumeration of what the damage of an enemy's attack changes.

    Members : ``STA`` (lowers Stamina), ``REA`` (lowers Reason), ``ALL`` (lowers both) and ``DOOM`` (raises Doom).
    """
    STA = "sta"
    REA = "rea"
    ALL = "all"
    DOOM = "doom"

class Gender(Enum):
    """
    Enumeration of the genders of the playable characters. Some enemies treat them differently (ex : an attack lowering
    Stamina against some characters, and both Stamina and Reason against others).

    Members : ``MALE`` and ``FEMALE``.
    """
    MALE = "male"
    FEMALE = "female"

class Timeline(Enum):
    """
    Enumeration of the timelines of the game. Some mysteries have a different route, events and endings in each
    (see :class:`environment.mystery.Mystery`).

    Members : ``A`` and ``B``.
    """
    A = "A"
    B = "B"

class EnemyType(Enum):
    """
    Enumeration of the primary types of enemies, as listed by the bestiary of the game : every enemy has exactly one
    (shown by an icon in battle). Some actions and items only work on some of them (ex : a ghost can't be hit by normal
    attacks, a vampire usually steals life). The other labels shown when the enemy is assessed (ex : its gender) are
    its tags (see :class:`environment.enemies.Enemy`).

    Members : ``CIRCLE``, ``ELDRITCH``, ``GHOST``, ``HUMAN``, ``MONSTER``, ``PLANT``, ``UNDEAD`` and ``VAMPIRE``.
    """
    GHOST = "ghost"
    HUMAN = "human"
    UNDEAD = "undead"
    MONSTER = "monster"
    ELDRITCH = "eldritch"
    PLANT = "plant"
    VAMPIRE = "vampire"
    CIRCLE = "circle"


class PassiveScope(Enum):
    """
    Enumeration of where an item has to be for its passive effects (see :mod:`environment.passives`) to count.

    It is used by :class:`environment.items.Item`, and read by :meth:`environment.character.Character.active_passives`.

    Members :

    - ``EQUIPPED`` : the passive effects count only while the item is equipped in one of the character's slots
      (ex : a flashlight giving +1 PER).
    - ``CARRIED`` : the passive effects count while the item is carried, i.e. in the inventory or equipped
      (ex : a statuette giving +1 KNW just by being in the inventory). An item in the storage isn't carried.
    """
    EQUIPPED = "equipped"
    CARRIED = "carried"

WEAPON_STATS = {StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA}
"""Stats a weapon's damage can depend on (Strength, Dexterity, Perception, Knowledge and Charisma)."""

STATS_WITH_MAXIMUM = {StatName.STA, StatName.REA}
"""Stats that have a maximum (Stamina and Reason) : their current value can't go above it. The other stats have none."""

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