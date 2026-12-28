"""
Integration tests : whole runs and whole fights, played at random. They don't check one rule, but that every part of the engine
works with the others (engine, possible moves, sample game) : a run always ends, never crashes, and the same seed with the same
moves gives the same run.

    pytest tests/integration         these ones (slower)
    pytest tests/test_environment    the unit tests
"""
import copy
import random

from environment.battle import CombatAction
from environment.character import Character
from environment.enemies import Enemy, EnemyAttack
from environment.gamestate import GameState
from environment.moves import current_screen, possible_moves
from environment.types import ActionCategory, EnemyType, Stats
from sample_game.game import VARIANTS, new_game


def random_run(seed:int, protected:bool = False, steps:int = 4000):
    """Plays a run of the sample game at random. Protected, the character is healed after each move, so that it goes far."""
    state, player, played = new_game(seed, **VARIANTS[seed % len(VARIANTS)]), random.Random(seed), []
    for _ in range(steps):
        moves = possible_moves(state)
        if not moves:
            break
        move = player.choice(moves)
        played.append(move.text)
        move.play(state)
        if protected and not state.is_over:
            stats = state.character.current_stats
            stats.STA, stats.REA, stats.DOOM = max(stats.STA, 8), max(stats.REA, 8), min(stats.DOOM, 40)
    return state, played


class TestRuns:
    def test_a_random_player_always_has_a_move_until_the_end(self):
        for seed in range(150):
            state, _ = random_run(seed)
            assert state.is_over, f"seed {seed} : still on the screen {current_screen(state)}"

    def test_protected_runs_reach_the_end_of_the_game(self):
        ends = {random_run(seed, protected=True)[0].end_reason for seed in range(60)}
        assert "victory" in ends

    def test_same_seed_and_same_moves_give_the_same_run(self):
        (a, played_a), (b, played_b) = random_run(12), random_run(12)
        assert played_a == played_b and a.log == b.log and vars(a.character.current_stats) == vars(b.character.current_stats)

    def test_listing_the_moves_changes_nothing(self):
        state = random_run(5, steps=40)[0]
        other = copy.deepcopy(state)
        for _ in range(10):
            possible_moves(other)
        assert [m.text for m in possible_moves(state)] == [m.text for m in possible_moves(other)]
        assert state.event_rng.random() == other.event_rng.random() and state.combat_rng.random() == other.combat_rng.random()


HIT = CombatAction("hit", ActionCategory.OFFENSIVE, 20, damage=3, hit_chance=60)

def fight(seed:int, health:int = 40, damage:int = 4):
    state = GameState(Character(Stats(STA=20, REA=20)), seed=seed, combat_actions=[HIT])
    state.start_battle([Enemy("Bear", health, 0, EnemyType.MONSTER, [EnemyAttack("bite", damage)])])
    return state

def play_turn(state):
    for _ in range(4):
        state.battle.queue_action(state, HIT)
    state.battle.play_turn(state)


class TestFights:
    def test_a_fight_ends_with_a_victory_or_a_death(self):
        results = set()
        for seed in range(60):
            state = fight(seed)
            while state.battle is not None and not state.is_over:
                play_turn(state)
            results.add(state.end_reason or "victory")
            assert (state.battle is None) != state.is_over
        assert results == {"victory", "death"}

    def test_same_seed_same_fight(self):
        def log(seed):
            state = fight(seed, health=100, damage=1)
            for _ in range(5):
                play_turn(state)
            return state.log
        assert log(1) == log(1) != log(2)
