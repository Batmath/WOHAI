"""The town of Hollowmere : 6 places to investigate, their sub-locations, and the rooms of the inn."""
from environment.event import Choice, Scene
from environment.location import Location, ShopLocation
from environment.modifiers import Impact, exp_change, funds_change, object_change, stat_change
from environment.types import StatName, ThreatLevel
from sample_game import events
from sample_game.things import (BELL_CLAPPER, CANDLE_STUB, EMBER, LOCKET, MINER_LAMP, SATCHEL, SMELLING_HERBS, STILLNESS,
                                VIGIL_CANDLE, WALKING_STICK, PICKAXE)

DOOM = StatName.DOOM
INVESTIGATION = [stat_change(1, DOOM)]


# --- Where the character lives ---

def _nap_once(state) -> bool:
    return "napped" not in state.mystery_flags

INN_ROOM = Location(name="Room at the inn", investigable=False, has_storage=True, actions=[
    Choice("Short nap", Scene("You wake up before the bell.", [stat_change(1, StatName.STA), stat_change(1, StatName.REA),
                                                                Impact(lambda state, amount: state.mystery_flags.add("napped"))]),
           condition=_nap_once, tells_outcome=True)])
"""Where the character is between two mysteries : a free nap once, the storage, and the choice of the next mystery."""

def _innkeeper(state, amount):
    state.change_stat(StatName.STA, 3)
    state.change_stat(StatName.REA, 3)

INN = Location(name="The inn", investigable=False, single_action=True, actions=[
    Choice("Sleep a few hours (+3 STA, +3 REA)", Scene("The bell keeps you awake for a while.", [Impact(_innkeeper)]), cost=[stat_change(3, DOOM)]),
    Choice("Do odd jobs (+1 FND)", Scene("The innkeeper pays in coins and gossip.", [funds_change(1), exp_change(2)]), cost=[stat_change(2, DOOM)])])
"""Where the character goes during a mystery to rest or to earn a little money : one action, then out."""


# --- Market square ---

GENERAL_STORE = ShopLocation([(VIGIL_CANDLE, 1), (SMELLING_HERBS, 2), (SATCHEL, 2), (MINER_LAMP, 3), (WALKING_STICK, 2), (PICKAXE, 3)],
                             offer_size=4, discount_items=[CANDLE_STUB], name="General store", visit_cost=[stat_change(3, DOOM)])
APOTHECARY = Location(name="Apothecary", investigable=False, actions=lambda state: [
    Choice(f"Treat {injury.name}", Scene("It stings.", [object_change(injury, -1)]), cost=[funds_change(-injury.heal_price)],
           condition=lambda state, price=injury.heal_price: state.character.funds >= price)
    for injury in state.character.injuries if injury.heal_price is not None])
PAWNBROKER = ShopLocation([(LOCKET, 2), (BELL_CLAPPER, 2)], offer_size=2, name="Pawnbroker", reroll_doom=None, hidden_item=False)
MARKET = Location(events.MARKET, name="Market square", sub_locations=[GENERAL_STORE, APOTHECARY, PAWNBROKER],
                  default_sub_locations=[GENERAL_STORE, APOTHECARY], visit_cost=INVESTIGATION)

# --- Old mine ---

MINE = Location(events.MINE, name="Old mine", visit_cost=INVESTIGATION, threat=ThreatLevel.DANGEROUS)

# --- Chapel ---

CHAPEL = Location(events.CHAPEL, name="Chapel", visit_cost=INVESTIGATION, threat=ThreatLevel.LOW)

# --- Docks ---

DOCKS = Location(events.DOCKS, name="Docks", visit_cost=INVESTIGATION)

# --- Archive ---

READING_ROOM = Location(name="Reading room", investigable=False, action_required=True, actions=[
    Choice("Copy old prayers", Scene("Some of them still work.", [object_change([EMBER, STILLNESS], 1)]), cost=[stat_change(3, DOOM)]),
    Choice("Read the town records", Scene("You take notes.", [exp_change(5)]), cost=[stat_change(2, DOOM)])])
ARCHIVE = Location(events.ARCHIVE, name="Town archive", sub_locations=[READING_ROOM], visit_cost=INVESTIGATION)

# --- Hollow woods ---

WOODS = Location(events.WOODS, name="Hollow woods", visit_cost=INVESTIGATION, threat=ThreatLevel.LOW)

TOWN = [INN, MARKET, MINE, CHAPEL, DOCKS, ARCHIVE, WOODS]
"""The places of the town, with the inn where the character rests (it isn't investigated)."""


# --- Places only reached during a mystery ---

GALLERIES = Location(name="Flooded galleries", enclosed=True, sub_locations=[
    Location(name=name, single_visit=True, visit_cost=INVESTIGATION)
    for name in ("North gallery", "Pump room", "Old chapel of the miners", "Collapsed shaft", "Ore chute", "Foreman's office")])
BELFRY = Location(name="Belfry")
