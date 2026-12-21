from environment.character import Character
from environment.event import Event, Scene
from environment.gamestate import GameState
from environment.location import Location
from environment.modifiers import Impact
from environment.mystery import Mystery, MysteryStep
from environment.status import Rule, Status
from environment.types import StatName, Stats, Timeline, Trigger

MYSTERY = Mystery("m", {Timeline.A: [MysteryStep([Location(name="Home")], [Event(1, "e", Scene("s"))])]})


def game(**kw):
    return GameState(Character(Stats(STA=8, REA=8)), **kw)

def solve(state, times=1):
    for _ in range(times):
        state.set_mystery(MYSTERY)
        state.finish_mystery("A")
    return [status.name for status in state.town_statuses]


def test_one_new_status_after_each_mystery_until_none_is_left():
    state = game(town_effects=[Status(n) for n in "abc"])
    assert state.town_statuses == []
    for expected in (1, 2, 3, 3):
        assert len(set(solve(state))) == len(state.town_statuses) == expected

def test_draw_depends_on_the_seed():
    effects = [Status(n) for n in "abcdef"]
    assert all(solve(game(seed=s, town_effects=effects), 3) == solve(game(seed=s, town_effects=effects), 3) for s in range(20))
    assert {solve(game(seed=s, town_effects=effects))[0] for s in range(100)} == set("abcdef")

def test_rules_of_a_town_status_react():
    def drain(state):
        state.change_stat(StatName.REA, -1)
    state = game()
    state.add_town_status(Status("Fog", rules=[Rule(Trigger.END_TURN, drain)]))
    state.emit(Trigger.END_TURN)
    assert state.character.current_stats.REA == 7

def test_choice_burning_the_school_changes_its_events():
    burned = Status("School Burned Down")
    school = Location([Event(1, "students", Scene("s"), condition=lambda s: not s.has_town_status("School Burned Down"))])
    state, burn = game(), Impact(lambda state, amount: state.add_town_status(burned), name="The school burns down")
    assert school.draw_event(state).name == "students"
    burn.apply(state); burn.apply(state)
    assert school.draw_event(state) is None and state.town_statuses == [burned]
