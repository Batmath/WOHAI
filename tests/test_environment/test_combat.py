"""Hitting and being hit. The actions are invented here : the engine only has to be able to represent them."""
import pytest

from environment.battle import CombatAction
from environment.character import Character
from environment.conditions import Injury, Perk
from environment.enemies import Enemy, EnemyAttack
from environment.gamestate import GameState
from environment.modifiers import object_change
from environment.status import Rule
from environment.types import ActionCategory, DamageTarget, EnemyType, StatName, Stats, Trigger

OFFENSIVE, DEFENSIVE = ActionCategory.OFFENSIVE, ActionCategory.DEFENSIVE
STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def attack(damage=3, hit_chance=100, effect=None, **kw):
    return CombatAction("hit", OFFENSIVE, 20, effect, damage=damage, hit_chance=hit_chance, **kw)

def setting(**values):
    """Action changing values of the battle (ex : a protection)."""
    def effect(state):
        for name, value in values.items():
            setattr(state.battle, name, value)
    return CombatAction("set", DEFENSIVE, 20, effect)

def enemy(name="Bear", health=10, damage=0, target=DamageTarget.STA, power=0, attacks=True, **attack):
    return Enemy(name, health, power, EnemyType.MONSTER, [EnemyAttack("bite", damage, target, **attack)] if attacks else [])

def fight(*enemies, actions=(), seed=0, **character):
    state = GameState(Character(Stats(STA=20, REA=20), **character), seed=seed, combat_actions=list(actions))
    state.start_battle(list(enemies))
    return state

def play(state, *actions):
    for action in actions:
        state.battle.queue_action(state, action)
    state.battle.play_turn(state)

def stats(state):
    current = state.character.current_stats
    return current.STA, current.REA, current.DOOM


# --- The player hits ---

@pytest.mark.parametrize("chance, low, high", [(0, 0, 0), (65, 570, 730), (100, 1000, 1000), (150, 1000, 1000), (-20, 0, 0)])
def test_hits_as_often_as_its_chance(chance, low, high):
    hit = attack(1, chance)
    state = fight(enemy(health=10**6), actions=[hit])
    assert low <= sum(state.battle.attack(state, hit) for _ in range(1000)) <= high

def test_hit_lowers_the_health_and_miss_does_nothing():
    for chance, health in ((100, 4), (0, 10)):
        hit = attack(3, chance)
        state = fight(enemy(), actions=[hit])
        play(state, hit, hit)
        assert state.battle.enemies[0].health == health

def test_chance_and_damage_can_depend_on_the_state():
    hit = attack(damage=lambda s: 2 * s.character.level, hit_chance=lambda s: 70 + 10 * s.character.level - s.battle.target.power)
    state = fight(enemy(power=25), actions=[hit], level=2)
    assert state.battle.hit_chance(state, hit) == 65
    state.battle.hit_bonus = 100
    play(state, hit)
    assert state.battle.enemies[0].health == 6

def test_hit_bonus_only_counts_for_the_next_attack():
    hit, aim = attack(1, 0), setting(hit_bonus=100)
    state = fight(enemy(), actions=[hit, aim])
    play(state, aim, hit, hit)
    assert state.battle.enemies[0].health == 9

def test_bullet_is_used_even_on_a_miss_and_needed():
    def use(state):
        state.character.bullets -= 1
    shoot = attack(5, 0, use, condition=lambda s: s.character.bullets >= 1)
    state = fight(enemy(), actions=[shoot], bullets=2)
    play(state, shoot, shoot, shoot)
    assert state.character.bullets == 0 and state.battle.available_actions(state) == []

def test_attacks_left_go_to_the_next_enemy():
    hit = attack(5)
    state = fight(enemy("A", 5), enemy("B", 12), actions=[hit])
    play(state, hit, hit)
    assert [e.health for e in state.battle.enemies] == [0, 7]

def test_choosing_the_target():
    hit = attack(5)
    a, b = enemy("A", 5), enemy("B", 5)
    state = fight(a, b, actions=[hit])
    state.battle.choose_target(state.battle.enemies[1])
    play(state, hit)
    assert [e.health for e in state.battle.enemies] == [5, 0]
    for wrong in (state.battle.enemies[1], a):
        with pytest.raises(ValueError):
            state.battle.choose_target(wrong)


# --- The enemy hits ---

@pytest.mark.parametrize("target, expected", [(DamageTarget.STA, (17, 20, 0)), (DamageTarget.REA, (20, 17, 0)),
                                              (DamageTarget.ALL, (17, 17, 0)), (DamageTarget.DOOM, (20, 20, 3))])
def test_enemy_hits_its_target(target, expected):
    state = fight(enemy(damage=3, target=target))
    play(state)
    assert stats(state) == expected

def test_halved_damage_is_rounded_down_and_only_lasts_one_turn():
    brace = setting(damage_taken_percent=50)
    state = fight(enemy(damage=3), actions=[brace])
    play(state, brace, brace)                               # twice changes nothing
    assert stats(state)[0] == 19
    play(state)
    assert stats(state)[0] == 16

def test_dodge_makes_the_enemy_miss_half_of_the_time():
    dodge, missed = setting(enemy_miss_chance=50), 0
    for seed in range(400):
        state = fight(enemy(damage=3), actions=[dodge], seed=seed)
        play(state, dodge)
        missed += stats(state)[0] == 20
    assert 160 <= missed <= 240

def test_injury_given_unless_protected():
    brace = setting(damage_taken_percent=50)
    claw = enemy(damage=2, impacts=[object_change(Injury(1, "Cut"), 1)],
                 impacts_condition=lambda s: s.battle.damage_taken_percent == 100)
    state = fight(claw, actions=[brace])
    play(state, brace)
    assert state.character.injuries == []
    play(state)
    assert len(state.character.injuries) == 1

def test_enemy_missing_gives_no_injury():
    dodge = setting(enemy_miss_chance=100)
    state = fight(enemy(damage=2, impacts=[object_change(Injury(1, "Cut"), 1)]), actions=[dodge])
    play(state, dodge)
    assert stats(state)[0] == 20 and state.character.injuries == []

def test_status_lowering_the_damage_received_in_combat():
    def one_less(state):
        state.context.amount = min(0, state.context.amount + 1)
    tough = Perk("Tough", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, one_less, lambda s: s.context.source == "combat")])
    state = fight(enemy(damage=3), perks=[tough])
    play(state)
    assert stats(state)[0] == 18

def test_defeated_enemy_doesnt_hit():
    hit = attack(99)
    state = fight(enemy(damage=3), actions=[hit])
    play(state, hit)
    assert state.battle is None and stats(state) == (20, 20, 0)

def test_two_enemies_hit_in_turn():
    state = fight(enemy("A", damage=3), enemy("B", damage=2, target=DamageTarget.REA))
    play(state); play(state); play(state)
    assert stats(state) == (14, 18, 0)

def test_statuses_react_to_hits():
    learner = Perk("Learner", rules=[Rule(Trigger.ON_DAMAGE, lambda s: s.change_exp(5)), Rule(Trigger.ON_HIT, lambda s: s.change_exp(1))])
    hit = attack(1)
    state = fight(enemy(damage=1), actions=[hit], perks=[learner])
    play(state, hit, hit)
    assert state.character.exp == 7


# --- Whole fights ---

def test_fight_until_the_victory_or_the_death():
    hit, results = attack(3, 60), set()
    for seed in range(60):
        state = fight(enemy(health=40, damage=4), actions=[hit], seed=seed)
        while state.battle is not None and not state.is_over:
            play(state, hit, hit, hit, hit)
        results.add(state.end_reason or "victory")
        assert (state.battle is None) != state.is_over
    assert results == {"victory", "death"}

def test_same_seed_same_fight():
    def log(seed):
        hit = attack(1, 50)
        state = fight(enemy(health=100, damage=1), actions=[hit], seed=seed)
        for _ in range(5):
            play(state, hit, hit, hit)
        return state.log
    assert log(1) == log(1) != log(2)
