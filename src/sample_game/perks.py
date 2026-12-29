"""Perks of Hollowmere : three are offered at each level, and some only belong to one character."""
from environment.conditions import Perk
from environment.modifiers import Changes, ContextChange, exp_change, funds_change, object_change, stat_change
from environment.passives import (ActionTimeBonus, AttackDamageBonus, CheckModifier, HitChanceBonus, InventoryBonus, MaxStatBonus, StatBonus,
                                  ThrowDamageBonus)
from environment.status import Rule
from environment.types import BLACK_MARKET, FAST_HANDS, IGNORE_THREAT, ActionCategory, EnemyType, StatName, Trigger
from sample_game.spells import SPELLS
from sample_game.statuses import ALLIES
from sample_game.tools import buying, casting, change, collect, hit_by_enemy, resting

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def _against(*types):
    return lambda state, action: state.battle.target.enemy_type in types

BROAD_SHOULDERS = Perk("Broad shoulders", passives=[MaxStatBonus(3, STA)])
NIGHT_OWL = Perk("Night owl", passives=[MaxStatBonus(3, REA)])
QUICK_HANDS = Perk("Quick hands", passives=[StatBonus(1, StatName.DEX)], tags={FAST_HANDS}, description="you can change weapons during a fight")
PACK_MULE = Perk("Pack mule", passives=[InventoryBonus(1)])
LOCAL_FRIEND = Perk("Local friend", rules=[Rule(Trigger.ON_MYSTERY_END, Changes(funds_change(2)))], description="+2 funds at the end of each mystery")
KNOWN_FACE = Perk("Known face", passives=[StatBonus(2, StatName.CHA)])
WELL_READ = Perk("Well read", passives=[StatBonus(2, StatName.KNW)])
SHARP_EYES = Perk("Sharp eyes", passives=[StatBonus(1, StatName.PER), HitChanceBonus(5)])
HEAVY_HANDED = Perk("Heavy handed", passives=[AttackDamageBonus(1)])
IRON_LUNGS = Perk("Iron lungs", passives=[ActionTimeBonus(-10, ActionCategory.OFFENSIVE)])
CHOIR_VOICE = Perk("Choir voice", passives=[ActionTimeBonus(-25, ActionCategory.SPIRITUAL)])
GRAVEDIGGER = Perk("Gravedigger", passives=[AttackDamageBonus(2, _against(EnemyType.UNDEAD, EnemyType.VAMPIRE))], description="against the undead and the vampires")
GOOD_ARM = Perk("Good arm", passives=[ThrowDamageBonus(2)])
STEADY_HEART = Perk("Steady heart", passives=[CheckModifier(-1)])
HAGGLER = Perk("Haggler", rules=[Rule(Trigger.BEFORE_PRICE, ContextChange(-1), buying)], description="everything costs 1 less in the shops")
SMUGGLERS_WORD = Perk("Smugglers' word", tags={BLACK_MARKET}, description="the shops show you what they hide, and buy anything")
DEEP_SLEEPER = Perk("Deep sleeper", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(1), resting)], description="resting gives 1 more STA and REA")
SHORTCUTS = Perk("Shortcuts", tags={IGNORE_THREAT}, description="the threat of the places doesn't change anything for you")
LEATHER_SKIN = Perk("Leather skin", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(1), lambda state: hit_by_enemy(state) and state.context.amount <= -3)],
                    description="enemies dealing 3 or more deal 1 less")
CURIOUS = Perk("Curious", rules=[Rule(Trigger.ON_BATTLE_END, Changes(exp_change(4)))], description="+4 EXP after each fight won")

# Applied once, then forgotten
OLD_PRAYER = Perk("Old prayer", instant=True, gain_impacts=[object_change(SPELLS, 1)])
COMPANY = Perk("Good company", instant=True, gain_impacts=[object_change(ALLIES, 1)])
QUIET_NIGHT = Perk("Quiet night", instant=True, gain_impacts=[stat_change(-8, DOOM)])

# --- For one character : specific_character is the name of the character ---

FIFTY_ADDRESSES = Perk("Fifty addresses", specific_character="Courier", rules=[Rule(Trigger.ON_VISIT, change(-1, DOOM), lambda state: state.event_rng.random() < 0.15)],
                       description="going somewhere sometimes gives -1 DOOM")
LAST_CART = Perk("The last cart", specific_character="Miner", passives=[MaxStatBonus(4, STA), StatBonus(-1, StatName.DEX)])
HOMEWORK = Perk("Homework", specific_character="Schoolteacher", rules=[Rule(Trigger.ON_MYSTERY_END, Changes(exp_change(15)))],
                description="+15 EXP at the end of each mystery")
ONE_SHOT = Perk("One shot", specific_character="Poacher", passives=[StatBonus(2, StatName.PER)])
SECOND_VOICE = Perk("Second voice", specific_character="Novice", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(1), lambda state: casting(state) and state.context.amount <= -2)],
                    description="your spells cost 1 less REA, never less than 1")

PERKS = collect(globals(), Perk)
SECOND_WIND = Perk("Second wind", instant=True, gain_impacts=[stat_change(2, STA), stat_change(2, REA)])
"""Offered when there aren't enough other perks left."""
