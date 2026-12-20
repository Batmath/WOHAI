"""Items, weapons, statuses, allies, spells and perks of Hollowmere."""
from environment.conditions import Ally, Curse, Injury, Perk, Spell
from environment.items import Item, Weapon
from environment.modifiers import funds_change, object_change, stat_change
from environment.passives import InventoryBonus, MaxStatBonus, MaxStatPercentBonus, StatBonus
from environment.status import Rule, Status
from environment.types import DamageType, StatName, Trigger
from sample_game.tools import change, collect

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM

# --- Items ---

CANDLE_STUB = Item("Candle stub", sell_price=0, throw_damage=1, description="what is left of a vigil candle")
VIGIL_CANDLE = Item("Vigil candle", sell_price=1, usable=True, usable_combat=True, use_effect=change(2, REA), consume_chance=1,
                    consume_effect=object_change(CANDLE_STUB, 1).apply, description="+2 REA, leaves a stub")
SMELLING_HERBS = Item("Bundle of herbs", sell_price=1, usable=True, usable_combat=True, use_effect=change(3, STA), consume_chance=1,
                      description="+3 STA")
MINER_LAMP = Item("Miner's lamp", slot="B", sell_price=2, passives=[StatBonus(1, StatName.PER)])
SATCHEL = Item("Leather satchel", slot="B", sell_price=1, passives=[InventoryBonus(2)])
BELL_CLAPPER = Item("Bell clapper", sell_price=3, throw_damage=4, description="heavy, and still warm")
LOCKET = Item("Tarnished locket", slot="C", sell_price=2, passives=[StatBonus(1, StatName.CHA), MaxStatBonus(1, REA)])

PICKAXE = Weapon("Pickaxe", 5, DamageType.SHARP, StatName.STR, 2, hit_chance=60, speed=110, sell_price=2, throw_damage=3)
WALKING_STICK = Weapon("Walking stick", 3, DamageType.BLUNT, StatName.DEX, 1, hit_chance=80, speed=70, sell_price=1, throw_damage=2)
FLARE_PISTOL = Weapon("Flare pistol", 1, DamageType.FIRE, StatName.PER, 1, hit_chance=70, speed=90, firing_damage=6,
                      firing_damage_stat=StatName.PER, sell_price=3)

ITEMS = collect(globals(), Item)

# --- Injuries and curses ---

BRUISED_RIBS = Injury(1, "Bruised ribs", passives=[MaxStatPercentBonus(-10, STA)], heal_price=1)
COAL_LUNG = Injury(2, "Coal lung", rules=[Rule(Trigger.ON_INVESTIGATION, change(-1, STA))], heal_price=2,
                   description="-1 STA at each investigation")
BELL_IN_THE_HEAD = Curse("Bell in the head", rules=[Rule(Trigger.ON_BATTLE_START, change(-1, REA))],
                         description="-1 REA at the start of each fight")
SALT_TONGUE = Curse("Salt tongue", passives=[StatBonus(-2, StatName.CHA)])

# --- Allies ---

STRAY_CAT = Ally("Soot-black cat", rules=[Rule(Trigger.ON_MYSTERY_END, change(2, REA))], tags={"ANIMAL"},
                 description="+2 REA at the end of each mystery")
OLD_MINER = Ally("Retired miner", passives=[StatBonus(1, StatName.STR)], tags={"HUMAN"})

# --- Spells ---

EMBER = Spell("Ember", use_effect=lambda state: state.battle.damage(state, state.battle.target, 4), reason_cost=2,
              use_condition=lambda state: state.battle is not None, description="4 damage to your target")
STILLNESS = Spell("Stillness", use_effect=change(3, STA), reason_cost=2, description="+3 STA")

# --- Perks ---

BROAD_SHOULDERS = Perk("Broad shoulders", passives=[MaxStatBonus(3, STA)])
NIGHT_OWL = Perk("Night owl", passives=[MaxStatBonus(3, REA)])
QUICK_HANDS = Perk("Quick hands", passives=[StatBonus(1, StatName.DEX)])
PACK_MULE = Perk("Pack mule", passives=[InventoryBonus(1)])
LOCAL_FRIEND = Perk("Local friend", rules=[Rule(Trigger.ON_MYSTERY_END, funds_change(2).apply)],
                    description="+2 funds at the end of each mystery")
PERKS = collect(globals(), Perk)
SECOND_WIND = Perk("Second wind", instant=True, gain_impacts=[stat_change(2, STA), stat_change(2, REA)])

# --- Town statuses ---

FOG = Status("Thick fog", rules=[Rule(Trigger.ON_INVESTIGATION, change(1, DOOM))], description="+1 DOOM at each investigation")
CURFEW = Status("Curfew", description="prices raised by 1 in the shops", rules=[
    Rule(Trigger.BEFORE_PRICE, lambda state: setattr(state.context, "amount", state.context.amount + 1),
         lambda state: state.context.kind == "buy")])
TOWN_EFFECTS = [FOG, CURFEW]
