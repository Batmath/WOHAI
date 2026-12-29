"""
Mysteries : the investigations the player leads, one after the other, during a run.

How it works in the game :

- A mystery is a route : a set of locations to investigate in order, some several times in a row
  (ex : Hospital 1/2, Hospital 2/2, Forest 0/1, then the final event). Each investigation of the route shows its own
  event. The player can still investigate anywhere : the other locations give their usual random events.
- Some steps are drawn at the start of the mystery : a location among several (ex : a person hidden at one of three
  places), or a sub-location of an enclosed location (ex : a room to find among the 3x3 tiles of a mansion, each tile
  being a sub-location investigated once).
- Some mysteries take place in their own area (ex : a mansion), cut off from the city, or are locked to a few
  locations. Their locations are ordinary :class:`environment.location.Location`.
- The last investigation of the route triggers the final event, which ends the mystery : its choices (and the ending reached) depend on what was done before, ex : the
  side quests completed. Each side quest completed gives its rewards at the end of the mystery.
- A mystery can have a different route in each timeline (see :class:`environment.types.Timeline`).

How it is represented here :

- :class:`Mystery`, :class:`MysteryStep` and :class:`SideQuest` describe a mystery and never change.
- :class:`MysteryProgress` holds what happens to a mystery during one run (it is stored in the game state).
"""
import random
from dataclasses import dataclass, field

from environment.event import Event
from environment.location import Location
from environment.modifiers import Impact
from environment.status import Rule, Triggerable
from environment.types import Condition, Timeline


@dataclass(frozen=True)
class MysteryStep:
    """
    One step of the route of a mystery : a location to investigate, once per event, in order.

    - When several locations are given, one of them (the target) is drawn at the start of the mystery, and the player
      has to find it : the other ones give their usual random events.
    - When the location is ``enclosed`` (see :class:`environment.location.Location`), the target is drawn among its
      sub-locations, and the player is shut inside it until it is found (ex : a mansion of 3x3 tiles, each tile being a
      sub-location that can only be investigated once).

    Ex : ``MysteryStep([hospital], [first_visit, second_visit])`` is shown "Hospital 1/2" then "Hospital 2/2", and
    ``MysteryStep([mansion], [study_room])`` is a search inside the mansion.

    :param locations: The location of the step, or the locations among which it is drawn.
    :type locations: tuple[:class:`environment.location.Location`, ...]

    :param events: Events shown by the investigations of the target, one per investigation, in order.
    :type events: tuple[:class:`environment.event.Event`, ...]

    :param name: Name shown to the player for a step whose location is drawn among several (ex : ``"Researcher"``).
        Defaults to an empty string.
    :type name: str, optional

    :param draw: Number of events drawn among ``events`` at the start of the mystery, in a random order (ex : 5 trials out of
        8). None to show them all, in their order. Defaults to None.
    :type draw: int, optional

    :param condition: Condition that has to be met for the target to show the event of the step (ex : not having lost the person
        followed). Otherwise, it gives its usual events and the route doesn't move on. None if there is none. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    :raises ValueError: If there is no location or no event, or if ``draw`` isn't between 1 and the number of events
    """
    # TODO : The text shown while searching an enclosed location (ex : "This must be the place where the key is!",
    #        alternating with the previous one) has no effect on the game, and isn't represented.
    locations: tuple[Location, ...]
    events: tuple[Event, ...]
    name: str = ""
    draw: int|None = None
    condition: Condition|None = None

    def __post_init__(self):
        object.__setattr__(self, "locations", tuple(self.locations))
        object.__setattr__(self, "events", tuple(self.events))
        if not self.locations or not self.events:
            raise ValueError("MysteryStep error : a step needs at least one location and one event")
        if self.draw is not None and not 1 <= self.draw <= len(self.events):
            raise ValueError(f"MysteryStep error : draw must be between 1 and {len(self.events)}, not {self.draw}")

    @property
    def area(self) -> Location|None:
        """The enclosed location the player is shut in during this step, None if there is none.

        :rtype: :class:`environment.location.Location` | None
        """
        only = self.locations[0]
        return only if len(self.locations) == 1 and only.enclosed else None

    @property
    def candidates(self) -> tuple[Location, ...]:
        """The locations among which the target is drawn : the sub-locations of the enclosed location, or the locations
        of the step.

        :rtype: tuple[:class:`environment.location.Location`, ...]
        """
        return tuple(self.area.sub_locations) if self.area is not None else self.locations


@dataclass(frozen=True)
class SideQuest:
    """
    An optional quest of a mystery (ex : investigate a location twice, discard two items). Each one completed gives
    its rewards at the end of the mystery, and some endings require it : the choices of the final event test
    :meth:`MysteryProgress.side_quest_done`. Since the last investigation of the route triggers the final event, nothing
    can be done for a side quest after it.

    :param name: Name of the side quest.
    :type name: str

    :param condition: Condition that is met once the side quest is completed (ex : the location was investigated twice,
        see :meth:`MysteryProgress.visits`).
    :type condition: :data:`environment.types.Condition`

    :param rewards: What it gives at the end of the mystery (ex : ``[exp_change(15)]``, an item, both). Defaults to
        nothing.
    :type rewards: list[:class:`environment.modifiers.Impact`], optional

    :param found: What it gives as soon as it is completed, during the mystery (ex : an item needed for one of the endings). Defaults
        to nothing.
    :type found: list[:class:`environment.modifiers.Impact`], optional

    :param text: Text shown to the player as soon as it is completed. Defaults to an empty string.
    :type text: str, optional
    """
    name: str
    condition: Condition
    rewards: tuple[Impact, ...] = ()
    found: tuple[Impact, ...] = ()
    text: str = ""

    def __post_init__(self):
        object.__setattr__(self, "rewards", tuple(self.rewards))
        object.__setattr__(self, "found", tuple(self.found))


@dataclass(frozen=True)
class Mystery:
    """
    A mystery, with its route in each timeline. It never changes : what happens to it during a run is in a
    :class:`MysteryProgress`.

    :param name: Name of the mystery.
    :type name: str

    :param routes: Steps to follow, for each timeline (the last step holds the final event). A mystery identical in every
        timeline gives the same route for each.
    :type routes: dict[:class:`environment.types.Timeline`, tuple[:class:`MysteryStep`, ...]]

    :param allowed_locations: Locations the player can investigate during the mystery : its own area, or the few
        locations it is locked to. None if the player can go anywhere in the city. Defaults to None.
    :type allowed_locations: tuple[:class:`environment.location.Location`, ...], optional

    :param side_quests: Optional quests of the mystery. Defaults to none.
    :type side_quests: tuple[:class:`SideQuest`, ...], optional

    :param rules: Rules of the mystery, reacting to the moments of the game like those of a status (ex : losing track
        of someone moving between locations). The game state makes them react, after the character's statuses.
        Defaults to none.
    :type rules: tuple[:class:`environment.status.Rule`, ...], optional

    :param place_events: Events that replace the usual ones of some locations during the mystery, when the location isn't the target of
        the step (ex : a shed that can be searched once). The first one that can happen is shown (see
        :meth:`environment.event.Event.can_happen`), a usual event if there is none. Defaults to none.
    :type place_events: dict[:class:`environment.location.Location`, list[:class:`environment.event.Event`]], optional

    :raises ValueError: If a route is empty
    """
    name: str
    routes: dict = field(hash=False)
    allowed_locations: tuple[Location, ...]|None = None
    side_quests: tuple[SideQuest, ...] = ()
    rules: tuple[Rule, ...] = ()
    place_events: dict = field(default_factory=dict, hash=False)

    def __post_init__(self):
        if self.allowed_locations is not None:
            object.__setattr__(self, "allowed_locations", tuple(self.allowed_locations))
        object.__setattr__(self, "side_quests", tuple(self.side_quests))
        object.__setattr__(self, "rules", tuple(self.rules))
        object.__setattr__(self, "routes", {timeline: tuple(steps) for timeline, steps in self.routes.items()})
        for timeline, steps in self.routes.items():
            if not steps:
                raise ValueError(f"Mystery error : the route of \"{self.name}\" in timeline {timeline.value} is empty")


class MysteryProgress:
    """
    What happens to a mystery during one run : the step reached, the investigations made, what was drawn at the start,
    and the ending reached.

    Once the last investigation of the route is done, its event (the final event) ends the mystery : nothing can be
    investigated for the mystery anymore.

    :param mystery: The mystery played.
    :type mystery: :class:`Mystery`

    :param timeline: Timeline of the run, which chooses the route.
    :type timeline: :class:`environment.types.Timeline`

    :param rng: Random generator used for what is drawn at the start (location among several, tile of a grid).
    :type rng: random.Random

    :raises KeyError: If the mystery has no route for this timeline
    """

    def __init__(self, mystery:Mystery, timeline:Timeline, rng:random.Random):
        self.mystery = mystery
        self.timeline = timeline
        self.route = mystery.routes[timeline]
        self.step_index = 0
        self.step_visits = 0
        self.ending:str|None = None
        # The rules of the mystery, sorted by trigger : this run's own reactions (see GameState.emit)
        self.reactions = Triggerable(list(mystery.rules))
        # Keyed by the locations themselves (not their id), so that a copied game keeps its counts
        self._visits:dict[Location, int] = {}
        self._searched:set[Location] = set()
        # Items discarded during the mystery (some side quests ask for it)
        self.items_discarded = 0
        # Names of the side quests already announced (see GameState.check_side_quests)
        self.quests_told:set[str] = set()
        # Locations that can't be investigated anymore during the mystery (see close)
        self._closed:set[Location] = set()
        # Drawn once for the whole mystery : the location of each step, or the tile of each grid
        self.drawn = [rng.choice(step.candidates) for step in self.route]
        # The events each step shows, in order
        self.events = [step.events if step.draw is None else tuple(rng.sample(step.events, step.draw)) for step in self.route]

    @property
    def is_route_over(self) -> bool:
        """Checks if every step of the route was done (the final event was shown).

        :rtype: bool
        """
        return self.step_index >= len(self.route)

    @property
    def current_step(self):
        """The step to do, None once the route is over.

        :rtype: :class:`MysteryStep` | None
        """
        return None if self.is_route_over else self.route[self.step_index]

    @property
    def target(self) -> Location|None:
        """The location that advances the mystery (the one drawn for the current step), None once the route is over.

        :rtype: :class:`environment.location.Location` | None
        """
        return None if self.is_route_over else self.drawn[self.step_index]

    def progress_text(self) -> str:
        """Returns the progress shown to the player for the current step (ex : ``"Hospital 1/2"``).

        :rtype: str
        """
        step = self.current_step
        if step is None:
            return "Mystery solved"
        if step.area is not None:
            return f"{step.area.name} {len(self._searched)}/{len(step.candidates)} searched"
        if len(step.locations) > 1:
            # Several locations : the target stays hidden, only the search is shown
            return f"{step.name} {len(self._searched)}/{len(step.locations)} searched"
        return f"{self.target.name} {self.step_visits}/{len(self.events[self.step_index])}"

    def allowed(self, location:Location) -> bool:
        """Checks if the player can investigate a location for the mystery : when shut in an enclosed location, only its
        sub-locations, otherwise the locations the mystery allows (or any, if it allows all of them). A location that
        can only be visited once (``single_visit``) can't be investigated again during the mystery. Nothing once the
        route is over.

        :param location: The location to check
        :type location: :class:`environment.location.Location`

        :rtype: bool
        """
        step = self.current_step
        if step is None:
            return False
        if location in self._closed or (location.single_visit and self.visits(location) > 0):
            return False
        if step.area is not None:
            return any(location is place for place in step.candidates)
        allowed = self.mystery.allowed_locations
        return allowed is None or any(location is place for place in allowed)

    def close(self, location:Location) -> None:
        """Closes a location until the end of the mystery : it can't be investigated anymore (ex : a side quest telling where not to
        search).

        :param location: The location to close
        :type location: :class:`environment.location.Location`
        """
        self._closed.add(location)

    def visits(self, location:Location) -> int:
        """Returns how many times a location was investigated during the mystery (ex : for a side quest).

        :rtype: int
        """
        return self._visits.get(location, 0)

    def investigate(self, location:Location, state = None) -> Event|None:
        """Records an investigation, and returns the event of the mystery it shows, if any.

        - At the target of the current step, it shows the next event of the step, and the route moves on once all of
          them were shown. The event of the last investigation is the final event.
        - Anywhere else, or if the condition of the step isn't met, it returns the event the mystery has for this location (see
          ``place_events`` in :class:`Mystery`), if any. Otherwise, it returns None : the location gives one of its usual random events.

        :param location: The location investigated
        :type location: :class:`environment.location.Location`

        :param state: The current game state, given to the conditions. None if the mystery has none. Defaults to None.
        :type state: :class:`environment.gamestate.GameState`, optional

        :return: The event of the mystery, or None
        :rtype: :class:`environment.event.Event` | None

        :raises ValueError: If the location can't be investigated (see :meth:`allowed`), ex : once the route is over
        """
        if not self.allowed(location):
            raise ValueError(f"\"{location.name}\" can't be investigated now during \"{self.mystery.name}\"")
        self._visits[location] = self.visits(location) + 1
        step = self.current_step
        if any(location is place for place in step.candidates):
            self._searched.add(location)
        if location is not self.target or (step.condition is not None and not step.condition(state)):
            return next((event for event in self.mystery.place_events.get(location, ()) if event.can_happen(state)), None)
        event = self.events[self.step_index][self.step_visits]
        self.step_visits += 1
        if self.step_visits == len(self.events[self.step_index]):
            self._next_step()
        return event

    def _next_step(self) -> None:
        self.step_index += 1
        self.step_visits = 0
        self._searched = set()

    def side_quest_done(self, name:str, state) -> bool:
        """Checks if a side quest of the mystery is completed.

        :param name: Name of the side quest
        :type name: str

        :param state: The current game state, given to the condition of the side quest
        :type state: :class:`environment.gamestate.GameState`

        :raises KeyError: If the mystery has no side quest with this name
        """
        for quest in self.mystery.side_quests:
            if quest.name == name:
                return bool(quest.condition(state))
        raise KeyError(f"\"{self.mystery.name}\" has no side quest \"{name}\"")

    def side_quests_done(self, state) -> int:
        """Returns the number of side quests completed.

        :rtype: int
        """
        return sum(self.side_quest_done(quest.name, state) for quest in self.mystery.side_quests)
