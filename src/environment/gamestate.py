"""
State of a run of the game : the character, where it is, the random generators, what has happened so far, and whether
the run is over.

Every effect and condition of the game receives the game state as its only argument (see :data:`environment.types.Effect`
and :data:`environment.types.Condition`).
"""
import copy
import random
from dataclasses import dataclass, field

from environment.battle import BattleState, CombatAction
from environment.character import MAX_DOOM
from environment.conditions import God, Perk, Spell
from environment.event import skill_check_passes
from environment.items import Item
from environment.location import MAX_ACTIVE_SUB_LOCATIONS
from environment.modifiers import Changes, ContextChange, Instead, add_changes, draw_impacts, exp_change, expected_changes, with_changes
from environment.mystery import MysteryProgress
from environment.passives import CheckModifier, ThrowDamageBonus
from environment.status import ConditionsUnmet, Rule, Status, Triggerable, Usable
from environment.types import BLACK_MARKET, IGNORE_THREAT, ILLICIT, FAST_HANDS, NO_SPELLS, StatName, ThreatLevel, Timeline, Trigger

ZERO_TRIGGERS = {StatName.STA: Trigger.ON_STAMINA_ZERO, StatName.REA: Trigger.ON_REASON_ZERO}
"""Trigger emitted when each stat falls to 0 or below (see :meth:`GameState.check_stats`)."""

LAST_STAND_LIMIT = -5
"""In Last Stand, during a battle, Stamina or Reason can go down to this value without the character dying."""

INVESTIGATION_EXP = 2
"""Experience given by each investigation."""

MYSTERY_EXP = 30
"""Experience given when a mystery is solved."""

RITUAL_LENGTH = 5
"""Number of steps of the secret ritual of a run."""

OFFERED_PERKS = 3
"""Number of perks offered at each level up."""

PERK_REROLL_DOOM = 4
"""Doom added when the perks offered are drawn again."""

SENT_ALLY_DAMAGE = (0, 5)
"""Lowest and highest damage of an ally sent against an enemy."""

# What each threat level does (wiki : Threat Level). TODO : how much bigger the losses are isn't documented : 1 is assumed.
THREAT_CHECK_MODIFIER = {ThreatLevel.SAFE: 0, ThreatLevel.LOW: 1, ThreatLevel.DANGEROUS: 1, ThreatLevel.DOOMED: 2}
"""Added to the die of the skill checks made at a location, for each threat level."""

THREAT_EXTRA_LOSS = {ThreatLevel.SAFE: 0, ThreatLevel.LOW: 0, ThreatLevel.DANGEROUS: 1, ThreatLevel.DOOMED: 1}
"""Added to each loss of Stamina or Reason in an event or a fight at a location, for each threat level."""

THREAT_INVESTIGATION_DOOM = {ThreatLevel.SAFE: 0, ThreatLevel.LOW: 0, ThreatLevel.DANGEROUS: 0, ThreatLevel.DOOMED: 1}
"""Added to the Doom of each investigation of a location, for each threat level."""

LEVEL_UP_GAINS = {StatName.STR: 1, StatName.DEX: 1, StatName.PER: 1, StatName.KNW: 1, StatName.CHA: 1, StatName.LCK: 1,
                  StatName.STA: 4, StatName.REA: 4}
"""What a level up adds to the current value of the stat chosen."""


@dataclass
class StatChangeContext:
    """
    Details of a current stat about to change (trigger ``BEFORE_STAT_CHANGE``). A rule can change ``amount``, or set
    ``cancelled`` to True.

    :param stat: The stat about to change.
    :param amount: The amount about to be added (negative for a loss).
    :param source: Where the change comes from (ex : ``"combat"``), None if it doesn't matter.
    :param cancelled: True if the change won't happen.
    :param answered: Names of the statuses that already reacted, written by those whose copies act together.
    """
    stat: StatName
    amount: int
    source: str|None = None
    cancelled: bool = False
    answered: set[str] = field(default_factory=set)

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
class ObjectContext:
    """
    The item or status concerned by the triggers ``ON_GAIN``, ``ON_USE`` and ``ON_DISCARD``. A rule can take back one just
    gained (ex : ``state.character.remove(state.context.obj)``).

    :param obj: The item or status gained, used or discarded.
    """
    obj: object

@dataclass
class ExpChangeContext:
    """
    Details of experience about to be gained or lost (trigger ``BEFORE_EXP_CHANGE``). A rule can change ``amount`` (ex : 0
    for a character that can't gain any).

    :param amount: The amount about to be added (negative for a loss).
    """
    amount: int

@dataclass
class PriceContext:
    """
    Details of a price about to be shown or paid (trigger ``BEFORE_PRICE``). A rule can change ``amount``.

    :param obj: What is paid for : the item bought, or the injury healed.
    :param base: The price before any change.
    :param amount: The price, as changed by the rules.
    :param kind: ``"buy"`` in a shop, ``"heal"`` at a doctor.
    """
    obj: object
    base: int
    amount: int
    kind: str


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

    :param location: Where the character is at the start. Defaults to ``home``.
    :type location: :class:`environment.location.Location`, optional

    :param last_stand: Option of the game : during a battle, Stamina or Reason can go down to -5 without the character
        dying (until the next encounter). Defaults to False.
    :type last_stand: bool, optional

    :param timeline: Timeline of the run, which chooses the route of the mysteries. Defaults to ``Timeline.A``.
    :type timeline: :class:`environment.types.Timeline`, optional

    :param god: The Old God of the run : its rules react during the whole run, and its own events are possible. Defaults to
        None.
    :type god: :class:`environment.conditions.God`, optional

    :param global_events: Events that can happen at any location (ex : the events of the gods). Defaults to none.
    :type global_events: list[:class:`environment.event.Event`], optional

    :param town_effects: Town statuses that can be drawn : one of them is added after each mystery, for the rest of the
        run (see :meth:`finish_mystery`). Defaults to none.
    :type town_effects: list[:class:`environment.status.Status`], optional

    :param perks: Perks that can be drawn at a level up. Defaults to none.
    :type perks: list[:class:`environment.conditions.Perk`], optional

    :param filler_perk: Perk filling the places left when fewer than three can be offered (ex : an instant one). None
        to leave them empty. Defaults to None.
    :type filler_perk: :class:`environment.conditions.Perk`, optional

    :param all_perks: Option of the game : the perks exclusive to a character can be offered to every character. Defaults
        to False.
    :type all_perks: bool, optional

    :param combat_actions: Actions available in every battle (see :class:`environment.battle.CombatAction`). Defaults to
        none.
    :type combat_actions: list[:class:`environment.battle.CombatAction`], optional

    :param ritual_choices: Steps the secret ritual of the run can be made of (ex : ``("Clap", "Bow")``). The ritual itself is
        drawn once, for the whole run : :data:`RITUAL_LENGTH` of them, with possible repetitions. It is in ``ritual``, and
        mustn't be shown to the player or to a model. Defaults to none (no ritual).
    :type ritual_choices: tuple[str, ...], optional

    :param ritual_hint_chance: Probability that a ritual that fails reveals the next step of the secret one, from the first
        to the last (see :meth:`reveal_ritual`). Defaults to 0.
    :type ritual_hint_chance: float, optional

    :param home: Where the character is between two mysteries (choosing the next one, taking a bath, reaching the storage).
        It can't be reached during a mystery : a home to rest in is an ordinary location of the city. None if there is none.
        Defaults to None.
    :type home: :class:`environment.location.Location`, optional

    :param locations: Locations of the city, without their sub-locations. Defaults to none.
    :type locations: list[:class:`environment.location.Location`], optional

    :param mysteries: Mysteries the run can have. Defaults to none.
    :type mysteries: list[:class:`environment.mystery.Mystery`], optional

    :param number_of_mysteries: Number of mysteries drawn among ``mysteries`` for the run, solved in the order the player
        wants. Before the first one starts, they can be drawn again as many times as wanted (see :meth:`reroll_mysteries`).
        None to keep them all. Defaults to None.
    :type number_of_mysteries: int, optional
    :type mysteries: list[:class:`environment.mystery.Mystery`], optional

    :param final_mystery: Mystery that only becomes possible once the others are solved. The run is won when there is none
        left. Defaults to None.
    :type final_mystery: :class:`environment.mystery.Mystery`, optional

    :param rules: Rules of the game itself, active during the whole run, that belong to no status (ex : a bonus for never
        resting during a mystery, enemies stronger after each mystery). Defaults to none.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param level_up_recovery: Stamina or Reason recovered by a level up, if one of them is chosen. Defaults to 4.
    :type level_up_recovery: int, optional

    The town statuses that are active are in ``town_statuses``. They are ordinary statuses : their rules react like those
    of the character (see :meth:`emit`). A condition can also test if one is active (see :meth:`has_town_status`).
    """

    def __init__(self, character, seed:int = 0, location = None, last_stand:bool = False,
                 timeline:Timeline = Timeline.A, god:God|None = None, global_events:list|None = None,
                 town_effects:list[Status]|None = None, perks:list[Perk]|None = None, filler_perk:Perk|None = None,
                 all_perks:bool = False, combat_actions:list[CombatAction]|None = None,
                 ritual_choices:tuple[str, ...] = (), ritual_hint_chance:float = 0,
                 home = None, locations:list|None = None, mysteries:list|None = None, final_mystery = None, number_of_mysteries:int|None = None,
                 rules:list[Rule]|None = None, level_up_recovery:int = LEVEL_UP_GAINS[StatName.STA]):
        self.character = character
        # What a level up adds to each stat : the Stamina or Reason recovered depends on the difficulty
        self.level_up_gains = {**LEVEL_UP_GAINS, StatName.STA: level_up_recovery, StatName.REA: level_up_recovery}
        self.reactions = Triggerable(rules)
        self.seed = seed
        self.event_rng = random.Random(f"{seed}-events")
        self.shop_rng = random.Random(f"{seed}-shop")
        self.combat_rng = random.Random(f"{seed}-combat")
        self.town_rng = random.Random(f"{seed}-town")
        self.perk_rng = random.Random(f"{seed}-perks")
        self.perks = list(perks or [])
        self.filler_perk = filler_perk
        self.all_perks = all_perks
        self.combat_actions = list(combat_actions or [])
        self.ritual_choices = tuple(ritual_choices)
        # Drawn with its own generator : it only depends on the seed, not on what happened before the first ritual
        self.ritual = tuple(random.Random(f"{seed}-ritual").choices(self.ritual_choices, k=RITUAL_LENGTH)
                            if self.ritual_choices else ())
        self.ritual_hint_chance = ritual_hint_chance
        # The first steps of the ritual already revealed to the player, which it can see
        self.known_ritual:tuple[str, ...] = ()
        # The perks to choose from while a level up is in progress, None otherwise
        self.offered_perks:list[Perk]|None = None
        # The active sub-locations of each location changed with City Planning, and whether they can still be changed
        self.city_planning:dict = {}
        self.city_planning_open = True
        # Offer of the shop visited, the hidden item included (see ShopLocation.visible_offer)
        self.shop_offer:list = []
        # The changes of the threat level of the locations (see change_threat), and whether an action was done in the current place
        self.threat_changes:dict = {}
        # Doom added now by investigating some locations, by name (ex : those a god forbids). The player knows it
        self.location_doom:dict[str, int] = {}
        self.acted_here = False
        # Everything that happens during the run, in order, for the player : where the character goes, the choices picked, the
        # scenes reached, the fights, the objects, the mysteries. What can't be seen in the game is never written
        self.log:list[str] = []
        self.god = god
        self.global_events = list(global_events or [])
        self.town_effects = list(town_effects or [])
        self.town_statuses:list[Status] = []
        self.home = home
        self.locations = list(locations or [])
        self.mystery_pool = list(mysteries or [])
        self.number_of_mysteries = number_of_mysteries
        self.mystery_rng = random.Random(f"{seed}-mysteries")
        # The mysteries of this run
        self.mysteries = self._draw_mysteries()
        self.final_mystery = final_mystery
        self.location = location if location is not None else home
        self.last_stand = last_stand
        self.battle:BattleState|None = None
        # The last scene reached : its choices are those to offer to the player
        self.scene = None
        self.flags:set[str] = set()
        # What the game data needs to remember during the run, by name (ex : the students met, how many wishes were made)
        self.notes:dict = {}
        self.mystery_flags:set[str] = set()
        # How close the recurring enemy of the run is : raised by some events and by resting. Its encounter is an ordinary global
        # event, with the condition that this is 4 or more
        self.truly_evil_count = 0
        self.timeline = timeline
        self.mystery:MysteryProgress|None = None
        self.completed_mysteries:list[MysteryProgress] = []
        # Number of enemies defeated or banished during the run, even in a fight the character then escapes from
        self.enemies_slain = 0
        self.is_over = False
        self.end_reason:str|None = None
        self.context = None
        # The items equipped whose worn_impacts are applied (see _update_worn)
        self._worn = []
        self._fallen = {stat for stat in ZERO_TRIGGERS if self._value(stat) <= 0}
        # The run starts : what the background and the god give once
        for status in (character.background, god):
            if status is not None:
                for impact in status.start_impacts:
                    impact.apply(self)

    def _value(self, stat:StatName) -> int:
        """Returns the own current value of a stat of the character (without the passive effects)."""
        return getattr(self.character.current_stats, stat.value)

    def emit(self, trigger:Trigger) -> None:
        """Announces a moment of the game : every active status of the character that has a rule for it reacts (see
        :meth:`environment.character.Character.react_to`), then the rules of the game, the god of the run, the town
        statuses, the rules of the current mystery, and the enemies of the battle.
        Nothing happens once the run is over.

        :param trigger: The moment of the game that is happening
        :type trigger: :class:`environment.types.Trigger`
        """
        if not self.is_over:
            self.character.react_to(trigger, self)
            self.reactions.react_to(trigger, self)
            if self.god is not None:
                self.god.react_to(trigger, self)
            for status in tuple(self.town_statuses):
                status.react_to(trigger, self)
            if self.mystery is not None:
                self.mystery.reactions.react_to(trigger, self)
            if self.battle is not None:
                for enemy in self.battle.living_enemies:
                    enemy.reactions.react_to(trigger, self)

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
        during the game goes through it. The log tells when the change isn't the one expected (ex : ``STA : -3 instead of -2``
        at a dangerous location).

        :param stat: The stat to change
        :type stat: :class:`environment.types.StatName`

        :param amount: The amount to add (negative for a loss)
        :type amount: int

        :param source: Where the change comes from (ex : ``"combat"``). Defaults to None.
        :type source: str, optional
        """
        expected, before = amount, self._value(stat)
        amount -= self._threat_loss(stat, amount, source)
        context = self.announce(Trigger.BEFORE_STAT_CHANGE, StatChangeContext(stat, amount, source))
        if not context.cancelled and context.amount:
            self.character.change_stat(stat, context.amount)
        changed = self._value(stat) - before
        self._log_difference(stat.value, changed, expected)
        if changed:
            self.announce(Trigger.AFTER_STAT_CHANGE, StatChangeContext(stat, changed, source))

    def _threat_loss(self, stat:StatName, amount:int, source:str|None) -> int:
        """Returns what a threatening location adds to a loss of Stamina or Reason, in an event or a fight."""
        if (amount < 0 and stat in ZERO_TRIGGERS and source in (None, "combat") and self.location is not None
                and self.location.investigable):
            return THREAT_EXTRA_LOSS[self.threat(self.location)]
        return 0

    def _rules(self, trigger:Trigger) -> list[Rule]:
        """Returns every rule that reacts to a trigger now, in the order of :meth:`emit`."""
        elements = [*self.character.active_statuses(), self.reactions, *([self.god] if self.god is not None else []), *self.town_statuses]
        if self.mystery is not None:
            elements.append(self.mystery.reactions)
        if self.battle is not None:
            elements += [enemy.reactions for enemy in self.battle.living_enemies]
        return [rule for element in elements for rule in element.rules_by_trigger.get(trigger, ())]

    def expected_stat_change(self, stat:StatName, amount:float, source:str|None = None) -> dict[str, float]:
        """Returns what :meth:`change_stat` is expected to really change, without changing anything : the amount, modified by the
        location and by the rules of the statuses, the god... Ex : ``{"STA": -3}`` for a loss of 2 in a fight with a burn, or
        ``{"DOOM": 2}`` if a status turns it into Doom.

        Only the effects that can be read count (see :class:`environment.modifiers.ContextChange` and
        :class:`environment.modifiers.Instead`), not the ordinary functions.

        :param stat: The stat to change
        :type stat: :class:`environment.types.StatName`

        :param amount: The amount to add
        :type amount: float

        :param source: Where the change comes from. Defaults to None.
        :type source: str, optional

        :rtype: dict[str, float]
        """
        context, changes = StatChangeContext(stat, amount - self._threat_loss(stat, amount, source), source), {}
        previous, self.context = self.context, context
        try:
            for rule in self._rules(Trigger.BEFORE_STAT_CHANGE):
                if isinstance(rule.effect, ContextChange) and rule.applies(self):
                    rule.effect(self)
                elif isinstance(rule.effect, Instead) and rule.applies(self):
                    context.cancelled = True
                    add_changes(changes, expected_changes(rule.effect.impacts, self))
        finally:
            self.context = previous
        if not context.cancelled:
            add_changes(changes, {stat.value: context.amount})
        return changes

    def expected_on_use(self, obj) -> dict[str, float]:
        """Returns what the statuses are expected to change when an item, a spell or an ally is used (``ON_USE``), without using it.
        Ex : ``{"DOOM": 3}`` for a spell, with a curse making each spell cost 3 Doom. Only the effects that can be read count (see
        :class:`environment.modifiers.Changes`).

        :param obj: What is used
        :type obj: :class:`environment.status.Usable`

        :rtype: dict[str, float]
        """
        changes, previous, self.context = {}, self.context, ObjectContext(obj)
        try:
            for rule in self._rules(Trigger.ON_USE):
                if isinstance(rule.effect, Changes) and rule.applies(self):
                    add_changes(changes, rule.effect.expected(self))
        finally:
            self.context = previous
        return changes

    def _log_difference(self, name:str, real:int, expected:int) -> None:
        """Writes a change in the log if it isn't the one expected (changed by a status or a threat, or stopped by a limit)."""
        if real != expected:
            self.log.append(f"{name} : {real:+d} instead of {expected:+d}")

    def change_exp(self, amount:int) -> None:
        """Changes the experience of the character, never below 0, after announcing it (``BEFORE_EXP_CHANGE``).

        :param amount: The amount to add (negative for a loss)
        :type amount: int
        """
        expected, before = amount, self.character.exp
        amount = self.announce(Trigger.BEFORE_EXP_CHANGE, ExpChangeContext(amount)).amount
        self.character.exp = max(0, self.character.exp + amount)
        self._log_difference("EXP", self.character.exp - before, expected)

    def change_faith(self, amount:int) -> None:
        """Changes the faith of the character. Nothing happens if it doesn't have this stat.

        :param amount: The amount to add (negative for a loss)
        :type amount: int
        """
        if self.character.faith is not None and amount:
            self.character.faith += amount
            self.log.append(f"FAITH : {amount:+d} ({self.character.faith})")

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
            self.announce(Trigger.ON_GAIN, ObjectContext(obj))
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
        modifier += sum(passive.amount for passive in self.character.active_passives(CheckModifier))
        passed = skill_check_passes(self.character.stat(stat), rng, modifier)
        passed = self.announce(Trigger.BEFORE_CHECK_RESOLVED, CheckContext(stat, passed)).passed
        self.log.append(f"{stat.value} check : {'success' if passed else 'failure'}")
        return passed

    def visit(self, location) -> None:
        """Moves the character to a location and pays what the visit costs (``visit_cost``, ex : +4% Doom for the shop),
        then checks the end of the run : a character whose Stamina or Reason is already at 0 or below dies here (ex :
        after a spell that lowered its maximum Stamina below 0).

        :param location: The location visited
        :type location: :class:`environment.location.Location`

        :raises ConditionsUnmet: If it is a sub-location that isn't active (see :meth:`toggle_sub_location`), or during a
            battle
        """
        self._go_to(location, f"Goes to {location.name}", location.visit_cost)

    def _go_to(self, location, reason:str, told:list) -> None:
        """Does what :meth:`visit` describes.

        :param reason: What the character does, for the log (ex : ``"Goes to Hospital"``)
        :param told: The changes to write next to it
        """
        if self.battle is not None:
            raise ConditionsUnmet("The character can't leave during a battle")
        if location.parent is not None and location not in self.active_sub_locations(location.parent):
            raise ConditionsUnmet(f"\"{location.name}\" isn't active : it has to be enabled in City Planning")
        self.log.append(with_changes(reason, told))
        self.location = location
        self.acted_here = False
        for impact in location.visit_cost:
            impact.apply(self)
        self.emit(Trigger.ON_VISIT)
        self.check_stats()
        if not self.is_over:
            location.on_visit(self)

    def price(self, obj, base:int, kind:str) -> int:
        """Returns a price once modified by the statuses, which are announced it (``BEFORE_PRICE``), ex : a town status
        raising the prices of the shops, a perk lowering them.

        :param obj: What is paid for (an item, an injury)
        :type obj: :class:`environment.status.Status`

        :param base: The price before any change
        :type base: int

        :param kind: ``"buy"`` in a shop, ``"heal"`` at a doctor
        :type kind: str

        :return: The price to pay, never below 0
        :rtype: int
        """
        return max(0, self.announce(Trigger.BEFORE_PRICE, PriceContext(obj, base, base, kind)).amount)

    def announce_buy(self, item) -> None:
        """Announces that an item was just bought in a shop (``ON_BUY``).

        :param item: The item
        :type item: :class:`environment.items.Item`
        """
        self.announce(Trigger.ON_BUY, ObjectContext(item))

    def pay(self, price:int, reason:str) -> None:
        """Pays a price in funds and writes it in the log.

        :param price: The price
        :type price: int

        :param reason: What is paid for, for the log (ex : ``"Buys Knife"``)
        :type reason: str

        :raises ConditionsUnmet: If the character hasn't enough funds (nothing is paid)
        """
        if self.character.funds < price:
            raise ConditionsUnmet(f"Not enough funds : {price} needed, the character has {self.character.funds}")
        self.character.funds -= price
        self.log.append(f"{reason} (-{price} FND)")

    def investigate(self, location):
        """Investigates a location, the main action of the game :

        1. pays the visit (see :meth:`visit`) and announces it (``ON_INVESTIGATION``) ;
        2. gives :data:`INVESTIGATION_EXP` experience ;
        3. finds the event : the one of the mystery if it is the location the mystery asks for, otherwise one drawn at the
           location (see :meth:`environment.location.Location.draw_event`) ;
        4. applies its first scene. Its choices are then played with :meth:`pick`.

        :param location: The location investigated
        :type location: :class:`environment.location.Location`

        :return: The event shown. None if the run ended before it, or if no event can happen there
        :rtype: :class:`environment.event.Event` | None

        :raises ValueError: If the location can't be investigated, or not during this mystery (nothing is paid)
        :raises ConditionsUnmet: If it is a sub-location that isn't active (nothing is paid)
        """
        if not location.investigable:
            raise ValueError(f"\"{location.name}\" can't be investigated")
        if self.mystery is not None and not self.mystery.allowed(location):
            raise ValueError(f"\"{location.name}\" can't be investigated now during \"{self.mystery.mystery.name}\"")
        self._go_to(location, f"Investigates {location.name}", [*location.visit_cost, exp_change(INVESTIGATION_EXP)])
        extra_doom = THREAT_INVESTIGATION_DOOM[self.threat(location)]
        if extra_doom:
            self.log.append(f"{location.name} is {self.threat(location).name.lower()} (+{extra_doom} DOOM)")
            self.change_stat(StatName.DOOM, extra_doom, "threat")
        if self.location_doom.get(location.name):
            self.log.append(f"{location.name} is forbidden (+{self.location_doom[location.name]} DOOM)")
            self.change_stat(StatName.DOOM, self.location_doom[location.name])
        self.emit(Trigger.ON_INVESTIGATION)
        self.check_stats()
        if self.is_over:
            return None
        self.change_exp(INVESTIGATION_EXP)
        event = self.mystery.investigate(location, self) if self.mystery is not None else None
        self.check_side_quests()
        if event is None:
            event = location.draw_event(self)
        if event is not None:
            event.start.apply(self)
            self.check_stats()
        return event

    def investigation_doom(self, location) -> int:
        """Returns the Doom an investigation of a location adds now, besides its ``visit_cost`` : because of its threat level
        (:data:`THREAT_INVESTIGATION_DOOM`), and because it is forbidden (``location_doom``).

        :param location: The location
        :type location: :class:`environment.location.Location`

        :rtype: int
        """
        threat = self.expected_stat_change(StatName.DOOM, THREAT_INVESTIGATION_DOOM[self.threat(location)], "threat")
        return threat.get(StatName.DOOM.value, 0) + self.location_doom.get(location.name, 0)

    def threat(self, location) -> ThreatLevel:
        """Returns the threat level of a location now : the one it starts with, changed during the run (see
        :meth:`change_threat`). It is ``SAFE`` for a character that ignores the threats (tag
        :data:`environment.types.IGNORE_THREAT`). What it does :

        - its skill checks are harder (:data:`THREAT_CHECK_MODIFIER`) ;
        - its losses of Stamina and Reason, in events and fights, are bigger (:data:`THREAT_EXTRA_LOSS`) ;
        - its investigations cost more Doom (:data:`THREAT_INVESTIGATION_DOOM`).

        :param location: The location
        :type location: :class:`environment.location.Location`

        :rtype: :class:`environment.types.ThreatLevel`
        """
        if self.has_tag(IGNORE_THREAT):
            return ThreatLevel.SAFE
        level = location.threat + self.threat_changes.get(location, 0)
        return ThreatLevel(min(max(level, ThreatLevel.SAFE), ThreatLevel.DOOMED))

    def change_threat(self, location, amount:int) -> None:
        """Changes the threat level of a location for the rest of the run (ex : -1 when the police patrols there, +1 after an
        event). It stays between ``SAFE`` and ``DOOMED``.

        :param location: The location
        :type location: :class:`environment.location.Location`

        :param amount: Number of levels added (negative to make it safer)
        :type amount: int
        """
        level = min(max(location.threat + self.threat_changes.get(location, 0) + amount, ThreatLevel.SAFE), ThreatLevel.DOOMED)
        self.threat_changes[location] = level - location.threat

    def is_inside_a_place(self) -> bool:
        """Checks if the character is inside a place that isn't investigated (ex : a shop, a doctor, the home of the city where it
        rests) : it has to leave it before going anywhere else. The ``home`` between two mysteries isn't one.

        :rtype: bool
        """
        return self.location is not None and self.location is not self.home and not self.location.investigable

    def leave(self) -> None:
        """Leaves the place the character is in : it goes back to the location around it, or to the city, without paying a
        visit. The stats are checked, like each time the player leaves a screen.

        :raises ConditionsUnmet: If the character isn't inside a place (see :meth:`is_inside_a_place`)
        """
        if not self.is_inside_a_place():
            raise ConditionsUnmet("The character isn't inside a place")
        self.log.append(f"Leaves {self.location.name}")
        self.location = self.location.parent
        self.check_stats()

    def reachable_locations(self) -> list:
        """Returns the places the character can go to during the mystery in progress : those it can investigate (see
        :meth:`environment.mystery.MysteryProgress.allowed`) and the others (ex : a shop). The places of the current step are added,
        even if they aren't in the city. When the mystery keeps the character in some locations, only these ones are returned. The character can't go where it already is, unless it is to
        investigate it again.

        :rtype: list[:class:`environment.location.Location`]
        """
        step = self.mystery.current_step if self.mystery is not None else None
        if step is not None and step.area is not None:
            places = list(step.candidates)
        else:
            only = self.mystery.mystery.allowed_locations if self.mystery is not None else None
            around = list(only) if only is not None else self.locations
            # The sub-locations of an enclosed location (ex : the rooms of a mansion) can't be reached from outside
            places = [place for location in around if self._is_open(location)
                      for place in [location] + ([] if location.enclosed else self.active_sub_locations(location))]
            # The places of the step that aren't in the city (ex : a cellar where the mystery ends)
            if step is not None:
                places += [place for place in step.candidates if not any(place is other for other in places)]
        return [place for place in places
                if (self.mystery is not None and self.mystery.allowed(place) if place.investigable
                    else place is not self.location)]

    def _is_open(self, location) -> bool:
        """Checks if a location isn't a place closed by City Planning (ex : a shop that a mystery lets the character go to).

        :rtype: bool
        """
        return location.parent is None or any(location is place for place in self.active_sub_locations(location.parent))

    def _draw_mysteries(self) -> list:
        """Draws the mysteries of the run among the pool, all of them if no number is given."""
        if self.number_of_mysteries is None or self.number_of_mysteries >= len(self.mystery_pool):
            return list(self.mystery_pool)
        return self.mystery_rng.sample(self.mystery_pool, self.number_of_mysteries)

    def can_reroll_mysteries(self) -> bool:
        """Checks if the mysteries of the run can be drawn again : only before the first one starts, and if there are more of
        them in the pool than in the run.

        :rtype: bool
        """
        return (self.mystery is None and not self.completed_mysteries and self.number_of_mysteries is not None
                and self.number_of_mysteries < len(self.mystery_pool))

    def reroll_mysteries(self) -> None:
        """Draws the mysteries of the run again. It costs nothing.

        :raises ConditionsUnmet: If it isn't possible anymore (see :meth:`can_reroll_mysteries`)
        """
        if not self.can_reroll_mysteries():
            raise ConditionsUnmet("The mysteries can only be drawn again before the first one")
        self.mysteries = self._draw_mysteries()
        self.log.append("New mysteries : " + ", ".join(mystery.name for mystery in self.mysteries))

    def remaining_mysteries(self) -> list:
        """Returns the mysteries the player can start : those that aren't solved, then the final one once they all are.

        :rtype: list[:class:`environment.mystery.Mystery`]
        """
        solved = [progress.mystery for progress in self.completed_mysteries]
        left = [mystery for mystery in self.mysteries if not any(mystery is other for other in solved)]
        if left or self.final_mystery is None or any(self.final_mystery is other for other in solved):
            return left
        return [self.final_mystery]

    def planned_locations(self) -> list:
        """Returns the locations City Planning applies to (see ``default_sub_locations`` in
        :class:`environment.location.Location`).

        :rtype: list[:class:`environment.location.Location`]
        """
        return [location for location in self.locations if location.default_sub_locations is not None]

    def active_sub_locations(self, location) -> list:
        """Returns the sub-locations of a location that can be visited now : all of them, or those chosen in City Planning if
        the location is limited (see ``default_sub_locations`` in :class:`environment.location.Location`).

        :param location: The location
        :type location: :class:`environment.location.Location`

        :rtype: list[:class:`environment.location.Location`]
        """
        if location.default_sub_locations is None:
            return list(location.sub_locations)
        return list(self.city_planning.get(location, location.default_sub_locations))

    def toggle_sub_location(self, sub_location) -> None:
        """City Planning : disables a sub-location if it is active, enables it otherwise. In the game, it is done once, at the
        start of the run (the first time the character goes home), until :meth:`close_city_planning`.

        :param sub_location: The sub-location to enable or disable
        :type sub_location: :class:`environment.location.Location`

        :raises ValueError: If City Planning doesn't apply to it
        :raises ConditionsUnmet: If City Planning is closed, or if it has to be enabled but
            :data:`environment.location.MAX_ACTIVE_SUB_LOCATIONS` are already active : another one has to be disabled first
        """
        # TODO : A sub-location that enables itself again after being disabled.
        if not self.city_planning_open:
            raise ConditionsUnmet("City Planning can't be changed anymore during this run")
        location = sub_location.parent
        if location is None or location.default_sub_locations is None:
            raise ValueError(f"City Planning doesn't apply to \"{sub_location.name}\"")
        active = self.active_sub_locations(location)
        if sub_location in active:
            active.remove(sub_location)
            self.log.append(f"Disables {sub_location.name}")
        elif len(active) >= MAX_ACTIVE_SUB_LOCATIONS:
            raise ConditionsUnmet(f"\"{location.name}\" already has {len(active)} active sub-locations : disable one first")
        else:
            active.append(sub_location)
            self.log.append(f"Enables {sub_location.name}")
        self.city_planning[location] = active

    def close_city_planning(self) -> None:
        """Confirms City Planning : the active sub-locations can't be changed anymore during the run."""
        self.city_planning_open = False
        self.log.append("City planning confirmed")

    def can_equip(self, item) -> bool:
        """Checks if the character can equip an item now. During a fight, it has to be a weapon that is fast to equip (see
        ``fast_equip`` in :class:`environment.items.Weapon`), or the character needs a status tagged
        :data:`environment.types.FAST_HANDS`.

        :param item: An item of the inventory
        :type item: :class:`environment.items.Item`

        :rtype: bool
        """
        return item.is_equippable and (self.battle is None or getattr(item, "fast_equip", False) or self.has_tag(FAST_HANDS))

    def equip(self, item) -> None:
        """Equips an item of the inventory (see :meth:`environment.character.Character.equip`) and writes it in the log.

        :param item: The item
        :type item: :class:`environment.items.Item`
        """
        self.character.equip(item)
        self.log.append(f"Equips {item.name}")
        self._update_worn()

    def _update_worn(self) -> None:
        """Applies what the items do when they are put on or taken off (``worn_impacts`` and ``unequip_effect`` of
        :class:`environment.items.Item`), for those equipped or gone since the last time, whatever the reason.
        """
        before, self._worn = self._worn, self.character.equipped_items()
        for item in before:
            if not any(item is worn for worn in self._worn):
                for impact in item.worn_impacts:
                    impact.opposite().apply(self)
                if item.unequip_effect is not None:
                    item.unequip_effect(self)
        for item in self._worn:
            if not any(item is worn for worn in before):
                for impact in item.worn_impacts:
                    impact.apply(self)

    def store(self, item) -> None:
        """Moves an item from the inventory to the storage, then checks the stats : in the game, it is done when the player
        leaves the storage.

        :param item: The item
        :type item: :class:`environment.items.Item`
        """
        self.character.send_storage(item)
        self.log.append(f"Stores {item.name}")
        self.check_stats()

    def take(self, item) -> None:
        """Moves an item from the storage to the inventory, then checks the stats, like :meth:`store`.

        :param item: The item
        :type item: :class:`environment.items.Item`
        """
        self.character.transfer_to_inventory(item)
        self.log.append(f"Takes {item.name}")
        self.check_stats()

    def _check_owned(self, obj, kinds:tuple = (Usable,)) -> None:
        """Checks that an object can be used or discarded by the character.

        :param obj: The object
        :param kinds: The classes accepted. Defaults to the usable ones (item, spell, ally)
        :type kinds: tuple[type, ...], optional

        :raises TypeError: If it isn't one of these classes
        :raises ValueError: If the character doesn't have it
        """
        if not isinstance(obj, kinds):
            raise TypeError(f"A {type(obj).__name__} can't be used, discarded, sold or thrown by the player")
        if not self.character.has(obj):
            raise ValueError(f"The character doesn't have \"{obj.name}\"")

    def can_use(self, obj) -> bool:
        """Checks if the character can use an item, a spell or an ally now : an item has to be carried (not in the storage)
        and usable (in combat, or out of it), and the use condition has to be met.

        :param obj: The item, spell or ally, owned by the character
        :type obj: :class:`environment.status.Usable`

        :rtype: bool
        """
        if isinstance(obj, Item):
            if not (obj.usable if self.battle is None else obj.usable_combat):
                return False
            if any(obj is stored for stored in self.character.storage):
                return False
        if isinstance(obj, Spell) and self.has_tag(NO_SPELLS):
            return False
        return obj.use_effect is not None and (obj.use_condition is None or bool(obj.use_condition(self)))

    def use(self, obj) -> None:
        """Uses an item, a spell or an ally : pays the Reason cost of a spell, applies the use effect, then removes the
        object (after announcing it, ``ON_USE``) if it is consumed (see ``consume_chance`` in :class:`environment.status.Usable`). Its
        ``consume_effect`` is then applied (ex : gaining an empty bottle). It doesn't count as discarded.

        It doesn't check the death : in the game, a spell can bring the maximum Stamina below 0, and the character only
        dies once the player leaves the screen (see :meth:`check_stats`).

        :param obj: The item, spell or ally used
        :type obj: :class:`environment.status.Usable`

        :raises TypeError: If it isn't an item, a spell or an ally
        :raises ValueError: If the character doesn't have it
        :raises ConditionsUnmet: If it can't be used now (see :meth:`can_use`)
        """
        self._check_owned(obj)
        if not self.can_use(obj):
            raise ConditionsUnmet(f"\"{obj.name}\" can't be used now")
        cost = f" (-{obj.reason_cost} REA)" if isinstance(obj, Spell) and obj.reason_cost else ""
        self.log.append(f"{'Casts' if isinstance(obj, Spell) else 'Uses'} {obj.name}{cost}")
        if isinstance(obj, Spell) and obj.reason_cost:
            self.change_stat(StatName.REA, -obj.reason_cost, "spell")
        obj.use_effect(self)
        self.announce(Trigger.ON_USE, ObjectContext(obj))
        # It may already have been removed by the effect
        if obj.consume_chance and self.event_rng.random() < obj.consume_chance and self.character.has(obj):
            self.character.remove(obj)
            if obj.consume_chance < 1:
                self.log.append(f"{obj.name} is used up")
            if obj.consume_effect is not None:
                obj.consume_effect(self)

    def can_throw(self, item) -> bool:
        """Checks if the character can throw an item now : during a battle, an item carried that has a ``throw_damage``.

        :param item: The item, owned by the character
        :type item: :class:`environment.items.Item`

        :rtype: bool
        """
        return (self.battle is not None and item.is_throwable
                and not any(item is stored for stored in self.character.storage))

    def thrown_damage(self, item) -> int:
        """Returns the damage of an item if it is thrown now : its ``throw_damage``, plus the bonuses of the character (see
        :class:`environment.passives.ThrowDamageBonus`).

        :param item: The item
        :type item: :class:`environment.items.Item`

        :rtype: int
        """
        return item.throw_damage + sum(bonus.amount for bonus in self.character.active_passives(ThrowDamageBonus))

    def throw(self, item) -> None:
        """Throws an item at the target of the battle : it always hits, and deals its ``throw_damage`` (which can be 0), plus the
        bonuses of the character (see :class:`environment.passives.ThrowDamageBonus`), unless the target is immune to it. It
        isn't an action of the queue : it takes no time. The character gets it back at the end of the battle if it wins, and
        loses it if it escapes.

        :param item: The item thrown
        :type item: :class:`environment.items.Item`

        :raises TypeError: If it isn't an item
        :raises ValueError: If the character doesn't have it
        :raises ConditionsUnmet: If it can't be thrown now (see :meth:`can_throw`)
        """
        self._check_owned(item, (Item,))
        if not self.can_throw(item):
            raise ConditionsUnmet(f"\"{item.name}\" can't be thrown now")
        target = self.battle.target
        damage = self.thrown_damage(item)
        self.character.remove(item)
        self.battle.thrown_items.append(item)
        self._update_worn()
        if target.is_immune_to(self, item):
            self.log.append(f"{item.name} has no effect on {target.name}")
            return
        self.log.append(f"{item.name} thrown at {target.name} (-{damage})")
        self.battle.damage(self, target, damage)

    def kill_ally(self, ally) -> None:
        """Makes an ally die : their ``kill_effect`` is applied, and not their ``discard_effect``, since they didn't leave.

        :param ally: The ally, owned by the character
        :type ally: :class:`environment.conditions.Ally`
        """
        self.character.remove(ally)
        self.log.append(f"{ally.name} dies")
        if ally.kill_effect is not None:
            ally.kill_effect(self)
        self._update_worn()

    def send_ally(self, ally) -> None:
        """Sends an ally against the target of the battle : they always hit, deal a random damage (see
        :data:`SENT_ALLY_DAMAGE`), and die. It isn't an action of the queue : it takes no time.

        :param ally: The ally, owned by the character
        :type ally: :class:`environment.conditions.Ally`

        :raises ConditionsUnmet: If there is no battle
        """
        if self.battle is None:
            raise ConditionsUnmet(f"\"{ally.name}\" can only be sent during a battle")
        target, damage = self.battle.target, self.combat_rng.randint(*SENT_ALLY_DAMAGE)
        self.log.append(f"{ally.name} sent against {target.name} (-{damage})")
        self.kill_ally(ally)
        self.battle.damage(self, target, damage)

    def can_discard(self, obj) -> bool:
        """Checks if an item, a spell or an ally can be discarded now.

        :param obj: The item, spell or ally, owned by the character
        :type obj: :class:`environment.status.Usable`

        :rtype: bool
        """
        return obj.discardable and (obj.discard_condition is None or bool(obj.discard_condition(self)))

    def discard(self, obj) -> None:
        """Discards an item, a spell, an ally (which leaves) or an effect (ex : a treatment), then applies its
        discard effect and announces it (``ON_DISCARD``). The items discarded are
        counted in the mystery in progress (``items_discarded``).

        :param obj: The item, spell or ally discarded
        :type obj: :class:`environment.status.Usable`

        :raises TypeError: If it is something else (an injury or a curse has to be healed)
        :raises ValueError: If the character doesn't have it
        :raises ConditionsUnmet: If it can't be discarded now (see :meth:`can_discard`)
        """
        # A plain Status is an effect : the injuries, curses and perks can't be discarded by the player
        self._check_owned(obj, (Usable, Status) if type(obj) is Status else (Usable,))
        if not self.can_discard(obj):
            raise ConditionsUnmet(f"\"{obj.name}\" can't be discarded now")
        self.character.remove(obj)
        self.log.append(f"Discards {obj.name}")
        if isinstance(obj, Item) and self.mystery is not None:
            self.mystery.items_discarded += 1
        if obj.discard_effect is not None:
            obj.discard_effect(self)
        self._update_worn()
        self.announce(Trigger.ON_DISCARD, ObjectContext(obj))
        self.check_side_quests()

    def can_sell(self, item) -> bool:
        """Checks if the character can sell an item now : anywhere, except during a battle. The item needs a selling price,
        and an item tagged :data:`environment.types.ILLICIT` a status tagged :data:`environment.types.BLACK_MARKET` (ex : a
        perk).

        :param item: The item, owned by the character
        :type item: :class:`environment.items.Item`

        :rtype: bool
        """
        allowed = ILLICIT not in item.tags or self.has_tag(BLACK_MARKET)
        return self.battle is None and item.sell_price is not None and allowed

    def sell(self, item) -> None:
        """Sells an item of the character for its ``sell_price``. It doesn't count as discarded.

        :param item: The item sold
        :type item: :class:`environment.items.Item`

        :raises TypeError: If it isn't an item
        :raises ValueError: If the character doesn't have it
        :raises ConditionsUnmet: If it can't be sold now (see :meth:`can_sell`)
        """
        self._check_owned(item, (Item,))
        if not self.can_sell(item):
            raise ConditionsUnmet(f"\"{item.name}\" can't be sold now")
        self.character.remove(item)
        self.character.funds += item.sell_price
        self.log.append(f"Sells {item.name} (+{item.sell_price} FND)")
        self._update_worn()

    def draw_perks(self) -> list[Perk]:
        """Draws the perks offered at a level up, without the same one twice, among those the character can have (see
        :meth:`environment.conditions.Perk.can_be_offered`) : the generic ones and its own, or all of them with the option
        ``all_perks``. The places left are filled with ``filler_perk``.

        :rtype: list[:class:`environment.conditions.Perk`]
        """
        possible = [perk for perk in self.perks if perk.can_be_offered(self.character, self.all_perks)]
        drawn = self.perk_rng.sample(possible, min(OFFERED_PERKS, len(possible)))
        if self.filler_perk is not None:
            drawn += [self.filler_perk] * (OFFERED_PERKS - len(drawn))
        return drawn

    def start_level_up(self) -> list[Perk]:
        """Starts a level up : draws the perks offered, stored in ``offered_perks``. It has to be finished with
        :meth:`level_up`.

        :return: The perks offered
        :rtype: list[:class:`environment.conditions.Perk`]

        :raises ConditionsUnmet: If the character hasn't enough experience, or if a level up is already in progress
        """
        if self.offered_perks is not None:
            raise ConditionsUnmet("A level up is already in progress")
        if not self.character.can_level_up():
            raise ConditionsUnmet("The character hasn't enough experience to level up")
        self.offered_perks = self.draw_perks()
        return self.offered_perks

    def reroll_perks(self) -> list[Perk]:
        """Draws the perks offered again, for :data:`PERK_REROLL_DOOM` Doom. If this Doom makes the character lose the experience
        needed (ex : a rule that empties it), the level up is cancelled.

        :return: The new perks offered, empty if the level up is cancelled
        :rtype: list[:class:`environment.conditions.Perk`]

        :raises ConditionsUnmet: If no level up is in progress
        """
        if self.offered_perks is None:
            raise ConditionsUnmet("No level up is in progress")
        self.log.append(f"Other perks (+{PERK_REROLL_DOOM} DOOM)")
        self.change_stat(StatName.DOOM, PERK_REROLL_DOOM)
        self.check_stats()
        if not self.character.can_level_up():
            self.offered_perks = None
            return []
        self.offered_perks = self.draw_perks()
        return self.offered_perks

    def level_up(self, perk:Perk|None, stat:StatName) -> None:
        """Finishes the level up : spends the experience, gives a copy of the perk chosen, and raises the stat chosen (see
        :data:`LEVEL_UP_GAINS`).

        :param perk: The perk chosen among ``offered_perks``. None only if none is offered
        :type perk: :class:`environment.conditions.Perk` | None

        :param stat: The stat raised, or Stamina or Reason to recover some
        :type stat: :class:`environment.types.StatName`

        :raises ConditionsUnmet: If no level up is in progress
        :raises ValueError: If the perk isn't offered, or if the stat can't be raised (Doom)
        """
        if self.offered_perks is None:
            raise ConditionsUnmet("No level up is in progress")
        if not any(perk is offered for offered in self.offered_perks or [None]):
            raise ValueError("The perk chosen isn't one of those offered")
        if stat not in LEVEL_UP_GAINS:
            raise ValueError(f"A level up can't raise {stat.value}")
        self.offered_perks = None
        self.character.level_up()
        self.log.append(f"Level {self.character.level} : {perk.name if perk is not None else 'no perk'}, "
                        f"+{self.level_up_gains[stat]} {stat.value}")
        if perk is not None:
            self.gain(copy.deepcopy(perk))
        self.change_stat(stat, self.level_up_gains[stat], "level up")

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
        self.log.append(with_changes(f"> {choice.text}", choice.cost))
        for impact in choice.cost:
            impact.apply(self)
        modifier = THREAT_CHECK_MODIFIER[self.threat(self.location)] if self.location is not None else 0
        scene = choice.resolve(self, self.event_rng, modifier)
        scene.apply(self)
        self.check_stats()
        return scene

    def act(self, choice):
        """Plays an action of the current location (see :meth:`pick`). If the location is for a single action (see
        ``single_action`` in :class:`environment.location.Location`), the character then leaves it.

        :param choice: One of the actions of the location
        :type choice: :class:`environment.event.Choice`

        :return: The scene reached
        :rtype: :class:`environment.event.Scene`
        """
        place = self.location
        self.acted_here = True
        scene = self.pick(choice)
        self.check_side_quests()
        if place.single_action and self.location is place:
            self.location = place.parent
        return scene

    def start_battle(self, enemies:list, victory = None, instant_death:bool = False, escape = None) -> None:
        """Starts a battle : checks first that the character is alive (Last Stand doesn't carry over from one battle to
        another), then announces it (``ON_BATTLE_START``) and prepares the first attack.

        :param enemies: Enemies met, as models
        :type enemies: list[:class:`environment.enemies.Enemy`]

        :param victory: Scene that follows the battle in the event. None if the event ends with it. Defaults to None.
        :type victory: :class:`environment.event.Scene`, optional

        :param instant_death: True if reaching 0 Stamina or Reason always kills in this battle. Defaults to False.
        :type instant_death: bool, optional

        :param escape: Scene that follows if the character runs away. None if the event then ends. Defaults to None.
        :type escape: :class:`environment.event.Scene`, optional

        :raises ConditionsUnmet: If a battle is already in progress
        """
        if self.battle is not None:
            raise ConditionsUnmet("A battle is already in progress")
        self.check_stats()
        if self.is_over:
            return
        self.battle = BattleState(enemies, victory, instant_death, escape)
        self.log.append("Turn 1")
        self.emit(Trigger.ON_BATTLE_START)
        self.battle.prepare_attack(self)

    def end_battle(self) -> None:
        """Ends the battle won : the items thrown are recovered, each enemy gives its experience and what it drops (see
        :meth:`environment.enemies.Enemy.roll_drops`), the victory is announced (``ON_BATTLE_END``), then the scene that follows
        is shown, if any.

        The death isn't checked here : in Last Stand, a character that wins below 0 can still recover before the next check
        (see :meth:`check_stats`).
        """
        self.log.append(f"Fight won (+{sum(enemy.xp for enemy in self.battle.enemies)} EXP)")
        for item in self.battle.thrown_items:
            self.character.add(item)
        for enemy in self.battle.enemies:
            self.change_exp(enemy.xp)
            for impact in draw_impacts(enemy.roll_drops(self, self.combat_rng), self):
                self.log.append(f"{enemy.name} drops : {impact.describe()}")
                impact.apply(self)
        self.emit(Trigger.ON_BATTLE_END)
        battle, self.battle = self.battle, None
        if battle.victory is not None:
            battle.victory.apply(self)

    def escape_battle(self) -> None:
        """Leaves the battle without winning it : nothing is gained, and the scene of the escape follows, if any. What it
        costs (ex : some Doom) belongs to the action used to escape.

        :raises ConditionsUnmet: If there is no battle
        """
        if self.battle is None:
            raise ConditionsUnmet("There is no battle to escape from")
        self.log.append("The character escapes")
        battle, self.battle = self.battle, None
        if battle.escape is not None:
            battle.escape.apply(self)

    def reveal_ritual(self, steps:int) -> None:
        """Reveals the first steps of the secret ritual to the player, for the rest of the run (``known_ritual``). It is called
        by a ritual that fails, with a chance (``ritual_hint_chance``), or by an event (ex : someone telling the first two).

        :param steps: Number of steps known from the start of the ritual. Nothing changes if the player already knows as many
        :type steps: int
        """
        if len(self.known_ritual) < min(steps, len(self.ritual)):
            self.known_ritual = self.ritual[:steps]
            self.log.append(f"The ritual starts with : {', '.join(self.known_ritual)}")

    def is_lethal(self, value:int) -> bool:
        """Checks if a value of Stamina or Reason kills the character : 0 or below, or below :data:`LAST_STAND_LIMIT`
        during a battle with the option ``last_stand`` (unless it is a battle with ``instant_death``).

        :param value: The value of Stamina or Reason
        :type value: int

        :rtype: bool
        """
        if self.last_stand and self.battle is not None and not self.battle.instant_death:
            return value < LAST_STAND_LIMIT
        return value <= 0

    def check_stats(self) -> None:
        """Checks Stamina, Reason and Doom. In the game, it happens each time the player leaves a screen, not at each change :
        a character at -1 Stamina dies when investigating, but also when closing the storage, and can still recover before
        that. :meth:`visit`, :meth:`investigate` and :meth:`pick` call it ; the game loop has to call it when the player
        closes another screen (ex : the storage).

        In two independent steps :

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
        self._update_worn()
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

        :param reason: Why the run is over (ex : ``"death"``, ``"doom"``, ``"victory"``)
        :type reason: str
        """
        self.is_over = True
        self.end_reason = reason
        self.log.append(f"End of the run : {reason}")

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
        self.log.append(f"Mystery started : {mystery.name}")
        # The character leaves its home : it is in the city, but at no location yet
        if self.location is self.home:
            self.location = None
        return self.mystery

    def check_side_quests(self) -> None:
        """Announces the side quests of the mystery that were just completed, once each, and gives what they give at once (see
        ``found`` in :class:`environment.mystery.SideQuest`)."""
        progress = self.mystery
        if progress is None:
            return
        for quest in progress.mystery.side_quests:
            if quest.name not in progress.quests_told and quest.condition(self):
                progress.quests_told.add(quest.name)
                found = draw_impacts(quest.found, self)
                if quest.text or found:
                    self.log.append(with_changes(quest.text or quest.name, found))
                for impact in found:
                    impact.apply(self)

    def finish_mystery(self, ending:str) -> None:
        """Records the ending reached for the current mystery, which is then completed : it gives
        :data:`MYSTERY_EXP` experience, each side quest completed gives its rewards, the statuses that only last until the end
        of the mystery disappear, and the town gets a new status, drawn among the ``town_effects`` that aren't active yet.
        The character goes back home, and the run is won if it was the last mystery.

        :param ending: The ending reached (ex : ``"A"``)
        :type ending: str

        :raises ValueError: If no mystery is in progress
        """
        if self.mystery is None:
            raise ValueError("No mystery is in progress")
        self.mystery.ending = ending
        self.log.append(f"Mystery solved : {self.mystery.mystery.name}, ending {ending} (+{MYSTERY_EXP} EXP)")
        # All checked before the first reward, so that a reward can't complete another side quest
        completed = [quest for quest in self.mystery.mystery.side_quests if quest.condition(self)]
        for quest in completed:
            rewards = draw_impacts(quest.rewards, self)
            self.log.append(with_changes(f"Side quest completed : {quest.name}", rewards))
            for impact in rewards:
                impact.apply(self)
        self.change_exp(MYSTERY_EXP)
        self.emit(Trigger.ON_MYSTERY_END)
        for status in self.character.owned():
            if status.until_mystery_end:
                self.character.remove(status)
        self.completed_mysteries.append(self.mystery)
        self.mystery = None
        possible = [status for status in self.town_effects if not self.has_town_status(status.name)]
        if possible:
            self.add_town_status(self.town_rng.choice(possible))
        if self.home is not None:
            self.location = self.home
        if self.mysteries and not self.remaining_mysteries():
            self.end("victory")

    def has_tag(self, tag:str) -> bool:
        """Checks if something active in the run has a tag : a status of the character (see
        :meth:`environment.character.Character.has_tag`), a town status, or the god.

        :param tag: The tag looked for
        :type tag: str

        :rtype: bool
        """
        return (self.character.has_tag(tag) or any(tag in status.tags for status in self.town_statuses)
                or (self.god is not None and tag in self.god.tags))

    def has_town_status(self, name:str) -> bool:
        """Checks if a town status is active.

        :param name: Name of the status (ex : ``"Storm"``)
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
            self.log.append(f"New in the town : {status.name}")
