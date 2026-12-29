"""
Impacts : the changes applied to the game (ex : by a scene, the cost of a choice, the attack of an enemy).

There is a single class, :class:`Impact` : a function that changes the game state, and a quantity given to this function.
Nothing happens when an impact is created (the events are written before any run exists) : the change is made when
:meth:`Impact.apply` is called with the game state of a run.

The functions below create the most common impacts (ex : ``stat_change(-4, StatName.REA)``), so that their function isn't
written again in each event. Any other change is written directly where it is needed : ::

    def lose_bullets(state, amount):
        state.character.bullets = max(0, state.character.bullets + amount)

    Scene("Your bag is torn.", [Impact(lose_bullets, -2, "bullets")])
"""
import copy
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from environment.types import StatName

if TYPE_CHECKING:
    # Only read by type checkers : environment.gamestate imports modules that import this one
    from environment.gamestate import GameState

DAMAGE = "damage"
"""Name of the impacts hurting an enemy (see :func:`deal_damage`)."""


@dataclass(frozen=True)
class Range:
    """
    A quantity drawn between two limits, both included, with the same chance for each integer.

    Ex : ``stat_change(Range(-2, -1), StatName.REA)`` removes 1 or 2 Reason.

    :param low: Lowest quantity
    :type low: int

    :param high: Highest quantity
    :type high: int

    :raises ValueError: If ``low`` is above ``high``
    """
    low: int
    high: int

    def __post_init__(self):
        if self.low > self.high:
            raise ValueError(f"Range error : {self.low} is above {self.high}")

    @property
    def mean(self) -> float:
        """Mean of the quantities that can be drawn.

        :rtype: float
        """
        return (self.low + self.high) / 2

    def draw(self, rng) -> int:
        """Draws a quantity.

        :param rng: Random generator used
        :type rng: random.Random

        :rtype: int
        """
        return rng.randint(self.low, self.high)


@dataclass(frozen=True)
class Impact:
    """
    A change of the game : a function and the quantity it receives.

    Ex : ``Impact(lambda state, amount: state.change_stat(StatName.REA, amount), -4, "REA")`` removes 4 Reason (shorter :
    ``stat_change(-4, StatName.REA)``).

    :param change: Function that makes the change. It receives the game state of the run and ``amount``, and modifies this
        game state directly (it returns nothing : returning a new one would mean copying the whole game each time).
        It isn't compared by ``==`` : two impacts with the same amount and the same name are equal.
    :type change: Callable[[:class:`environment.gamestate.GameState`, int], None]

    :param amount: Quantity given to ``change`` (negative to remove). 0 if the change has no quantity (ex : ending the
        mystery). If it isn't constant : a :class:`Range` if it is drawn, or a function receiving the game state (ex : damage
        depending on a stat). Defaults to 0.
    :type amount: int | :class:`Range` | Callable[[:class:`environment.gamestate.GameState`], int], optional

    :param name: What changes, shown to the player and in the logs (ex : ``"REA"``). Empty if there is nothing to
        tell the player (ex : remembering that something was done). Defaults to an empty string.
    :type name: str, optional

    :param real: Function returning what is really expected to change once the statuses have modified it, by name. It receives the
        game state and the amount. None if nothing modifies it. Defaults to None.
    :type real: Callable[[:class:`environment.gamestate.GameState`, float], dict[str, float]], optional

    :param draw: Function drawing what a random impact really gives, as a list of impacts that aren't random anymore (see
        :func:`draw_impacts`). It receives the game state. None if only the amount can be random. Defaults to None.
    :type draw: Callable[[:class:`environment.gamestate.GameState`], list[:class:`Impact`]], optional
    """
    change: Callable[["GameState", int], None] = field(compare=False)
    amount: int|Range|Callable = 0
    name: str = ""
    real: Callable|None = field(default=None, compare=False)
    draw: Callable|None = field(default=None, compare=False)

    def apply(self, state) -> None:
        """Makes the change in the game state given.

        :param state: The game state of the run
        :type state: :class:`environment.gamestate.GameState`
        """
        amount = self.amount
        if isinstance(amount, Range):
            amount = amount.draw(state.event_rng)
        elif callable(amount):
            amount = amount(state)
        self.change(state, amount)

    def opposite(self) -> "Impact":
        """Returns the impact that undoes this one. Ex : ``+5 DOOM`` for ``-5 DOOM``. Its amount has to be constant."""
        return Impact(self.change, -self.amount, self.name, self.real)

    def expected(self, state) -> float:
        """Returns the quantity to expect, without changing anything : the amount, or the mean of the range if it is drawn.
        Ex : -1.5 for ``stat_change(Range(-2, -1), StatName.REA)``.

        :param state: The game state of the run
        :type state: :class:`environment.gamestate.GameState`

        :rtype: float
        """
        if isinstance(self.amount, Range):
            return self.amount.mean
        return self.amount(state) if callable(self.amount) else self.amount

    def describe(self) -> str:
        """Returns the signed amount and what changes, or only the name if there is no amount.

        :return: Ex : ``-4 REA``, ``+1 Knife``, ``Ending A``, ``-2 to -1 REA`` if the amount is drawn
        :rtype: str
        """
        if isinstance(self.amount, Range):
            return f"{self.amount.low:+d} to {self.amount.high:+d} {self.name}" if self.name else ""
        if callable(self.amount):
            return self.name
        return f"{self.amount:+d} {self.name}" if self.amount and self.name else self.name


def expected_changes(impacts, state) -> dict[str, float]:
    """Returns what impacts are expected to change, without applying them : the total for each name.
    Ex : ``{"REA": -2, "STA": 1}``. Only what has a quantity is in it. The changes of stats are the real ones, once modified by what
    the character has (see :meth:`environment.gamestate.GameState.expected_stat_change`).

    :param impacts: The impacts
    :type impacts: Iterable[:class:`Impact`]

    :param state: The game state of the run
    :type state: :class:`environment.gamestate.GameState`

    :rtype: dict[str, float]
    """
    changes = {}
    for impact in impacts:
        if impact.name and impact.amount:
            amount = impact.expected(state)
            real = impact.real(state, amount) if impact.real is not None else {impact.name: amount}
            add_changes(changes, real)
    return changes


def add_changes(changes:dict[str, float], others:dict[str, float]) -> None:
    """Adds expected changes to others, name by name.

    :param changes: The changes completed
    :type changes: dict[str, float]

    :param others: The changes to add
    :type others: dict[str, float]
    """
    for name, amount in others.items():
        changes[name] = changes.get(name, 0) + amount


@dataclass(frozen=True)
class ContextChange:
    """
    An effect changing the amount of what is about to happen (a change of stat, a price, experience), for the rules on the
    ``BEFORE_...`` triggers. Like :class:`Changes`, it can be read before it happens.

    Ex : ``ContextChange(-1)`` makes a loss of 2 Stamina a loss of 3.

    :param amount: Amount added
    :type amount: int
    """
    amount: int

    def __call__(self, state) -> None:
        state.context.amount += self.amount


class Instead:
    """
    An effect cancelling a change of stat about to happen, for the rules on ``BEFORE_STAT_CHANGE`` : the impacts given are applied
    instead. Without impacts, nothing happens. It can be read before it happens too.

    Ex : ``Instead(stat_change(5, StatName.DOOM))`` for a spell that costs Doom and not Reason anymore.

    :param impacts: What happens instead
    :type impacts: :class:`Impact`
    """
    def __init__(self, *impacts:Impact):
        self.impacts = impacts

    def __call__(self, state) -> None:
        state.context.cancelled = True
        for impact in self.impacts:
            impact.apply(state)

    def __deepcopy__(self, memo):
        return self


class Changes:
    """
    An effect made of impacts, applied in order. It is used wherever an effect is asked for (ex : ``use_effect``), but unlike an
    ordinary function, what it changes can be read before it happens (see :func:`expected_changes`).

    Ex : ``Changes(stat_change(-2, StatName.REA), stat_change(1, StatName.STA))``.

    :param impacts: The impacts
    :type impacts: :class:`Impact`
    """
    def __init__(self, *impacts:Impact):
        self.impacts = impacts

    def __call__(self, state) -> None:
        for impact in self.impacts:
            impact.apply(state)

    def __deepcopy__(self, memo):
        """Returns the effect itself : it never changes. Like this, the action of a copied item is still equal to the original."""
        return self

    def expected(self, state) -> dict[str, float]:
        """Returns what the effect is expected to change (see :func:`expected_changes`).

        :rtype: dict[str, float]
        """
        return expected_changes(self.impacts, state)


def draw_impacts(impacts:list, state) -> list[Impact]:
    """Draws everything random in impacts, without applying them, so that the player is told what really happens and not what could
    happen. Ex : ``+1 one of Camera, Map`` becomes ``+1 Camera``, and ``-2 to -1 REA`` becomes ``-2 REA``.

    :param impacts: The impacts
    :type impacts: list[:class:`Impact`]

    :param state: The game state of the run
    :type state: :class:`environment.gamestate.GameState`

    :return: The impacts to tell and to apply
    :rtype: list[:class:`Impact`]
    """
    drawn = []
    for impact in impacts:
        if impact.draw is not None:
            drawn += impact.draw(state)
        elif isinstance(impact.amount, Range):
            drawn.append(replace(impact, amount=impact.amount.draw(state.event_rng)))
        else:
            drawn.append(impact)
    return drawn


def with_changes(text:str, impacts:list) -> str:
    """Returns a text followed by the changes the player is told about. Ex : ``You rest. (+3 STA, +3 REA)``.

    :param text: The text
    :type text: str

    :param impacts: The changes. Those without a name aren't told
    :type impacts: list[:class:`Impact`]

    :rtype: str
    """
    told = [impact.describe() for impact in impacts if impact.describe()]
    return f"{text} ({', '.join(told)})" if told else text


def stat_change(amount:int, stat:StatName, source:str|None = None) -> Impact:
    """Creates an impact changing a current stat of the character (see
    :meth:`environment.gamestate.GameState.change_stat`). Ex : ``stat_change(-4, StatName.REA)``.

    :param amount: Amount added to the stat (negative to remove)
    :type amount: int

    :param stat: The stat changed
    :type stat: :class:`environment.types.StatName`

    :param source: Where the change comes from (ex : ``"rest"``), so that a status can only modify these changes. None if
        it doesn't matter. Defaults to None.
    :type source: str, optional

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.change_stat(stat, amount, source), amount, stat.value,
                  lambda state, amount: state.expected_stat_change(stat, amount, source))


def exp_change(amount:int) -> Impact:
    """Creates an impact changing the experience of the character, never below 0 (see
    :meth:`environment.gamestate.GameState.change_exp`). Ex : ``exp_change(-15)``.

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.change_exp(amount), amount, "EXP")


def faith_change(amount:int) -> Impact:
    """Creates an impact changing the faith of the character (see :meth:`environment.gamestate.GameState.change_faith`). Nothing
    happens to a character that doesn't have this stat.

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.change_faith(amount), amount, "FAITH",
                  lambda state, amount: {"FAITH": amount} if state.character.faith is not None else {})


def funds_change(amount:int) -> Impact:
    """Creates an impact changing the funds of the character, never below 0. Ex : ``funds_change(5)``.

    :rtype: :class:`Impact`
    """
    def change(state, amount):
        state.character.funds = max(0, state.character.funds + amount)
    return Impact(change, amount, "FND")


def deal_damage(amount, target:Callable|None = None) -> Impact:
    """Creates an impact hurting an enemy of the battle, which always hits (see
    :meth:`environment.battle.BattleState.damage`). Ex : ``deal_damage(5)``.

    :param amount: Damage dealt, or a function receiving the game state
    :type amount: int | :class:`Range` | Callable[[:class:`environment.gamestate.GameState`], int]

    :param target: Function receiving the game state and returning the enemy hurt. None for the target chosen by the player.
        Defaults to None.
    :type target: Callable, optional

    :rtype: :class:`Impact`
    """
    def change(state, amount):
        state.battle.damage(state, target(state) if target is not None else state.battle.target, amount)
    return Impact(change, amount, DAMAGE)


def threat_change(location, amount:int) -> Impact:
    """Creates an impact changing the threat level of a location for the rest of the run (see
    :meth:`environment.gamestate.GameState.change_threat`). Ex : ``threat_change(HOSPITAL, 1)``.

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.change_threat(location, amount), amount, f"threat of {location.name}")


LONGEST_LIST = 8
"""Number of names shown for an object drawn from a list. A longer list is only told as "random item", "random curse"..."""

def object_change(obj, amount:int) -> Impact:
    """Creates an impact giving or removing an object (item, ally, curse, injury, spell).

    Ex : ``object_change(knife, 1)`` gives a knife, ``object_change(curse, -1)`` removes the curse,
    ``object_change([knife, bat, amulet], 1)`` gives one of the three at random.

    Gaining gives a copy of the object, since a scene can be played several times. Losing removes this very object if the
    character has it, otherwise the objects of the character with the same class and the same name. Applying it raises a ValueError if the character has fewer of them
    than the number to lose.

    :param obj: The object gained or lost. With a list, each object gained is drawn from it with ``state.event_rng`` (the
        same seed gives the same reward)
    :type obj: :class:`environment.status.Status` | list[:class:`environment.status.Status`]

    :param amount: Number of objects gained (positive) or lost (negative)
    :type amount: int

    :rtype: :class:`Impact`

    :raises ValueError: If the list is empty, or if an object drawn from a list is to be lost
    """
    if isinstance(obj, (list, tuple)):
        if not obj or amount < 0:
            raise ValueError("object_change error : a random object needs a list that isn't empty, and can only be gained")
        # A long list would fill the screen
        pool, name = tuple(obj), ("one of " + ", ".join(possible.name for possible in obj) if len(obj) <= LONGEST_LIST
                                  else f"random {type(obj[0]).__name__.lower()}")
    else:
        pool, name = None, obj.name

    def change(state, amount):
        if amount > 0:
            for _ in range(amount):
                gained = copy.deepcopy(state.event_rng.choice(pool) if pool else obj)
                if pool:
                    # Nothing else tells it, when it doesn't come from a scene (ex : an item used)
                    state.log.append(f"Gets {gained.name}")
                state.gain(gained)
            return
        if amount == -1 and state.character.has(obj):
            state.character.remove(obj)
            return
        same = [owned for owned in state.character.owned() if type(owned) is type(obj) and owned.name == obj.name]
        if len(same) < -amount:
            raise ValueError(f"The character has {len(same)} \"{obj.name}\", it can't lose {-amount}")
        for owned in same[:-amount]:
            state.character.remove(owned)

    def draw(state):
        return [object_change(state.event_rng.choice(pool), 1) for _ in range(amount)]

    return Impact(change, amount, name, draw=draw if pool else None)


def start_event(events:list) -> Impact:
    """Creates an impact that launches another event, right after the scene that has it : the choices of its first scene are
    the next ones. It is for the events that no place gives by itself (ex : those of another world).

    :param events: The possible events, one of them is drawn with ``state.event_rng``
    :type events: list[:class:`environment.event.Event`]

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.event_rng.choice(events).start.apply(state))


def end_mystery(ending:str) -> Impact:
    """Creates an impact ending the current mystery (see :meth:`environment.gamestate.GameState.finish_mystery`).
    Ex : ``end_mystery("A")``.

    :param ending: The ending reached
    :type ending: str

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.finish_mystery(ending), name=f"Ending {ending}")


def start_battle(enemies:list, victory = None, instant_death:bool = False, escape = None) -> Impact:
    """Creates an impact starting a battle (see :meth:`environment.gamestate.GameState.start_battle`). It should be the last
    impact of its scene. Ex : ::

        Scene("A bear comes out of the woods !", [start_battle([bear], victory=Scene("It runs away.", [exp_change(5)]))])

    :param enemies: Enemies met, as models
    :type enemies: list[:class:`environment.enemies.Enemy`]

    :param victory: Scene that follows the battle in the event. None if the event ends with it. Defaults to None.
    :type victory: :class:`environment.event.Scene`, optional

    :param instant_death: True if reaching 0 Stamina or Reason always kills in this battle. Defaults to False.
    :type instant_death: bool, optional

    :param escape: Scene that follows if the character runs away. None if the event then ends. Defaults to None.
    :type escape: :class:`environment.event.Scene`, optional

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.start_battle(enemies, victory, instant_death, escape),
                  name="Fight : " + ", ".join(enemy.name for enemy in enemies))
