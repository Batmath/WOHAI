"""The town of Hollowmere : 8 places to investigate, their sub-locations, and the rooms of the inn."""
from environment.event import Choice, ConditionalChoice, Scene
from environment.location import Location, ShopLocation
from environment.modifiers import Impact, exp_change, funds_change, object_change, stat_change
from environment.types import StatName, ThreatLevel
from sample_game import events
from sample_game.items import (BELL_CLAPPER, BITTER_TONIC, BLACK_BREAD, BOAT_HOOK, CANDLE_STUB, CHAPEL_WATER, COAL_SPADE, DRIED_MOTH, EMPTY_FLASK, FIELD_BOOK,
                               FLARE_PISTOL, FOUNDRY_HAMMER, FOWLING_GUN, GRAVE_SALT, GUTTING_KNIFE, HAND_BELL, HONEY_JAR, HORSESHOE, HYMN_SHEET,
                               LAMP_OIL, LAMPLIGHTER_POLE, LEAD_SHOT, LINEN_STRIPS, LOCKET, MINER_LAMP, MINERS_BRANDY, MOURNING_VEIL, NAIL_CHARM,
                               OILSKIN_COAT, OLD_DIARY, PICKAXE, PRAYER_CORD, RUSTED_SABRE, SATCHEL, SLING, SMELLING_HERBS, SPYGLASS, TUNING_FORK,
                               VIGIL_CANDLE, WALKING_STICK, WORK_GLOVES)
from sample_game.spells import SPELLS
from sample_game.statuses import APPRENTICE, MIDWIFE, NIGHT_WATCHMAN, OLD_GOAT, cure, minor_injuries
from sample_game.tools import can_pay, has, remember, special

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM
INVESTIGATION = [stat_change(1, DOOM)]
"""What an investigation costs."""

FOG_LIMIT = 4
"""From this value, what walks in the fog can be met (see THE_FOG_WALKS in events.py)."""


# --- Where the character lives ---

def _once(flag:str):
    return lambda state: flag not in state.mystery_flags

INN_ROOM = Location(name="Room above the inn", investigable=False, has_storage=True, actions=[
    Choice("Short nap", Scene("You wake up before the bell.", [stat_change(1, STA), stat_change(1, REA), remember("washed")]),
           condition=_once("washed"), tells_outcome=True),
    Choice("Read your notes again", Scene("Something was there from the start.", [exp_change(6), remember("washed")]),
           condition=_once("washed"), tells_outcome=True),
    Choice("Fill a flask at the pump", Scene("The water tastes like metal.", [object_change(EMPTY_FLASK, -1), object_change(CHAPEL_WATER, 1), remember("pump")]),
           condition=lambda state: has(state, EMPTY_FLASK.name) and _once("pump")(state))])
"""Where the character is between two mysteries : one moment to rest or to think, the storage, and the choice of the next mystery."""

def _closer(state, amount):
    state.truly_evil_count += amount

def inn(prep, difficulty) -> Location:
    """Where the character goes during a mystery to rest, to get ready or to earn a little money : one action, then out.

    :param prep: What this character finds when they get ready
    :param difficulty: The difficulty of the run, which changes what the rest gives
    """
    return Location(name="The inn", investigable=False, single_action=True, actions=[
        Choice("Sleep a few hours", Scene("The bell keeps you awake for a while.", [
            stat_change(difficulty.rest, STA, "rest"), stat_change(difficulty.rest, REA, "rest"), Impact(_closer, 1)]), cost=[stat_change(3, DOOM)], tells_outcome=True),
        Choice("Get ready", Scene("You empty your drawers.", [object_change(prep, 1)]), cost=[stat_change(2, DOOM), funds_change(-1)], condition=can_pay(1),
               tells_outcome=True),
        Choice("Do odd jobs", Scene("The innkeeper pays in coins and gossip.", [funds_change(1), exp_change(2)]), cost=[stat_change(2, DOOM)], tells_outcome=True,
               condition=lambda state: not state.has_town_status("Locked shutters"))])


# --- Market square : two of the four are open at once ---

GENERAL_STORE = ShopLocation([(VIGIL_CANDLE, 1), (BLACK_BREAD, 1), (SATCHEL, 2), (MINER_LAMP, 2), (WALKING_STICK, 1), (WORK_GLOVES, 2), (HONEY_JAR, 2),
                              (LAMP_OIL, 2), (SLING, 2), (FIELD_BOOK, 3)],
                             offer_size=5, discount_items=[CANDLE_STUB, EMPTY_FLASK, DRIED_MOTH], name="General store", visit_cost=[stat_change(3, DOOM)])
APOTHECARY = ShopLocation([(SMELLING_HERBS, 2), (BITTER_TONIC, 3), (LINEN_STRIPS, 2), (HONEY_JAR, 2), (CHAPEL_WATER, 2)], offer_size=3, name="Apothecary",
                          visit_cost=[stat_change(2, DOOM)])
PAWNBROKER = ShopLocation([(LOCKET, 2), (BELL_CLAPPER, 2), (SPYGLASS, 3), (RUSTED_SABRE, 3), (HAND_BELL, 3), (HORSESHOE, 1), (MOURNING_VEIL, 2)], offer_size=3,
                          name="Pawnbroker", visit_cost=[stat_change(2, DOOM)], reroll_doom=None, hidden_item=False)

def _watch_house(state) -> list[Choice]:
    """The watch makes a dangerous place safer, and pays for what the character knows."""
    choices = [Choice(f"Ask for a lantern patrol in {place.name}", Scene("Two men with lanterns leave at once.", [
        special(lambda state, place=place: state.change_threat(place, -1), "a safer place")]), cost=[stat_change(1, DOOM)])
        for place in state.locations if place.investigable and state.threat(place) > ThreatLevel.SAFE]
    return choices + [Choice("Tell them what you know", Scene("The captain writes half of it.", [exp_change(-12), funds_change(1)]),
                             condition=lambda state: state.character.exp >= 12, tells_outcome=True)]

WATCH_HOUSE = Location(name="Watch house", investigable=False, visit_cost=[stat_change(1, DOOM)], actions=_watch_house)
MARKET = Location(events.MARKET, name="Market square", sub_locations=[GENERAL_STORE, APOTHECARY, PAWNBROKER, WATCH_HOUSE],
                  default_sub_locations=[GENERAL_STORE, WATCH_HOUSE], visit_cost=INVESTIGATION)

# --- Old mine ---

TOOL_SHED = ShopLocation([(PICKAXE, 3), (COAL_SPADE, 2), (FOUNDRY_HAMMER, 4), (MINER_LAMP, 2), (LAMP_OIL, 1), (MINERS_BRANDY, 2)], offer_size=4, name="Tool shed",
                         visit_cost=[stat_change(3, DOOM)])
MINE = Location(events.MINE, name="Old mine", sub_locations=[TOOL_SHED], visit_cost=INVESTIGATION)

# --- Chapel : two of the three are open at once ---

CONFESSIONAL = Location(name="Confessional", investigable=False, visit_cost=[stat_change(1, DOOM)], actions=lambda state: [
    Choice(f"Confess : {curse.name}", Scene("Behind the grille, someone takes it from you.", [cure(curse)]), cost=[stat_change(4, DOOM)])
    for curse in state.character.curses] + [Choice("Stay in the dark", Scene("Nobody answers. It helps.", [stat_change(1, REA)]), cost=[stat_change(1, DOOM)])])
OSSUARY = ShopLocation([(GRAVE_SALT, 1), (HYMN_SHEET, 2), (PRAYER_CORD, 2), (NAIL_CHARM, 2), (DRIED_MOTH, 1), (TUNING_FORK, 4)], offer_size=3, name="Ossuary",
                       visit_cost=[stat_change(3, DOOM)])
CLOISTER = Location(name="Cloister", investigable=False, action_required=True, actions=[
    Choice("Learn the first steps of the rite", Scene("An old monk shows you, twice.", [special(lambda state: state.reveal_ritual(2))]), cost=[stat_change(2, DOOM)]),
    Choice("Sweep the leaves", Scene("They come back as you sweep.", [exp_change(4)]), cost=[stat_change(1, DOOM)])])
CHAPEL = Location(events.CHAPEL, name="Chapel", sub_locations=[CONFESSIONAL, OSSUARY, CLOISTER], default_sub_locations=[CONFESSIONAL, CLOISTER],
                  visit_cost=INVESTIGATION)

# --- Docks : two of the three are open at once ---

CHANDLERY = ShopLocation([(BOAT_HOOK, 2), (GUTTING_KNIFE, 1), (OILSKIN_COAT, 3), (SPYGLASS, 3), (LAMPLIGHTER_POLE, 3), (FLARE_PISTOL, 3), (MINERS_BRANDY, 1)],
                         offer_size=4, name="Chandlery", visit_cost=[stat_change(3, DOOM)])
CELLAR = ShopLocation([(FOWLING_GUN, 6), (LEAD_SHOT, 2), (RUSTED_SABRE, 3), (BITTER_TONIC, 2), (MINERS_BRANDY, 1)], offer_size=3, name="Smugglers' cellar",
                      visit_cost=[stat_change(2, DOOM)], reroll_doom=2)

COMPANIONS = [APPRENTICE, NIGHT_WATCHMAN, MIDWIFE, OLD_GOAT]
CREW_LIMIT = 3
"""Nobody follows a character who already has this many allies."""

def _room_for_one(state) -> bool:
    return len(state.character.allies) < CREW_LIMIT

SAILORS_TABLE = Location(name="Sailors' table", investigable=False, visit_cost=[stat_change(1, DOOM)], actions=[
    Choice("Buy a round", Scene("By the third glass, someone wants to come with you.", [object_change(COMPANIONS, 1)]), cost=[funds_change(-2)],
           condition=lambda state: can_pay(2)(state) and _room_for_one(state)),
    ConditionalChoice("Tell them about the bell", lambda state: state.character.stat(StatName.CHA) >= 7 and _room_for_one(state),
                      Scene("The table goes quiet. Someone stands up.", [object_change(COMPANIONS, 1)]), Scene("They laugh, then they leave."), cost=[stat_change(3, DOOM)])])
DOCKS = Location(events.DOCKS, name="Docks", sub_locations=[CHANDLERY, CELLAR, SAILORS_TABLE], default_sub_locations=[CHANDLERY, SAILORS_TABLE],
                 visit_cost=INVESTIGATION)

# --- Archive ---

READING_ROOM = Location(name="Copying room", investigable=False, action_required=True, actions=[
    Choice("Copy old prayers", Scene("Some of them still work.", [object_change(SPELLS, 1)]), cost=[stat_change(3, DOOM)]),
    Choice("Read the town records", Scene("You take notes.", [exp_change(6)]), cost=[stat_change(2, DOOM)])])
LOST_PROPERTY = ShopLocation([(OLD_DIARY, 1), (SATCHEL, 2), (FIELD_BOOK, 2), (LOCKET, 2), (HORSESHOE, 1)], offer_size=3, name="Lost property",
                             visit_cost=[stat_change(1, DOOM)], reroll_doom=None, hidden_item=False)
ARCHIVE = Location(events.ARCHIVE, name="Town archive", sub_locations=[READING_ROOM, LOST_PROPERTY], visit_cost=INVESTIGATION)

# --- Hollow woods ---

WELL = Location(name="Dry well", investigable=False, visit_cost=[stat_change(1, DOOM)], actions=[
    Choice("Drop a coin", Scene("You never hear it land.", [stat_change(-3, DOOM)]), cost=[funds_change(-1)], condition=can_pay(1)),
    Choice("Whisper a secret", Scene("The well whispers it back, a little changed.", [exp_change(10), stat_change(-2, REA)]), tells_outcome=True)])
WOODS = Location(events.WOODS, name="Hollow woods", sub_locations=[WELL], visit_cost=INVESTIGATION)

# --- Infirmary ---

def _surgery(state) -> list[Choice]:
    prices = [(injury, state.price(injury, injury.heal_price, "heal")) for injury in state.character.injuries if injury.heal_price is not None]
    return [Choice(f"Treat {injury.name}", Scene("It stings.", [cure(injury)]), cost=[funds_change(-price)], condition=can_pay(price)) for injury, price in prices]

SURGEON = Location(name="Surgeon", investigable=False, actions=_surgery)
WARD = Location(name="Quiet ward", investigable=False, visit_cost=[stat_change(3, DOOM)], single_action=True, actions=[
    Choice("Lie down", Scene("Someone changes your bandages while you sleep.", [stat_change(2, STA, "rest"), special(
        lambda state: [cure(injury).apply(state) for injury in minor_injuries(state)], "minor injuries healed")])),
    Choice("Sit with the patients", Scene("They have seen it too.", [stat_change(1, REA), exp_change(3)]))])
INFIRMARY = Location(events.INFIRMARY, name="Infirmary", sub_locations=[SURGEON, WARD], visit_cost=INVESTIGATION)

# --- Weaving mill ---

MILL = Location(events.MILL, name="Weaving mill", visit_cost=INVESTIGATION)

TOWN = [MARKET, MINE, CHAPEL, DOCKS, ARCHIVE, WOODS, INFIRMARY, MILL]
"""The places to investigate. The inn is added by new_game (game.py) : it depends on the character and on the difficulty."""


# --- Places only reached during a mystery ---

def _to_search(name:str, *rooms:str) -> Location:
    """An area the character can't leave before finding the right room. Each room can only be searched once, so an area is only used by
    one step of a mystery."""
    return Location(name=name, enclosed=True, sub_locations=[Location(events.GALLERIES, name=room, single_visit=True, visit_cost=INVESTIGATION) for room in rooms])

GALLERIES = _to_search("Upper galleries", "North gallery", "Lamp room", "Stables", "Ore chute")
DEEP_GALLERIES = _to_search("Flooded galleries", "Pump room", "Old chapel of the miners", "Collapsed shaft", "Foreman's office", "Powder store", "Last seam")
LODGE = Location(name="Snowed-in lodge")
BELFRY = Location(name="Belfry")
BELFRY_DOOR = Location(name="Foot of the belfry", investigable=False, has_storage=True, actions=[
    Choice("Sit on the last step", Scene("You listen to the wind above.", [stat_change(1, STA, "rest"), stat_change(1, REA, "rest"), stat_change(2, DOOM)]), tells_outcome=True,
           condition=lambda state: state.mystery is not None and state.mystery.step_index == 0 and state.mystery.step_visits == 0)])
"""Before the last mystery starts for good : once the character climbs, there is no way back."""
