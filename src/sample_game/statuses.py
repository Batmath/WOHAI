"""Injuries, curses, allies, and what happens to the town of Hollowmere after each mystery."""
from environment.conditions import Ally, Curse, Injury
from environment.modifiers import Changes, ContextChange, Impact, stat_change
from environment.passives import (ActionTimeBonus, AttackDamageBonus, CheckModifier, HitChanceBonus, InventoryBonus, MaxStatBonus,
                                  MaxStatPercentBonus, StatBonus)
from environment.status import Rule, Status
from environment.types import NO_SPELLS, ActionCategory, StatName, Trigger
from sample_game.tools import buying, change, collect, hit_by_enemy, resting

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM

NO_FLEEING = "NO FLEEING"
"""Tag preventing the character from fleeing a fight (ex : a god)."""


def cure(status) -> Impact:
    """Impact healing an injury or lifting a curse the character has."""
    return Impact(lambda state, amount: state.character.remove(status), -1, status.name)

def minor_injuries(state) -> list[Injury]:
    return [injury for injury in state.character.injuries if injury.severity == 1]


# --- Injuries : Injury(severity, name). The surgeon asks 1 fund for a minor one, 2 for a serious one ---

BRUISED_RIBS = Injury(1, "Bruised ribs", passives=[MaxStatPercentBonus(-10, STA)], heal_price=1)
TWISTED_ANKLE = Injury(1, "Twisted ankle", passives=[StatBonus(-2, StatName.DEX)], heal_price=1)
DUST_IN_THE_EYES = Injury(1, "Dust in the eyes", passives=[StatBonus(-2, StatName.PER)], heal_price=1)
SCALDED_HANDS = Injury(1, "Scalded hands", passives=[HitChanceBonus(-10)], heal_price=1)
SWOLLEN_THROAT = Injury(1, "Swollen throat", tags={NO_SPELLS}, heal_price=1, description="you can't cast spells")
TRAPPED_LEG = Injury(1, "Wire around the leg", tags={NO_FLEEING}, heal_price=1, description="you can't flee from a fight")
COAL_LUNG = Injury(2, "Coal lung", rules=[Rule(Trigger.ON_INVESTIGATION, change(-1, STA))], heal_price=2,
                   description="-1 STA at each investigation")
PINNED_SHOULDER = Injury(2, "Pinned shoulder", passives=[ActionTimeBonus(10)], heal_price=2)
OPEN_GASH = Injury(2, "Open gash", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(-1), hit_by_enemy)], heal_price=2,
                   description="enemies deal 1 more damage")
CRUSHED_FINGERS = Injury(2, "Crushed fingers", passives=[AttackDamageBonus(-1)], heal_price=2)

INJURIES = collect(globals(), Injury)
MINOR_INJURIES = [injury for injury in INJURIES if injury.severity == 1]

# --- Curses : the surgeon can't do anything about them ---

BELL_IN_THE_HEAD = Curse("Bell in the head", rules=[Rule(Trigger.ON_BATTLE_START, change(-1, REA))],
                         description="-1 REA at the start of each fight")
SALT_TONGUE = Curse("Salt tongue", passives=[StatBonus(-2, StatName.CHA)])
BORROWED_SHADOW = Curse("Borrowed shadow", passives=[CheckModifier(1)])
COUNTING = Curse("Counting the steps", passives=[MaxStatPercentBonus(-10, REA)])
MOTH_DREAMS = Curse("Moth dreams", rules=[Rule(Trigger.ON_MYSTERY_END, change(-2, REA))], description="-2 REA at the end of each mystery")
OPEN_HAND = Curse("Open hand", rules=[Rule(Trigger.BEFORE_PRICE, ContextChange(1), buying)], description="everything costs 1 more in the shops")
FORGOTTEN_FACE = Curse("Forgotten face", passives=[StatBonus(1, StatName.KNW), StatBonus(-3, StatName.CHA)])
SLEEPLESS = Curse("Sleepless", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(-1), resting)], description="resting gives 1 less STA and REA")

CURSES = collect(globals(), Curse)

# --- Allies ---

STRAY_CAT = Ally("Soot-black cat", rules=[Rule(Trigger.ON_MYSTERY_END, change(2, REA))], tags={"ANIMAL"},
                 description="+2 REA at the end of each mystery")
OLD_GOAT = Ally("Old goat", passives=[InventoryBonus(1)], tags={"ANIMAL"})
OLD_MINER = Ally("Retired miner", passives=[StatBonus(1, StatName.STR)], tags={"HUMAN"})
APPRENTICE = Ally("Runaway apprentice", passives=[StatBonus(1, StatName.DEX)], tags={"HUMAN"}, kill_effect=change(-2, REA),
                  description="-2 REA if they die")
NIGHT_WATCHMAN = Ally("Night watchman", passives=[HitChanceBonus(10)], tags={"HUMAN"})
BELL_FOUNDER = Ally("Bell founder", passives=[StatBonus(1, StatName.KNW), ActionTimeBonus(-10, ActionCategory.SPIRITUAL)], tags={"HUMAN"})
MIDWIFE = Ally("Midwife", use_effect=Changes(stat_change(4, STA)), use_condition=lambda state: state.battle is None, consume_chance=0.5,
               tags={"HUMAN"}, description="+4 STA, but she can leave after it")

ALLIES = collect(globals(), Ally)

# --- Town statuses : one more after each mystery ---

FOG = Status("Thick fog", rules=[Rule(Trigger.ON_INVESTIGATION, change(1, DOOM), lambda state: state.event_rng.random() < 0.5)],
             description="an investigation can cost 1 more DOOM")
CURFEW = Status("Curfew", description="prices raised by 1 in the shops", rules=[Rule(Trigger.BEFORE_PRICE, ContextChange(1), buying)])
RESTLESS_GRAVES = Status("Restless graves", rules=[Rule(Trigger.ON_BATTLE_START, change(-1, REA))], description="-1 REA at the start of each fight")
COLD_ROOMS = Status("Cold rooms", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(-1), resting)], description="resting gives 1 less STA and REA")
BLACK_RAIN = Status("Black rain", rules=[Rule(Trigger.ON_VISIT, change(-1, STA), lambda state: state.event_rng.random() < 0.25)],
                    description="going out can cost 1 STA")
LOCKED_SHUTTERS = Status("Locked shutters", description="nobody hires you for odd jobs anymore")
TOWN_EFFECTS = [FOG, CURFEW, RESTLESS_GRAVES, COLD_ROOMS, BLACK_RAIN, LOCKED_SHUTTERS]
