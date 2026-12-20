"""The 20 random events of Hollowmere : 6 can happen anywhere, the others belong to one place."""
from environment.event import CheckedChoice, Choice, ConditionalChoice, Event, Scene
from environment.modifiers import exp_change, funds_change, object_change, start_battle, stat_change
from environment.types import StatName
from sample_game import enemies as foes
from sample_game.things import (BRUISED_RIBS, EMBER, FLARE_PISTOL, LOCKET, MINER_LAMP, OLD_MINER, PICKAXE, SALT_TONGUE,
                                SATCHEL, SMELLING_HERBS, STILLNESS, STRAY_CAT, VIGIL_CANDLE)
from sample_game.tools import has

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM

# --- Anywhere : numbers 1 to 99 ---

FOLLOWING_STEPS = Event(1, "Steps", Scene("Footsteps match yours, one second late.", choices=[
    Choice("Turn around", Scene("A hound made of coal dust.", [start_battle([foes.PIT_HOUND], Scene("It crumbles."))])),
    CheckedChoice("Keep walking", StatName.PER, Scene("They stop at the corner.", [exp_change(3)]),
                  Scene("They don't.", [stat_change(-2, REA)]))]))

BLACK_CAT = Event(2, "Cat", Scene("A soot-black cat sits on your doorstep.", choices=[
    ConditionalChoice("Share your bread", lambda state: state.character.funds >= 1,
                      Scene("It decides you are its owner.", [funds_change(-1), object_change(STRAY_CAT, 1)]),
                      Scene("You have nothing to share.")),
    Choice("Shoo it away", Scene("It leaves soot on your boots."))]), condition=lambda state: not state.character.allies)

TOLLING = Event(3, "Tolling", Scene("The bell rings thirteen times. Someone is standing in the belfry.", [
    start_battle([foes.BELL_RINGER], Scene("The bell is quiet."))]))

LOST_PURSE = Event(4, "Purse", Scene("A purse lies in the gutter, heavy with coins.", choices=[
    Choice("Keep it", Scene("Nobody comes for it.", [funds_change(3), stat_change(1, DOOM)])),
    Choice("Leave it at the inn", Scene("The innkeeper thanks you.", [exp_change(4)]))]))

WINDOW_LIGHT = Event(5, "Window", Scene("A lamp burns in a window of a house that burned down years ago.", choices=[
    CheckedChoice("Knock", StatName.CHA, Scene("An old woman gives you a candle.", [object_change(VIGIL_CANDLE, 1)]),
                  Scene("The lamp goes out, and so do you.", [stat_change(-3, REA)])),
    Choice("Look away", Scene("It follows you for three streets."))]))

COUGHING_MAN = Event(6, "Cough", Scene("A man coughs black dust and asks for water.", choices=[
    Choice("Help him", Scene("He tells you where the old shaft is.", [exp_change(5)]), cost=[stat_change(-1, STA)]),
    Choice("Walk on", Scene("The cough follows you."))]))

# --- Market square : numbers 100 to 199 ---

AUCTION = Event(100, "Auction", Scene("An auction for the belongings of a missing family.", choices=[
    Choice("Bid", Scene("You win a satchel.", [object_change(SATCHEL, 1)]), cost=[funds_change(-2)],
           condition=lambda state: state.character.funds >= 2),
    Choice("Watch", Scene("Nobody bids on the portrait.", [stat_change(-1, REA)]))]))

PICKPOCKET = Event(101, "Pickpocket", Scene("A child bumps into you and runs.", choices=[
    CheckedChoice("Chase", StatName.DEX, Scene("You get your coins back, and more.", [funds_change(1)]),
                  Scene("Gone.", [funds_change(-2)])),
    Choice("Let it go", Scene("The child waves from a roof."))]))

WAX_SELLER = Event(102, "Candle seller", Scene("The candle seller is made of his own wax.", [start_battle([foes.TALLOW_MAN], Scene("The stall smells of honey."))]))

# --- Old mine : numbers 200 to 299 ---

CAVE_IN = Event(200, "Cave-in", Scene("The ceiling groans.", choices=[
    CheckedChoice("Run", StatName.DEX, Scene("You make it out.", [exp_change(3)]), Scene("Stones hit you.", [object_change(BRUISED_RIBS, 1)])),
    CheckedChoice("Hold the beam", StatName.STR, Scene("It holds.", [exp_change(6)]), Scene("It doesn't.", [stat_change(-3, STA)]))]))

DROWNED_SHAFT = Event(201, "Drowned shaft", Scene("A miner climbs out of the flooded shaft, still holding his pick.", choices=[
    Choice("Fight", Scene("He swings.", [start_battle([foes.DROWNED_MINER], Scene("He sinks back.", [object_change(PICKAXE, 1)]))])),
    CheckedChoice("Talk to him", StatName.CHA, Scene("He remembers his name, and follows you.", [object_change(OLD_MINER, 1)]),
                  Scene("He doesn't remember you.", [start_battle([foes.DROWNED_MINER], Scene("He sinks back."))]))]))

LAMP_ON_THE_FLOOR = Event(202, "Lamp", Scene("A lamp still burns at the end of a gallery.", choices=[
    Choice("Take it", Scene("It is warm.", [object_change(MINER_LAMP, 1)])),
    Choice("Blow it out", Scene("Something sighs in the dark.", [stat_change(-1, REA), exp_change(2)]))]))

# --- Chapel : numbers 300 to 399 ---

EMPTY_PEWS = Event(300, "Pews", Scene("Every pew has a name carved in it. One is yours.", choices=[
    Choice("Sit", Scene("You pray without knowing to whom.", [stat_change(2, REA), stat_change(1, DOOM)])),
    Choice("Scratch your name out", Scene("The wood bleeds a little.", [object_change(SALT_TONGUE, 1), exp_change(5)]))]))

THE_DEACON = Event(301, "Sermon", Scene("The deacon turns to you. His face is a clock.", [
    start_battle([foes.CLOCKWORK_DEACON], Scene("The hands stop.", [exp_change(5)]))]))

# --- Docks : numbers 400 to 499 ---

NET_FULL_OF_KEYS = Event(400, "Keys", Scene("The fishermen pull up a net full of keys.", choices=[
    CheckedChoice("Search the net", StatName.PER, Scene("One key fits your door.", [exp_change(6)]), Scene("You cut your hand.", [stat_change(-2, STA)])),
    Choice("Help them throw it back", Scene("They pay you for your time.", [funds_change(1)]))]))

FLARE = Event(401, "Flare", Scene("A boat fires a flare, then sinks without a sound.", choices=[
    Choice("Dive for it", Scene("The pistol is still dry.", [object_change(FLARE_PISTOL, 1), stat_change(-2, STA)])),
    Choice("Watch the water", Scene("Moths rise from where it sank.", [start_battle([foes.MOTH_SWARM], Scene("The water is calm."))]))]))

# --- Archive : numbers 500 to 599 ---

LEDGER = Event(500, "Ledger", Scene("A ledger lists every death in town. The last line is still blank.", choices=[
    CheckedChoice("Read it", StatName.KNW, Scene("You learn a word that burns.", [object_change(EMBER, 1)]), Scene("You read your name.", [stat_change(-3, REA)])),
    Choice("Close it", Scene("The pages keep turning inside."))]))

LIBRARIAN = Event(501, "Librarian", Scene("The archivist hums the bell's tune.", choices=[
    Choice("Hum along", Scene("She teaches you the rest of it.", [object_change(STILLNESS, 1)]), cost=[stat_change(-2, REA)]),
    Choice("Ask her to stop", Scene("She stops breathing too.", [stat_change(-1, REA), exp_change(4)]))]))

# --- Hollow woods : numbers 600 to 699 ---

WIDOW = Event(600, "Lantern", Scene("A widow with a lantern asks if you have seen her husband.", choices=[
    Choice("Show her the locket", Scene("She weeps, and gives you something.", [object_change(SMELLING_HERBS, 1), exp_change(6)]),
           condition=lambda state: has(state, "Tarnished locket")),
    Choice("Say no", Scene("She doesn't believe you.", [start_battle([foes.LANTERN_WIDOW], Scene("The lantern goes out."))]))]))

FOREMANS_CAMP = Event(601, "Camp", Scene("A foreman counts his workers. His shadow counts them again.", [
    start_battle([foes.FOREMAN, foes.SHADOW], Scene("The camp is empty.", [object_change(LOCKET, 1)]))]))

EVERYWHERE = [FOLLOWING_STEPS, BLACK_CAT, TOLLING, LOST_PURSE, WINDOW_LIGHT, COUGHING_MAN]
MARKET = [AUCTION, PICKPOCKET, WAX_SELLER]
MINE = [CAVE_IN, DROWNED_SHAFT, LAMP_ON_THE_FLOOR]
CHAPEL = [EMPTY_PEWS, THE_DEACON]
DOCKS = [NET_FULL_OF_KEYS, FLARE]
ARCHIVE = [LEDGER, LIBRARIAN]
WOODS = [WIDOW, FOREMANS_CAMP]
