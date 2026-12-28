import copy

import pytest

from environment.battle import CombatAction
from environment.character import Character
from environment.conditions import Perk, Spell
from environment.enemies import Enemy, EnemyAttack
from environment.event import Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location
from environment.modifiers import object_change
from environment.mystery import Mystery, MysteryStep, SideQuest
from environment.passives import ActionTimeBonus, GrantedAction
from environment.status import ConditionsUnmet, Status
from environment.types import ActionCategory, EnemyType, StatName, Stats, Timeline

OFFENSIVE, DEFENSIVE, SUPPORT, SPIRITUAL = ActionCategory
REA = StatName.REA


def action(name, time=50, category=SUPPORT, effect=lambda state: None, **kw):
    return CombatAction(name, category, time, effect, **kw)

def hit(amount):
    return lambda state: state.battle.damage(state, state.battle.living_enemies[0], amount)

def fight(*general, enemies=None, character=None, **enemy):
    state = GameState(Character(Stats(STA=10, REA=10), **(character or {})), combat_actions=list(general))
    state.start_battle(enemies or [Enemy("Bear", 10, 0, EnemyType.MONSTER, [EnemyAttack("bite")], **enemy)])
    return state, state.battle

def names(state):
    return [a.name for a in state.battle.available_actions(state)]


class TestQueue:
    def test_at_most_200_time_units(self):
        slow = action("slow", 80)
        state, battle = fight(slow)
        battle.queue_action(state, slow); battle.queue_action(state, slow)
        assert battle.time_left(state) == 40 and not battle.can_queue(state, slow)
        with pytest.raises(ConditionsUnmet):
            battle.queue_action(state, slow)
        battle.unqueue_action(0)
        assert battle.time_left(state) == 120 and battle.can_queue(state, slow)

    def test_at_most_8_actions_even_if_time_is_left(self):
        quick = action("quick", 5)
        state, battle = fight(quick)
        for _ in range(8):
            battle.queue_action(state, quick)
        assert battle.time_left(state) == 160 and not battle.can_queue(state, quick)

    def test_nothing_happens_before_the_turn_is_played_then_in_order(self):
        done = []
        a, b = (action(n, effect=lambda state, n=n: done.append(n)) for n in "ab")
        state, battle = fight(a, b)
        for chosen in (b, a, b):
            battle.queue_action(state, chosen)
        assert done == []
        battle.play_turn(state)
        assert done == ["b", "a", "b"] and battle.queue == [] and battle.turn == 2 and battle.time_left(state) == 200
        assert [line for line in state.log if line.startswith(">")] == ["> b", "> a", "> b"]

    def test_empty_queue_passes_the_turn(self):
        state, battle = fight()
        battle.play_turn(state)
        assert battle.turn == 2

    def test_no_place_to_take_out(self):
        with pytest.raises(IndexError):
            fight()[1].unqueue_action(0)

    def test_actions_left_are_lost_after_the_victory(self):
        kill, after = action("kill", effect=hit(99)), action("after", effect=lambda state: state.change_stat(REA, -5))
        state, battle = fight(kill, after)
        battle.queue_action(state, kill); battle.queue_action(state, after)
        battle.play_turn(state)
        assert state.battle is None and state.character.current_stats.REA == 10

    def test_action_not_possible_anymore_is_skipped(self):
        def offer(state):
            state.character.funds -= 1
        offering = action("offer", effect=offer, condition=lambda state: state.character.funds >= 1)
        state, battle = fight(offering, character=dict(funds=1))
        battle.queue_action(state, offering); battle.queue_action(state, offering)
        battle.play_turn(state)
        assert state.character.funds == 0 and state.log.count("offer : impossible") == 1 and battle.turn == 2

    def test_attack_queued_then_weapon_thrown(self):
        attack = action("Attack", time=lambda s: s.character.slots["A"].speed, condition=lambda s: s.character.slots["A"] is not None)
        axe = Item("Axe", slot="A", throw_damage=1)
        axe.speed = 80
        state, battle = fight(attack, character=dict(slots={"A": axe}))
        battle.queue_action(state, attack)
        assert battle.time_left(state) == 120
        state.throw(axe)
        assert battle.time_left(state) == 200
        battle.play_turn(state)
        assert "Attack : impossible" in state.log and battle.turn == 2


class TestActionSources:
    """Where the actions come from."""

    def test_spell_giving_an_action_until_the_end_of_the_mystery(self):
        bite = action("Bite", 55, OFFENSIVE, hit(3))
        teeth = Status("Teeth", passives=[GrantedAction(bite)], until_mystery_end=True)
        spell = Spell("Teeth", use_effect=object_change(teeth, 1).apply)
        state, battle = fight(action("Kick"), character=dict(spells=[spell]))
        assert names(state) == ["Kick"]
        battle.queue_action(state, state.combat_actions[0])
        state.use(spell)                                        # casting takes no time and no place in the queue
        assert names(state) == ["Kick", "Bite"] and battle.time_left(state) == 150 and len(battle.queue) == 1
        battle.queue_action(state, bite)
        battle.play_turn(state)
        assert battle.enemies[0].health == 7
        state.battle = None
        state.set_mystery(Mystery("m", {Timeline.A: [MysteryStep([Location()], [Event(1, "e", Scene("s"))])]}))
        state.finish_mystery("A")
        state.start_battle([Enemy("Wolf", 5, 0, EnemyType.MONSTER)])
        assert names(state) == ["Kick"]

    def test_item_gives_its_action_only_while_equipped(self):
        flash = action("Flash")
        camera = Item("Camera", slot="B", passives=[GrantedAction(flash)])
        state, battle = fight(character=dict(inventory=[camera]))
        assert names(state) == []
        state.character.equip(camera)
        assert names(state) == ["Flash"]

    def test_same_action_given_twice_appears_once(self):
        flash = action("Flash")
        state, _ = fight(character=dict(perks=[Perk(n, passives=[GrantedAction(flash)]) for n in "ab"]))
        assert names(state) == ["Flash"]

    def test_enemy_gives_its_own_action_while_it_lives(self):
        unplug = action("Unplug")
        enemies = [Enemy("Dreamer", 5, 0, EnemyType.MONSTER, actions=[unplug]), Enemy("Guard", 5, 0, EnemyType.HUMAN)]
        state, battle = fight(action("Kick"), enemies=enemies)
        assert names(state) == ["Kick", "Unplug"]
        battle.damage(state, battle.enemies[0], 5)
        assert names(state) == ["Kick"]

    def test_enemy_only_fought_with_its_own_actions(self):
        flash = Perk("p", passives=[GrantedAction(action("Flash"))])
        state, battle = fight(action("Kick"), character=dict(perks=[flash]), actions=[action("Answer")], allows=lambda state, a: False)
        assert names(state) == ["Answer"]
        with pytest.raises(ConditionsUnmet):
            battle.queue_action(state, state.combat_actions[0])

    def test_enemy_disabling_a_category(self):
        state, _ = fight(action("Kick", category=OFFENSIVE), action("Dodge", category=DEFENSIVE),
                         allows=lambda state, a: a.category is not OFFENSIVE)
        assert names(state) == ["Dodge"]

    @pytest.mark.parametrize("done", [True, False])
    def test_action_unlocked_by_a_side_quest_reveals_another_form(self, done):
        def reveal(state):
            state.battle.enemies[0].name = "True form"
        examine = action("Examine", effect=reveal, condition=lambda state: state.mystery.side_quest_done("wounds", state))
        stranger = Enemy("Stranger", 10, 0, EnemyType.HUMAN, actions=[examine])
        state = GameState(Character(Stats(STA=10, REA=10)))
        state.set_mystery(Mystery("m", {Timeline.A: [MysteryStep([Location()], [Event(1, "e", Scene("s"))])]},
                                  side_quests=[SideQuest("wounds", lambda s: done)]))
        state.start_battle([stranger])
        assert names(state) == (["Examine"] if done else [])
        if done:
            state.battle.queue_action(state, examine)
            state.battle.play_turn(state)
            assert state.battle.enemies[0].name == "True form" and stranger.name == "Stranger"


class TestTime:
    def test_time_depending_on_the_state(self):
        attack = action("Attack", time=lambda state: 80 if state.character.slots["A"] else 60)
        state, battle = fight(attack)
        assert attack.time_needed(state) == 60
        state.character.slots["A"] = Item("Axe", slot="A")
        assert attack.time_needed(state) == 80

    def test_statuses_changing_the_time_of_actions(self):
        beads = Item("Beads", slot="C", passives=[ActionTimeBonus(-20, SPIRITUAL)])
        ears = Status("Ears", passives=[ActionTimeBonus(10)])
        clap, kick = action("Clap", 50, SPIRITUAL), action("Kick", 50, OFFENSIVE)
        state, battle = fight(clap, kick, character=dict(slots={"C": beads}))
        assert (clap.time_needed(state), kick.time_needed(state)) == (40, 50)
        for _ in range(5):
            battle.queue_action(state, clap)
        assert battle.time_left(state) == 0
        state.gain(ears)
        assert (clap.time_needed(state), kick.time_needed(state)) == (44, 55)     # 50 x 0.8 x 1.1

    def test_time_saved_by_a_stat_isnt_changed_by_the_percentages(self):
        brace = action("Brace", 160, time_saved=lambda s: 5 * s.character.stat(StatName.STR))
        state = GameState(Character(Stats(STR=8, STA=10, REA=10)), combat_actions=[brace])
        assert brace.time_needed(state) == 120
        state.gain(Status("Fast", passives=[ActionTimeBonus(-10)]))
        assert brace.time_needed(state) == 104                                  # 160 x 0.9 - 40
        assert action("a", 10, time_saved=50).time_needed(state) == 0

    def test_category_must_be_one_of_the_enum(self):
        with pytest.raises(TypeError):
            CombatAction("x", "offensive", 10, lambda state: None)

    def test_copied_battle_keeps_its_own_queue(self):
        kick = action("Kick", effect=hit(2))
        state, battle = fight(kick)
        battle.queue_action(state, kick)
        other = copy.deepcopy(state)
        other.battle.play_turn(other)
        assert other.battle.enemies[0].health == 8 and battle.enemies[0].health == 10 and len(battle.queue) == 1

    def test_time_modifiers_seen_in_the_game(self):
        """Seen in the game : Clap takes 30, 27 with a status at 0.9x, and 36 with a status at 1.2x."""
        clap = action("Clap", 30, SPIRITUAL)
        for bonus, time in ((-10, 27), (20, 36)):
            state, _ = fight(clap)
            state.gain(Status("Nicotine", passives=[ActionTimeBonus(bonus)]))
            assert clap.time_needed(state) == time
