"""
Events of the game : the scenes the player goes through when investigating a location.

How it works in the game :

- When the player investigates a location (see :class:`environment.location.Location`), an event is drawn from the
  location's pool. This pool mixes generic events, that can happen in any run, and events attached to the current
  mystery (some events are also attached to a specific character or god).
- An event shows an initial text, then offers the player several choices (often more than two).
- Some choices require a skill check on one of the character's stats : the outcome then depends on the character's
  stats (success or failure). Other choices have a single, fixed outcome.
- A skill check is a 1d12 roll made against the checked stat of the character : the check succeeds if the roll is
  lower than or equal to the stat (the player wins ties). Dangerous locations add +1 or +2 to the roll, which makes
  their checks harder (see :meth:`environment.gamestate.GameState.threat`).
- An outcome shows a text and applies changes to the character (stats such as Reason or Stamina, items,
  statuses...). It can end the event, or continue it with new choices. An outcome can also lead to a combat.

How it is represented here : an event is a tree.

- :class:`Scene` : a node of the tree. A text, the changes it applies, and the choices that follow. A scene with no
  choice is a leaf : the event ends there. Every scene, with everything below it, is a complete tree itself
  (a single leaf included).
- :class:`Choice` : a branch of the tree, a simple choice that always leads to the same scene. The same class
  is used for the fixed actions of a location.
- :class:`ConditionalChoice` : a branch with a success and a failure scene, decided by a condition (ex : enough
  experience, a minimum of 8 in a stat). :class:`CheckedChoice` decides it by a skill check instead.
- :class:`Event` : the event itself. Its name, what it is attached to (mystery, character, god), and its starting
  scene, the root of the tree.

The tree alternates between scenes and choices : ``Scene -> Choice -> Scene -> Choice -> ...``

Ex : ::

    leave  = Scene("You walk away.")
    hurt   = Scene("You hurt your shoulder.", [stat_change(-1, StatName.STA)])
    stairs = Scene("The door gives way. A staircase goes down.", choices=[
                 Choice("Go down", Scene("You go down the stairs.", [stat_change(-1, StatName.REA)])),
                 Choice("Leave", leave),
             ])
    door   = Scene("You find a locked door.", choices=[
                 CheckedChoice("Force it", StatName.STR, success=stairs, failure=hurt),
                 Choice("Leave", leave),
             ])
    event  = Event(1, "The locked door", start=door)
"""
import random

from environment.modifiers import Impact, draw_impacts, stat_change, with_changes
from environment.status import ConditionsUnmet
from environment.types import Condition, StatName

CHECK_DIE = 12 # Dice Check 


def skill_check_passes(stat:int, rng:random.Random, modifier:int = 0) -> bool:
    """Rolls a skill check : the total of the roll is 1d12 plus ``modifier``, and it is compared to the value of the
    checked stat.

    If the total is above the stat, the check fails. If it is equal or below, the check succeeds (the player wins ties).
    Ex : with STR 7 at a location adding +1, a 6 on the die gives a total of 7 (success, tie), a 7 on the die gives
    a total of 8 (failure).

    :param stat: Value of the checked stat of the character
    :type stat: int

    :param rng: Random generator used for the roll. Giving a generator created with a fixed seed
        (``random.Random(seed)``) makes the result reproducible.
    :type rng: random.Random

    :param modifier: Amount added to the roll, ex : +1 or +2 at a dangerous location. Defaults to 0.
    :type modifier: int, optional

    :return: True if the check succeeds, False otherwise
    :rtype: bool
    """
    roll = rng.randint(1, CHECK_DIE) + modifier
    return roll <= stat


class Scene:
    """
    A node of the tree of an event : the text shown to the player, the changes it applies, and the choices that follow.

    A scene with no choice is a leaf : the event ends after it. A scene with choices continues the event : the player
    picks one of them, which leads to another scene. Every scene, with everything below it, is a complete tree itself
    (a single leaf included), so the same code handles an event of any depth.

    Ex : ``Scene("You feel stronger", [stat_change(2, StatName.STR)])`` (a leaf), or
    ``Scene("A door blocks the way.", choices=[force, leave])`` (a scene that continues).

    :param text: Text displayed when the scene is reached.
    :type text: str

    :param impacts: Changes applied when the scene is reached, usually created with the functions of
        :mod:`environment.modifiers` (ex : :func:`environment.modifiers.stat_change`,
        :func:`environment.modifiers.object_change`, or :func:`environment.modifiers.start_battle` for a fight).
        Defaults to a new empty list.
    :type impacts: list[:class:`environment.modifiers.Impact`], optional

    :param choices: Choices offered to the player after the scene. None or empty if the event ends here.
        Defaults to a new empty list.
    :type choices: list[:class:`Choice`], optional
    """
    def __init__(self, text:str, impacts:list[Impact]|None = None, choices:list["Choice"]|None = None) -> None:
        self.text = text
        self.impacts = impacts if impacts is not None else []
        self.choices = choices if choices is not None else []

    @property
    def is_leaf(self) -> bool:
        """Checks if the scene ends the event, i.e. if it has no choice.

        :return: True if the scene has no choice, False otherwise
        :rtype: bool
        """
        return not self.choices

    def apply(self, state) -> None:
        """Applies every impact of the scene to the game state, in order, and writes the scene in the log of the run
        (ex : ``"You rest. (+3 STA, +3 REA)"``). What is random is drawn first, so that the log tells what really happened.

        :param state: The current game state, which contains the character
        :type state: :class:`environment.gamestate.GameState`
        """
        impacts = draw_impacts(self.impacts, state)
        state.log.append(with_changes(self.text, impacts))
        state.scene = self
        for impact in impacts:
            impact.apply(state)

    def get_choice(self, i, state = None):
        """Returns the choice at index ``i``, to select it.

        If ``state`` is given, the choice also has to be unlocked (see :meth:`Choice.condition_met`).

        :param i: Index of the choice
        :type i: int

        :param state: The current game state, used to check the condition of the choice. None to skip the check.
            Defaults to None.
        :type state: :class:`environment.gamestate.GameState`, optional

        :return: The choice at index ``i``
        :rtype: :class:`Choice`

        :raises IndexError: If ``i`` isn't a valid index of the list of choices
        :raises ConditionsUnmet: If ``state`` is given and the choice is locked
        """
        if i >= len(self.choices) or i < 0:
            raise IndexError("get_choice Error : tried to select an unrecognized choice on the scene \"{}\"".format(self.text))
        choice = self.choices[i]
        if state is not None and not choice.condition_met(state):
            raise ConditionsUnmet(f"The choice \"{choice.text}\" is locked : its condition isn't met")
        return choice

    def available_choices(self, state) -> list["Choice"]:
        """Returns the choices of the scene that can currently be selected (their condition is met, or they have none).

        :param state: The current game state, given to the conditions of the choices
        :type state: :class:`environment.gamestate.GameState`

        :return: The unlocked choices, in their order
        :rtype: list[:class:`Choice`]
        """
        return [choice for choice in self.choices if choice.condition_met(state)]

    def leaves(self) -> list["Scene"]:
        """Returns every possible ending of the scene, i.e. every leaf below it (the scene itself if it is a leaf).

        It goes through the tree recursively : a leaf returns itself, any other scene returns the leaves of all the
        outcomes of all its choices.

        :return: The leaves below the scene, in the order of the choices and outcomes
        :rtype: list[:class:`Scene`]
        """
        if self.is_leaf:
            return [self]
        return [leaf for choice in self.choices for outcome in choice.outcomes for leaf in outcome.leaves()]

    def read_choices(self, state = None):
        """Prints the choices of the scene in a readable format, numbered from 1.

        If ``state`` is given, the locked choices are still printed (as in the game, where they are greyed out), but
        marked ``[LOCKED]``.

        :param state: The current game state, used to check the condition of each choice. None to print them all
            without checking. Defaults to None.
        :type state: :class:`environment.gamestate.GameState`, optional
        """
        for i,choice in enumerate(self.choices):
            locked = state is not None and not choice.condition_met(state)
            print("Choice {}{}".format(i+1, " [LOCKED]" if locked else ""))
            print("{}\n".format(str(choice)))

    def _format(self, depth:int) -> str:
        """Returns the readable representation of the scene and of everything below it, indented by ``depth``.

        :param depth: Depth of the scene in the tree (0 for the starting scene)
        :type depth: int

        :rtype: str
        """
        indent = "\t" * depth
        lines = [indent + self.text]
        lines += [indent + "  " + impact.describe() for impact in self.impacts if impact.describe()]
        lines += [choice._format(depth + 1) for choice in self.choices]
        return "\n".join(lines)

    def __str__(self):
        """Returns a readable representation of the scene and of everything below it : its text, one line per impact
        (as given by :meth:`environment.modifiers.Impact.describe`, ex : ``+2 STR``), then each choice and its
        outcomes, indented one level deeper.

        :return: The representation of the scene and its sub-tree
        :rtype: str
        """
        return self._format(0)


class Choice:
    """
    A branch of the tree of an event : one option offered to the player after a :class:`Scene`. The same class is
    used for the fixed actions available at a location (see :attr:`environment.location.Location.actions`).

    A :class:`Choice` is a simple choice : it always leads to the same scene, ``outcome``, whose changes are applied
    every time (ex : running away, taking an item). A choice whose result depends on a skill check is a
    :class:`CheckedChoice`, which inherits from this class.

    Both kinds share the same methods (:meth:`resolve`, :attr:`outcomes`...), so the code using a choice never has
    to check which kind it is : each class applies its own rule.

    A choice can also cost something (ex : Doom, money).

    In the game, a choice can be locked behind something the character has : an item (ex : a flashlight), a spell, an
    ally, a status... It is given by ``condition`` : a function that receives the game state and returns True if the
    choice can be selected. A locked choice is still shown to the player, but can't be selected (see
    :meth:`condition_met`, :meth:`Scene.available_choices` and :meth:`Scene.get_choice`). Without a condition, the
    choice can always be selected.

    Ex : ``Choice("Run away", Scene("You run away."))``, or a choice locked behind a flashlight (any item whose name
    contains "Flashlight") : ::

        Choice("Use your flashlight", Scene("..."),
               condition=lambda state: any("Flashlight" in item.name for item in state.character.inventory))

    :param text: Text displayed for the choice.
    :type text: str

    :param outcome: Scene reached when the player picks the choice.
    :type outcome: :class:`Scene`

    :param cost: What the player pays to pick the choice (ex : Doom, money), before its outcome is decided. Defaults to
        a new empty list.
    :type cost: list[:class:`environment.modifiers.Impact`], optional

    :param condition: Condition that has to be met for the choice to be selected (ex : an item, a spell, an ally or a
        status owned, enough money, action unlocked). None if the choice can always be selected. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    :param tells_outcome: Indicates if the player sees what the outcome changes before choosing (ex : a hot bath giving 2
        Stamina). Defaults to False.
    :type tells_outcome: bool, optional

    :param menu: Menu in which the choice is shown, for a screen showing few things at once (ex : ``("Student Aoi",)`` for
        everything that can be done with a student). Empty to show it directly. Defaults to ().
    :type menu: tuple[str, ...], optional
    """
    def __init__(self, text:str, outcome:Scene, cost:list[Impact]|None = None, condition:Condition|None = None,
                 tells_outcome:bool = False, menu:tuple[str, ...] = ()):
        self.text = text
        self.outcome = outcome
        self.tells_outcome = tells_outcome
        self.menu = tuple(menu)
        self.cost = cost if cost is not None else []
        self.condition = condition

    @property
    def outcomes(self) -> list[Scene]:
        """Every scene the choice can lead to. For a simple choice, only ``outcome``.

        :rtype: list[:class:`Scene`]
        """
        return [self.outcome]

    def condition_met(self, state) -> bool:
        """Checks if the choice can currently be selected by the player : its condition is met, or it has none.

        :param state: The current game state, given to :attr:`condition`
        :type state: :class:`environment.gamestate.GameState`

        :return: True if the choice has no condition or if its condition is met, False if it is locked
        :rtype: bool
        """
        return self.condition is None or bool(self.condition(state))

    def resolve(self, state, rng:random.Random, modifier:int = 0) -> Scene:
        """Returns the scene reached when the player picks the choice. For a simple choice, always ``outcome``.

        It has the same parameters as :meth:`CheckedChoice.resolve`, so any choice can be resolved the same way.
        They aren't used by a simple choice.

        It only decides the scene reached : paying the cost and applying the scene is done by
        :meth:`environment.gamestate.GameState.pick`.

        :param state: The current game state (unused by a simple choice)
        :type state: :class:`environment.gamestate.GameState`

        :param rng: Random generator used for the rolls (unused by a simple choice)
        :type rng: random.Random

        :param modifier: Check modifier of the location (unused by a simple choice). Defaults to 0.
        :type modifier: int, optional

        :return: The scene reached
        :rtype: :class:`Scene`
        """
        return self.outcome

    def _format(self, depth:int) -> str:
        """Returns the readable representation of the choice and of its outcome, indented by ``depth``.

        :param depth: Depth of the choice in the tree
        :type depth: int

        :rtype: str
        """
        indent = "\t" * depth
        return "\n".join([indent + "- " + self.text, self.outcome._format(depth + 1)])

    def __str__(self):
        """Returns a readable representation of the choice : its text and the scenes it leads to, with everything
        below them.

        :return: The representation of the choice and its sub-tree
        :rtype: str
        """
        return self._format(0)


class ConditionalChoice(Choice):
    """
    A choice with two possible outcomes, ``success`` and ``failure``, decided by a condition on the game state when the
    choice is picked. The choice itself is never locked by it : the player can always pick it, and the condition only
    decides what happens.

    Ex : an option that needs 15 experience (with less, it fails), or a minimum of 8 in a stat : ::

        ConditionalChoice("Share your experience", check=lambda state: state.character.exp >= 15,
                          success=Scene("...", [exp_change(-15), funds_change(2)]),
                          failure=Scene("...", [stat_change(-1, StatName.REA)]))
        ConditionalChoice("Decipher the symbols", check=lambda state: state.character.stat(StatName.KNW) >= 8,
                          success=..., failure=...)

    The parameters shared with :class:`Choice` (``text``, ``cost``, ``condition``) are described there. ``condition``
    still decides if the choice is available at all, ``check`` decides its outcome.

    :param check: Condition deciding the outcome : ``success`` if it is met, ``failure`` otherwise.
    :type check: :data:`environment.types.Condition`

    :param success: Scene reached if the check is met.
    :type success: :class:`Scene`

    :param failure: Scene reached otherwise.
    :type failure: :class:`Scene`

    :param tells_outcome: Indicates if the player sees before choosing what happens in both cases, the impacts that the two scenes
        share (ex : resting always gives Stamina). Defaults to False.
    :type tells_outcome: bool, optional
    """

    def __init__(self, text:str, check:Condition, success:Scene, failure:Scene,
                 cost:list[Impact]|None = None, condition:Condition|None = None, tells_outcome:bool = False):
        # Choice.__init__ isn't called : it would store an ``outcome``, which this choice doesn't have.
        self.text = text
        self.check = check
        self.success = success
        self.failure = failure
        self.tells_outcome = tells_outcome
        self.cost = cost if cost is not None else []
        self.condition = condition

    @property
    def outcomes(self) -> list[Scene]:
        """Every scene the choice can lead to : ``[success, failure]``.

        :rtype: list[:class:`Scene`]
        """
        return [self.success, self.failure]

    def resolve(self, state, rng:random.Random, modifier:int = 0) -> Scene:
        """Returns ``success`` if the check is met, ``failure`` otherwise. ``rng`` and ``modifier`` are unused : they are
        there so that every choice is resolved the same way.

        :param state: The current game state, given to the check
        :type state: :class:`environment.gamestate.GameState`

        :rtype: :class:`Scene`
        """
        return self.success if self.check(state) else self.failure

    def _label(self) -> str:
        """Text shown after the text of the choice, to tell how its outcome is decided."""
        return " (Condition)"

    def _format(self, depth:int) -> str:
        """Returns the readable representation of the choice and its two outcomes labelled SUCCESS / FAILURE, indented
        by ``depth``.

        :param depth: Depth of the choice in the tree
        :type depth: int

        :rtype: str
        """
        indent = "\t" * depth
        return "\n".join([
            indent + "- " + self.text + self._label(),
            indent + "  SUCCESS :", self.success._format(depth + 1),
            indent + "  FAILURE :", self.failure._format(depth + 1),
        ])


class CheckedChoice(ConditionalChoice):
    """
    A conditional choice whose outcome is decided by a skill check : a 1d12 roll against the checked stat of the
    character, plus the modifier of the location (see :func:`skill_check_passes`). There is no difficulty specific to a
    choice : only the stat checked is given.

    The other parameters are those of :class:`ConditionalChoice`.

    Ex : ``CheckedChoice("Force the door", StatName.STR, success=stairs, failure=hurt)``.

    :param skill_check: Stat checked when the choice is picked.
    :type skill_check: :class:`environment.types.StatName`

    :param modifier: Amount added to the roll instead of the modifier of the location (ex : an event that doesn't happen at the
        location where the character is). None to use the one of the location. Defaults to None.
    :type modifier: int, optional
    """

    def __init__(self, text:str, skill_check:StatName, success:Scene, failure:Scene,
                 cost:list[Impact]|None = None, condition:Condition|None = None, modifier:int|None = None):
        super().__init__(text, None, success, failure, cost, condition)
        self.skill_check = skill_check
        self.modifier = modifier

    def resolve(self, state, rng:random.Random, modifier:int = 0) -> Scene:
        """Rolls the skill check and returns the scene reached : ``success`` if the check succeeds, ``failure``
        otherwise. It only decides the scene reached : it doesn't apply its impacts, and doesn't pay the cost.

        :param state: The current game state, which rolls the check (see
            :meth:`environment.gamestate.GameState.event_check`) : the statuses can change its result.
        :type state: :class:`environment.gamestate.GameState`

        :param rng: Random generator used for the roll (ex : ``state.event_rng``), which makes it reproducible.
        :type rng: random.Random

        :param modifier: Amount added to the roll : the check modifier of the location where the event happens
            (see :meth:`environment.gamestate.GameState.threat`). Defaults to 0.
        :type modifier: int, optional

        :rtype: :class:`Scene`
        """
        if self.modifier is not None:
            modifier = self.modifier
        return self.success if state.event_check(self.skill_check, rng, modifier) else self.failure

    def _label(self) -> str:
        return f" (Skill Check: {self.skill_check.value})"


class Event():
    """
    An event of the game, drawn when the player investigates a location.

    An event is a tree of :class:`Scene` : ``start`` is its root, the first scene shown to the player. The event
    itself only holds what concerns the whole tree : its identifier, its name, and what it is attached to.

    Events are drawn from the pool of the investigated location : generic events can happen in any run, while others
    are attached to the current mystery, to a specific character or to a specific god.
    An event can also have a ``condition`` (ex : a character that has enough funds). :meth:`can_happen` checks all of
    it, and :meth:`environment.location.Location.draw_event` only draws among the events that can happen.

    To check if an event is attached to a character, a mystery or a god, test the matching attribute against None
    (ex : ``event.specific_mystery is not None``).

    :param id: Identifier of the event, used to check against the wikis that the event has been registered correctly.
    :type id: int

    :param name: Name of the event.
    :type name: str

    :param start: First scene of the event, the root of its tree.
    :type start: :class:`Scene`

    :param specific_character: ID of the character the event is attached to. None if the event isn't
        character-specific. Defaults to None.
    :type specific_character: int, optional

    :param specific_mystery: Name of the mystery the event is attached to. None if the event isn't
        mystery-specific. Defaults to None.
    :type specific_mystery: str, optional

    :param specific_god: Name of the god the event is attached to. None if the event isn't god-specific.
        Defaults to None.
    :type specific_god: str, optional

    :param condition: Condition that has to be met for the event to happen (ex :
        ``lambda state: state.character.funds >= 3``). None if there is none. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional
    """

    def __init__(self, id, name, start:Scene, specific_character = None, specific_mystery = None, specific_god = None,
                 condition:Condition|None = None):
        self.id = id
        self.name = name
        self.start = start
        self.specific_character = specific_character # Some events are attached to a specific character in the game. None if the event isn't.
        self.specific_mystery = specific_mystery # Similarly, some events are attached to specific mysteries.
        self.specific_god = specific_god # Some events are also attached to certain gods.
        self.condition = condition

    def can_happen(self, state) -> bool:
        """Checks if the event can happen now : the character, the mystery in progress and the god of the run are those it
        is attached to (if any), and its condition is met (if any).

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: bool
        """
        mystery = state.mystery.mystery.name if state.mystery is not None else None
        god = state.god.name if state.god is not None else None
        return (self.specific_character in (None, state.character.id)
                and self.specific_mystery in (None, mystery)
                and self.specific_god in (None, god)
                and (self.condition is None or bool(self.condition(state))))

    def __str__(self):
        """Returns a readable representation of the event : its name, then its whole tree of scenes.

        :return: The representation of the event
        :rtype: str
        """
        return "{}\n{}".format(self.name, str(self.start))


if __name__ == "__main__":

    stares_back = CheckedChoice("Stares back", StatName.STR,
        success=Scene("The god is pleased with your strength", [stat_change(2, StatName.REA), stat_change(2, StatName.STA)]),
        failure=Scene("The god is angered by your weakness", [stat_change(-4, StatName.REA)]))

    runs_away = Choice("Runs away", Scene("The god respects your caution", [stat_change(1, StatName.LCK)]))

    start = Scene("An old god has risen from its slumber. It stares at you..", choices=[stares_back, runs_away])
    event = Event(1, "Encounter with the Old God", start)
    print(event)
