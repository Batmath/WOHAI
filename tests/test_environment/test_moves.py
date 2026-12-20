"""The list of possible moves, on a small invented game."""
import copy
import random
import re

from environment.battle import CombatAction
from environment.character import Character
from environment.conditions import Ally, Injury, Perk, Spell
from environment.enemies import Drop, Enemy, EnemyAttack
from environment.event import CheckedChoice, Choice, Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location, ShopLocation
from environment.modifiers import end_mystery, exp_change, funds_change, object_change, start_battle, stat_change
from environment.moves import current_screen, possible_moves
from environment.mystery import Mystery, MysteryStep
from environment.passives import StatBonus
from environment.status import Status
from environment.types import BLACK_MARKET, ActionCategory, EnemyType, StatName, Stats, Timeline

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def small_game(seed=0, **character):
    def heal(state):
        state.change_stat(STA, 3)
    rest = Choice("Rest", Scene("You sleep.", [stat_change(3, STA), stat_change(3, REA)]), cost=[stat_change(3, DOOM)])
    stick, drink = Item("Stick", sell_price=1, throw_damage=2, slot="A", passives=[StatBonus(1, StatName.STR)]), \
        Item("Drink", sell_price=1, usable=True, usable_combat=True, use_effect=heal, consume_chance=1)
    wolf = Enemy("Wolf", 6, 10, EnemyType.MONSTER, [EnemyAttack("bite", 2)], xp=8, drops=[Drop([object_change(stick, 1)], 0.5)])
    ghost = Enemy("Ghost", 5, 0, EnemyType.GHOST, [EnemyAttack("scream", 1)], banishable=True, immune_to=lambda state, source: True)
    shop = ShopLocation([(stick, 1), (drink, 1), (Item("Hat", slot="B"), 2), (Item("Lamp"), 2)], offer_size=2,
                        discount_items=[drink], name="Shop", visit_cost=[stat_change(2, DOOM)])
    healer = Location(name="Healer", investigable=False, actions=lambda state: [
        Choice(f"Heal {i.name}", Scene("Healed.", [object_change(i, -1)])) for i in state.character.injuries])
    library, park = Location(name="Library"), Location(name="Park")
    events = [
        Event(1, "wolf", Scene("A wolf !", choices=[
            Choice("Fight", Scene("It jumps.", [start_battle([wolf, wolf], victory=Scene("It runs.", [funds_change(2)]))])),
            CheckedChoice("Hide", StatName.DEX, Scene("It leaves."), Scene("It bites.", [object_change(Injury(1, "Bite"), 1)]))])),
        Event(2, "ghost", Scene("Cold air.", [start_battle([ghost])])),
        Event(3, "bag", Scene("A bag.", choices=[Choice("Take", Scene("Yours.", [object_change([stick, drink], 1), exp_change(20)]))]))]
    town = Location(events, name="Town", sub_locations=[shop, healer, library, park], default_sub_locations=[shop, healer],
                    visit_cost=[stat_change(1, DOOM)])
    forest = Location(events, name="Forest", visit_cost=[stat_change(1, DOOM)])
    tiles = [Location(events, name=f"Room {i}", single_visit=True) for i in range(4)]
    manor = Location(name="Manor", sub_locations=tiles, enclosed=True)
    end = Event(9, "end", Scene("The end.", choices=[Choice("Burn", Scene("A.", [end_mystery("A")])),
                                                     Choice("Flee", Scene("B.", [end_mystery("B")]))]))
    clue = Event(8, "clue", Scene("A clue."))
    mysteries = [Mystery("The well", {Timeline.A: [MysteryStep([forest], [clue, end])]}),
                 Mystery("The manor", {Timeline.A: [MysteryStep([town], [clue]), MysteryStep([manor], [end])]})]
    actions = [CombatAction("Punch", ActionCategory.OFFENSIVE, 60, damage=2, hit_chance=80),
               CombatAction("Run", ActionCategory.DEFENSIVE, 100, lambda s: s.escape_battle())]
    actions += [CombatAction(n, ActionCategory.SPIRITUAL, 40, lambda s, n=n: s.battle.add_ritual_step(s, n)) for n in ("Clap", "Bow")]
    character.setdefault("funds", 3)
    house = Location(name="House", investigable=False, actions=[rest])
    return GameState(Character(Stats(STR=5, DEX=6, STA=12, REA=12), **character), seed=seed, combat_actions=actions,
                     ritual_choices=("Clap", "Bow"), ritual_hint_chance=0.5, locations=[house, town, forest, manor],
                     home=Location(name="Home", investigable=False, has_storage=True), mysteries=mysteries,
                     final_mystery=Mystery("The tower", {Timeline.A: [MysteryStep([forest], [end])]}),
                     perks=[Perk(f"Perk {i}") for i in range(5)], town_effects=[Status("Fog"), Status("Rain")])

def texts(state):
    """Texts of the moves, without the costs in Doom of this small game."""
    return [re.sub(r" \(\+[123] DOOM\)", "", move.text) for move in possible_moves(state)]

def play(state, *names):
    for name in names:
        possible_moves(state)[texts(state).index(name)].play(state)
    return state

def started(**character):
    return play(small_game(**character), "Confirm the city planning", "Start The well")


# --- Each screen ---

def test_a_run_starts_with_the_city_planning_then_home():
    state = small_game()
    assert current_screen(state) == "city planning"
    assert texts(state) == ["Confirm the city planning", "Disable Shop", "Disable Healer"]         # two are already active
    play(state, "Disable Shop")
    assert texts(state) == ["Confirm the city planning", "Disable Healer", "Enable Shop", "Enable Library", "Enable Park"]
    play(state, "Enable Library", "Confirm the city planning")
    assert current_screen(state) == "town" and texts(state) == ["Start The well", "Start The manor"]         # no resting

def test_town_during_a_mystery():
    state = started()
    around = ["Go to House", "Investigate Town", "Go to Shop", "Go to Healer", "Investigate Forest", "Investigate Manor"]
    assert state.location is None and texts(state) == around                   # the home between two mysteries is closed
    play(state, "Go to House")
    assert current_screen(state) == "place" and texts(state) == ["Leave House", "Rest"]
    play(state, "Rest", "Leave House")
    assert texts(state) == around

def test_character_shut_in_the_manor():
    state = play(small_game(), "Confirm the city planning", "Start The manor", "Investigate Town")
    rooms = {"Investigate Room 0", "Investigate Room 1", "Investigate Room 2", "Investigate Room 3"}
    assert set(texts(state)) == rooms
    end = state.mystery.target.name
    other = next(room for room in sorted(rooms) if end not in room)
    state.event_rng = random.Random(3)
    play(state, other)
    while current_screen(state) != "town":
        (state.escape_battle() if state.battle else possible_moves(state)[-1].play(state))
    assert other not in texts(state)                                                               # visited once

def test_event_only_offers_unlocked_choices():
    state = small_game()
    state.scene = Scene("?", choices=[Choice("A", Scene("a")), Choice("B", Scene("b"), condition=lambda s: False)])
    assert current_screen(state) == "event" and texts(state) == ["A"]
    state.scene = Scene("?", choices=[Choice("B", Scene("b"), condition=lambda s: False)])
    assert texts(state) == ["Go on"]
    play(state, "Go on")
    assert current_screen(state) == "city planning"

def test_place_for_a_single_action():
    state = started()
    state.locations[0].single_action = True
    play(state, "Go to House")
    assert texts(state) == ["Rest"]                                  # can't leave without doing something
    play(state, "Rest")
    assert state.location is None and current_screen(state) == "town"
    state.locations[0].actions = []
    play(state, "Go to House")
    assert texts(state) == ["Leave House"]                           # unless there is nothing to do

def test_choice_telling_its_outcome():
    state = started()
    state.scene = Scene("?", choices=[Choice("Hot", Scene("a", [stat_change(2, STA)]), tells_outcome=True), Choice("Cold", Scene("b", [stat_change(2, STA)]))])
    assert [m.text for m in possible_moves(state)] == ["Hot (+2 STA)", "Cold"]

def test_shop():
    state = play(started(funds=1), "Go to Shop")
    moves = texts(state)
    assert current_screen(state) == "place" and moves[0] == "Leave Shop" and "Other items" in moves
    assert "Buy a discount item" in moves and all("(1 FND)" in m for m in moves if m.startswith("Buy ") and "discount" not in m)
    play(state, "Buy a discount item")
    assert not any(m.startswith("Buy") for m in texts(state)) and "Use Drink" in texts(state)
    play(state, "Leave Shop")
    assert state.location.name == "Town" and current_screen(state) == "town"

def test_hidden_item_never_in_the_moves_without_the_card():
    for seed in range(30):
        without = play(small_game(seed, funds=9), "Confirm the city planning", "Start The well", "Go to Shop")
        hidden = without.shop_offer[-1][0].name
        assert not any(m.startswith(f"Buy {hidden} ") for m in texts(without))
        without.gain(Perk("Card", tags={BLACK_MARKET}))
        assert any(m.startswith(f"Buy {hidden} ") for m in texts(without))

def test_battle():
    state = started(inventory=[Item("Brick", throw_damage=1), Item("Hat", slot="B")])
    state.start_battle([Enemy("Rat", 9, 0, EnemyType.MONSTER), Enemy("Rat", 9, 0, EnemyType.MONSTER)])
    assert current_screen(state) == "battle"
    assert texts(state) == ["Play the turn", "Queue Punch (60)", "Queue Run (100)", "Queue Clap (40)", "Queue Bow (40)",
                            "Target Rat (2)", "Throw Brick (1)"]
    play(state, "Queue Punch (60)", "Queue Run (100)")
    assert "Queue Punch (60)" not in texts(state) and "Queue Clap (40)" in texts(state)             # 40 left
    play(state, "Take back Run", "Target Rat (2)", "Throw Brick (1)", "Play the turn")
    assert state.battle.enemies[0].health == 9 and state.battle.enemies[1].health < 9 and state.battle.turn == 2

def test_level_up():
    state = started(exp=99)
    assert "Level up" not in texts(state)
    state.change_exp(1)
    play(state, "Level up")
    assert current_screen(state) == "level up" and len(texts(state)) == 3 * 8 + 1
    play(state, "Other perks (+4 DOOM)")
    play(state, next(t for t in texts(state) if t.endswith("+4 STA")))
    assert state.character.level == 2 and len(state.character.perks) == 1 and current_screen(state) == "town"

def test_items_storage_spells_and_allies():
    spell, ally = Spell("Light", use_effect=lambda s: None), Ally("Dog")
    state = play(small_game(inventory=[Item("Hat", slot="B", sell_price=2)], storage=[Item("Box", discardable=False)],
                            spells=[spell], allies=[ally]), "Confirm the city planning")
    moves = texts(state)[2:]
    assert moves == ["Store Hat", "Take Box", "Cast Light", "Equip Hat", "Sell Hat (+2 FND)", "Discard Hat", "Discard Light", "Discard Dog"]
    play(state, "Equip Hat", "Take Box")
    assert "Discard Box" not in texts(state) and [i.name for i in state.character.inventory] == ["Box"]

def test_storage_only_where_it_can_be_reached():
    assert not any(text.startswith("Store") for text in texts(started(inventory=[Item("Hat")])))

def test_menus_group_the_moves():
    state = started(inventory=[Item("Hat", slot="B")], allies=[Ally("Dog")])
    menus = {re.sub(r" \(\+[123] DOOM\)", "", m.text): m.menu for m in possible_moves(state)}
    assert menus["Investigate Town"] == menus["Go to Shop"] == ("Town",) and menus["Go to House"] == ("House",) and menus["Investigate Forest"] == ("Forest",)
    assert menus["Equip Hat"] == menus["Discard Hat"] == ("Items", "Hat") and menus["Discard Dog"] == ("Allies", "Dog")

def test_identical_items_give_one_move():
    state = started(inventory=[Item("Hat"), Item("Hat")])
    assert texts(state).count("Discard Hat") == 1

def test_moving_an_item_below_zero_stamina_kills():
    state = play(small_game(inventory=[Item("Hat")]), "Confirm the city planning")
    state.change_stat(STA, -13)
    assert not state.is_over
    play(state, "Store Hat")
    assert state.end_reason == "death" and possible_moves(state) == [] and current_screen(state) is None

def test_moves_tell_the_stat_checked_and_the_cost():
    state = started()
    assert [m.text for m in possible_moves(state)][1:3] == ["Investigate Town (+1 DOOM)", "Go to Shop (+2 DOOM)"]
    state.scene = Scene("?", choices=[CheckedChoice("Force", StatName.STR, Scene("a"), Scene("b"), cost=[stat_change(-1, STA)])])
    assert [m.text for m in possible_moves(state)] == ["Force [STR] (-1 STA)"]

def test_final_mystery_comes_last_then_the_run_is_won():
    state = play(small_game(), "Confirm the city planning")
    for name in ("The well", "The manor"):
        assert "Start The tower" not in texts(state)
        state.set_mystery(next(m for m in state.mysteries if m.name == name))
        state.finish_mystery("A")
        assert state.location is state.home and not state.is_over
    assert texts(state)[0] == "Start The tower"
    play(state, "Start The tower", "Investigate Forest", "Burn")
    assert state.end_reason == "victory"


# --- Whole runs, played at random ---

def random_run(seed, steps=3000):
    state, player, log = small_game(seed), random.Random(seed), []
    for _ in range(steps):
        moves = possible_moves(state)
        if not moves:
            break
        # Moves that only go round in circles are played less often
        weights = [0.05 if m.text.startswith(("Store", "Take", "Equip", "Target", "Disable", "Enable")) else 1 for m in moves]
        move = player.choices(moves, weights)[0]
        log.append(move.text)
        move.play(state)
    return state, log

def test_random_player_always_has_a_move_until_the_end():
    ends = {}
    for seed in range(300):
        state, _ = random_run(seed)
        assert state.is_over, f"seed {seed} : {current_screen(state)}"
        ends[state.end_reason] = ends.get(state.end_reason, 0) + 1
    assert set(ends) == {"death", "doom", "victory"}, ends

def test_same_seed_and_same_moves_give_the_same_run():
    (a, moves_a), (b, moves_b) = random_run(12), random_run(12)
    assert moves_a == moves_b and a.log == b.log and vars(a.character.current_stats) == vars(b.character.current_stats)

def test_listing_the_moves_changes_nothing():
    state = random_run(5, steps=40)[0]
    other = copy.deepcopy(state)
    for _ in range(10):
        possible_moves(other)
    assert texts(state) == texts(other) and state.event_rng.random() == other.event_rng.random()
    assert state.shop_rng.random() == other.shop_rng.random() and state.combat_rng.random() == other.combat_rng.random()


def test_mysteries_can_be_drawn_again_only_before_the_first_one():
    pool = [Mystery(f"Case {i}", {Timeline.A: [MysteryStep([Location(name="x")], [Event(i, "e", Scene("s", [end_mystery("A")]))])]}) for i in range(8)]
    state = GameState(Character(Stats(STA=9, REA=9)), seed=4, mysteries=pool, number_of_mysteries=3)
    state.close_city_planning()
    first = [m.name for m in state.mysteries]
    assert len(first) == 3 and "Other mysteries" in texts(state)
    seen = set(first)
    for _ in range(10):
        play(state, "Other mysteries")
        seen.update(m.name for m in state.mysteries)
        assert len(state.mysteries) == 3
    assert len(seen) > 5 and state.character.current_stats.DOOM == 0
    play(state, texts(state)[0])
    assert not state.can_reroll_mysteries()
    state.finish_mystery("A")
    assert "Other mysteries" not in texts(state)
