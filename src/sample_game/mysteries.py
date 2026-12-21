"""The 5 mysteries of Hollowmere, one of each kind, the last one only once the others are solved."""
from environment.event import CheckedChoice, Choice, Event, Scene
from environment.modifiers import end_mystery, exp_change, funds_change, object_change, start_battle, stat_change
from environment.mystery import Mystery, MysteryStep, SideQuest
from environment.types import StatName, Timeline
from sample_game import enemies as foes
from sample_game.places import ARCHIVE, BELFRY, CHAPEL, DOCKS, GALLERIES, MARKET, MINE, WOODS
from sample_game.things import COAL_LUNG, LOCKET
from sample_game.tools import remember

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def both(steps:list) -> dict:
    return {Timeline.A: steps, Timeline.B: steps}

def clue(number:int, text:str, *impacts) -> Event:
    return Event(number, f"Clue {number}", Scene(text, list(impacts)))


# 1. A few places in order, two endings, a side quest
THIRTEENTH_BELL = Mystery("The Thirteenth Bell", both([
    MysteryStep([CHAPEL], [clue(1000, "The bell has thirteen marks of wear, not twelve.", exp_change(3))]),
    MysteryStep([ARCHIVE], [clue(1001, "The bell was cast with the ashes of a foundry fire.")]),
    MysteryStep([CHAPEL], [Event(1002, "Belfry", Scene("The rope moves on its own.", choices=[
        Choice("Cut the rope", Scene("The bell falls silent forever.", [end_mystery("A")])),
        Choice("Hold the rope", Scene("Someone pulls back.", [start_battle([foes.BELL_RINGER], Scene("Silence.", [end_mystery("B")]),
                                                                           escape=Scene("The bell rings all night.", [end_mystery("C")]))]))]))])]),
    side_quests=[SideQuest("Visit the docks", lambda state: state.mystery.visits(DOCKS) >= 1, [exp_change(15)])])

# 2. The same place several times, and an ending earned by what was found
MISSING_SHIFT = Mystery("The Missing Shift", both([
    MysteryStep([MINE], [
        clue(1010, "The roster lists forty miners. Thirty-nine came out."),
        Event(1011, "Helmet", Scene("A helmet with a name scratched inside.", choices=[
            Choice("Read the name", Scene("It is the foreman's.", [remember("knows the name")])),
            Choice("Leave it", Scene("It rolls after you."))])),
        Event(1012, "The fortieth", Scene("The last miner waits at the bottom, holding his lamp.", choices=[
            Choice("Call the foreman's name", Scene("The miner nods and walks into the dark.", [end_mystery("A")]),
                   condition=lambda state: "knows the name" in state.mystery_flags),
            Choice("Fight him", Scene("He swings.", [start_battle([foes.DROWNED_MINER], Scene("His lamp goes out.", [end_mystery("B")]),
                                                                  escape=Scene("You leave him there.", [stat_change(4, DOOM), end_mystery("C")]))])),
            Choice("Take him up", Scene("He breathes the dust you breathe.", [object_change(COAL_LUNG, 1), end_mystery("C")]))]))])]))

# 3. Someone hidden in one of three places, and a different end in each timeline
_WITNESS = MysteryStep([MARKET, DOCKS, WOODS], [clue(1020, "The lamplighter was hiding. He saw the widow every night.", exp_change(5))],
                       name="The lamplighter")
LAMPLIGHTER = Mystery("The Lamplighter's Rounds", {
    Timeline.A: [_WITNESS, MysteryStep([WOODS], [Event(1021, "Widow", Scene("The widow waits by her lantern.", choices=[
        Choice("Give her the locket", Scene("She finally rests.", [object_change(LOCKET, -1), end_mystery("A")]),
               condition=lambda state: any(obj.name == "Tarnished locket" for obj in state.character.owned())),
        CheckedChoice("Talk her into leaving", StatName.CHA, Scene("She walks into the fog.", [end_mystery("B")]),
                      Scene("Her lantern burns brighter.", [stat_change(-3, REA), end_mystery("C")]))]))])],
    Timeline.B: [_WITNESS, MysteryStep([DOCKS], [Event(1022, "Pier", Scene("The lamplighter lights the sea.", choices=[
        Choice("Help him", Scene("The boats find their way home.", [funds_change(3), end_mystery("A")])),
        Choice("Stop him", Scene("The fog swallows the pier.", [stat_change(3, DOOM), end_mystery("B")]))]))])]})

# 4. Galleries to search room by room, cut off from the town
FLOODED = Mystery("Below the Waterline", both([
    MysteryStep([MINE], [clue(1030, "The water in the mine rises a little each night.")]),
    MysteryStep([GALLERIES], [Event(1031, "The pump", Scene("The old pump still turns, by itself.", choices=[
        Choice("Stop it", Scene("The water climbs to your knees, then stops.", [end_mystery("A")])),
        CheckedChoice("Repair it", StatName.KNW, Scene("The galleries drain.", [exp_change(10), end_mystery("B")]),
                      Scene("It bites your hand.", [stat_change(-3, STA), end_mystery("C")]))]))])]))

# 5. The last one : trials drawn at random in the belfry, then the king of the hollow
TRIALS = [
    Event(1100, "Stairs", Scene("The stairs ring under your feet.", choices=[
        CheckedChoice("Climb quietly", StatName.DEX, Scene("Nothing hears you."), Scene("Everything hears you.", [stat_change(-2, REA)]))])),
    Event(1101, "Ropes", Scene("A hundred ropes hang in the dark.", choices=[
        Choice("Pull one", Scene("A bell somewhere stops.", [stat_change(-1, DOOM)])), Choice("Climb past", Scene("They brush your face.", [stat_change(-1, REA)]))])),
    Event(1102, "Deacon", Scene("The deacon guards the last door.", [start_battle([foes.CLOCKWORK_DEACON], Scene("His gears stop."))])),
    Event(1103, "Window", Scene("From here, the town looks empty.", choices=[
        Choice("Look", Scene("You see your own room, lit.", [stat_change(-1, REA), exp_change(5)])), Choice("Keep climbing", Scene("The wind pushes you up."))]))]

LAST_BELL = Mystery("The Last Bell", allowed_locations=[BELFRY], routes=both([
    MysteryStep([BELFRY], TRIALS, draw=2),
    MysteryStep([BELFRY], [Event(1110, "The top", Scene("The Hollow King wears the bell as a crown.", choices=[
        Choice("Face him", Scene("He rises.", [start_battle([foes.HOLLOW_KING], Scene("The bell cracks. Morning comes.", [end_mystery("A")]))]))]))])]))

MYSTERIES = [THIRTEENTH_BELL, MISSING_SHIFT, LAMPLIGHTER, FLOODED]
FINAL_MYSTERY = LAST_BELL
