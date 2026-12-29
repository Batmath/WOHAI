"""The actions of the player outside of combat : investigating, City Planning, resting, using, discarding, leveling up."""
import copy

import pytest

from environment.character import Character
from environment.conditions import Ally, Curse, Injury, Perk, Spell
from environment.event import Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location
from environment.modifiers import end_mystery, exp_change, object_change, stat_change
from environment.mystery import Mystery, MysteryStep, SideQuest
from environment.passives import MaxStatPercentBonus, StatBonus
from environment.status import ConditionsUnmet, Rule, Status
from environment.types import BLACK_MARKET, ILLICIT, StatName, Stats, Timeline, Trigger

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def game(sta=10, rea=10, character=None, **kw):
    return GameState(Character(Stats(STR=5, STA=sta, REA=rea), **(character or {})), **kw)

def stats(state):
    current = state.character.current_stats
    return current.STA, current.REA, current.DOOM

def event(name, *impacts):
    return Event(1, name, Scene(name, list(impacts)))


def mystery(place, *events, **kw):
    return Mystery("m", {Timeline.A: [MysteryStep([place], list(events))]}, **kw)


class TestInvestigating:
    def test_investigation_pays_doom_gives_exp_and_shows_an_event(self):
        state, forest = game(), Location([event("bear", stat_change(-2, STA))], name="Forest", visit_cost=[stat_change(1, DOOM)])
        assert state.investigate(forest).name == "bear"
        assert stats(state) == (8, 10, 1) and state.character.exp == 2 and state.location is forest

    def test_mystery_event_at_its_location_random_event_elsewhere(self):
        forest, hospital = Location([event("bear")], name="Forest"), Location([event("nurse")], name="Hospital")
        state = game()
        state.set_mystery(mystery(hospital, event("clue"), event("final", end_mystery("A"))))
        assert [state.investigate(place).name for place in (forest, hospital, forest, hospital)] == ["bear", "clue", "bear", "final"]
        assert state.mystery is None and state.completed_mysteries[0].ending == "A"
        assert state.investigate(hospital).name == "nurse"          # the mystery is over

    def test_dead_character_sees_no_event_and_gains_nothing(self):
        state, forest = game(), Location([event("bear")])
        state.character.add(Curse("price", passives=[MaxStatPercentBonus(-100, STA)]))
        assert state.investigate(forest) is None
        assert state.is_over and state.character.exp == 0

    def test_doom_of_the_visit_can_end_the_run(self):
        state = game()
        state.character.change_stat(DOOM, 99)
        assert state.investigate(Location([event("bear")], visit_cost=[stat_change(1, DOOM)])) is None
        assert state.end_reason == "doom"

    def test_refused_investigation_costs_nothing(self):
        cost = [stat_change(5, DOOM)]
        mansion, forest = Location(name="Mansion"), Location([event("bear")], name="Forest", visit_cost=cost)
        state = game()
        state.set_mystery(mystery(mansion, event("clue"), allowed_locations=[mansion]))
        for place in (forest, Location(name="Home", investigable=False, visit_cost=cost)):
            with pytest.raises(ValueError):
                state.investigate(place)
        assert stats(state)[2] == 0 and state.character.exp == 0

    def test_statuses_react_to_an_investigation(self):
        roads_closed = Status("Roads Closed", rules=[Rule(Trigger.ON_INVESTIGATION, lambda s: s.change_stat(DOOM, 1),
                                                          lambda s: "OUTSIDE" in s.location.name)])
        state = game()
        state.add_town_status(roads_closed)
        state.investigate(Location(name="Forest OUTSIDE")); state.investigate(Location(name="Downtown"))
        assert stats(state)[2] == 1


def downtown():
    places = [Location(name=n) for n in ("Shop", "Police", "Occult shop", "Vending machine")]
    return (Location(name="Downtown", sub_locations=places, default_sub_locations=places[:2]), *places)


class TestCityPlanning:
    def test_only_two_active_sub_locations(self):
        state = game()
        town, shop, police, occult, _ = downtown()
        assert state.active_sub_locations(town) == [shop, police]
        with pytest.raises(ConditionsUnmet):
            state.visit(occult)
        with pytest.raises(ConditionsUnmet):
            state.toggle_sub_location(occult)                       # already two
        state.toggle_sub_location(shop); state.toggle_sub_location(occult)
        state.visit(occult)
        assert state.active_sub_locations(town) == [police, occult]

    def test_city_planning_is_fixed_once_closed(self):
        state = game()
        town, shop, police, *_ = downtown()
        state.close_city_planning()
        with pytest.raises(ConditionsUnmet):
            state.toggle_sub_location(shop)
        assert state.active_sub_locations(town) == [shop, police]

    def test_city_planning_of_a_run_doesnt_change_the_others(self):
        a, b = game(), game()
        town, shop, police, *_ = downtown()
        a.toggle_sub_location(shop)
        assert a.active_sub_locations(town) == [police] and b.active_sub_locations(town) == [shop, police]

    def test_tiles_of_a_mansion_are_all_active(self):
        tiles = [Location(name=str(i)) for i in range(9)]
        mansion, state = Location(name="Mansion", sub_locations=tiles, enclosed=True), game()
        assert state.active_sub_locations(mansion) == tiles
        with pytest.raises(ValueError):
            state.toggle_sub_location(tiles[0])

    def test_invalid_default_sub_locations(self):
        a, b, c = (Location(name=n) for n in "abc")
        for defaults in ([a, b, c], [Location(name="elsewhere")]):
            with pytest.raises(ValueError):
                Location(sub_locations=[a, b, c], default_sub_locations=defaults)


def heal(state):
    state.change_stat(STA, 3)


class TestUsingAndDiscarding:
    def test_spell_costs_reason_and_is_kept(self):
        spell = Spell("Mend", use_effect=heal, reason_cost=2)
        state = game(character=dict(spells=[spell]))
        state.character.change_stat(STA, -5)
        state.use(spell)
        assert stats(state) == (8, 8, 0) and state.character.spells == [spell]

    @pytest.mark.parametrize("chance, low, high", [(0, 0, 0), (1, 200, 200), (0.2, 20, 60)])
    def test_consumed_according_to_its_chance(self, chance, low, high):
        lost = 0
        for seed in range(200):
            drink = Item("Drink", usable=True, use_effect=heal, consume_chance=chance)
            state = game(seed=seed, character=dict(inventory=[drink]))
            state.use(drink)
            lost += drink not in state.character.inventory
        assert low <= lost <= high

    def test_water_leaves_an_empty_bottle_even_with_a_full_inventory(self):
        empty = Item("Empty bottle")
        water = [Item("Water", usable=True, use_effect=heal, consume_chance=1,
                      consume_effect=object_change(empty, 1).apply) for _ in range(2)]
        state = game(character=dict(inventory=[*water, Item("a"), Item("b")]))       # 4 places, all taken
        state.set_mystery(mystery(Location(), event("e")))
        for bottle in water:
            state.use(bottle)
        assert [i.name for i in state.character.inventory] == ["a", "b", "Empty bottle", "Empty bottle"]
        assert state.character.storage == [] and not state.character.has(empty)      # each one is a new bottle
        assert state.mystery.items_discarded == 0                                    # consumed isn't discarded

    @pytest.mark.parametrize("chance, reason", [(0, 10), (1, 9)])
    def test_consume_effect_only_if_consumed(self, chance, reason):
        spell = Spell("Once", use_effect=heal, consume_chance=chance, consume_effect=lambda s: s.change_stat(REA, -1))
        state = game(character=dict(spells=[spell]))
        state.use(spell)
        assert stats(state)[1] == reason and state.character.has(spell) is (chance == 0)

    def test_what_cant_be_used(self):
        stored, combat_only = Item("a", usable=True, use_effect=heal), Item("b", usable_combat=True, use_effect=heal)
        locked, useless = Ally("c", use_effect=heal, use_condition=lambda s: False), Ally("d")
        state = game(character=dict(storage=[stored], inventory=[combat_only], allies=[locked, useless]))
        for obj in (stored, combat_only, locked, useless):
            with pytest.raises(ConditionsUnmet):
                state.use(obj)
        with pytest.raises(ValueError):
            state.use(Ally("stranger", use_effect=heal))

    def test_flesh_regrowth_kills_only_at_the_next_investigation(self):
        def regrow(state):
            state.gain(Curse("Price", passives=[MaxStatPercentBonus(-20, STA)]))
        spell = Spell("Flesh Regrowth", use_effect=regrow)
        state = game(sta=17, character=dict(spells=[spell]))
        for _ in range(22):
            state.use(spell)
        assert state.character.max_stat(STA) == -49 and not state.is_over
        state.investigate(Location([event("bear")]))
        assert state.end_reason == "death"

    @pytest.mark.parametrize("healed", [True, False])
    def test_leaving_a_screen_kills_unless_healed_before(self, healed):
        drink = Item("Drink", usable=True, use_effect=heal)
        state = game(character=dict(inventory=[drink]))
        state.change_stat(STA, -11)                                 # -1 STA, still on the same screen
        assert not state.is_over
        if healed:
            state.use(drink)
        state.check_stats()                                         # the storage is closed
        assert state.is_over is not healed

    def test_discard_removes_then_applies_the_effect(self):
        ally = Ally("Dog", discard_effect=lambda s: s.change_stat(REA, -2))
        state = game(character=dict(allies=[ally]))
        state.discard(ally)
        assert state.character.allies == [] and stats(state)[1] == 8

    def test_what_cant_be_discarded(self):
        cursed, locked = Item("a", discardable=False), Item("b", discard_condition=lambda s: False)
        injury = Injury(1, "Cut")
        state = game(character=dict(inventory=[cursed, locked], injuries=[injury]))
        for obj in (cursed, locked):
            with pytest.raises(ConditionsUnmet):
                state.discard(obj)
        with pytest.raises(TypeError):
            state.discard(injury)
        assert len(state.character.inventory) == 2

    def test_side_quest_discarding_two_items(self):
        for discarded, exp in ((1, 0), (2, 15)):
            items, ally = [Item("a"), Item("b")], Ally("Dog")
            state, quest = game(character=dict(inventory=list(items), allies=[ally])), \
                SideQuest("Discard 2 items", lambda s: s.mystery.items_discarded >= 2, [exp_change(15)])
            state.set_mystery(mystery(Location(), event("e"), side_quests=[quest]))
            for obj in [*items[:discarded], ally]:                  # an ally isn't an item
                state.discard(obj)
            state.finish_mystery("A")
            assert state.character.exp == 30 + exp                  # 30 for the mystery itself

    def test_statuses_react_to_what_is_used_or_discarded(self):
        occult_signs = Perk("Signs", rules=[Rule(Trigger.ON_USE, lambda s: s.change_exp(5), lambda s: isinstance(s.context.obj, Spell))])
        gift = Perk("Gift", rules=[Rule(Trigger.ON_DISCARD, lambda s: s.change_exp(50), lambda s: isinstance(s.context.obj, Ally))])
        spell, drink, ally = Spell("Mend", use_effect=heal), Item("Drink", usable=True, use_effect=heal), Ally("Dog")
        state = game(character=dict(spells=[spell], inventory=[drink], allies=[ally], perks=[occult_signs, gift]))
        state.use(spell); state.use(drink)
        assert state.character.exp == 5
        state.discard(drink); state.discard(ally)
        assert state.character.exp == 55

    def test_character_that_cant_gain_experience(self):
        def none(state):
            state.context.amount = min(0, state.context.amount)
        commoner = Perk("Commoner", rules=[Rule(Trigger.BEFORE_EXP_CHANGE, none)])
        state = game(character=dict(perks=[commoner], exp=20))
        state.investigate(Location([event("lesson", exp_change(10))]))
        assert state.character.exp == 20
        exp_change(-5).apply(state)
        assert state.character.exp == 15


class TestMysteryEffects:
    """What lasts until the end of the mystery."""

    def test_effects_until_the_end_of_the_mystery(self):
        def see(state):
            state.gain(Status("Third eye", passives=[StatBonus(1, StatName.KNW)], discardable=False, until_mystery_end=True))
        spell, scar = Spell("Third Eye", use_effect=see), Injury(1, "Scar")
        hangover = Injury(1, "Hangover", passives=[StatBonus(-1, StatName.STR)], until_mystery_end=True)
        state = game(character=dict(spells=[spell], injuries=[hangover, scar], curses=[Curse("Ears", until_mystery_end=True)]))
        state.set_mystery(mystery(Location(), event("e")))
        state.use(spell)
        c = state.character
        assert (c.stat(StatName.KNW), c.stat(StatName.STR)) == (1, 4)
        with pytest.raises(ConditionsUnmet):
            state.discard(c.effects[0])
        state.finish_mystery("A")
        assert (c.stat(StatName.KNW), c.stat(StatName.STR)) == (0, 5)
        assert c.injuries == [scar] and c.effects == [] and c.curses == [] and c.spells == [spell]

    def test_reactions_to_the_end_of_a_mystery_know_the_ending(self):
        friend = Ally("Friend", rules=[Rule(Trigger.ON_MYSTERY_END, lambda s: s.change_stat(REA, 1))])
        knight = Perk("Knight", rules=[Rule(Trigger.ON_MYSTERY_END, lambda s: s.change_stat(DOOM, 6),
                                            lambda s: s.mystery.ending != "A")])
        for ending, doom in (("A", 0), ("B", 6)):
            state = game(character=dict(allies=[copy.deepcopy(friend)], perks=[copy.deepcopy(knight)]))
            state.character.change_stat(REA, -3)
            state.set_mystery(mystery(Location(), event("e")))
            state.finish_mystery(ending)
            assert stats(state)[1:] == (8, doom)


class TestSelling:
    def test_items_are_sold_anywhere_without_limit(self):
        items = [Item("Knife", sell_price=2), Item("Hat", sell_price=1)]
        gift = Item("Gift")
        state = game(character=dict(inventory=[*items, gift]))
        state.set_mystery(mystery(Location(), event("e")))
        for item in items:
            state.sell(item)
        assert state.character.funds == 3 and state.character.inventory == [gift] and state.mystery.items_discarded == 0
        with pytest.raises(ConditionsUnmet):                          # no selling price
            state.sell(gift)
        with pytest.raises(ValueError):                               # already sold
            state.sell(items[0])

    def test_illicit_item_only_sold_with_the_yakuza_card(self):
        gun = Item("Gun", sell_price=3, tags={ILLICIT})
        state = game(character=dict(inventory=[gun]))
        with pytest.raises(ConditionsUnmet):
            state.sell(gun)
        state.gain(Perk("Yakuza Card", tags={BLACK_MARKET}))
        state.sell(gun)
        assert state.character.funds == 3


GENERIC, OWN, OTHER = [Perk(f"g{i}") for i in range(4)], Perk("own", specific_character=1), Perk("other", specific_character=2)
FILLER = Perk("Filler", instant=True, gain_impacts=[stat_change(2, STA), stat_change(2, REA)])

def leveling(exp=100, perks=None, **kw):
    return game(character=dict(id=1, exp=exp), perks=GENERIC + [OWN, OTHER] if perks is None else perks, **kw)


class TestLevelingUp:
    def test_three_different_perks_the_character_can_have(self):
        seen = set()
        for seed in range(100):
            names = [p.name for p in leveling(seed=seed).start_level_up()]
            assert len(set(names)) == 3
            seen |= set(names)
        assert seen == {"g0", "g1", "g2", "g3", "own"}

    def test_all_perks_option(self):
        seen = {p.name for seed in range(100) for p in leveling(seed=seed, all_perks=True).start_level_up()}
        assert "other" in seen

    def test_filler_perk_fills_the_places_left(self):
        state = leveling(perks=[OWN, OTHER], filler_perk=FILLER)
        assert [p.name for p in state.start_level_up()] == ["own", "Filler", "Filler"]

    def test_level_up_gives_the_perk_and_the_stat_and_spends_the_exp(self):
        state = leveling(exp=130)
        perk = state.start_level_up()[0]
        state.level_up(perk, StatName.STR)
        c = state.character
        assert (c.exp, c.level, c.stat(StatName.STR), [p.name for p in c.perks]) == (30, 2, 6, [perk.name])
        assert c.perks[0] is not perk and state.offered_perks is None
        c.exp = 100
        assert perk.name not in [p.name for p in state.draw_perks() + state.draw_perks()]

    @pytest.mark.parametrize("stat", [StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA, StatName.LCK])
    def test_level_up_raises_any_of_the_six_stats_by_one(self, stat):
        state = leveling()
        before = state.character.stat(stat)
        state.level_up(state.start_level_up()[0], stat)
        assert state.character.stat(stat) == before + 1

    def test_level_up_can_recover_stamina(self):
        state = leveling()
        state.character.change_stat(STA, -7)
        state.level_up(state.start_level_up()[0], STA)
        assert stats(state)[0] == 7

    def test_reroll_costs_doom(self):
        state = leveling()
        first = list(state.start_level_up())
        rerolls = [state.reroll_perks() for _ in range(5)]
        assert stats(state)[2] == 20 and any(r != first for r in rerolls)

    def test_reroll_that_empties_the_experience_cancels_the_level_up(self):
        def empties(state):
            state.character.exp = 0
        state = leveling(rules=[Rule(Trigger.AFTER_STAT_CHANGE, empties)])
        state.start_level_up()
        assert state.reroll_perks() == []
        assert state.offered_perks is None and state.character.level == 1

    def test_level_up_refused(self):
        state = leveling(exp=99)
        for action in (state.start_level_up, state.reroll_perks, lambda: state.level_up(None, STA)):
            with pytest.raises(ConditionsUnmet):
                action()
        state = leveling()
        offered = state.start_level_up()
        for perk, stat in ((OTHER, STA), (None, STA), (offered[0], DOOM)):
            with pytest.raises(ValueError):
                state.level_up(perk, stat)
        assert state.character.exp == 100 and state.character.level == 1

    def test_copied_game_goes_on_by_itself(self):
        town, shop, *_ = downtown()
        state = leveling(location=town)
        state.toggle_sub_location(shop)
        other = copy.deepcopy(state)
        other.toggle_sub_location(other.location.sub_locations[0])
        assert len(other.active_sub_locations(other.location)) == 2 and len(state.active_sub_locations(town)) == 1
        assert [p.name for p in other.start_level_up()] == [p.name for p in state.start_level_up()]
