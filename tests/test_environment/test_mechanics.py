"""
Catalogue of mechanics : one invented example of each unusual kind of rule, written only as data. A mechanic that can't be
written here without touching the engine is something the engine lacks.
"""
import pytest

from environment.battle import CombatAction
from environment.character import Character
from environment.conditions import Ally, Background, Curse, God, Injury, Perk, Spell
from environment.enemies import Enemy, EnemyAttack
from environment.event import Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location
from environment.modifiers import object_change
from environment.mystery import Mystery, MysteryStep
from environment.passives import StatBonus
from environment.status import Rule, Status
from environment.types import ActionCategory, EnemyType, PassiveScope, StatName, Stats, Timeline, Trigger

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM
HIT = CombatAction("Hit", ActionCategory.OFFENSIVE, 20, damage=4)


def game(seed=0, actions=(HIT,), god=None, rules=None, **character):
    return GameState(Character(Stats(STA=20, REA=20, STR=5), **character), seed=seed, combat_actions=list(actions), god=god,
                     rules=rules)

def enemy(name="Thing", health=10, damage=0, power=0, **kw):
    return Enemy(name, health, power, EnemyType.MONSTER, [EnemyAttack("hit", damage)], **kw)

def fight(*enemies, **kw):
    state = game(**kw)
    state.start_battle(list(enemies))
    return state

def play(state, *names):
    for name in names:
        state.battle.queue_action(state, next(a for a in state.battle.available_actions(state) if a.name == name))
    state.battle.play_turn(state)

def stats(state):
    c = state.character.current_stats
    return c.STA, c.REA, c.DOOM

def mystery(place):
    return Mystery("m", {Timeline.A: [MysteryStep([place], [Event(1, "e", Scene("s"))])]})

def once_with_chance(chance, effect):
    """Effect that only happens sometimes."""
    def maybe(state):
        if state.combat_rng.random() < chance:
            effect(state)
    return maybe


class TestEnemies:
    def test_enemy_recovering_when_below_half(self):
        def recover(state):
            boss = state.battle.enemies[0]
            boss.heal(boss.max_health)
        state = fight(enemy(health=10, rules=[Rule(Trigger.END_TURN, recover, lambda s: s.battle.enemies[0].health < 5)]))
        play(state, "Hit")
        assert state.battle.enemies[0].health == 6
        play(state, "Hit")
        assert state.battle.enemies[0].health == 10

    def test_enemy_stealing_life(self):
        leech = enemy(health=10, damage=3, rules=[Rule(Trigger.ON_DAMAGE, lambda s: s.battle.enemies[0].heal(3))])
        state = fight(leech)
        play(state, "Hit")
        assert state.battle.enemies[0].health == 9 and stats(state)[0] == 17

    def test_enemy_stronger_with_doom(self):
        def grow(state):
            state.battle.enemies[0].power = state.character.current_stats.DOOM // 2
        state = game()
        state.change_stat(DOOM, 60)
        state.start_battle([enemy(rules=[Rule(Trigger.ON_BATTLE_START, grow)])])
        assert state.battle.enemies[0].power == 30

    def test_enemy_killing_after_three_turns(self):
        state = fight(enemy(health=99, rules=[Rule(Trigger.END_TURN, lambda s: s.end("death"), lambda s: s.battle.turn == 3)]))
        play(state); play(state)
        assert not state.is_over
        play(state)
        assert state.end_reason == "death"

    def test_boss_only_beaten_by_repeating_its_own_action(self):
        push = CombatAction("Push the door", ActionCategory.SUPPORT, 150, lambda s: s.battle.damage(s, s.battle.enemies[0], 1))
        state = fight(enemy("Guard of the door", health=3, damage=1, allows=lambda state, action: False, actions=[push]))
        play(state, "Push the door"); play(state, "Push the door")
        assert state.battle is not None and stats(state)[0] == 18
        play(state, "Push the door")
        assert state.battle is None and stats(state)[0] == 18

    def test_boss_appeased_by_sacrificing_an_ally(self):
        def sacrifice(state):
            state.character.remove(state.character.allies[0])
            state.battle.damage(state, state.battle.enemies[0], 999)
        offer = CombatAction("Offer", ActionCategory.SUPPORT, 100, sacrifice, condition=lambda s: bool(s.character.allies))
        boss = enemy(immune_to=lambda state, source: True, actions=[offer])
        state = fight(boss, allies=[Ally("Friend")])
        play(state, "Hit")
        assert state.battle.enemies[0].health == 10
        play(state, "Offer")
        assert state.battle is None and state.character.allies == []

    def test_shield_protecting_the_other_enemy(self):
        heart = enemy("Heart", health=4, immune_to=lambda state, source: not state.battle.enemies[0].is_defeated)
        state = fight(enemy("Shield", health=4), heart)
        guard, core = state.battle.enemies
        state.battle.choose_target(core)
        play(state, "Hit")
        assert core.health == 4
        state.battle.choose_target(guard)
        play(state, "Hit", "Hit")
        assert state.battle is None


class TestCursesInjuriesSpells:
    def test_damage_turned_into_doom(self):
        def turn(state):
            state.context.cancelled = True
            state.change_stat(DOOM, -state.context.amount)
        pact = Status("Pact", discardable=False, rules=[Rule(Trigger.BEFORE_STAT_CHANGE, turn, lambda s: s.context.stat is STA and s.context.amount < 0)])
        state = fight(enemy(damage=3))
        state.gain(pact)
        play(state)
        assert stats(state) == (20, 20, 3)

    def test_reason_lost_also_costs_stamina(self):
        curse = Curse("Sorrow", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, lambda s: s.change_stat(STA, -1),
                                            lambda s: s.context.stat is REA and s.context.amount < 0)])
        state = game(curses=[curse])
        state.change_stat(REA, -3); state.change_stat(REA, 1)
        assert stats(state) == (19, 18, 0)

    def test_chance_of_a_curse_at_each_wound(self):
        hurt, cursed = 0, 0
        for seed in range(200):
            mark = Background("Mark", rules=[Rule(Trigger.ON_DAMAGE, once_with_chance(0.2, object_change(Curse("Stain"), 1).apply))])
            state = fight(enemy(damage=1), seed=seed, background=mark)
            play(state)
            cursed += len(state.character.curses)
        assert 20 <= cursed <= 65

    def test_effect_replaced_by_an_injury_after_a_wound(self):
        def tear(state):
            object_change(Status("Bad stitches"), -1).apply(state)
            object_change([Injury(1, "A"), Injury(1, "B")], 1).apply(state)
        hasty = Status("Bad stitches", rules=[Rule(Trigger.ON_DAMAGE, tear)])
        state = fight(enemy(damage=1), effects=[hasty])
        play(state)
        assert state.character.effects == [] and len(state.character.injuries) == 1

    def test_spell_giving_a_permanent_stat_for_a_curse(self):
        seal = Spell("Seal", consume_chance=1, use_effect=lambda s: (s.gain(Status("Sealed strength", passives=[StatBonus(1, StatName.STR)], discardable=False)),
                                                                     s.gain(Curse("Debt"))))
        state = game(spells=[seal])
        state.use(seal)
        assert state.character.stat(StatName.STR) == 6 and len(state.character.curses) == 1 and state.character.spells == []


class TestItemsAlliesGodsRun:
    def test_item_sometimes_making_another_one(self):
        made = 0
        for seed in range(200):
            pot = Item("Pot", rules=[Rule(Trigger.ON_INVESTIGATION, once_with_chance(0.1, object_change(Item("Meal"), 1).apply))],
                       passive_scope=PassiveScope.CARRIED)
            state = game(seed=seed, inventory=[pot])
            state.investigate(Location())
            made += len(state.character.inventory) - 1
        assert 5 <= made <= 40

    def test_god_angered_by_spells(self):
        spell = Spell("Light", use_effect=lambda s: None)
        state = game(god=God("Eye", rules=[Rule(Trigger.ON_USE, lambda s: s.change_stat(DOOM, 2), lambda s: isinstance(s.context.obj, Spell))]), spells=[spell])
        state.use(spell)
        assert stats(state)[2] == 2

    def test_god_forbidding_some_places(self):
        gaze = God("Gaze", rules=[Rule(Trigger.ON_VISIT, lambda s: s.change_stat(DOOM, 2), lambda s: s.location.name == "Shop")])
        state = game(god=gaze)
        state.visit(Location(name="Park")); state.visit(Location(name="Shop"))
        assert stats(state)[2] == 2

    def test_bonus_for_never_resting_during_a_mystery(self):
        """A rule of the game itself : it belongs to no status."""
        tireless = Rule(Trigger.ON_MYSTERY_END, lambda s: (s.change_stat(STA, 1), s.change_stat(REA, 1), s.change_stat(DOOM, -1)),
                        lambda s: "rested" not in s.mystery_flags)
        for rested, result in ((False, (16, 16, 4)), (True, (15, 15, 5))):
            state = game(rules=[tireless])
            state.change_stat(STA, -5); state.change_stat(REA, -5); state.change_stat(DOOM, 5)
            state.set_mystery(mystery(Location()))
            if rested:
                state.mystery_flags.add("rested")
            state.finish_mystery("A")
            assert stats(state) == result

    def test_enemies_stronger_after_each_mystery(self):
        def stronger(state):
            for opponent in state.battle.enemies:
                opponent.health += 2 * len(state.completed_mysteries)
        state = game(rules=[Rule(Trigger.ON_BATTLE_START, stronger)])
        state.set_mystery(mystery(Location())); state.finish_mystery("A")
        state.start_battle([enemy(health=10)])
        assert state.battle.enemies[0].health == 12
