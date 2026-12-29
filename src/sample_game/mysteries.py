"""
The 8 mysteries of Hollowmere, and the last one, which only opens once the others are solved. A run draws some of them.

Each one shows something else that a mystery can do : places in order, endings earned by a side quest or by what was found, someone
hidden in one of several places, two timelines, an area to search room by room, a place the character is locked in.
"""
from environment.event import CheckedChoice, Choice, Event, Scene
from environment.modifiers import Range, end_mystery, exp_change, funds_change, object_change, start_battle, stat_change
from environment.mystery import Mystery, MysteryStep, SideQuest
from environment.status import Rule
from environment.types import StatName, Timeline, Trigger
from sample_game import enemies as foes
from sample_game.items import BITTER_TONIC, FIELD_BOOK, HAND_BELL, LOCKET, SILVER_THREAD
from sample_game.places import ARCHIVE, BELFRY, BELFRY_DOOR, CHAPEL, DEEP_GALLERIES, DOCKS, GALLERIES, INFIRMARY, LODGE, MARKET, MILL, MINE, WOODS
from sample_game.statuses import BELL_FOUNDER, COAL_LUNG, COUNTING, MOTH_DREAMS, OPEN_GASH
from sample_game.tools import can_pay, change, owns, remember

STR, DEX, PER, KNW, CHA, LCK = StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA, StatName.LCK
STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def both(steps:list) -> dict:
    """The same route in both timelines."""
    return {Timeline.A: steps, Timeline.B: steps}

def clue(number:int, text:str, *impacts) -> Event:
    return Event(number, f"Clue {number}", Scene(text, list(impacts)))

def ending(letter:str, text:str, *impacts) -> Scene:
    return Scene(text, [*impacts, end_mystery(letter)])

def fight(text:str, enemy, victory:Scene, escape:Scene|None = None) -> Scene:
    """The last fight of a mystery. Fleeing it has to lead to an ending too, unless the enemy prevents it."""
    return Scene(text, [start_battle([enemy], victory, escape=escape)])


# 1. A few places in order, three endings, a side quest : numbers 1000 to 1009
THIRTEENTH_BELL = Mystery("The Thirteenth Bell", both([
    MysteryStep([CHAPEL], [clue(1000, "The bell has thirteen marks of wear, not twelve.", exp_change(3))]),
    MysteryStep([ARCHIVE], [clue(1001, "The bell was cast with the ashes of a foundry fire.", stat_change(-1, REA)),
                            clue(1003, "The founder signed for thirteen bells. Twelve were delivered.")]),
    MysteryStep([MINE], [clue(1004, "The mould of the last one is still in the mine, open, and empty.")]),
    MysteryStep([CHAPEL], [Event(1002, "Belfry", Scene("The rope moves on its own.", choices=[
        Choice("Cut the rope", ending("A", "The bell falls silent forever.")),
        Choice("Hold the rope", fight("Someone pulls back.", foes.BELL_RINGER, ending("B", "Silence."), ending("C", "The bell rings all night.", stat_change(4, DOOM)))),
        Choice("Let the founder ring it", ending("D", "One last time, and he smiles.", object_change(HAND_BELL, 1)), condition=owns(BELL_FOUNDER.name))]))])]),
    side_quests=[SideQuest("Visit the docks", lambda state: state.mystery.visits(DOCKS) >= 1, [exp_change(15)])])

# 2. The same place several times, and an ending earned by what was found : numbers 1010 to 1019
MISSING_SHIFT = Mystery("The Missing Shift", both([
    MysteryStep([ARCHIVE], [clue(1013, "Forty miners were paid on the day of the flood. Thirty-nine signed.")]),
    MysteryStep([MINE], [
        clue(1010, "The roster lists forty miners. Thirty-nine came out."),
        Event(1011, "Helmet", Scene("A helmet with a name scratched inside.", choices=[
            Choice("Read the name", Scene("It is the foreman's.", [stat_change(-1, REA), remember("knows the name")])),
            Choice("Leave it", Scene("It rolls after you."))])),
        Event(1012, "The fortieth", Scene("The last miner waits at the bottom, holding his lamp.", choices=[
            Choice("Call the foreman's name", ending("A", "The miner nods and walks into the dark."), condition=lambda state: "knows the name" in state.mystery_flags),
            Choice("Fight him", fight("He swings.", foes.DROWNED_MINER, ending("B", "His lamp goes out."), ending("C", "You leave him there.", stat_change(4, DOOM)))),
            Choice("Take him up", ending("D", "He breathes the dust you breathe.", object_change(COAL_LUNG, 1), exp_change(10)))]))])]))

# 3. Someone hidden in one of three places, and a different end in each timeline : numbers 1020 to 1029
_WITNESS = MysteryStep([MARKET, DOCKS, WOODS], [clue(1020, "The lamplighter was hiding. He saw the widow every night.", exp_change(5))], name="The lamplighter")
_COLD_LAMPS = MysteryStep([MARKET], [clue(1023, "Every lamp of the square was lit at noon, by someone very tall.")])
LAMPLIGHTER = Mystery("The Lamplighter's Rounds", {
    Timeline.A: [_COLD_LAMPS, _WITNESS, MysteryStep([WOODS], [Event(1021, "Widow", Scene("The widow waits by her lantern.", choices=[
        Choice("Give her the locket", ending("A", "She finally rests.", object_change(LOCKET, -1)), condition=owns(LOCKET.name)),
        CheckedChoice("Talk her into leaving", CHA, ending("B", "She walks into the fog."), ending("C", "Her lantern burns brighter.", stat_change(-3, REA))),
        Choice("Break the lantern", fight("The light gets angry.", foes.LANTERN_WIDOW, ending("B", "It is dark, and it is over."),
                                          ending("C", "The light follows you home.", stat_change(4, DOOM))))]))])],
    Timeline.B: [_COLD_LAMPS, _WITNESS, MysteryStep([DOCKS], [Event(1022, "Pier", Scene("The lamplighter lights the sea.", choices=[
        Choice("Help him", ending("A", "The boats find their way home.", funds_change(2)), cost=[stat_change(-2, STA)]),
        Choice("Stop him", ending("B", "The fog swallows the pier.", stat_change(3, DOOM)))]))])]})

# 4. Galleries to search room by room, cut off from the town : numbers 1030 to 1039
FLOODED = Mystery("Below the Waterline", both([
    MysteryStep([MINE], [clue(1030, "The water in the mine rises a little each night.")]),
    MysteryStep([GALLERIES], [clue(1032, "You find the plan of the pumps, and the way in closes behind you.")]),
    MysteryStep([DEEP_GALLERIES], [Event(1031, "The pump", Scene("The old pump still turns, by itself.", choices=[
        Choice("Stop it", ending("A", "The water climbs to your knees, then stops.")),
        CheckedChoice("Repair it", KNW, ending("B", "The galleries drain.", exp_change(10)), ending("C", "It bites your hand.", stat_change(-3, STA)))]))])]))

# 5. An ending that needs what a side quest gives : numbers 1040 to 1049
WEAVERS_PATTERN = Mystery("The Weaver's Pattern", both([
    MysteryStep([MARKET], [clue(1040, "Three families wear the same new coat. None of them bought it.")]),
    MysteryStep([MILL], [clue(1041, "The closed mill sold cloth last week.", exp_change(3)),
                         Event(1042, "First loom", Scene("The first loom weaves a street of the town, house by house.", choices=[
                             CheckedChoice("Follow the thread", PER, Scene("It goes under the floor.", [exp_change(8)]), Scene("It goes around your wrist.", [object_change(COUNTING, 1)])),
                             Choice("Pull the thread", Scene("A chimney falls, outside.", [stat_change(3, DOOM)]))]))]),
    MysteryStep([MILL], [Event(1043, "Head weaver", Scene("The head weaver has your face half done.", choices=[
        Choice("Tie the silver thread", ending("A", "The pattern closes, and lets everyone go.", object_change(SILVER_THREAD, -1), stat_change(-5, DOOM)),
               condition=owns(SILVER_THREAD.name)),
        Choice("Burn the mill", ending("B", "Coats burn in every wardrobe.", stat_change(5, DOOM))),
        Choice("Cut her threads", fight("She stands up. She has more arms than the loom.", foes.HEAD_WEAVER, ending("C", "The cloth is only cloth.", exp_change(10)),
                                        ending("B", "You run, and the lamp falls behind you.", stat_change(5, DOOM))))]))])]),
    side_quests=[SideQuest("Search the archive twice", lambda state: state.mystery.visits(ARCHIVE) >= 2, [exp_change(10)], found=[object_change(SILVER_THREAD, 1)],
                           text="Between two registers, a silver thread is still tied to its needle.")])

# 6. Locked in one place, with nights drawn at random : numbers 1050 to 1069
NIGHTS = [
    Event(1050, "Snow", Scene("The snow is higher than the door.", choices=[
        CheckedChoice("Dig", STR, Scene("You see the sky, for a moment.", [exp_change(6)]), Scene("It falls back.", [stat_change(-2, STA)])),
        Choice("Wait", Scene("The guests play cards. Nobody deals.", [stat_change(2, DOOM)]))])),
    Event(1051, "Dinner", Scene("There is one plate too many.", choices=[
        Choice("Sit down", Scene("The meat is very tender.", [stat_change(3, STA), stat_change(-2, REA)])),
        CheckedChoice("Count the guests", PER, Scene("One of them doesn't eat.", [exp_change(6), remember("knows the guest")]), Scene("You count yourself twice.", [stat_change(-2, REA)]))])),
    Event(1052, "Register", Scene("The same name is in the register every winter.", choices=[
        Choice("Tear the page", Scene("Someone upstairs drops a glass.", [remember("knows the guest"), stat_change(2, DOOM)])),
        CheckedChoice("Compare the handwriting", KNW, Scene("You know whose it is.", [remember("knows the guest"), exp_change(5)]), Scene("It is yours.", [stat_change(-3, REA)]))])),
    Event(1053, "Corridor", Scene("Your door is open, and you closed it.", choices=[
        CheckedChoice("Go in quietly", DEX, Scene("The window is open too.", [exp_change(5)]), Scene("Something leaves through you.", [object_change(MOTH_DREAMS, 1)])),
        Choice("Sleep downstairs", Scene("The chair is hard, and the fire is low.", [stat_change(-1, STA)]))])),
    Event(1054, "Cellar", Scene("The cellar is locked from the inside.", choices=[
        CheckedChoice("Break the lock", STR, Scene("Bottles, and a way to feel better.", [object_change(BITTER_TONIC, 1)]), Scene("Your shoulder breaks first.", [stat_change(-2, STA)])),
        Choice("Knock", Scene("\"Not yet,\" says a voice.", [stat_change(-1, REA)]))]))]

WINTER_GUEST = Mystery("A Guest for the Winter", allowed_locations=[LODGE], routes=both([
    MysteryStep([LODGE], NIGHTS, draw=4),
    MysteryStep([LODGE], [Event(1060, "Last night", Scene("On the last night, one guest offers you a glass.", choices=[
        Choice("Call him by the name in the register", ending("A", "He pays for all his winters, and goes out in the snow.", funds_change(3)),
               condition=lambda state: "knows the guest" in state.mystery_flags),
        Choice("Break the glass", fight("He was thirsty anyway.", foes.FIRST_GUEST, ending("B", "The snow melts in an hour."), ending("C", "You walk home in the snow.", stat_change(-3, STA)))),
        Choice("Drink", ending("D", "You sleep until spring.", stat_change(3, STA), stat_change(8, DOOM)))]))])]))

# 7. Something that happens during the whole mystery, and a spirit to send back : numbers 1070 to 1079
def _elsewhere(state) -> bool:
    return state.location not in (INFIRMARY, CHAPEL, WOODS)

_FOLLOW = MysteryStep([INFIRMARY], [clue(1070, "Eleven patients sleep with their shoes on. The mud on them is fresh."),
                                   Event(1071, "Midnight", Scene("At midnight, they all stand up.", choices=[
                                       CheckedChoice("Follow them", DEX, Scene("They don't hear you.", [exp_change(6)]), Scene("One of them holds your hand.", [stat_change(-2, REA)])),
                                       CheckedChoice("Wake one of them", CHA, Scene("He tells you what they dream about.", [exp_change(10), remember("knows the dream")]),
                                                     Scene("He screams until morning.", [stat_change(-2, REA)]))]))])

def _circle(number:int) -> Event:
    return Event(number, "The circle", Scene("They stand in a circle, around someone who isn't there.", choices=[
        Choice("Tell them the end of the dream", ending("A", "They open their eyes, one after the other.", stat_change(2, REA)), condition=lambda state: "knows the dream" in state.mystery_flags),
        Choice("Step into the circle", fight("Now there is someone.", foes.SLEEPING_CROWD, ending("B", "They fall asleep, for real."), ending("C", "You wake up in bed twelve.", object_change(MOTH_DREAMS, 1)))),
        Choice("Break the circle", ending("C", "Two of them never wake up.", stat_change(-3, REA)))]))

SLEEPWALKERS = Mystery("The Sleepwalkers", {
    Timeline.A: [_FOLLOW, MysteryStep([WOODS], [_circle(1072)])],
    Timeline.B: [_FOLLOW, MysteryStep([CHAPEL], [_circle(1073)])]},
    # They keep walking while the character does something else
    rules=[Rule(Trigger.ON_INVESTIGATION, change(1, DOOM), _elsewhere)])

# 8. A long one, with events of its own in a place that isn't on the route : numbers 1080 to 1099
TIDE_LEDGER = Mystery("The Tide Ledger", both([
    MysteryStep([DOCKS], [clue(1080, "A ship came back without its crew, and with its accounts in order.")]),
    MysteryStep([ARCHIVE], [Event(1081, "Accounts", Scene("The ledger of the ship counts people, not crates.", choices=[
        CheckedChoice("Find the last name", KNW, Scene("Someone still owes a year.", [exp_change(8)]), Scene("The columns move while you read.", [stat_change(-2, REA)])),
        Choice("Copy everything", Scene("It takes the whole night.", [exp_change(5), stat_change(3, DOOM)]))]))]),
    MysteryStep([MARKET, INFIRMARY, MILL], [clue(1082, "The debtor was hiding. \"It wasn't my signature,\" he says.", exp_change(5))], name="The debtor"),
    MysteryStep([DOCKS], [clue(1083, "The ship is back, one pier closer."),
                          Event(1084, "Keeper", Scene("The keeper of the tide opens the ledger at your page.", choices=[
                              Choice("Give the keeper the first page", ending("A", "Without a beginning, there is no debt.", object_change(FIELD_BOOK, 1), exp_change(10)),
                                     condition=lambda state: "first page" in state.mystery_flags),
                              Choice("Pay for him", ending("B", "The keeper gives you a receipt."), cost=[funds_change(-3)], condition=can_pay(3)),
                              Choice("Tear the ledger", fight("The sea stands up.", foes.TIDE_KEEPER, ending("C", "Names wash up on the beach all week.", exp_change(15)),
                                                              ending("D", "The debtor is gone in the morning.", stat_change(5, DOOM)))),
                              Choice("Give him the debtor", ending("D", "The ship leaves on time.", funds_change(2), stat_change(-4, REA)))]))])]),
    place_events={WOODS: [Event(1090, "Wreck", Scene("A rowing boat lies in the woods, far from any water.", choices=[
        CheckedChoice("Search it", PER, Scene("Under the bench, the first page of a ledger.", [remember("first page"), remember("wreck")]),
                      Scene("Only nails.", [object_change(OPEN_GASH, 1), remember("wreck")])),
        Choice("Leave it", Scene("It creaks, as if it were tied up.", [remember("wreck")]))]), condition=lambda state: "wreck" not in state.mystery_flags)]})

# 9. The last one : trials drawn at random in the belfry, then the king of the hollow : numbers 1100 to 1119
TRIALS = [
    Event(1100, "Stairs", Scene("The stairs ring under your feet.", choices=[
        CheckedChoice("Climb quietly", DEX, Scene("Nothing hears you.", [exp_change(5)]), Scene("Everything hears you.", [stat_change(-2, REA)]))])),
    Event(1101, "Ropes", Scene("A hundred ropes hang in the dark.", choices=[
        Choice("Pull one", Scene("A bell somewhere stops.", [stat_change(Range(-3, 2), DOOM)])), Choice("Climb past", Scene("They brush your face.", [stat_change(-1, REA)]))])),
    Event(1102, "Deacon", Scene("The deacon guards a door.", [start_battle([foes.CLOCKWORK_DEACON], Scene("His gears stop."))])),
    Event(1103, "Landing", Scene("From here, the town looks empty.", choices=[
        Choice("Look", Scene("You see your own room, lit.", [stat_change(-1, REA), exp_change(5)])), Choice("Keep climbing", Scene("The wind pushes you up.", [stat_change(1, DOOM)]))])),
    Event(1104, "Missing steps", Scene("Ten steps are missing.", choices=[
        CheckedChoice("Jump", STR, Scene("You land on the eleventh.", [exp_change(5)]), Scene("You land on the first.", [stat_change(-3, STA)])),
        CheckedChoice("Trust that they are there", LCK, Scene("They are.", [exp_change(10)]), Scene("They were.", [stat_change(-4, STA)]))])),
    Event(1105, "Names", Scene("The names of the town are carved on the wall, and yours is the last one.", choices=[
        CheckedChoice("Carve another name", CHA, Scene("Someone else feels cold tonight.", [stat_change(-3, DOOM)]), Scene("The wall doesn't believe you.", [stat_change(-2, REA)])),
        Choice("Read them all", Scene("You owe them that.", [stat_change(3, DOOM), exp_change(10)]))])),
    Event(1106, "Borrowed face", Scene("Your neighbor waits on the stairs, with your face.", [start_battle([foes.FACELESS_NEIGHBOR], Scene("The face was a bad copy."))])),
    Event(1107, "Clockwork", Scene("Gears turn in the wall. One of them holds the door.", choices=[
        CheckedChoice("Work out which one", KNW, Scene("The door opens on the first try.", [exp_change(5)]), Scene("Not this one.", [stat_change(-2, STA)])),
        Choice("Put your arm in", Scene("The door opens.", [object_change(OPEN_GASH, 1)]))]))]

LAST_BELL = Mystery("The Last Bell", allowed_locations=[BELFRY_DOOR, BELFRY], routes=both([
    MysteryStep([BELFRY], TRIALS, draw=5),
    MysteryStep([BELFRY], [Event(1110, "The top", Scene("The Hollow King wears the bell as a crown.", choices=[
        Choice("Face him", Scene("He rises.", [start_battle([foes.HOLLOW_KING], ending("A", "The bell cracks. Morning comes."))]))]))])]))

MYSTERIES = [THIRTEENTH_BELL, MISSING_SHIFT, LAMPLIGHTER, FLOODED, WEAVERS_PATTERN, WINTER_GUEST, SLEEPWALKERS, TIDE_LEDGER]
FINAL_MYSTERY = LAST_BELL
