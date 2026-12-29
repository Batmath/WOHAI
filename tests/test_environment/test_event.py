import random

from environment.character import Character
from environment.event import CheckedChoice, Scene, skill_check_passes
from environment.items import Item
from environment.passives import StatBonus
from environment.types import StatName, Stats


class FixedDie:
    """Stands in for random.Random : every roll gives ``value``."""
    def __init__(self, value):
        self.value = value

    def randint(self, a, b):
        return self.value


def State(character):
    """A game state for the character, with its default settings."""
    from environment.gamestate import GameState
    return GameState(character)


class TestSkillChecks:
    def test_skill_check_tie_is_a_success(self):
        assert skill_check_passes(7, FixedDie(7))

    def test_skill_check_modifier_is_added_to_the_roll(self):
        assert skill_check_passes(7, FixedDie(6), modifier=1)        # total 7 <= 7
        assert not skill_check_passes(7, FixedDie(7), modifier=1)    # total 8 > 7

    def test_resolve_uses_the_bonuses_of_equipped_items(self):
        ring = Item("Ring", slot="B", passives=[StatBonus(1, StatName.STR)])
        character = Character(Stats(STR=7), inventory=[ring])
        choice = CheckedChoice("Force", StatName.STR, success=Scene("ok"), failure=Scene("ko"))
        state = State(character)
        assert choice.resolve(state, FixedDie(8)).text == "ko"       # 8 > 7 without the ring
        character.equip(ring)
        assert choice.resolve(state, FixedDie(8)).text == "ok"       # 8 <= 7 + 1 with the ring

    def test_resolve_is_reproducible_with_a_seed(self):
        choice = CheckedChoice("Force", StatName.STR, success=Scene("ok"), failure=Scene("ko"))
        state = State(Character(Stats(STR=6)))
        first = [choice.resolve(state, random.Random(42)).text for _ in range(5)]
        second = [choice.resolve(state, random.Random(42)).text for _ in range(5)]
        assert first == second


import pytest
from environment.event import Choice
from environment.status import ConditionsUnmet


def has_flashlight(state):
    return any("Flashlight" in item.name for item in state.character.inventory)


def make_scene():
    use_flashlight = Choice("Use your flashlight", Scene("You read the markings."), condition=has_flashlight)
    leave = Choice("Leave", Scene("You leave."))
    return Scene("Strange markings cover the wall.", choices=[use_flashlight, leave])


class TestLockedChoices:
    def test_choice_without_condition_can_always_be_selected(self):
        assert Choice("Leave", Scene("You leave.")).condition_met(State(Character(Stats())))

    def test_locked_choice_without_the_item(self):
        scene = make_scene()
        state = State(Character(Stats()))
        assert not scene.choices[0].condition_met(state)
        assert [c.text for c in scene.available_choices(state)] == ["Leave"]
        with pytest.raises(ConditionsUnmet):
            scene.get_choice(0, state)

    def test_choice_unlocked_by_any_flashlight(self):
        scene = make_scene()
        state = State(Character(Stats(), inventory=[Item("Heavy Duty Flashlight")]))
        assert scene.get_choice(0, state).text == "Use your flashlight"
        assert len(scene.available_choices(state)) == 2

    def test_read_choices_marks_locked_choices(self, capsys):
        make_scene().read_choices(State(Character(Stats())))
        out = capsys.readouterr().out
        assert "Choice 1 [LOCKED]" in out
        assert "Choice 2\n" in out


from environment.event import ConditionalChoice
from environment.modifiers import exp_change, funds_change, stat_change


def share_experience():
    return ConditionalChoice("Share your experience", check=lambda state: state.character.exp >= 15,
                             success=Scene("ok", [exp_change(-15), funds_change(2)]),
                             failure=Scene("ko", [stat_change(-1, StatName.REA)]))


class TestConditionalChoices:
    @pytest.mark.parametrize("exp, reached", [(10, "ko"), (15, "ok"), (40, "ok")])
    def test_conditional_choice_outcome(self, exp, reached):
        state = State(Character(Stats(REA=5), exp=exp))
        choice = share_experience()
        assert choice.condition_met(state)                       # never locked by its check
        assert choice.resolve(state, random.Random(0)).text == reached

    def test_threshold_is_a_conditional_choice(self):
        choice = ConditionalChoice("Decipher", check=lambda state: state.character.stat(StatName.KNW) >= 8,
                                   success=Scene("ok"), failure=Scene("ko"))
        statuette = Item("Statuette", slot="C", passives=[StatBonus(1, StatName.KNW)])
        character = Character(Stats(KNW=7), inventory=[statuette])
        assert choice.resolve(State(character), None).text == "ko"
        character.equip(statuette)
        assert choice.resolve(State(character), None).text == "ok"

    def test_checked_choice_is_a_conditional_choice(self):
        choice = CheckedChoice("Force", StatName.STR, success=Scene("ok"), failure=Scene("ko"))
        assert isinstance(choice, ConditionalChoice) and choice.outcomes[0].text == "ok"
        assert "(Skill Check: STR)" in str(choice) and "(Condition)" in str(share_experience())
