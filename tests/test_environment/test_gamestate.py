import copy
from types import SimpleNamespace as NS

import pytest

from environment.battle import BattleState
from environment.character import Character
from environment.conditions import Curse, Injury, Perk
from environment.enemies import Enemy
from environment.event import CheckedChoice, Choice, Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location
from environment.mystery import Mystery, MysteryStep, SideQuest
from environment.modifiers import Impact, Range, end_mystery, exp_change, funds_change, object_change, stat_change
from environment.passives import MaxStatBonus
from environment.status import ConditionsUnmet, Rule
from environment.types import EnemyType, StatName, Stats, ThreatLevel, Timeline, Trigger

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM
BEAR = Enemy("Bear", 10, 0, EnemyType.MONSTER)


def state_with(*perks, sta=8, rea=8, **kw):
    return GameState(Character(Stats(STR=7, STA=sta, REA=rea), perks=list(perks)), **kw)

def restore(stat, doom=5):
    """Effect of a status like Always There : the stat back to its maximum, and Doom."""
    def effect(state):
        c = state.character
        c.change_stat(stat, c.max_stat(stat) - getattr(c.current_stats, stat.value))
        c.change_stat(DOOM, doom)
    return effect

def always_there(doom=5):
    return Perk("Always There", rules=[Rule(Trigger.ON_STAMINA_ZERO, restore(STA, doom)),
                                       Rule(Trigger.ON_REASON_ZERO, restore(REA, doom))])

def hit(state, stat, amount):
    state.character.change_stat(stat, -amount)
    state.check_stats()


class TestRandomness:
    def test_same_seed_same_draws_and_parts_independent(self):
        a, b = state_with(seed=7), state_with(seed=7)
        for _ in range(50):
            a.shop_rng.random()                      # many more shop draws in a
        assert [a.event_rng.random() for _ in range(5)] == [b.event_rng.random() for _ in range(5)]
        assert state_with(seed=8).event_rng.random() != state_with(seed=7).event_rng.random()


class TestDeathAndDoom:
    def test_death_at_zero_outside_battle(self):
        state = state_with()
        hit(state, REA, 8)
        assert state.is_over and state.end_reason == "death"

    @pytest.mark.parametrize("damage, dead", [(13, False), (14, True)])   # 8 - 13 = -5 survives, -6 dies
    def test_last_stand_limit(self, damage, dead):
        state = state_with(last_stand=True)
        state.battle = BattleState([BEAR])
        hit(state, STA, damage)
        assert state.is_over is dead

    def test_fight_without_last_stand_kills_at_zero(self):
        state = state_with(last_stand=True)
        state.battle = BattleState([BEAR], instant_death=True)         # an instant-death fight
        hit(state, STA, 8)
        assert state.is_over

    def test_new_encounter_ends_the_grace(self):
        state = state_with(last_stand=True)
        state.battle = BattleState([BEAR])
        hit(state, STA, 10)
        assert not state.is_over
        state.battle = None                          # the next encounter starts : checked before setting the battle
        state.check_stats()
        assert state.is_over

    def test_doom_ends_the_run_and_stays_between_0_and_100(self):
        state = state_with()
        state.character.change_stat(DOOM, -5)
        assert state.character.current_stats.DOOM == 0
        state.character.change_stat(DOOM, 150)
        state.check_stats()
        assert state.character.current_stats.DOOM == 100 and state.end_reason == "doom"


class TestStatAtZero:
    """Triggers when a stat falls to 0."""

    def test_always_there_works_at_every_fall_in_every_mode(self):
        for last_stand in (False, True):
            state = state_with(always_there(), last_stand=last_stand)
            state.battle = BattleState([BEAR])
            for _ in range(4):
                hit(state, STA, 8)
            assert not state.is_over
            assert state.character.current_stats.STA == 8 and state.character.current_stats.DOOM == 20

    def test_trigger_once_per_fall(self):
        log = []
        state = state_with(Perk("p", rules=[Rule(Trigger.ON_STAMINA_ZERO, lambda s: log.append("zero"))]), last_stand=True)
        state.battle = BattleState([BEAR])
        for _ in range(4):
            hit(state, STA, 3)                       # 5, 2, -1, -4 : one fall
        assert log == ["zero"]

    def test_both_stats_at_once(self):
        state = state_with(always_there())
        state.character.change_stat(STA, -8)
        hit(state, REA, 8)
        assert not state.is_over and state.character.current_stats.DOOM == 10

    def test_chain_fall_is_handled(self):
        # Restoring Stamina costs all the Reason : Reason falls in turn, and is restored too
        chain = Perk("Chain", rules=[Rule(Trigger.ON_STAMINA_ZERO, lambda s: (restore(STA)(s), s.character.change_stat(REA, -8))),
                                     Rule(Trigger.ON_REASON_ZERO, restore(REA))])
        state = state_with(chain)
        hit(state, STA, 8)
        assert not state.is_over and (state.character.current_stats.STA, state.character.current_stats.REA) == (8, 8)

    def test_reactions_undoing_each_other_dont_loop_forever(self):
        flip = Perk("Flip", rules=[Rule(Trigger.ON_STAMINA_ZERO, lambda s: (restore(STA)(s), s.character.change_stat(REA, -8))),
                                   Rule(Trigger.ON_REASON_ZERO, lambda s: (restore(REA)(s), s.character.change_stat(STA, -8)))])
        state = state_with(flip)
        hit(state, STA, 8)                           # each trigger once : the call ends, Stamina stays at 0
        assert state.is_over

    def test_nothing_happens_once_over(self):
        log = []
        state = state_with(Perk("p", rules=[Rule(Trigger.END_TURN, lambda s: log.append(1))]))
        state.end("death")
        state.emit(Trigger.END_TURN)
        assert log == []


class TestFlags:
    def test_mystery_flags_reset_but_not_run_flags(self):
        state = state_with()
        state.flags.add("drawer_opened"); state.mystery_flags.add("showered")
        state.set_mystery(Mystery("m", {Timeline.A: [MysteryStep([Location(name="Home")], [Event(1, "e", Scene("s"))])]}))
        assert state.flags == {"drawer_opened"} and state.mystery_flags == set()


class TestImpacts:
    def test_stat_change_goes_through_change_stat(self):
        state = state_with(sta=8)
        stat_change(5, STA).apply(state)
        assert state.character.current_stats.STA == 8          # capped at the maximum

    def test_object_change_gives_a_copy_each_time(self):
        curse = Curse("Hunger")
        state = state_with()
        object_change(curse, 1).apply(state)
        object_change(curse, 1).apply(state)
        assert len(state.character.curses) == 2
        assert all(c is not curse for c in state.character.curses)

    def test_object_change_removes_by_name(self):
        state = state_with()
        object_change(Item("Empty bottle"), 2).apply(state)
        object_change(Item("Empty bottle"), -1).apply(state)
        assert [i.name for i in state.character.inventory] == ["Empty bottle"]
        with pytest.raises(ValueError):
            object_change(Injury(1, "Cut"), -1).apply(state)

    def test_scene_applies_its_impacts(self):
        state = state_with(sta=8)
        Scene("Hurt", [stat_change(-2, STA), object_change(Injury(1, "Cut"), 1)]).apply(state)
        assert state.character.current_stats.STA == 6 and len(state.character.injuries) == 1

    def test_resolve_with_the_game_state(self):
        state = state_with()
        choice = CheckedChoice("Force", StatName.STR, success=Scene("ok"), failure=Scene("ko"))
        results = {choice.resolve(state, state.event_rng).text for _ in range(200)}
        assert results == {"ok", "ko"}

    def test_copied_game_continues_on_its_own(self):
        state = state_with(always_there(), seed=3)
        clone = copy.deepcopy(state)
        hit(clone, STA, 8)
        assert clone.character.current_stats.DOOM == 5 and state.character.current_stats.DOOM == 0
        assert clone.event_rng.random() == state.event_rng.random()

    def test_exp_and_funds_changes(self):
        state = state_with()
        exp_change(110).apply(state); funds_change(5).apply(state)
        assert state.character.can_level_up()
        exp_change(-15).apply(state); funds_change(-5).apply(state)
        assert (state.character.exp, state.character.funds) == (95, 0)
        exp_change(-200).apply(state); funds_change(-3).apply(state)       # an event takes more than there is
        assert (state.character.exp, state.character.funds) == (0, 0)
        assert exp_change(-15).describe() == "-15 EXP" and funds_change(5).describe() == "+5 FND"


class TestVisits:
    def test_visit_pays_its_cost_each_time(self):
        state, shop = state_with(), Location(name="Shop", visit_cost=[stat_change(4, DOOM)])
        state.visit(shop)
        state.visit(shop)
        assert state.location is shop and state.character.current_stats.DOOM == 8

    def test_maximum_below_zero_kills_at_the_next_visit(self):
        state = state_with()
        state.character.add(Curse("Price of a spell", passives=[MaxStatBonus(-20, STA)]))
        assert state.character.current_stats.STA == -12 and not state.is_over
        state.visit(Location(name="Forest"))
        assert state.is_over and state.end_reason == "death"


class TestPickingAChoice:
    def test_pick_pays_then_applies_the_outcome(self):
        state = state_with()
        scene = state.pick(Choice("Study", Scene("You learn.", [exp_change(10)]), cost=[stat_change(3, DOOM), stat_change(-2, REA)]))
        stats = state.character.current_stats
        assert (scene.text, state.character.exp, stats.DOOM, stats.REA) == ("You learn.", 10, 3, 6)

    def test_locked_choice_costs_nothing(self):
        state = state_with()
        with pytest.raises(ConditionsUnmet):
            state.pick(Choice("Study", Scene("s"), cost=[stat_change(3, DOOM)], condition=lambda s: False))
        assert state.character.current_stats.DOOM == 0

    def test_cost_can_kill(self):
        state = state_with()
        state.pick(Choice("Sacrifice", Scene("s"), cost=[stat_change(-8, STA)]))
        assert state.end_reason == "death"

    @pytest.mark.parametrize("threat, text", [(ThreatLevel.SAFE, "won"), (ThreatLevel.DOOMED, "lost")])
    def test_location_threat_changes_the_check(self, threat, text):
        state = state_with()
        state.location = Location(name="Forest", threat=threat)
        state.event_rng = NS(randint=lambda low, high: 7)      # STR 7 : a 7 succeeds (tie), a 9 fails
        assert state.pick(CheckedChoice("Force", StatName.STR, Scene("won"), Scene("lost"))).text == text


class TestProgress:
    """Perks, random rewards, side quests, Something Truly Evil."""

    def test_perk_gain_impacts(self):
        state = state_with()
        state.character.change_stat(STA, -5)
        state.gain(Perk("Rest", instant=True, gain_impacts=[stat_change(4, STA)]))
        assert state.character.current_stats.STA == 7 and state.character.perks == []
        state.gain(Perk("Tough", passives=[MaxStatBonus(2, STA)], gain_impacts=[stat_change(5, STA)]))
        assert state.character.current_stats.STA == 10 and len(state.character.perks) == 1

    def test_random_reward_depends_on_the_seed_only(self):
        reward = object_change([Curse(n) for n in "abcdef"], 1)
        def drawn(seed):
            state = state_with(seed=seed)
            reward.apply(state)
            return state.character.curses[0].name
        assert all(drawn(seed) == drawn(seed) for seed in range(20))
        assert {drawn(seed) for seed in range(100)} == set("abcdef")

    def test_random_object_cant_be_lost_or_drawn_from_nothing(self):
        for obj, amount in (([], 1), ([Curse("a")], -1)):
            with pytest.raises(ValueError):
                object_change(obj, amount)

    def test_side_quests_completed_give_their_rewards(self):
        done, not_done = (lambda s: True), (lambda s: False)
        quests = [SideQuest("exp", done, [exp_change(15)]), SideQuest("both", done, [exp_change(15), object_change(Item("Gem"), 1)]),
                  SideQuest("missed", not_done, [exp_change(100)]), SideQuest("nothing", done)]
        state = state_with()
        state.set_mystery(Mystery("m", {Timeline.A: [MysteryStep([Location(name="Home")], [Event(1, "e", Scene("s"))])]},
                                  side_quests=quests))
        end_mystery("A").apply(state)
        assert state.character.exp == 30 + 2 * 15 and [i.name for i in state.character.inventory] == ["Gem"]
        assert state.mystery is None

    def test_impact_written_directly_with_a_function(self):
        state = state_with()
        def give_bullets(state, amount):
            state.character.bullets += amount
        impact = Impact(give_bullets, 2, "bullets")
        impact.apply(state); impact.apply(state)
        assert state.character.bullets == 4 and impact.describe() == "+2 bullets"

    def test_impact_descriptions(self):
        described = [i.describe() for i in (stat_change(-4, REA), object_change(Item("Knife"), 1), object_change([Item("Knife"), Item("Bat")], 1),
                                            end_mystery("A"))]
        assert described == ["-4 REA", "+1 Knife", "+1 one of Knife, Bat", "Ending A"]

    def test_random_reward_is_told_once_drawn(self):
        names = {"Knife", "Bat"}
        for seed in range(5):
            state = state_with(seed=seed)
            Scene("A gift.", [object_change([Item("Knife"), Item("Bat")], 1), stat_change(Range(-3, -1), REA)]).apply(state)
            (item,), lost = state.character.inventory, state.character.current_stats.REA - 8
            assert item.name in names and state.log[-1] == f"A gift. (+1 {item.name}, {lost} REA)"
