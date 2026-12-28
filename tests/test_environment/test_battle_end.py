"""End of a fight (rewards, escape), items thrown, and the ritual."""
import itertools

import pytest

from environment.battle import CombatAction
from environment.character import Character
from environment.conditions import Perk
from environment.enemies import Drop, Enemy, EnemyAttack
from environment.event import Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location
from environment.modifiers import object_change
from environment.mystery import Mystery, MysteryStep
from environment.passives import ThrowDamageBonus
from environment.status import ConditionsUnmet
from environment.types import ActionCategory, EnemyType, StatName, Stats

STA, DOOM = StatName.STA, StatName.DOOM
CLAP, BOW = (CombatAction(n, ActionCategory.SPIRITUAL, 20, lambda s, n=n: s.battle.add_ritual_step(s, n)) for n in ("Clap", "Bow"))
STEPS = {"Clap": CLAP, "Bow": BOW}
HIT = CombatAction("Hit", ActionCategory.OFFENSIVE, 20, damage=5)


def enemy(name="Bear", health=10, damage=0, **kw):
    return Enemy(name, health, 0, kw.pop("type", EnemyType.MONSTER), [EnemyAttack("bite", damage)], **kw)

def fight(*enemies, seed=0, last_stand=False, victory=None, actions=(HIT, CLAP, BOW), hints=0, **character):
    state = GameState(Character(Stats(STA=20, REA=20), **character), seed=seed, combat_actions=list(actions),
                      ritual_choices=("Clap", "Bow"), ritual_hint_chance=hints, last_stand=last_stand)
    state.start_battle(list(enemies), victory=victory)
    return state

def play(state, *actions):
    for action in actions:
        state.battle.queue_action(state, action)
    state.battle.play_turn(state)


class TestVictory:
    def test_victory_gives_the_exp_and_drops_of_every_enemy(self):
        knife = Drop([object_change(Item("Knife"), 1)])
        state = fight(enemy("A", 5, xp=10, drops=[knife]), enemy("B", 5, xp=4), victory=Scene("You won."))
        play(state, HIT)
        assert state.character.exp == 0 and state.character.inventory == []      # nothing before the end of the fight
        play(state, HIT)
        assert state.character.exp == 14 and [i.name for i in state.character.inventory] == ["Knife"]
        assert state.scene.text == "You won." and state.battle is None

    def test_drops_are_random(self):
        found = 0
        for seed in range(300):
            state = fight(enemy(health=5, drops=[Drop([object_change(Item("Gem"), 1)], chance=0.3)]), seed=seed)
            play(state, HIT)
            found += len(state.character.inventory)
        assert 60 <= found <= 120

    def test_winning_below_zero_in_last_stand_leaves_a_chance_to_recover(self):
        for healed in (True, False):
            state = fight(enemy(health=5), last_stand=True)
            state.change_stat(STA, -22)
            play(state, HIT)
            assert state.battle is None and not state.is_over
            if healed:
                state.change_stat(STA, 5)
            state.start_battle([enemy()])
            assert state.is_over is not healed


def run_away(state):
    state.change_stat(DOOM, 5, "escape")
    state.escape_battle()

RUN = CombatAction("Run", ActionCategory.DEFENSIVE, 50, run_away, condition=lambda s: not s.character.has_tag("STUCK"))


class TestEscape:
    def test_escape_gives_nothing_and_avoids_the_attack(self):
        state = fight(enemy(damage=3, xp=10, drops=[Drop([object_change(Item("Gem"), 1)])]), victory=Scene("You won."), actions=[RUN, HIT])
        play(state, HIT, RUN, HIT)
        c = state.character
        assert (c.exp, c.inventory, c.current_stats.STA, c.current_stats.DOOM) == (0, [], 20, 5)
        assert state.battle is None and state.scene is None and state.log[-1] == "The character escapes"

    def test_scene_following_an_escape(self):
        state = fight(enemy(), actions=[RUN])
        state.battle.escape = Scene("You run until the morning.")
        play(state, RUN)
        assert state.battle is None and state.scene.text == "You run until the morning."

    def test_escape_prevented_by_the_enemy_or_by_a_status(self):
        boss = enemy(allows=lambda state, action: action.name != "Run")
        for state in (fight(boss, actions=[RUN]), fight(enemy(), actions=[RUN], perks=[Perk("Sprain", tags={"STUCK"})])):
            assert state.battle.available_actions(state) == []

    def test_no_battle_to_escape(self):
        with pytest.raises(ConditionsUnmet):
            GameState(Character(Stats(STA=5, REA=5))).escape_battle()


class TestThrowing:
    def test_thrown_item_always_hits_and_takes_no_time(self):
        for seed in range(50):
            brick, earring = Item("Brick", throw_damage=3), Item("Earring", throw_damage=0)
            state = fight(enemy(), inventory=[brick, earring], seed=seed)
            state.throw(earring)
            assert state.battle.enemies[0].health == 10
            state.throw(brick)
            assert state.battle.enemies[0].health == 7 and state.character.inventory == []
            assert state.battle.time_left(state) == 200 and state.battle.turn == 1

    def test_thrown_items_are_recovered_by_winning_but_not_by_escaping(self):
        for end, kept in ((HIT, ["Brick"]), (RUN, [])):
            brick = Item("Brick", throw_damage=5)
            state = fight(enemy(), inventory=[brick], actions=[HIT, RUN])
            state.throw(brick)
            with pytest.raises(ValueError):
                state.throw(brick)                                  # not twice in the same battle
            play(state, end)
            assert state.battle is None and [i.name for i in state.character.inventory] == kept

    def test_throw_damage_bonus_and_target(self):
        bricks = [Item("Brick", throw_damage=3) for _ in range(2)]
        state = fight(enemy("A"), enemy("B"), inventory=list(bricks), perks=[Perk("Arm", passives=[ThrowDamageBonus(2)])])
        state.battle.choose_target(state.battle.enemies[1])
        state.throw(bricks[0])
        assert [e.health for e in state.battle.enemies] == [10, 5]
        state.throw(bricks[1])
        assert [e.health for e in state.battle.enemies] == [10, 0] and state.battle.target.name == "A"

    def test_last_enemy_defeated_by_a_thrown_item(self):
        brick = Item("Brick", throw_damage=3)
        state = fight(enemy(health=3, xp=7), inventory=[brick])
        state.throw(brick)
        assert state.battle is None and state.character.exp == 7

    def test_what_cant_be_thrown(self):
        stored, soft, brick = Item("a", throw_damage=1), Item("b"), Item("c", throw_damage=1)
        state = fight(enemy(), inventory=[soft, brick], storage=[stored])
        for item in (stored, soft):
            with pytest.raises(ConditionsUnmet):
                state.throw(item)
        state.battle = None
        with pytest.raises(ConditionsUnmet):
            state.throw(brick)
        assert brick in state.character.inventory

    def test_thrown_item_isnt_discarded(self):
        brick = Item("Brick", throw_damage=1)
        state = fight(enemy(), inventory=[brick])
        state.set_mystery(Mystery("m", {state.timeline: [MysteryStep([Location()], [Event(1, "e", Scene("s"))])]}))
        state.throw(brick)
        assert state.mystery.items_discarded == 0


class TestImmunity:
    def test_enemy_immune_to_attacks_but_not_to_thrown_items(self):
        brick = Item("Brick", throw_damage=3)
        state = fight(enemy(immune_to=lambda state, source: isinstance(source, CombatAction)), inventory=[brick])
        play(state, HIT)
        assert state.battle.enemies[0].health == 10
        state.throw(brick)
        assert state.battle.enemies[0].health == 7

    def test_enemy_immune_to_everything_loses_the_item_too(self):
        brick = Item("Brick", throw_damage=3)
        state = fight(enemy(immune_to=lambda state, source: True), inventory=[brick])
        state.throw(brick)
        assert state.battle.enemies[0].health == 10 and state.character.inventory == []


def ghost(damage=0, **kw):
    return enemy("Ghost", 10, damage, type=EnemyType.GHOST, banishable=True, immune_to=lambda state, source: True, **kw)

def right(state):
    return [STEPS[step] for step in state.ritual]


class TestRitual:
    def test_ritual_is_drawn_once_per_run_from_the_seed_only(self):
        a, b = fight(ghost(), seed=3), fight(ghost(), seed=3)
        b.event_rng.random(); b.combat_rng.random()
        assert len(a.ritual) == 5 and a.ritual == b.ritual and set(a.ritual) <= {"Clap", "Bow"}
        assert len({fight(ghost(), seed=s).ritual for s in range(400)}) == 2 ** 5
        assert GameState(Character(Stats(STA=5, REA=5)), seed=3).ritual == ()

    def test_right_ritual_banishes_the_ghost_before_it_attacks(self):
        state = fight(ghost(damage=3, xp=10))
        play(state, *right(state), HIT)
        assert state.battle is None and state.character.current_stats.STA == 20
        assert state.character.exp == 10 + 15

    def test_score_is_the_number_of_right_places(self):
        for tried in itertools.product(("Clap", "Bow"), repeat=5):
            state = fight(ghost())
            battle = state.battle
            for step in tried:
                battle.add_ritual_step(state, step)
            assert battle.last_ritual_score == sum(x == y for x, y in zip(tried, state.ritual)) and battle.ritual_steps == []
            assert (state.battle is None) == (tried == state.ritual)

    def test_wrong_ritual_does_nothing_and_a_new_one_can_be_tried(self):
        state = fight(ghost())
        wrong = right(state)
        wrong[0] = BOW if wrong[0] is CLAP else CLAP
        play(state, *wrong)
        assert state.battle.last_ritual_score == 4 and state.battle.enemies[0].health == 10
        play(state, *right(state))
        assert state.battle is None

    def test_ritual_has_to_be_done_in_one_turn(self):
        state = fight(ghost())
        steps = right(state)
        play(state, *steps[:3])
        assert state.battle.last_ritual_score == 3 and state.battle.ritual_steps == []      # told even if incomplete
        play(state, *steps[3:])
        assert state.battle is not None
        play(state, *steps)
        assert state.battle is None

    def test_turn_without_ritual_keeps_the_last_score(self):
        state = fight(ghost())
        play(state, right(state)[0])
        play(state)
        assert state.battle.last_ritual_score == 1

    def test_same_ritual_for_the_next_ghost(self):
        state = fight(ghost())
        known = right(state)
        play(state, *known)
        state.start_battle([ghost()])
        play(state, *known)
        assert state.battle is None

    def test_enemy_killed_during_the_turn_never_attacks(self):
        state = fight(enemy(health=5, damage=3))
        play(state, HIT)
        assert state.battle is None and state.character.current_stats.STA == 20

    def test_the_other_enemy_attacks_when_the_ghost_is_banished(self):
        state = fight(ghost(damage=1), enemy("Wolf", damage=3))
        play(state, *right(state))
        assert state.character.current_stats.STA == 17

    def test_only_the_banishable_enemies_are_banished(self):
        state = fight(ghost(), enemy("Wolf"))
        play(state, *right(state))
        assert [e.name for e in state.battle.living_enemies] == ["Wolf"] and state.character.exp == 15
        play(state, *right(state))
        assert len(state.battle.living_enemies) == 1 and state.character.exp == 15

    def test_unknown_step(self):
        state = fight(ghost())
        with pytest.raises(ValueError):
            state.battle.add_ritual_step(state, "Jump")


def wrong(state):
    """A ritual whose last step is the wrong one."""
    steps = right(state)
    return steps[:4] + [BOW if steps[4] is CLAP else CLAP]


class TestRitualHints:
    def test_each_failed_ritual_reveals_the_next_step(self):
        state = fight(ghost(), hints=1)
        assert state.known_ritual == ()
        for known in (1, 2, 3, 4, 5, 5):
            play(state, *wrong(state))
            assert state.known_ritual == state.ritual[:known]

    def test_hints_are_random_and_only_for_failures(self):
        revealed = 0
        for seed in range(400):
            state = fight(ghost(), seed=seed, hints=0.5)
            play(state, *wrong(state))
            revealed += len(state.known_ritual)
            winner = fight(ghost(), seed=seed, hints=1)
            play(winner, *right(winner))
            assert winner.known_ritual == ()
        assert 160 <= revealed <= 240

    def test_hints_are_kept_for_the_next_ghost(self):
        state = fight(ghost(), hints=1)
        play(state, *wrong(state))
        play(state, *right(state))
        state.start_battle([ghost()])
        assert state.known_ritual == state.ritual[:1]

    def test_event_telling_the_first_two_steps(self):
        state = fight(ghost())
        state.reveal_ritual(2)
        assert state.known_ritual == state.ritual[:2] and state.log[-1].startswith("The ritual starts with")
        lines = len(state.log)
        state.reveal_ritual(1); state.reveal_ritual(2)                # already known
        assert state.known_ritual == state.ritual[:2] and len(state.log) == lines
