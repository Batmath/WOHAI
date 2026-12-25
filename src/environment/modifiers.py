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
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from environment.types import StatName

if TYPE_CHECKING:
    # Only read by type checkers : environment.gamestate imports modules that import this one
    from environment.gamestate import GameState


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
        mystery). Defaults to 0.
    :type amount: int, optional

    :param name: What changes, shown to the player and in the logs (ex : ``"REA"``). Empty if there is nothing to
        tell the player (ex : remembering that something was done). Defaults to an empty string.
    :type name: str, optional
    """
    change: Callable[["GameState", int], None] = field(compare=False)
    amount: int = 0
    name: str = ""

    def apply(self, state) -> None:
        """Makes the change in the game state given.

        :param state: The game state of the run
        :type state: :class:`environment.gamestate.GameState`
        """
        self.change(state, self.amount)

    def describe(self) -> str:
        """Returns the signed amount and what changes, or only the name if there is no amount.

        :return: Ex : ``-4 REA``, ``+1 Knife``, ``Ending A``
        :rtype: str
        """
        return f"{self.amount:+d} {self.name}" if self.amount and self.name else self.name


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
    return Impact(lambda state, amount: state.change_stat(stat, amount, source), amount, stat.value)


def exp_change(amount:int) -> Impact:
    """Creates an impact changing the experience of the character, never below 0 (see
    :meth:`environment.gamestate.GameState.change_exp`). Ex : ``exp_change(-15)``.

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.change_exp(amount), amount, "EXP")


def funds_change(amount:int) -> Impact:
    """Creates an impact changing the funds of the character, never below 0. Ex : ``funds_change(5)``.

    :rtype: :class:`Impact`
    """
    def change(state, amount):
        state.character.funds = max(0, state.character.funds + amount)
    return Impact(change, amount, "FND")


def threat_change(location, amount:int) -> Impact:
    """Creates an impact changing the threat level of a location for the rest of the run (see
    :meth:`environment.gamestate.GameState.change_threat`). Ex : ``threat_change(HOSPITAL, 1)``.

    :rtype: :class:`Impact`
    """
    return Impact(lambda state, amount: state.change_threat(location, amount), amount, f"threat of {location.name}")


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
        pool, name = tuple(obj), "one of " + ", ".join(possible.name for possible in obj)
    else:
        pool, name = None, obj.name

    def change(state, amount):
        if amount > 0:
            for _ in range(amount):
                gained = copy.deepcopy(state.event_rng.choice(pool) if pool else obj)
                if pool:
                    # The scene only told what it could be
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
    return Impact(change, amount, name)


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
