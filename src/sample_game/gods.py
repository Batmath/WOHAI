"""The gods sleeping under Hollowmere : one of them is drawn for each run, and its rule lasts the whole run."""
from environment.conditions import God, Spell
from environment.modifiers import object_change
from environment.status import Rule
from environment.types import StatName, Trigger
from sample_game.actions import NO_FLEEING
from sample_game.things import EMBER, STILLNESS
from sample_game.tools import change, collect

DROWNED_CHOIR = God("The Drowned Choir", tags={NO_FLEEING}, description="you can't flee from a fight")

ASH_MOTHER = God("The Ash Mother", rules=[Rule(Trigger.ON_BATTLE_END, change(2, StatName.DOOM))],
                 description="+2 DOOM after each fight won")

LANTERN_SAINT = God("The Lantern Saint", start_impacts=[object_change([EMBER, STILLNESS], 1)],
                    rules=[Rule(Trigger.ON_USE, change(-1, StatName.REA), lambda state: isinstance(state.context.obj, Spell))],
                    description="you start with a random spell, but each spell costs 1 more REA")

GODS = collect(globals(), God)
