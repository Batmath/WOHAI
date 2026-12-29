"""The gods sleeping under Hollowmere : one of them is drawn for each run, and its rule lasts the whole run."""
from environment.conditions import God
from environment.modifiers import Changes, ContextChange, exp_change, funds_change, object_change
from environment.status import Rule
from environment.types import StatName, Trigger
from sample_game.spells import SPELLS
from sample_game.statuses import BORROWED_SHADOW, NO_FLEEING
from sample_game.tools import casting, change, collect, resting

DROWNED_CHOIR = God("The Drowned Choir", tags={NO_FLEEING}, description="you can't flee from a fight")

ASH_MOTHER = God("The Ash Mother", rules=[Rule(Trigger.ON_BATTLE_END, change(2, StatName.DOOM))],
                 description="+2 DOOM after each fight won")

LANTERN_SAINT = God("The Lantern Saint", start_impacts=[object_change(SPELLS, 1)],
                    rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(-1), casting)],
                    description="you start with a random spell, but each spell costs 1 more REA")

PATIENT_ROOT = God("The Patient Root", start_impacts=[funds_change(2)], rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(-1), resting)],
                   description="you start with 2 more funds, but resting gives 1 less STA and REA")

WEAVER_OF_HOURS = God("The Weaver of Hours", start_impacts=[object_change(BORROWED_SHADOW, 1)], rules=[Rule(Trigger.ON_MYSTERY_END, Changes(exp_change(15)))],
                      description="you start with a curse, but each mystery gives 15 more EXP")

GODS = collect(globals(), God)
