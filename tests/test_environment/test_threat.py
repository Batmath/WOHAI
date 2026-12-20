"""Threat levels (wiki : Threat Level) : what each one does, and how a run changes them."""
import pytest

from environment.character import Character
from environment.conditions import Perk
from environment.enemies import Enemy, EnemyAttack
from environment.event import CheckedChoice, Event, Scene
from environment.gamestate import GameState
from environment.location import Location
from environment.modifiers import stat_change, threat_change
from environment.moves import possible_moves
from environment.mystery import Mystery, MysteryStep
from environment.types import IGNORE_THREAT, EnemyType, StatName, Stats, ThreatLevel, Timeline

SAFE, LOW, DANGEROUS, DOOMED = ThreatLevel
STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def game(threat, seed=0, perks=()):
    place = Location([Event(1, "e", Scene("Hit.", [stat_change(-2, STA)]))], name="Woods", threat=threat)
    state = GameState(Character(Stats(STA=20, REA=20, KNW=6), perks=list(perks)), seed=seed, locations=[place],
                      mysteries=[Mystery("m", {Timeline.A: [MysteryStep([Location(name="far")], [Event(2, "e", Scene("s"))])]})])
    state.close_city_planning()
    state.set_mystery(state.mysteries[0])
    return state, place

def stats(state):
    current = state.character.current_stats
    return current.STA, current.REA, current.DOOM


@pytest.mark.parametrize("threat, sta, doom", [(SAFE, 18, 0), (LOW, 18, 0), (DANGEROUS, 17, 0), (DOOMED, 17, 1)])
def test_losses_and_doom_of_each_level(threat, sta, doom):
    state, place = game(threat)
    state.investigate(place)
    assert stats(state)[0] == sta and stats(state)[2] == doom

@pytest.mark.parametrize("threat, chance", [(SAFE, 6 / 12), (LOW, 5 / 12), (DANGEROUS, 5 / 12), (DOOMED, 4 / 12)])
def test_skill_checks_of_each_level(threat, chance):
    passed = 0
    for seed in range(800):
        state, place = game(threat, seed)
        state.location = place
        passed += state.pick(CheckedChoice("Check", StatName.KNW, Scene("ok"), Scene("ko"))).text == "ok"
    assert abs(passed / 800 - chance) < 0.05

def test_bigger_losses_in_a_fight_too_but_not_for_resting_or_spells():
    state, place = game(DANGEROUS)
    state.location = place
    state.start_battle([Enemy("Wolf", 9, 0, EnemyType.MONSTER, [EnemyAttack("bite", 2)])])
    state.battle.play_turn(state)
    assert stats(state)[0] == 17
    state.battle = None
    state.change_stat(REA, -2, "spell")
    assert stats(state)[1] == 18

def test_a_run_changes_the_level_without_changing_the_location():
    state, place = game(LOW)
    threat_change(place, 5).apply(state)
    assert state.threat(place) == DOOMED and place.threat == LOW
    threat_change(place, -9).apply(state)
    assert state.threat(place) == SAFE
    threat_change(place, 1).apply(state)
    assert state.threat(place) == LOW

def test_two_runs_keep_their_own_levels():
    (a, place), (b, _) = game(LOW), game(LOW)
    a.change_threat(place, 1)
    assert a.threat(place) == DANGEROUS and b.threat(place) == LOW

def test_ignoring_the_threats():
    state, place = game(DOOMED, perks=[Perk("Shroud", tags={IGNORE_THREAT})])
    state.investigate(place)
    assert state.threat(place) == SAFE and stats(state)[0] == 18 and stats(state)[2] == 0

def test_the_player_sees_the_level():
    state, place = game(DANGEROUS)
    assert "Investigate Woods [dangerous]" in [move.text for move in possible_moves(state)]
    state.change_threat(place, 1)
    assert "Investigate Woods [doomed, +1 DOOM]" in [move.text for move in possible_moves(state)]
    state.change_threat(place, -1)
    state.change_threat(place, -2)
    assert "Investigate Woods" in [move.text for move in possible_moves(state)]

def test_a_threat_level_must_be_given_as_one():
    with pytest.raises(TypeError):
        Location(threat=2)
