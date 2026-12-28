import copy

import pytest

from environment.character import Character
from environment.conditions import Curse, Perk
from environment.enemies import Enemy, EnemyAttack
from environment.event import Choice, Event, Scene
from environment.gamestate import GameState
from environment.location import Location
from environment.modifiers import exp_change, start_battle, stat_change
from environment.status import ConditionsUnmet, Rule
from environment.types import EnemyType, StatName, Stats, Trigger

STA, REA = StatName.STA, StatName.REA


def enemy(name, health=10, attacks=("hit",), **kw):
    return Enemy(name, health, 0, EnemyType.MONSTER, [EnemyAttack(a, damage=1) for a in attacks], **kw)

def game(**kw):
    character = {k: kw.pop(k) for k in ("curses", "perks") if k in kw}
    return GameState(Character(Stats(STA=10, REA=10), **character), **kw)

def fight(*enemies, **kw):
    state = game(**kw)
    state.start_battle(list(enemies))
    return state, state.battle

def attackers(state, turns):
    """Names of the enemies attacking during the next turns."""
    names = []
    for _ in range(turns):
        names.append(state.battle.attacker.name if state.battle.attacker else None)
        state.battle.end_turn(state)
    return names


class TestStart:
    """A battle started from an event."""

    def test_event_starts_a_fight_then_continues_after_the_victory(self):
        bear = enemy("Bear", health=5)
        after = Scene("The way is free.", [exp_change(10)], choices=[Choice("Go on", Scene("You go on."))])
        forest = Location([Event(1, "bear", Scene("A bear !", choices=[
            Choice("Fight", Scene("It attacks.", [start_battle([bear], victory=after)])), Choice("Leave", Scene("You leave."))]))])
        state = game()
        event = state.investigate(forest)
        assert state.scene is event.start and state.battle is None
        state.pick(event.start.choices[0])
        assert [e.name for e in state.battle.enemies] == ["Bear"] and state.battle.turn == 1
        state.battle.damage(state, state.battle.enemies[0], 5)
        assert state.battle is None and state.scene is after and state.character.exp == 2 + 10
        assert bear.health == 5                                         # the model is untouched

    def test_two_fights_against_the_same_model_are_independent(self):
        bear = enemy("Bear")
        (a, battle_a), (_, battle_b) = fight(bear), fight(bear)
        battle_a.damage(a, battle_a.enemies[0], 4)
        assert battle_b.enemies[0].health == 10

    def test_no_leaving_and_no_other_fight_during_a_battle(self):
        state, _ = fight(enemy("Bear"))
        for action in (lambda: state.visit(Location()), lambda: state.start_battle([enemy("Wolf")])):
            with pytest.raises(ConditionsUnmet):
                action()

    def test_a_battle_needs_an_enemy(self):
        with pytest.raises(ValueError):
            game().start_battle([])


class TestTurnOrder:
    """Who attacks."""

    def test_single_enemy_attacks_every_turn(self):
        state, battle = fight(enemy("A"))
        assert attackers(state, 3) == ["A", "A", "A"] and battle.turn == 4

    def test_two_enemies_alternate_and_the_first_starts(self):
        assert attackers(fight(enemy("A"), enemy("B"))[0], 5) == ["A", "B", "A", "B", "A"]

    def test_three_enemies_attack_in_order(self):
        assert attackers(fight(enemy("A"), enemy("B"), enemy("C"))[0], 4) == ["A", "B", "C", "A"]

    @pytest.mark.parametrize("defeated, left", [(0, "B"), (1, "A")])
    def test_the_one_left_attacks_every_turn(self, defeated, left):
        state, battle = fight(enemy("A"), enemy("B"))
        battle.damage(state, battle.enemies[defeated], 99)
        assert state.battle is battle and attackers(state, 3) == [left] * 3

    def test_enemy_without_attack_is_skipped_but_can_act(self):
        def heal_the_other(state):
            state.battle.enemies[0].heal(1)
        healer = enemy("Healer", attacks=(), rules=[Rule(Trigger.END_TURN, heal_the_other)])
        state, battle = fight(enemy("Boss", health=10), healer)
        battle.damage(state, battle.enemies[0], 3)
        assert attackers(state, 2) == ["Boss", "Boss"] and battle.enemies[0].health == 9
        battle.damage(state, battle.enemies[1], 99)
        battle.end_turn(state)
        assert battle.enemies[0].health == 9                            # defeated, it doesn't heal anymore

    def test_nobody_attacks_if_no_enemy_can(self):
        assert attackers(fight(enemy("Statue", attacks=()))[0], 2) == [None, None]

    def test_attack_is_known_in_advance_and_reproducible(self):
        def names(seed):
            state, battle = fight(enemy("A", attacks=("bite", "claw", "howl")), seed=seed)
            result = []
            for _ in range(20):
                result.append(battle.attacker.next_attack.name)
                battle.end_turn(state)
            return result
        assert names(1) == names(1) != names(2) and set(names(1)) == {"bite", "claw", "howl"}


class TestTriggers:
    """Moments of the battle."""

    def test_statuses_react_to_the_start_and_the_end(self):
        fearful = Curse("Fear", rules=[Rule(Trigger.ON_BATTLE_START, lambda s: s.change_stat(REA, -1))])
        looter = Perk("Looter", rules=[Rule(Trigger.ON_BATTLE_END, lambda s: s.change_exp(len(s.battle.enemies)))])
        state, battle = fight(enemy("A"), enemy("B"), curses=[fearful], perks=[looter])
        assert state.character.current_stats.REA == 9 and state.character.exp == 0
        for e in battle.enemies:
            battle.damage(state, e, 99)
        assert state.character.exp == 2 and state.battle is None

    def test_dying_at_the_end_of_a_turn_stops_the_battle(self):
        poison = Curse("Poison", rules=[Rule(Trigger.END_TURN, lambda s: s.change_stat(STA, -5))])
        state, battle = fight(enemy("A"), curses=[poison])
        battle.end_turn(state); battle.end_turn(state)
        assert state.is_over and battle.turn == 2

    @pytest.mark.parametrize("option, instant_death, dead", [(True, False, False), (True, True, True), (False, False, True)])
    def test_last_stand_only_with_the_option_and_never_in_an_instant_death_battle(self, option, instant_death, dead):
        state = game(last_stand=option)
        state.start_battle([enemy("A")], instant_death=instant_death)
        state.change_stat(STA, -12)
        state.check_stats()
        assert state.is_over is dead

    def test_last_stand_doesnt_carry_over_to_the_next_battle(self):
        state, battle = fight(enemy("A"), last_stand=True)
        state.change_stat(STA, -12)
        battle.damage(state, battle.enemies[0], 99)
        state.start_battle([enemy("B")])
        assert state.is_over and state.battle is None

    def test_copied_battle_goes_on_by_itself(self):
        state, battle = fight(enemy("A"), enemy("B"))
        other = copy.deepcopy(state)
        other.battle.damage(other, other.battle.enemies[0], 99)
        assert attackers(other, 2) == ["B", "B"] and attackers(state, 2) == ["A", "B"]
