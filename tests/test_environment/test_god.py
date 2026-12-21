from environment.battle import CombatAction
from environment.character import Character
from environment.conditions import God, Perk
from environment.enemies import Enemy
from environment.gamestate import GameState
from environment.modifiers import exp_change
from environment.status import Rule, Status
from environment.types import ActionCategory, EnemyType, StatName, Stats, Trigger

REA, DOOM = StatName.REA, StatName.DOOM
RUN = CombatAction("Run", ActionCategory.DEFENSIVE, 50, lambda s: s.escape_battle(), condition=lambda s: not s.has_tag("WEB"))


def game(god=None):
    return GameState(Character(Stats(STA=10, REA=10)), god=god, combat_actions=[RUN])

def test_god_preventing_the_escape():
    for god, names in ((None, ["Run"]), (God("Spider", tags={"WEB"}), [])):
        state = game(god)
        state.start_battle([Enemy("Bear", 5, 0, EnemyType.MONSTER)])
        assert [a.name for a in state.battle.available_actions(state)] == names

def test_god_reacting_during_the_whole_run():
    def doom(state):
        state.change_stat(DOOM, (1 - state.context.amount) // 2)
    nightmares = God("Dreamer", rules=[Rule(Trigger.BEFORE_STAT_CHANGE, doom, lambda s: s.context.stat is REA and s.context.amount < 0)])
    state = game(nightmares)
    state.change_stat(REA, -3); state.change_stat(REA, 1); state.change_stat(REA, -2)
    assert state.character.current_stats.DOOM == 2 + 1          # 1 for 2 Reason lost, rounded up

def test_god_giving_something_at_the_start():
    assert game(God("Eye", start_impacts=[exp_change(5)])).character.exp == 5

def test_tag_of_the_run_comes_from_anywhere():
    state = game(God("Spider", tags={"WEB"}))
    state.gain(Perk("p", tags={"A"})); state.add_town_status(Status("t", tags={"B"}))
    assert all(state.has_tag(tag) for tag in ("WEB", "A", "B")) and not state.has_tag("C")
