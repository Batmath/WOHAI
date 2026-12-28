"""
Backgrounds written as data : only rules, passives and start impacts, with no code specific to any background in the
engine. The small effect functions below are generic : they could be reused by any status.
"""
import random

from environment.character import Character
from environment.conditions import Ally, Background, Curse, Injury
from environment.event import CheckedChoice, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location
from environment.modifiers import exp_change, funds_change, object_change, stat_change
from environment.mystery import Mystery, MysteryStep
from environment.event import Event
from environment.passives import MaxStatBonus
from environment.status import Rule
from environment.types import StatName, Stats, Timeline, Trigger

STA, REA = StatName.STA, StatName.REA


# --- Generic effects and conditions (reusable by any status) ---

def cancel(state):
    state.context.cancelled = True

def fail_the_check(state):
    state.context.passed = False

def reduce_by(amount):
    def effect(state):
        state.context.amount = min(0, state.context.amount + amount)
    return effect

def take_back(state):
    state.character.remove(state.context.obj)

def recovery_of_sta_or_rea(state):
    return state.context.stat in (STA, REA) and state.context.amount > 0

def loss_from(source):
    return lambda state: state.context.source == source and state.context.amount < 0

def gained_with_tag(kind, tag):
    return lambda state: isinstance(state.context.obj, kind) and tag in state.context.obj.tags


# --- The backgrounds, as data ---

ELDRITCH_PARASITE = Background("Eldritch Parasite",
    passives=[MaxStatBonus(20, STA), MaxStatBonus(20, REA)],
    rules=[Rule(Trigger.BEFORE_STAT_CHANGE, cancel, recovery_of_sta_or_rea)])

ILL_FATED = Background("Ill-Fated", start_impacts=[exp_change(133)],
    rules=[Rule(Trigger.BEFORE_CHECK_RESOLVED, fail_the_check)])

SCARS = Background("Scars",
    passives=[MaxStatBonus(-3, STA), MaxStatBonus(-3, REA)],
    rules=[Rule(Trigger.BEFORE_STAT_CHANGE, reduce_by(1), loss_from("combat"))])

SEVENTH_CURSE = Background("The Seventh Curse", start_impacts=[funds_change(4)],
    rules=[Rule(Trigger.ON_GAIN, take_back, gained_with_tag(Ally, "HUMAN"))])


def run(background, sta=10, rea=10, **stats):
    return GameState(Character(Stats(STA=sta, REA=rea, **stats), background=background, funds=4))


class TestBackgrounds:
    def test_eldritch_parasite(self):
        state = run(ELDRITCH_PARASITE)
        assert state.character.max_stat(STA) == 30
        stat_change(-5, STA).apply(state)
        stat_change(+3, STA).apply(state)                # no recovery by any means
        stat_change(+2, StatName.STR).apply(state)       # the other stats aren't concerned
        assert state.character.current_stats.STA == 5 and state.character.current_stats.STR == 2

    def test_ill_fated(self):
        state = run(ILL_FATED, STR=12)
        assert state.character.exp == 133               # given once, at the start
        choice = CheckedChoice("Force", StatName.STR, success=Scene("ok"), failure=Scene("ko"))
        assert {choice.resolve(state, random.Random(seed)).text for seed in range(50)} == {"ko"}

    def test_scars(self):
        state = run(SCARS)
        assert state.character.max_stat(STA) == 7 and state.character.current_stats.STA == 7   # starts at its maximum
        state.change_stat(STA, -2, source="combat")     # combat damage : 1 less
        state.change_stat(STA, -2)                      # other losses : unchanged
        state.change_stat(STA, -1, source="combat")     # never turned into a gain
        assert state.character.current_stats.STA == 7 - 1 - 2 - 0

    def test_seventh_curse(self):
        state = run(SEVENTH_CURSE)
        assert state.character.funds == 8               # double starting funds
        object_change(Ally("Student", tags={"HUMAN"}), 1).apply(state)
        object_change(Ally("Dog", tags={"ANIMAL"}), 1).apply(state)
        assert [ally.name for ally in state.character.allies] == ["Dog"]

    def test_start_impacts_given_once_only(self):
        import copy
        state = run(ILL_FATED)
        clone = copy.deepcopy(state)
        assert clone.character.exp == 133

    def test_background_reacts_like_any_status(self):
        log = []
        marked = Background("Marked", rules=[Rule(Trigger.END_TURN, lambda state: log.append("marked"))])
        state = run(marked)
        state.emit(Trigger.END_TURN)
        assert log == ["marked"] and not marked.discardable

    def test_mystery_rules_react(self):
        log = []
        place = Location(name="Place")
        mystery = Mystery("Rules", {Timeline.A: [MysteryStep([place], [Event(0, "e", Scene("e"))])]},
                          rules=[Rule(Trigger.ON_INVESTIGATION, lambda state: log.append("mystery"))])
        state = run(None)
        state.emit(Trigger.ON_INVESTIGATION)
        state.set_mystery(mystery)
        state.emit(Trigger.ON_INVESTIGATION)
        assert log == ["mystery"]

    def test_announcements_restore_the_previous_context(self):
        seen = []
        nested = Background("Nested", rules=[
            Rule(Trigger.ON_GAIN, lambda state: (state.change_stat(STA, -1), seen.append(type(state.context).__name__)))])
        state = run(nested)
        object_change(Curse("x"), 1).apply(state)
        assert seen == ["ObjectContext"] and state.context is None
