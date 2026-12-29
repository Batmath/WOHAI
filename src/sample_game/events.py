"""
The random events of Hollowmere : some can happen anywhere, the others belong to one place, to one character or to one god.

Each event has its own number : 1 to 99 anywhere, then a hundred per place, 900 to 999 for the gods, and 1000 or more for the mysteries.
"""
from environment.event import CheckedChoice, Choice, ConditionalChoice, Event, Scene
from environment.modifiers import Impact, Range, exp_change, funds_change, object_change, start_battle, stat_change
from environment.types import StatName
from sample_game import enemies as foes
from sample_game.gods import ASH_MOTHER, DROWNED_CHOIR, LANTERN_SAINT, PATIENT_ROOT, WEAVER_OF_HOURS
from sample_game.items import (BLACK_BREAD, CHAPEL_WATER, COAL_SPADE, CRACKED_LENS, FLARE_PISTOL, GRAVE_SALT, HONEY_JAR, HORSESHOE, HYMN_SHEET, LAMP_OIL,
                               LINEN_STRIPS, LOCKET, MINER_LAMP, OLD_DIARY, PICKAXE, SATCHEL, SILVER_SPOONS, SMELLING_HERBS, TUNING_FORK, VIGIL_CANDLE,
                               WORK_GLOVES)
from sample_game.spells import EMBER, SPELLS, STILLNESS
from sample_game.statuses import (APPRENTICE, BELL_FOUNDER, BORROWED_SHADOW, BRUISED_RIBS, CRUSHED_FINGERS, DUST_IN_THE_EYES, MIDWIFE, MOTH_DREAMS, OLD_GOAT,
                                  OLD_MINER, OPEN_GASH, OPEN_HAND, PINNED_SHOULDER, SALT_TONGUE, SCALDED_HANDS, SLEEPLESS, STRAY_CAT, TWISTED_ANKLE, cure,
                                  minor_injuries)
from sample_game.tools import can_pay, owns, special

STR, DEX, PER, KNW, CHA, LCK = StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA, StatName.LCK
STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def _meets(number:int, text:str, enemies, after:str, *rewards, **more) -> Event:
    """An event that is only a fight."""
    enemies = enemies if isinstance(enemies, list) else [enemies]
    return Event(number, enemies[0].name, Scene(text, [start_battle(enemies, Scene(after, list(rewards)))]), **more)

def _closer(state, amount):
    state.truly_evil_count += amount

FOG_COMES = Impact(_closer, 1)
"""What walks in the fog comes closer. The player isn't told."""


# --- Anywhere : numbers 1 to 99 ---

FOLLOWING_STEPS = Event(1, "Steps", Scene("Footsteps match yours, one second late.", choices=[
    Choice("Turn around", Scene("A hound made of coal dust.", [start_battle([foes.PIT_HOUND], Scene("It crumbles."))])),
    CheckedChoice("Keep walking", PER, Scene("They stop at the corner.", [exp_change(3)]), Scene("They don't.", [stat_change(-2, REA)]))]))

BLACK_CAT = Event(2, "Cat", Scene("A soot-black cat sits on your doorstep.", choices=[
    ConditionalChoice("Share your bread", can_pay(1), Scene("It decides you are its owner.", [funds_change(-1), object_change(STRAY_CAT, 1)]),
                      Scene("You have nothing to share.")),
    Choice("Shoo it away", Scene("It leaves soot on your boots."))]), condition=lambda state: not state.character.allies)

TOLLING = _meets(3, "The bell rings thirteen times. Someone is standing in the belfry.", foes.BELL_RINGER, "The bell is quiet.")

LOST_PURSE = Event(4, "Purse", Scene("A purse lies in the gutter, heavy with coins.", choices=[
    Choice("Keep it", Scene("Nobody comes for it.", [funds_change(2), stat_change(2, DOOM)])),
    Choice("Leave it at the inn", Scene("The innkeeper thanks you.", [exp_change(5)]))]))

WINDOW_LIGHT = Event(5, "Window", Scene("A lamp burns in a window of a house that burned down years ago.", choices=[
    CheckedChoice("Knock", CHA, Scene("An old woman gives you a candle.", [object_change(VIGIL_CANDLE, 1)]),
                  Scene("The lamp goes out, and so do you.", [stat_change(-2, REA)])),
    Choice("Look away", Scene("It follows you for three streets.", [FOG_COMES]))]))

COUGHING_MAN = Event(6, "Cough", Scene("A man coughs black dust and asks for water.", choices=[
    Choice("Help him", Scene("He tells you where the old shaft is.", [exp_change(6)]), cost=[stat_change(-1, STA)]),
    Choice("Walk on", Scene("The cough follows you.", [FOG_COMES]))]))

BORROWED_COAT = Event(7, "Coat", Scene("You find a letter in your own pocket. It isn't your handwriting.", choices=[
    CheckedChoice("Read it", KNW, Scene("Someone was here before you, and took notes.", [exp_change(8)]), Scene("It describes your death.", [stat_change(-3, REA)])),
    Choice("Burn it", Scene("The smoke smells like your house.", [stat_change(1, DOOM)]))]))

LOOSE_STONE = Event(8, "Wall", Scene("The wall above you leans, slowly.", choices=[
    CheckedChoice("Jump", DEX, Scene("Only dust.", [exp_change(3)]), Scene("Not fast enough.", [object_change(TWISTED_ANKLE, 1)])),
    CheckedChoice("Push it back", STR, Scene("It stands, and you too.", [exp_change(6)]), Scene("It was heavier than it looked.", [stat_change(-3, STA)]))]))

GAME_OF_CUPS = Event(9, "Cups", Scene("Three cups, one ball, and a man who never blinks.", choices=[
    CheckedChoice("Bet a coin", LCK, Scene("He pays, politely.", [funds_change(2)]), Scene("There was no ball.", [funds_change(-1)]), condition=can_pay(1)),
    CheckedChoice("Watch his hands", PER, Scene("He has one too many.", [exp_change(5)]), Scene("You lose an hour.", [stat_change(2, DOOM)]))]))

THICK_FOG = Event(10, "Fog", Scene("The fog comes up to your waist. Something in it is as tall as the houses.", choices=[
    Choice("Hide in a doorway", Scene("It passes. It takes its time.", [stat_change(2, DOOM)])),
    CheckedChoice("Follow it", DEX, Scene("It stops where the bell can't be heard.", [exp_change(10), FOG_COMES]), Scene("It turns around.", [stat_change(-2, REA), FOG_COMES]))]))

KIND_STRANGER = Event(11, "Stranger", Scene("A woman looks at your wounds and opens her bag.", choices=[
    Choice("Let her work", Scene("She doesn't ask for anything. Not yet.", [special(
        lambda state: [cure(injury).apply(state) for injury in minor_injuries(state)], "minor injuries healed"), stat_change(1, STA)])),
    Choice("Ask who she is", Scene("She delivered half of the town. She comes along.", [object_change(MIDWIFE, 1)]), condition=lambda state: len(state.character.allies) < 3)]),
    condition=lambda state: bool(minor_injuries(state)))

DEBT = _meets(12, "A man in a clean suit reads your name from a list.", foes.DEBT_COLLECTOR, "He crosses your name out.",
              condition=lambda state: state.character.funds <= 2)
NO_FACE = _meets(13, "Your neighbor greets you. You can't remember their face, even now.", foes.FACELESS_NEIGHBOR, "The door across the street is open. Nobody lives there.")

THE_FOG_WALKS = _meets(14, "The fog stops moving. It was never the fog.", foes.FOG_WALKER, "For the first time in weeks, you see the stars.",
                       special(lambda state: setattr(state, "truly_evil_count", 0)), stat_change(-5, DOOM), condition=lambda state: state.truly_evil_count >= 4)

# Only for one character
WRONG_ADDRESS = Event(20, "Parcel", Scene("A parcel in your bag has your own name on it.", choices=[
    Choice("Open it", Scene("It is what you needed.", [object_change([SMELLING_HERBS, LINEN_STRIPS, HONEY_JAR], 1)])),
    Choice("Deliver it anyway", Scene("Someone at home signs for it.", [exp_change(12), stat_change(-2, REA)]))]), specific_character="Courier")
FORMER_PUPIL = Event(21, "Pupil", Scene("A pupil you buried last winter raises her hand.", choices=[
    CheckedChoice("Answer her question", KNW, Scene("She writes it down, and fades.", [exp_change(12)]), Scene("You don't know. She waits.", [stat_change(-3, REA)])),
    Choice("End the lesson", Scene("The bell rings, too early.", [stat_change(2, DOOM)]))]), specific_character="Schoolteacher")

EVERYWHERE = [FOLLOWING_STEPS, BLACK_CAT, TOLLING, LOST_PURSE, WINDOW_LIGHT, COUGHING_MAN, BORROWED_COAT, LOOSE_STONE, GAME_OF_CUPS, THICK_FOG, KIND_STRANGER, DEBT,
              NO_FACE, THE_FOG_WALKS, WRONG_ADDRESS, FORMER_PUPIL]

# --- Market square : numbers 100 to 199 ---

AUCTION = Event(100, "Auction", Scene("An auction for the belongings of a missing family.", choices=[
    Choice("Bid on the satchel", Scene("Nobody bids against you.", [object_change(SATCHEL, 1)]), cost=[funds_change(-1)], condition=can_pay(1)),
    Choice("Bid on the closed box", Scene("Spoons, and a curse.", [object_change(SILVER_SPOONS, 1), object_change(OPEN_HAND, 1)]), cost=[funds_change(-1)], condition=can_pay(1)),
    Choice("Watch", Scene("Nobody bids on the portrait. It looks like you.", [stat_change(-1, REA)]))]))
PICKPOCKET = Event(101, "Small thief", Scene("A child bumps into you and runs.", choices=[
    CheckedChoice("Chase", DEX, Scene("You get your coins back, and more.", [funds_change(1)]), Scene("Gone.", [funds_change(-2)])),
    Choice("Let it go", Scene("The child waves from a roof."))]))
WAX_SELLER = _meets(102, "The candle seller is made of his own wax.", foes.TALLOW_MAN, "The stall smells of honey.")
SCALES = Event(103, "Scales", Scene("The butcher's scales weigh your hand before you touch them.", choices=[
    CheckedChoice("Ask what he sells", CHA, Scene("He wraps something for you, for free.", [object_change(HONEY_JAR, 1)]), Scene("He sharpens a knife.", [stat_change(-2, REA)])),
    Choice("Tip the scales", Scene("The whole market turns to you.", [funds_change(1), stat_change(3, DOOM)]))]))
ALLEY = _meets(104, "The alley was longer yesterday. Someone waits at the end of it.", foes.CUTPURSE, "The alley is short again.")
LAST_SHOW = _meets(105, "\"One seat left for tonight.\" The theatre closed before you were born.", foes.TICKET_SELLER, "The ticket in your hand is blank.")

# --- Old mine : numbers 200 to 299 ---

CAVE_IN = Event(200, "Cave-in", Scene("The ceiling groans.", choices=[
    CheckedChoice("Run", DEX, Scene("You make it out.", [exp_change(3)]), Scene("Stones hit you.", [object_change(BRUISED_RIBS, 1)])),
    CheckedChoice("Hold the beam", STR, Scene("It holds.", [exp_change(7)]), Scene("It doesn't.", [object_change(PINNED_SHOULDER, 1)]))]))
DROWNED_SHAFT = Event(201, "Drowned shaft", Scene("A miner climbs out of the flooded shaft, still holding his pick.", choices=[
    Choice("Fight", Scene("He swings.", [start_battle([foes.DROWNED_MINER], Scene("He sinks back.", [object_change(PICKAXE, 1)]))])),
    CheckedChoice("Talk to him", CHA, Scene("He remembers his name, and follows you.", [object_change(OLD_MINER, 1)]),
                  Scene("He doesn't remember you.", [start_battle([foes.DROWNED_MINER], Scene("He sinks back."))]))]))
LAMP_ON_THE_FLOOR = Event(202, "Lamp", Scene("A lamp still burns at the end of a gallery.", choices=[
    Choice("Take it", Scene("It is warm.", [object_change(MINER_LAMP, 1)])),
    Choice("Blow it out", Scene("Something sighs in the dark.", [stat_change(-1, REA), exp_change(4)]))]))
BLACK_DUST = Event(203, "Dust", Scene("The dust in the gallery falls upwards.", choices=[
    CheckedChoice("Hold your breath", STR, Scene("You count to a hundred.", [exp_change(5)]), Scene("You count to forty.", [object_change(DUST_IN_THE_EYES, 1)])),
    Choice("Light it", Scene("It burns for a very short time.", [object_change(LAMP_OIL, -1), exp_change(10)]), condition=owns(LAMP_OIL.name))]))
CRAWLERS = _meets(204, "Hands come out of the narrow shaft. You count nine.", foes.SHAFT_CRAWLER, "The shaft is only a shaft.")
BLIND_SEAM = _meets(205, "Something in the coal turns its head to listen.", foes.SEAM_BLIND, "The seam closes.", exp_change(4))

# --- Chapel : numbers 300 to 399 ---

EMPTY_PEWS = Event(300, "Pews", Scene("Every pew has a name carved in it. One is yours.", choices=[
    Choice("Sit", Scene("You pray without knowing to whom.", [stat_change(2, REA), stat_change(2, DOOM)])),
    Choice("Scratch your name out", Scene("The wood bleeds a little.", [object_change(SALT_TONGUE, 1), exp_change(8)]))]))
THE_DEACON = _meets(301, "The deacon turns to you. His face is a clock.", foes.CLOCKWORK_DEACON, "The hands stop.", exp_change(5))
CHOIR = _meets(302, "The choir sings one voice too many.", foes.WEEPING_CHORISTER, "The song has an end again.")
NINTH_TOMB = _meets(303, "The ninth tomb is made up like a bed.", foes.TOMB_LODGER, "You leave the lid open, for the sun.")
FONT = Event(304, "Font", Scene("The water in the font is warm, and moves.", choices=[
    Choice("Fill a flask", Scene("It keeps moving in the flask.", [object_change(CHAPEL_WATER, 1), stat_change(1, DOOM)])),
    CheckedChoice("Look into it", PER, Scene("You see where the bell was cast.", [exp_change(8)]), Scene("You see yourself, older, waving.", [object_change(MOTH_DREAMS, 1)]))]))
FOUNDER = Event(305, "Founder", Scene("The man who cast the bell sleeps in the crypt, alive and ashamed.", choices=[
    CheckedChoice("Ask him to help you", CHA, Scene("He takes his coat.", [object_change(BELL_FOUNDER, 1)]), Scene("He gives you his fork, and turns to the wall.", [
        object_change(TUNING_FORK, 1), stat_change(-1, REA)])),
    Choice("Let him sleep", Scene("You close the door on your way out.", [exp_change(3)]))]))

# --- Docks : numbers 400 to 499 ---

NET_FULL_OF_KEYS = Event(400, "Keys", Scene("The fishermen pull up a net full of keys.", choices=[
    CheckedChoice("Search the net", PER, Scene("One key fits your door.", [exp_change(6)]), Scene("You cut your hand.", [stat_change(-2, STA)])),
    Choice("Help them throw it back", Scene("They pay you for your time.", [funds_change(1)]))]))
FLARE = Event(401, "Flare", Scene("A boat fires a flare, then sinks without a sound.", choices=[
    Choice("Dive for it", Scene("The pistol is still dry.", [object_change(FLARE_PISTOL, 1), stat_change(-2, STA)])),
    Choice("Watch the water", Scene("Moths rise from where it sank.", [start_battle([foes.MOTH_SWARM], Scene("The water is calm."))]))]))
BRIDE = _meets(402, "The net is too heavy. A veil is caught in it.", foes.NET_BRIDE, "You cut the net, and she sinks, smiling.")
NIGHT_CARGO = Event(403, "Cargo", Scene("Men unload crates without a lantern.", choices=[
    CheckedChoice("Pretend to be one of them", CHA, Scene("They pay you like the others.", [funds_change(2)]), Scene("They know each other.", [
        start_battle([foes.SMUGGLER], Scene("The others are gone, with the boat."))])),
    CheckedChoice("Steal a crate", DEX, Scene("It is full of linen. And tonic.", [object_change(LINEN_STRIPS, 1), object_change(SMELLING_HERBS, 1)]),
                  Scene("It is full of hooks.", [object_change(OPEN_GASH, 1)])),
    Choice("Call the watch", Scene("They come, too slowly.", [exp_change(4), stat_change(1, DOOM)]))]))
TIDE = Event(404, "Tide", Scene("The sea has gone out too far. There is a door on the sand.", choices=[
    CheckedChoice("Open it", KNW, Scene("A stairway. You take a map of it.", [exp_change(10)]), Scene("The sea comes back.", [stat_change(-3, STA)])),
    Choice("Wait for the sea", Scene("Something knocks from the other side, politely.", [stat_change(-1, REA)]))]))

# --- Archive : numbers 500 to 599 ---

LEDGER = Event(500, "Ledger", Scene("A ledger lists every death in town. The last line is still blank.", choices=[
    CheckedChoice("Read it", KNW, Scene("You learn a word that burns.", [object_change(EMBER, 1)]), Scene("You read your name.", [stat_change(-3, REA)])),
    Choice("Close it", Scene("The pages keep turning inside."))]))
LIBRARIAN = Event(501, "Librarian", Scene("The archivist hums the bell's tune.", choices=[
    Choice("Hum along", Scene("She teaches you the rest of it.", [object_change(STILLNESS, 1)]), cost=[stat_change(-2, REA)]),
    Choice("Ask her to stop", Scene("She stops breathing too.", [stat_change(-1, REA), exp_change(4)]))]))
INK = _meets(502, "The ink of an old register gets up and straightens its tie.", foes.INK_CLERK, "The page is blank now.")
LAST_ROW = _meets(503, "Someone reads aloud in the last row. The dates are tomorrow's.", foes.READER, "The book closes on its own bookmark.")
SHELVES = Event(504, "Shelves", Scene("One shelf holds the diaries of people who never lived.", choices=[
    Choice("Take one", Scene("It starts on the day you were born.", [object_change(OLD_DIARY, 1)])),
    CheckedChoice("Put them in order", KNW, Scene("Together, they make a map.", [exp_change(9)]), Scene("There is a gap for yours.", [object_change(SLEEPLESS, 1)]))]))
PAPER_CUTS = Event(505, "Paper", Scene("A gust turns the reading room into a storm of paper.", choices=[
    CheckedChoice("Catch the right page", DEX, Scene("A hymn, almost whole.", [object_change(HYMN_SHEET, 1)]), Scene("You catch all the wrong ones.", [stat_change(-2, STA)])),
    Choice("Close the window", Scene("There is no window.", [stat_change(-1, REA)]))]))

# --- Hollow woods : numbers 600 to 699 ---

WIDOW = Event(600, "Lantern", Scene("A widow with a lantern asks if you have seen her husband.", choices=[
    Choice("Show her the locket", Scene("She weeps, and gives you something.", [object_change(SMELLING_HERBS, 1), exp_change(8)]), condition=owns(LOCKET.name)),
    Choice("Say no", Scene("She doesn't believe you.", [start_battle([foes.LANTERN_WIDOW], Scene("The lantern goes out."))]))]))
FOREMANS_CAMP = _meets(601, "A foreman counts his workers. His shadow counts them again.", [foes.FOREMAN, foes.SHADOW], "The camp is empty.", object_change(LOCKET, 1))
BRIARS = _meets(602, "A child sits in the briars. Then the briars stand up.", foes.BRIAR_CHILD, "The thorns are only thorns.")
STAG = Event(603, "Stag", Scene("A stag without anything inside looks at you.", choices=[
    CheckedChoice("Stand still", LCK, Scene("It bows, and leaves something behind.", [object_change(HORSESHOE, 1)]), Scene("It has seen others stand still.", [
        start_battle([foes.HOLLOW_STAG], Scene("Leaves pour out of it.", [exp_change(3)]))])),
    Choice("Walk away slowly", Scene("It walks beside you, for an hour.", [stat_change(2, DOOM)]))]))
GOAT = Event(604, "Goat", Scene("A goat follows a path that isn't there.", choices=[
    CheckedChoice("Follow it", PER, Scene("It knows the way out, and wants to come.", [object_change(OLD_GOAT, 1)]), Scene("It was lost too.", [stat_change(-2, STA)])),
    Choice("Make your own way", Scene("You come back at night.", [stat_change(3, DOOM), exp_change(3)]))]))
HUNTERS_HUT = Event(605, "Hut", Scene("A hunter's hut. The soup is still hot, and the dust is thick.", choices=[
    Choice("Eat", Scene("It tastes like home.", [stat_change(3, STA), stat_change(-1, REA)])),
    Choice("Search the shelves", Scene("Someone was ready to leave.", [object_change([BLACK_BREAD, GRAVE_SALT, LAMP_OIL], 1)]), cost=[stat_change(1, DOOM)])]))

# --- Infirmary : numbers 700 to 799 ---

TWICE_STITCHED = _meets(700, "The patient of bed nine died this morning. He asks you the time.", foes.STITCHED_PATIENT, "You close his eyes again.")
CLOSED_WARD = _meets(701, "The nurse of the closed ward says you are late for your treatment.", foes.NIGHT_NURSE, "The ward has been empty for years.")
SHARED_FEVER = _meets(702, "Everyone in the room shivers at the same moment.", foes.FEVER, "Someone asks for soup.")
SHORT_OF_HANDS = Event(703, "Night shift", Scene("They are short of hands tonight.", choices=[
    CheckedChoice("Hold the lamp for the surgeon", DEX, Scene("Your hand doesn't shake.", [exp_change(8), funds_change(1)]), Scene("You look at the wrong moment.", [stat_change(-2, REA)])),
    CheckedChoice("Talk to the patients", CHA, Scene("One of them saw what you are looking for.", [exp_change(8)]), Scene("One of them recognizes you.", [stat_change(-2, REA)])),
    Choice("Take what you need", Scene("Nobody sees you.", [object_change(LINEN_STRIPS, 1), stat_change(2, DOOM)]))]))
STERILIZER = Event(704, "Steam", Scene("The sterilizer whistles a tune you know.", choices=[
    CheckedChoice("Open the valve", KNW, Scene("Silence, at last.", [exp_change(6)]), Scene("Steam.", [object_change(SCALDED_HANDS, 1)])),
    Choice("Whistle the end of it", Scene("Something under the floor is satisfied.", [stat_change(1, REA), stat_change(2, DOOM)]))]))

# --- Weaving mill : numbers 800 to 899 ---

LOOMS = _meets(800, "The looms work by themselves. No, not by themselves.", foes.LOOM_SPIDER, "The threads hang loose.")
BOBBINS = _meets(801, "A girl changes the bobbins. The mill has been closed for thirty years.", foes.BOBBIN_GIRL, "She was only waiting for the end of her shift.")
SHIFT_CHANGE = _meets(802, "\"You are late,\" says the overseer, and he opens his watch.", foes.OVERSEER, "The machines stop, one after the other.", funds_change(1))
HALF_A_CLOTH = Event(803, "Cloth", Scene("The cloth on the loom shows this very room, and you in it.", choices=[
    Choice("Cut yourself out", Scene("Your shadow stays on the cloth.", [object_change(BORROWED_SHADOW, 1), stat_change(-5, DOOM)])),
    CheckedChoice("Read what comes next", PER, Scene("You learn who is behind the door.", [exp_change(9)]), Scene("It ends soon.", [stat_change(-3, REA)]))]))
GEARS = Event(804, "Gears", Scene("Something shines between two gears.", choices=[
    CheckedChoice("Reach for it", DEX, Scene("Good gloves.", [object_change(WORK_GLOVES, 1)]), Scene("The gears move once.", [object_change(CRUSHED_FINGERS, 1)])),
    Choice("Leave it there", Scene("The gears look disappointed."))]))
APPRENTICES = Event(805, "Apprentice", Scene("An apprentice hides under a table, and asks you not to say it.", choices=[
    Choice("Offer them another job", Scene("They don't look back.", [object_change(APPRENTICE, 1)]), cost=[funds_change(-1)],
           condition=lambda state: can_pay(1)(state) and len(state.character.allies) < 3),
    Choice("Say nothing", Scene("They leave you what they stole.", [object_change([BLACK_BREAD, COAL_SPADE, CRACKED_LENS], 1)])),
    Choice("Call the overseer", Scene("You are paid. You don't sleep well.", [funds_change(2), stat_change(-3, REA)]))]))

# --- Gods : numbers 900 to 999, only during the runs of each one ---

HYMN_UNDER_WATER = Event(900, "Hymn", Scene("Every drain in the street sings.", choices=[
    CheckedChoice("Cover your ears", STR, Scene("You feel it in your teeth.", [exp_change(6)]), Scene("You sing too.", [stat_change(-3, REA)])),
    Choice("Listen to the end", Scene("You know the words now.", [object_change(SPELLS, 1), stat_change(4, DOOM)]))]), specific_god=DROWNED_CHOIR.name)
WARM_ASHES = Event(901, "Ashes", Scene("Warm ashes fall. Children catch them with their tongues.", choices=[
    Choice("Send them home", Scene("They have your voice when they answer.", [stat_change(-2, REA)])),
    Choice("Taste them", Scene("You feel strong, and very old.", [stat_change(3, STA), stat_change(3, DOOM)]))]), specific_god=ASH_MOTHER.name)
SAINTS_DAY = Event(902, "Procession", Scene("A procession carries a lantern with nobody under it.", choices=[
    Choice("Walk with them", Scene("The light doesn't burn.", [stat_change(3, REA), stat_change(3, DOOM)])),
    CheckedChoice("Look at who carries it", PER, Scene("You write down the names.", [exp_change(10)]), Scene("You carry it.", [object_change(SLEEPLESS, 1)]))]),
    specific_god=LANTERN_SAINT.name)
ROOTS = Event(903, "Roots", Scene("Roots came through the floor of your room, and held your hand while you slept.", choices=[
    CheckedChoice("Pull free", STR, Scene("They let go, slowly.", [exp_change(6)]), Scene("They don't.", [stat_change(-2, STA)])),
    Choice("Sleep a little more", Scene("You are heavy, and calm.", [stat_change(2, STA), stat_change(4, DOOM)]))]), specific_god=PATIENT_ROOT.name)
LOST_HOUR = Event(904, "Hour", Scene("Every clock in town skips the same hour.", choices=[
    CheckedChoice("Remember it", KNW, Scene("You were somewhere. You learned something.", [exp_change(15)]), Scene("You were somewhere. You did something.", [stat_change(-3, REA)])),
    Choice("Let it go", Scene("It was a short hour.", [stat_change(Range(-2, 2), DOOM)]))]), specific_god=WEAVER_OF_HOURS.name)
GODS = [HYMN_UNDER_WATER, WARM_ASHES, SAINTS_DAY, ROOTS, LOST_HOUR]

# --- Flooded galleries : numbers 950 to 999, only during a mystery ---

COLD_WATER = Event(950, "Water", Scene("The water is up to your chest.", choices=[
    CheckedChoice("Swim", STR, Scene("There is air on the other side.", [exp_change(4)]), Scene("There isn't.", [stat_change(-2, STA)])),
    Choice("Go around", Scene("You lose the light for a while.", [stat_change(2, DOOM)]))]))
LUNCH_BOX = Event(951, "Lunch box", Scene("A lunch box floats by. It is still closed.", choices=[
    Choice("Open it", Scene("The bread is dry.", [object_change(BLACK_BREAD, 1)])), Choice("Leave it", Scene("It follows you.", [stat_change(-1, REA)]))]))
FORTY_LAMPS = _meets(952, "Forty lamps are lit under the water. One comes up.", foes.DROWNED_MINER, "Thirty-nine lamps.")
KNOCKING = Event(953, "Knocking", Scene("Someone knocks on the other side of the rock, in groups of three.", choices=[
    Choice("Knock back", Scene("It stops for good.", [stat_change(-2, REA), exp_change(6)])), Choice("Keep quiet", Scene("It gets closer.", [stat_change(1, DOOM)]))]))

MARKET = [AUCTION, PICKPOCKET, WAX_SELLER, SCALES, ALLEY, LAST_SHOW]
MINE = [CAVE_IN, DROWNED_SHAFT, LAMP_ON_THE_FLOOR, BLACK_DUST, CRAWLERS, BLIND_SEAM]
CHAPEL = [EMPTY_PEWS, THE_DEACON, CHOIR, NINTH_TOMB, FONT, FOUNDER]
DOCKS = [NET_FULL_OF_KEYS, FLARE, BRIDE, NIGHT_CARGO, TIDE]
ARCHIVE = [LEDGER, LIBRARIAN, INK, LAST_ROW, SHELVES, PAPER_CUTS]
WOODS = [WIDOW, FOREMANS_CAMP, BRIARS, STAG, GOAT, HUNTERS_HUT]
INFIRMARY = [TWICE_STITCHED, CLOSED_WARD, SHARED_FEVER, SHORT_OF_HANDS, STERILIZER]
MILL = [LOOMS, BOBBINS, SHIFT_CHANGE, HALF_A_CLOTH, GEARS, APPRENTICES]
GALLERIES = [COLD_WATER, LUNCH_BOX, FORTY_LAMPS, KNOCKING]
