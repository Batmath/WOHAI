import pytest

from environment.character import Character
from environment.conditions import Curse, God
from environment.event import Event, Scene
from environment.gamestate import GameState
from environment.location import Location
from environment.mystery import Mystery, MysteryStep
from environment.types import Stats, Timeline

HOME = Location(name="Home")


def event(name, **attached):
    return Event(1, name, Scene(name), **attached)

def game(id=None, god=None, mystery=None, **kw):
    state = GameState(Character(Stats(STA=8, REA=8), id=id), god=God(god, Curse("c")) if god else None, **kw)
    if mystery:
        state.set_mystery(Mystery(mystery, {Timeline.A: [MysteryStep([HOME], [event("final")])]}))
    return state

def names(location, state):
    return {e.name for e in location.available_events(state)}


@pytest.mark.parametrize("attached, right, wrong", [
    (dict(specific_character=1), dict(id=1), dict(id=2)),
    (dict(specific_god="Eye"), dict(god="Eye"), dict(god="Flame")),
    (dict(specific_mystery="Mansion"), dict(mystery="Mansion"), dict(mystery="Hospital")),
])
def test_attached_event_only_happens_in_the_right_run(attached, right, wrong):
    forest = Location([event("generic"), event("attached", **attached)])
    assert names(forest, game(**right)) == {"generic", "attached"}
    assert names(forest, game(**wrong)) == names(forest, game()) == {"generic"}

def test_condition_of_an_event():
    forest, state = Location([event("close", condition=lambda s: s.truly_evil_count >= 2)]), game()
    assert forest.draw_event(state) is None
    state.truly_evil_count = 2
    assert forest.draw_event(state).name == "close"

def test_global_events_happen_everywhere():
    state = game(god="Eye", global_events=[event("stars", specific_god="Eye"), event("fire", specific_god="Flame")])
    assert names(HOME, state) == {"stars"} and names(Location([event("tree")]), state) == {"tree", "stars"}

def test_draw_is_reproducible_and_reaches_every_event():
    forest = Location([event(n) for n in "abcd"])
    def draws(seed):
        state = game(seed=seed)
        return [forest.draw_event(state).name for _ in range(50)]
    assert draws(3) == draws(3) and draws(3) != draws(4) and set(draws(3)) == set("abcd")
