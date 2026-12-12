"""
State of a run of the game : the character, where it is, the random generators, what has happened so far, and whether
the run is over.

Every effect and condition of the game receives the game state as its only argument (see :data:`environment.types.Effect`
and :data:`environment.types.Condition`).
"""
import random
from dataclasses import dataclass

from environment.character import MAX_DOOM
from environment.conditions import God, Perk
from environment.event import skill_check_passes
from environment.mystery import MysteryProgress
from environment.status import ConditionsUnmet, Status
from environment.types import StatName, Timeline, Trigger

ZERO_TRIGGERS = {StatName.STA: Trigger.ON_STAMINA_ZERO, StatName.REA: Trigger.ON_REASON_ZERO}
"""Trigger emitted when each stat falls to 0 or below (see :meth:`GameState.check_stats`)."""

LAST_STAND_LIMIT = -5
"""In Last Stand, during a battle, Stamina or Reason can go down to this value without the character dying."""

# TODO : use(obj) : check the use condition (raise ConditionsUnmet otherwise), apply the use effect, pay the cost
#        (ex : the Reason cost of a spell), and remove the object if it is consumed. Works for items, spells and allies.
# TODO : discard(obj) : check discardable and the discard condition, apply the discard effect, then call
#        character.remove(obj). Works for items, allies, curses, injuries...
# TODO : battle : a BattleState (enemies, turn, timeline, queued actions, is_bracing, last_stand...) during a combat.
#        It gives combat effects a place to act (ex : lowering the enemy's power).


@dataclass
class StatChangeContext:
    """
    Details of a current stat about to change (trigger ``BEFORE_STAT_CHANGE``). A rule can change ``amount``, or set
    ``cancelled`` to True.

    :param stat: The stat about to change.
    :param amount: The amount about to be added (negative for a loss).
    :param source: Where the change comes from (ex : ``"combat"``), None if it doesn't matter.
    :param cancelled: True if the change won't happen.
    """
    stat: StatName
    amount: int
    source: str|None = None
    cancelled: bool = False

@dataclass
class CheckContext:
    """
    Details of an event skill check about to be used (trigger ``BEFORE_CHECK_RESOLVED``). A rule can change ``passed``.

    :param stat: The stat checked.
    :param passed: True if the check succeeds.
    """
    stat: StatName
    passed: bool

@dataclass
class GainContext:
    """
    Details of an item or status just gained by the character (trigger ``ON_GAIN``). A rule can take it back
    (ex : ``state.character.remove(state.context.obj)``).

    :param obj: The item or status gained.
    """
    obj: object


class GameState:
    """
    State of a run of the game. The game state decides *when* things happen (see :meth:`emit`), each status of the
    character decides *what* it does then.

    Randomness : the run has one seed, and one random generator per part of the game, all derived from the seed. The
    same seed with the same actions therefore gives the same run, and drawing more in one part (ex : the shop) doesn't
    change the draws of the others (ex : the skill checks).

    :param character: The character of the run.
    :type character: :class:`environment.character.Character`

    :param seed: Seed of the run. Defaults to 0.
    :type seed: int, optional

    :param location: Where the character is. None if it isn't anywhere yet. Defaults to None.
    :type location: :class:`environment.location.Location`, optional

    :param last_stand: Option of the game : during a battle, Stamina or Reason can go down to -5 without the character
        dying (until the next encounter). Defaults to False.
    :type last_stand: bool, optional

    :param timeline: Timeline of the run, which chooses the route of the mysteries. Defaults to ``Timeline.A``.
    :type timeline: :class:`environment.types.Timeline`, optional

    :param god: The Old God of the run, which makes its own events possible. Defaults to None.
    :type god: :class:`environment.conditions.God`, optional

    :param global_events: Events that can happen at any location (ex : the events of the gods). Defaults to none.
    :type global_events: list[:class:`environment.event.Event`], optional

    :param town_effects: Town statuses that can be drawn : one of them is added after each mystery, for the rest of the
        run (see :meth:`finish_mystery`). Defaults to none.
    :type town_effects: list[:class:`environment.status.Status`], optional

    The town statuses that are active are in ``town_statuses``. They are ordinary statuses : their rules react like those
    of the character (see :meth:`emit`). A condition can also test if one is active (see :meth:`has_town_status`).
    """

    def __init__(self, character, seed:int = 0, location = None, last_stand:bool = False,
                 timeline:Timeline = Timeline.A, god:God|None = None, global_events:list|None = None,
                 town_effects:list[Status]|None = None):
        self.character = character
        self.seed = seed
        self.event_rng = random.Random(f"{seed}-events")
        self.shop_rng = random.Random(f"{seed}-shop")
        self.combat_rng = random.Random(f"{seed}-combat")
        self.town_rng = random.Random(f"{seed}-town")
        self.god = god
        self.global_events = list(global_events or [])
        self.town_effects = list(town_effects or [])
        self.town_statuses:list[Status] = []
        self.location = location
        self.last_stand = last_stand
        self.battle = None
        self.flags:set[str] = set()
        self.mystery_flags:set[str] = set()
        # How close Something Truly Evil is : raised by some events, its fight starts at 4
        self.truly_evil_count = 0
        self.timeline = timeline
        self.mystery:MysteryProgress|None = None
        self.completed_mysteries:list[MysteryProgress] = []
        self.is_over = False
        self.end_reason:str|None = None
        self.context = None
        self._fallen = {stat for stat in ZERO_TRIGGERS if self._value(stat) <= 0}
        # The run starts : what the background gives once
        if character.background is not None:
            for impact in character.background.start_impacts:
                impact.apply(self)

    def _value(self, stat:StatName) -> int:
        """Returns the own current value of a stat of the character (without the passive effects)."""
        return getattr(self.character.current_stats, stat.value)

    def emit(self, trigger:Trigger) -> None:
        """Announces a moment of the game : every active status of the character that has a rule for it reacts (see
        :meth:`environment.character.Character.react_to`), then the town statuses, then the rules of the current mystery.
        Nothing happens once the run is over.

        :param trigger: The moment of the game that is happening
        :type trigger: :class:`environment.types.Trigger`
        """
        if not self.is_over:
            self.character.react_to(trigger, self)
            for status in tuple(self.town_statuses):
                status.react_to(trigger, self)
            if self.mystery is not None:
                self.mystery.reactions.react_to(trigger, self)

    def announce(self, trigger:Trigger, context):
        """Emits a trigger with the details of what is about to happen : during the reactions, the rules find them in
        ``state.context`` and can modify them. They are returned once every reaction is done, and the previous details
        are restored (an announcement can happen during the reactions to another one).

        :param trigger: What is about to happen
        :type trigger: :class:`environment.types.Trigger`

        :param context: Its details (ex : a :class:`StatChangeContext`)

        :return: The details, as modified by the rules
        """
        previous, self.context = self.context, context
        try:
            self.emit(trigger)
        finally:
            self.context = previous
        return context

    def change_stat(self, stat:StatName, amount:int, source:str|None = None) -> None:
        """Changes a current stat of the character, after announcing it (``BEFORE_STAT_CHANGE``) : the statuses can modify
        or cancel the change (ex : a background preventing any recovery of Stamina and Reason). Every change of a stat
        during the game goes through it.

        :param stat: The stat to change
        :type stat: :class:`environment.types.StatName`

        :param amount: The amount to add (negative for a loss)
        :type amount: int

        :param source: Where the change comes from (ex : ``"combat"``). Defaults to None.
        :type source: str, optional
        """
        context = self.announce(Trigger.BEFORE_STAT_CHANGE, StatChangeContext(stat, amount, source))
        if not context.cancelled and context.amount:
            self.character.change_stat(stat, context.amount)

    def gain(self, obj) -> None:
        """Gives an item or a status to the character (see :meth:`environment.character.Character.add`), then announces
        it (``ON_GAIN``) : a status can take it back (ex : a background removing every human ally gained).

        A perk also applies its ``gain_impacts``, once. An instant perk only does that : it isn't stored, so it isn't
        announced.

        :param obj: The item or status gained
        :type obj: :class:`environment.status.Status`
        """
        if not (isinstance(obj, Perk) and obj.instant):
            self.character.add(obj)
            self.announce(Trigger.ON_GAIN, GainContext(obj))
        if isinstance(obj, Perk):
            for impact in obj.gain_impacts:
                impact.apply(self)

    def event_check(self, stat:StatName, rng:random.Random, modifier:int = 0) -> bool:
        """Rolls an event skill check (see :func:`environment.event.skill_check_passes`), then announces its result
        (``BEFORE_CHECK_RESOLVED``) : a status can change it (ex : a background making every event check fail).

        :param stat: The stat checked
        :type stat: :class:`environment.types.StatName`

        :param rng: Random generator used for the roll
        :type rng: random.Random

        :param modifier: Amount added to the roll (ex : the check modifier of the location). Defaults to 0.
        :type modifier: int, optional

        :return: True if the check succeeds
        :rtype: bool
        """
        passed = skill_check_passes(self.character.stat(stat), rng, modifier)
        return self.announce(Trigger.BEFORE_CHECK_RESOLVED, CheckContext(stat, passed)).passed

    def visit(self, location) -> None:
        """Moves the character to a location and pays what the visit costs (``visit_cost``, ex : +4% Doom for the shop),
        then checks the end of the run : a character whose Stamina or Reason is already at 0 or below dies here (ex :
        after a spell that lowered its maximum Stamina below 0).

        :param location: The location visited
        :type location: :class:`environment.location.Location`
        """
        self.location = location
        for impact in location.visit_cost:
            impact.apply(self)
        self.check_stats()

    def pick(self, choice):
        """Plays a choice picked by the player : pays its cost, decides its outcome (with the check modifier of the
        current location), applies the scene reached, then checks the end of the run.

        :param choice: The choice picked, from a scene or from the actions of a location
        :type choice: :class:`environment.event.Choice`

        :return: The scene reached, which may offer other choices
        :rtype: :class:`environment.event.Scene`

        :raises ConditionsUnmet: If the choice is locked (nothing is paid)
        """
        if not choice.condition_met(self):
            raise ConditionsUnmet(f"The choice \"{choice.text}\" is locked : its condition isn't met")
        for impact in choice.cost:
            impact.apply(self)
        modifier = self.location.check_modifier if self.location is not None else 0
        scene = choice.resolve(self, self.event_rng, modifier)
        scene.apply(self)
        self.check_stats()
        return scene

    def is_lethal(self, value:int) -> bool:
        """Checks if a value of Stamina or Reason kills the character : 0 or below, or below :data:`LAST_STAND_LIMIT`
        during a battle in Last Stand.

        :param value: The value of Stamina or Reason
        :type value: int

        :rtype: bool
        """
        if self.battle is not None and getattr(self.battle, "last_stand", False):
            return value < LAST_STAND_LIMIT
        return value <= 0

    def check_stats(self) -> None:
        """To call once an action is fully applied. In two independent steps :

        1. For each of Stamina and Reason that has fallen to 0 or below, emits its trigger (``ON_STAMINA_ZERO`` /
           ``ON_REASON_ZERO``), so that statuses can react (ex : a status restoring the stat). The stats are read again
           after the reactions : a stat restored counts as up, and a stat brought to 0 by a reaction is handled too.
           It is emitted again at each new fall, but at most once per trigger and per call, so that two reactions
           undoing each other can't loop forever.
        2. Checks the end of the run, from the values only (never from the triggers) : death (see :meth:`is_lethal`),
           or Doom reaching :data:`MAX_DOOM`.

        To check the death without the grace of Last Stand when a new encounter starts, call it before setting the
        battle.
        """
        if self.is_over:
            return
        emitted = set()
        while True:
            fallen = [stat for stat in ZERO_TRIGGERS
                      if self._value(stat) <= 0 and stat not in self._fallen and stat not in emitted]
            if not fallen:
                break
            for stat in fallen:
                emitted.add(stat)
                self.emit(ZERO_TRIGGERS[stat])
        # Read after the reactions : a stat restored by one of them counts as up again
        self._fallen = {stat for stat in ZERO_TRIGGERS if self._value(stat) <= 0}

        if any(self.is_lethal(self._value(stat)) for stat in ZERO_TRIGGERS):
            self.end("death")
        elif self._value(StatName.DOOM) >= MAX_DOOM:
            self.end("doom")

    def end(self, reason:str) -> None:
        """Ends the run.

        :param reason: Why the run is over (ex : ``"death"``, ``"doom"``)
        :type reason: str
        """
        self.is_over = True
        self.end_reason = reason

    def set_mystery(self, mystery) -> MysteryProgress:
        """Records that a new mystery starts : what is drawn for it is drawn, and what could only be done once per
        mystery (``mystery_flags``) can be done again. Playing it is up to the game loop.

        :param mystery: The mystery that starts
        :type mystery: :class:`environment.mystery.Mystery`

        :return: Its progress, also stored in ``mystery``
        :rtype: :class:`environment.mystery.MysteryProgress`
        """
        self.mystery = MysteryProgress(mystery, self.timeline, self.event_rng)
        self.mystery_flags.clear()
        return self.mystery

    def finish_mystery(self, ending:str) -> None:
        """Records the ending reached for the current mystery, which is then completed : each side quest completed gives
        its rewards, and the town gets a new status, drawn among the ``town_effects`` that aren't active yet.

        :param ending: The ending reached (ex : ``"A"``)
        :type ending: str

        :raises ValueError: If no mystery is in progress
        """
        if self.mystery is None:
            raise ValueError("No mystery is in progress")
        self.mystery.ending = ending
        # All checked before the first reward, so that a reward can't complete another side quest
        completed = [quest for quest in self.mystery.mystery.side_quests if quest.condition(self)]
        for quest in completed:
            for impact in quest.rewards:
                impact.apply(self)
        self.completed_mysteries.append(self.mystery)
        self.mystery = None
        possible = [status for status in self.town_effects if not self.has_town_status(status.name)]
        if possible:
            self.add_town_status(self.town_rng.choice(possible))

    def has_town_status(self, name:str) -> bool:
        """Checks if a town status is active.

        :param name: Name of the status (ex : ``"School Burned Down"``)
        :type name: str

        :rtype: bool
        """
        return any(status.name == name for status in self.town_statuses)

    def add_town_status(self, status:Status) -> None:
        """Adds a town status for the rest of the run, unless it is already active. It can also be called by an impact
        (ex : a choice burning the school down).

        :param status: The status to add
        :type status: :class:`environment.status.Status`
        """
        if not self.has_town_status(status.name):
            self.town_statuses.append(status)
