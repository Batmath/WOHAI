"""Items and weapons of Hollowmere. A character has three slots : A (the weapon), B (what is carried) and C (what is worn)."""
from environment.items import Item, Weapon
from environment.modifiers import Changes, ContextChange, Impact, exp_change, object_change, stat_change
from environment.passives import (ActionTimeBonus, GrantedAction, HitChanceBonus, InventoryBonus, MaxStatBonus, StatBonus, ThrowDamageBonus)
from environment.status import Rule
from environment.types import ILLICIT, SHOWS_CHECKS, ActionCategory, DamageType, PassiveScope, StatName, Trigger
from sample_game.actions import RING_HAND_BELL
from sample_game.spells import SPELLS
from sample_game.statuses import cure, minor_injuries
from sample_game.tools import change, collect, hit_by_enemy, special

STR, DEX, PER, KNW, CHA, LCK = StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA, StatName.LCK
STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM
SHARP, BLUNT, FIREARM, BURNING, MAGIC = DamageType


def _food(name:str, price:int, effect, description:str, **more) -> Item:
    """Something used once, in or out of a fight."""
    return Item(name, sell_price=price, usable=True, usable_combat=True, use_effect=effect, consume_chance=1, description=description, **more)

def _load(state, amount):
    state.character.bullets += amount


# --- Used once ---

CANDLE_STUB = Item("Candle stub", sell_price=0, throw_damage=1, description="what is left of a vigil candle")
EMPTY_FLASK = Item("Empty flask", sell_price=0, throw_damage=2, description="it can be filled at the inn")
VIGIL_CANDLE = _food("Vigil candle", 1, change(2, REA), "+2 REA, leaves a stub", consume_effect=object_change(CANDLE_STUB, 1).apply)
SMELLING_HERBS = _food("Bundle of herbs", 1, change(3, STA), "+3 STA")
BLACK_BREAD = _food("Black bread", 0, change(1, STA), "+1 STA")
HONEY_JAR = _food("Jar of honey", 1, Changes(stat_change(2, STA), stat_change(1, REA)), "+2 STA, +1 REA")
CHAPEL_WATER = _food("Chapel water", 1, change(3, REA), "+3 REA, leaves a flask", consume_effect=object_change(EMPTY_FLASK, 1).apply)
MINERS_BRANDY = _food("Miner's brandy", 1, Changes(stat_change(4, REA), stat_change(-1, STA)), "+4 REA, -1 STA", throw_damage=2)
BITTER_TONIC = _food("Bitter tonic", 2, Changes(stat_change(6, STA), stat_change(2, DOOM)), "+6 STA, +2 DOOM")
LINEN_STRIPS = Item("Linen strips", sell_price=1, usable=True, consume_chance=1, use_condition=lambda state: bool(minor_injuries(state)),
                    use_effect=Changes(special(lambda state: cure(minor_injuries(state)[0]).apply(state), "a minor injury healed")),
                    description="heals a minor injury")
OLD_DIARY = Item("Someone's diary", sell_price=1, usable=True, consume_chance=1, use_effect=Changes(exp_change(12)), description="+12 EXP")
HYMN_SHEET = Item("Torn hymn sheet", sell_price=1, usable=True, consume_chance=1, use_effect=Changes(object_change(SPELLS, 1), stat_change(-1, REA)),
                  description="a random spell, -1 REA")
DRIED_MOTH = Item("Dried moth", sell_price=0, usable=True, consume_chance=1, use_effect=change(-3, DOOM), description="-3 DOOM")
LEAD_SHOT = Item("Pouch of lead shot", sell_price=1, usable=True, usable_combat=True, consume_chance=1, use_effect=Changes(Impact(_load, 3, "bullets")),
                 description="+3 bullets")

# --- To throw, or to sell ---

LAMP_OIL = Item("Flask of lamp oil", sell_price=1, throw_damage=7, description="burns whatever it hits")
GRAVE_SALT = Item("Grave salt", sell_price=1, throw_damage=6, description="even the dead feel it")
BELL_CLAPPER = Item("Bell clapper", sell_price=3, throw_damage=4, description="heavy, and still warm")
SILVER_SPOONS = Item("Silver spoons", sell_price=3, description="someone's initials were scratched off")
CONTRABAND = Item("Sealed crate", sell_price=5, tags={ILLICIT}, description="nobody honest would buy it")
SILVER_THREAD = Item("Silver thread", discardable=False, description="cut from the first loom of the mill")

# --- Slot B : carried ---

MINER_LAMP = Item("Miner's lamp", slot="B", sell_price=2, passives=[StatBonus(1, PER)])
SATCHEL = Item("Leather satchel", slot="B", sell_price=1, passives=[InventoryBonus(2)])
SPYGLASS = Item("Brass spyglass", slot="B", sell_price=2, passives=[HitChanceBonus(10)])
HAND_BELL = Item("Hand bell", slot="B", sell_price=2, passives=[GrantedAction(RING_HAND_BELL)])
OILSKIN_COAT = Item("Oilskin coat", slot="B", sell_price=2, rules=[Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(1),
                    lambda state: hit_by_enemy(state) and state.context.stat is STA and state.context.amount <= -2)],
                    description="enemies dealing 2 or more STA deal 1 less")
FIELD_BOOK = Item("Field book", slot="B", sell_price=2, passives=[StatBonus(1, KNW)], rules=[Rule(Trigger.ON_MYSTERY_END, Changes(exp_change(5)))],
                  description="+5 EXP at the end of each mystery")
SLING = Item("Shepherd's sling", slot="B", sell_price=1, passives=[ThrowDamageBonus(2)])

# --- Slot C : worn ---

LOCKET = Item("Tarnished locket", slot="C", sell_price=2, passives=[StatBonus(1, CHA), MaxStatBonus(1, REA)])
WORK_GLOVES = Item("Work gloves", slot="C", sell_price=1, passives=[StatBonus(1, STR)])
PRAYER_CORD = Item("Knotted prayer cord", slot="C", sell_price=2, passives=[ActionTimeBonus(-20, ActionCategory.SPIRITUAL)])
CRACKED_LENS = Item("Cracked lens", slot="C", sell_price=2, tags={SHOWS_CHECKS}, description="shows which stat a choice depends on")
NAIL_CHARM = Item("Crooked nail charm", slot="C", sell_price=1, passives=[MaxStatBonus(2, STA)])
MOURNING_VEIL = Item("Mourning veil", slot="C", sell_price=2, passives=[StatBonus(2, CHA)], worn_impacts=[stat_change(-1, REA)],
                     description="-1 REA when you put it on")

# Works in the inventory
HORSESHOE = Item("Bent horseshoe", sell_price=1, throw_damage=2, passives=[StatBonus(1, LCK)], passive_scope=PassiveScope.CARRIED)

# --- Weapons : Weapon(name, damage, type, stat, hands), then the chance to hit and the time of an attack ---

PICKAXE = Weapon("Pickaxe", 6, SHARP, STR, 2, hit_chance=65, speed=105, sell_price=2, throw_damage=3)
WALKING_STICK = Weapon("Walking stick", 3, BLUNT, DEX, 1, hit_chance=80, speed=70, sell_price=1, throw_damage=2)
GUTTING_KNIFE = Weapon("Gutting knife", 3, SHARP, DEX, 1, hit_chance=80, speed=60, sell_price=1, throw_damage=3, fast_equip=True)
BOAT_HOOK = Weapon("Boat hook", 4, SHARP, DEX, 2, hit_chance=75, speed=80, sell_price=1, throw_damage=3)
COAL_SPADE = Weapon("Coal spade", 5, BLUNT, STR, 2, hit_chance=70, speed=90, sell_price=1, throw_damage=2)
FOUNDRY_HAMMER = Weapon("Foundry hammer", 8, BLUNT, STR, 2, hit_chance=65, speed=120, sell_price=3, throw_damage=4)
RUSTED_SABRE = Weapon("Rusted sabre", 5, SHARP, DEX, 1, hit_chance=70, speed=80, sell_price=2, throw_damage=2)
LAMPLIGHTER_POLE = Weapon("Lamplighter's pole", 4, BURNING, PER, 2, hit_chance=75, speed=85, sell_price=2, throw_damage=2)
TUNING_FORK = Weapon("Bell founder's fork", 4, MAGIC, KNW, 1, hit_chance=80, speed=80, sell_price=3, throw_damage=1)
CHAIR_LEG = Weapon("Chair leg", 3, BLUNT, STR, 1, hit_chance=65, speed=80, sell_price=0, throw_damage=3)
BROKEN_LANTERN = Weapon("Broken lantern", 3, SHARP, DEX, 1, hit_chance=70, speed=75, sell_price=0, throw_damage=4)
FLARE_PISTOL = Weapon("Flare pistol", 2, BURNING, PER, 1, hit_chance=70, speed=90, firing_damage=8, firing_damage_stat=PER, sell_price=3)
FOWLING_GUN = Weapon("Fowling gun", 3, FIREARM, PER, 2, hit_chance=75, speed=95, firing_damage=12, firing_damage_stat=PER, sell_price=4)

ITEMS = collect(globals(), Item)
"""Everything above, weapons included (a weapon is an item)."""
