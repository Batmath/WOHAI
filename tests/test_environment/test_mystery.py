import copy
import random
from collections import Counter

import pytest

from environment.character import Character
from environment.event import Choice, Event, Scene
from environment.gamestate import GameState
from environment.location import Location
from environment.modifiers import end_mystery
from environment.mystery import Mystery, MysteryProgress, MysteryStep, SideQuest
from environment.types import Stats, Timeline

HOSPITAL, DOWNTOWN, SCHOOL, FOREST, MANSION = (Location(name=n) for n in ("Hospital", "Downtown", "School", "Forest", "Mansion"))


def ev(text):
    return Event(0, text, Scene(text))

def progress(mystery, seed=0, timeline=Timeline.A):
    return MysteryProgress(mystery, timeline, random.Random(seed))

ROUTE = Mystery("Route", {Timeline.A: [MysteryStep([HOSPITAL], [ev("h1"), ev("h2")]),
                                       MysteryStep([DOWNTOWN], [ev("final")])]})


class TestRoute:
    def test_route_in_order_with_progress_text(self):
        p = progress(ROUTE)
        assert p.progress_text() == "Hospital 0/2"
        assert p.investigate(HOSPITAL).name == "h1" and p.progress_text() == "Hospital 1/2"
        assert p.investigate(HOSPITAL).name == "h2" and p.progress_text() == "Downtown 0/1"
        assert p.investigate(DOWNTOWN).name == "final"
        assert p.is_route_over and p.progress_text() == "Mystery solved"

    def test_other_locations_dont_advance_the_mystery(self):
        p = progress(ROUTE)
        assert p.investigate(DOWNTOWN) is None          # Downtown isn't the current step : a usual random event
        assert p.investigate(SCHOOL) is None
        assert p.progress_text() == "Hospital 0/2" and p.visits(DOWNTOWN) == 1

    def test_same_location_several_times_in_a_row(self):
        school = Mystery("School", {Timeline.A: [MysteryStep([SCHOOL], [ev(str(i)) for i in range(5)])]},
                         allowed_locations=[SCHOOL])
        p = progress(school)
        assert [p.investigate(SCHOOL).name for _ in range(5)] == ["0", "1", "2", "3", "4"] and p.is_route_over


class TestDrawnLocations:
    def test_hidden_location_drawn_once_and_reproducible(self):
        flood = Mystery("Flood", {Timeline.A: [MysteryStep([SCHOOL, FOREST, MANSION], [ev("found")])]})
        drawn = Counter(progress(flood, seed).target.name for seed in range(300))
        assert set(drawn) == {"School", "Forest", "Mansion"}
        assert progress(flood, 4).target is progress(flood, 4).target
        p = progress(flood, 4)
        wrong = next(place for place in (SCHOOL, FOREST, MANSION) if place is not p.target)
        assert p.investigate(wrong) is None and p.investigate(p.target).name == "found"


TILES = tuple(Location(name=f"Mansion tile {i}", single_visit=True) for i in range(9))
MANSION_GRID = Location(name="Mansion", sub_locations=list(TILES), enclosed=True)
GRID = Mystery("Grid", {Timeline.A: [MysteryStep([SCHOOL], [ev("before")]),
                                     MysteryStep([MANSION_GRID], [ev("study room")]),
                                     MysteryStep([MANSION], [ev("final")])]})


class TestGrid:
    def test_grid_locks_the_tiles_and_each_tile_once(self):
        p = progress(GRID, seed=1)
        p.investigate(SCHOOL)
        assert not p.allowed(SCHOOL) and all(p.allowed(tile) for tile in TILES)
        other = next(tile for tile in TILES if tile is not p.target)
        assert p.investigate(other) is None and p.progress_text() == "Mansion 1/9 searched"
        assert not p.allowed(other)
        with pytest.raises(ValueError):
            p.investigate(other)                        # already investigated
        with pytest.raises(ValueError):
            p.investigate(SCHOOL)                       # locked in the grid
        assert p.investigate(p.target).name == "study room"
        assert p.allowed(SCHOOL) and p.progress_text() == "Mansion 0/1"

    def test_grid_target_is_random_and_found_once_in_9_tiles(self):
        targets = {progress(GRID, seed).drawn[1].name for seed in range(200)}
        assert targets == {tile.name for tile in TILES}
        p = progress(GRID, seed=5)
        p.investigate(SCHOOL)
        found = []
        for tile in TILES:
            if p.step_index == 1:
                found.append(p.investigate(tile))
        assert sum(event is not None for event in found) == 1


class TestLockedMysteries:
    def test_locked_mystery(self):
        p = progress(Mystery("Locked", {Timeline.A: [MysteryStep([SCHOOL], [ev("a")])]}, allowed_locations=[SCHOOL, FOREST]))
        assert p.allowed(FOREST) and not p.allowed(HOSPITAL)
        with pytest.raises(ValueError):
            p.investigate(HOSPITAL)

    def test_special_area_flags(self):
        foyer = Location(name="Foyer", can_rest=False, has_storage=False)
        assert not foyer.can_rest and not foyer.has_storage and Location().can_rest


class TestTimelines:
    def test_route_depends_on_the_timeline(self):
        m = Mystery("Two", {Timeline.A: [MysteryStep([SCHOOL], [ev("a")])], Timeline.B: [MysteryStep([FOREST], [ev("b")])]})
        assert progress(m, timeline=Timeline.A).target is SCHOOL and progress(m, timeline=Timeline.B).target is FOREST
        with pytest.raises(KeyError):
            progress(Mystery("OnlyA", {Timeline.A: [MysteryStep([SCHOOL], [ev("a")])]}), timeline=Timeline.B)


class TestSideQuestsAndEndings:
    def test_side_quest_and_ending_in_the_game_state(self):
        mansion_twice = SideQuest("Mansion", lambda state: state.mystery.visits(MANSION) >= 2)
        final = Event(0, "final", Scene("The end.", choices=[
            Choice("Good ending", Scene("A", [end_mystery("A")]),
                   condition=lambda state: state.mystery.side_quest_done("Mansion", state)),
            Choice("Other ending", Scene("C", [end_mystery("C")]))]))
        mystery = Mystery("Quest", {Timeline.A: [MysteryStep([HOSPITAL], [ev("start")]), MysteryStep([SCHOOL], [final])]},
                          side_quests=[mansion_twice])
        state = GameState(Character(Stats()))
        p = state.set_mystery(mystery)
        p.investigate(MANSION); p.investigate(MANSION)
        p.investigate(HOSPITAL)
        event = p.investigate(SCHOOL)                    # the last investigation : the final event
        assert p.side_quests_done(state) == 1
        good = event.start.get_choice(0, state)               # unlocked by the side quest
        good.resolve(state, state.event_rng).apply(state)
        assert state.mystery is None and state.completed_mysteries[0].ending == "A"

    def test_empty_route_refused(self):
        with pytest.raises(ValueError):
            Mystery("Empty", {Timeline.A: []})
        with pytest.raises(ValueError):
            MysteryStep([], [ev("a")])

    def test_mystery_shared_between_runs(self):
        a, b = progress(ROUTE), progress(ROUTE)
        a.investigate(HOSPITAL)
        assert b.progress_text() == "Hospital 0/2"
        assert copy.deepcopy(a).progress_text() == "Hospital 1/2"

    def test_copied_game_keeps_the_visits(self):
        state = GameState(Character(Stats()))
        state.set_mystery(ROUTE)
        state.mystery.investigate(DOWNTOWN)
        clone = copy.deepcopy(state)
        place = clone.mystery.route[1].locations[0]                 # the copy's own Downtown
        assert clone.mystery.visits(place) == 1

    def test_nothing_can_be_investigated_after_the_final_event(self):
        p = progress(ROUTE)
        for place in (HOSPITAL, HOSPITAL, DOWNTOWN):
            p.investigate(place)
        assert p.is_route_over
        for place in (DOWNTOWN, SCHOOL):
            assert not p.allowed(place)
            with pytest.raises(ValueError):
                p.investigate(place)

    def test_hidden_location_progress_doesnt_reveal_the_target(self):
        flood = Mystery("Flood", {Timeline.A: [MysteryStep([SCHOOL, FOREST, MANSION], [ev("found")], name="Researcher")]})
        p = progress(flood, 4)
        assert p.progress_text() == "Researcher 0/3 searched"
        wrong = next(place for place in (SCHOOL, FOREST, MANSION) if place is not p.target)
        p.investigate(wrong)
        assert p.progress_text() == "Researcher 1/3 searched"
        assert p.allowed(wrong)                          # not single_visit : it can be investigated again

    def test_enclosed_location_needs_sub_locations(self):
        with pytest.raises(ValueError):
            Location(name="Empty", enclosed=True)

    def test_single_visit_location_outside_a_search(self):
        well = Location(name="Well", single_visit=True)
        p = progress(ROUTE)
        p.investigate(well)
        assert not p.allowed(well)


class TestDrawnEvents:
    def test_events_of_a_step_drawn_at_random(self):
        place = Location(name="Tower")
        trials = [Event(i, str(i), Scene(str(i))) for i in range(6)]
        mystery = Mystery("m", {Timeline.A: [MysteryStep([place], trials, draw=3), MysteryStep([place], [Event(9, "end", Scene("end"))])]})
        orders = set()
        for seed in range(60):
            progress = MysteryProgress(mystery, Timeline.A, random.Random(seed))
            assert progress.progress_text() == "Tower 0/3"
            shown = [progress.investigate(place).name for _ in range(4)]
            assert shown[-1] == "end" and len(set(shown[:3])) == 3 and progress.is_route_over
            orders.add(tuple(shown))
        assert len(orders) > 20

    def test_invalid_number_of_events_drawn(self):
        for draw in (0, 2):
            with pytest.raises(ValueError):
                MysteryStep([Location()], [Event(1, "e", Scene("s"))], draw=draw)
