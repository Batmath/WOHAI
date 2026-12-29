import copy
import dataclasses
import random
from collections import Counter
from types import SimpleNamespace as NS

import pytest

from environment.conditions import Injury
from environment.enemies import Drop, Enemy, EnemyAttack
from environment.location import Location
from environment.items import Item
from environment.modifiers import object_change
from environment.types import DamageTarget, DamageType, EnemyType

HIT = EnemyAttack("hit", damage=2)
SPECIAL = EnemyAttack("special", damage=4, telegraph="...", impacts=[object_change(Injury(1, "cut"), 1)],
                      impacts_condition=lambda state: not state.battle.is_bracing,
                      condition=lambda state: state.battle.turn >= 2)


def turn(n):
    return NS(battle=NS(turn=n))

@pytest.fixture
def ghoul():
    return Enemy("Ghoul", health=20, power=20, enemy_type=EnemyType.UNDEAD, attacks=[HIT, SPECIAL],
                 weakness=DamageType.FIRE, skill="CORPSE EATER", xp=10)


class TestModelUnchanged:
    """A fight never changes the model."""

    def test_two_fights_at_the_same_location(self, ghoul):
        forest = Location(ennemies=[ghoul])
        first = forest.ennemies[0].spawn()
        first.take_damage(50)
        first.power -= 10
        second = forest.ennemies[0].spawn()
        assert first.is_defeated
        assert (second.health, second.power) == (20, 20)

    def test_spawn_shares_no_container_with_the_model(self, ghoul):
        enemy = ghoul.spawn()
        for name, value in vars(ghoul).items():
            if isinstance(value, (list, set, dict)):
                assert getattr(enemy, name) == value and getattr(enemy, name) is not value, name

    def test_spawn_from_a_wounded_enemy_is_at_full_health(self, ghoul):
        ghoul.take_damage(5)
        ghoul.choose_next_attack(turn(1), random.Random(0))
        enemy = ghoul.spawn()
        assert enemy.health == 20 and enemy.next_attack is None

    def test_given_containers_are_copied(self):
        attacks = [HIT]
        enemy = Enemy("x", 1, 0, EnemyType.HUMAN, attacks=attacks)
        attacks.clear()
        assert enemy.attacks == [HIT]

    def test_attack_cannot_be_modified(self):
        impacts = []
        attack = EnemyAttack("a", impacts=impacts)
        impacts.append("x")
        assert attack.impacts == ()
        with pytest.raises(dataclasses.FrozenInstanceError):
            attack.damage = 3


class TestDamage:
    def test_damage(self, ghoul):
        ghoul.take_damage(19)
        assert ghoul.health == 1 and not ghoul.is_defeated
        ghoul.take_damage(5)
        assert ghoul.health == 0 and ghoul.is_defeated


class TestAttackChoice:
    def test_attack_chosen_only_if_its_condition_is_met(self, ghoul):
        rng = random.Random(0)
        assert {ghoul.choose_next_attack(turn(1), rng).name for _ in range(100)} == {"hit"}
        assert {ghoul.choose_next_attack(turn(2), rng).name for _ in range(100)} == {"hit", "special"}

    def test_weights(self):
        enemy, rng = Enemy("x", 1, 0, EnemyType.HUMAN, attacks=[EnemyAttack("a", weight=3), EnemyAttack("b")]), random.Random(0)
        count = Counter(enemy.choose_next_attack(None, rng).name for _ in range(8000))
        assert 0.72 < count["a"] / 8000 < 0.78

    def test_next_attack_is_stored(self, ghoul):
        assert ghoul.choose_next_attack(turn(2), random.Random(1)) is ghoul.next_attack

    @pytest.mark.parametrize("attacks", [[], [SPECIAL]])
    def test_enemy_that_cannot_attack(self, attacks):
        enemy = Enemy("x", 1, 0, EnemyType.HUMAN, attacks=attacks)
        assert enemy.choose_next_attack(turn(1), random.Random(0)) is None

    def test_same_seed_same_attacks(self, ghoul):
        a, b = ([ghoul.spawn().choose_next_attack(turn(2), rng).name for _ in range(30)]
                for rng in (random.Random(5), random.Random(5)))
        assert a == b

    def test_copied_fight_is_independent(self, ghoul):
        enemy = ghoul.spawn()
        enemy.choose_next_attack(turn(1), random.Random(0))
        clone = copy.deepcopy(enemy)
        clone.take_damage(20)
        assert enemy.health == 20 and clone.next_attack == enemy.next_attack


class TestHitImpacts:
    """Impacts when the attack hits."""

    @pytest.mark.parametrize("is_bracing, happens", [(False, True), (True, False)])
    def test_impacts_prevented_by_bracing(self, is_bracing, happens):
        state = NS(battle=NS(turn=2, is_bracing=is_bracing))
        assert SPECIAL.impacts_on_hit(state) == (SPECIAL.impacts if happens else ())
        assert SPECIAL.condition_met(state)       # bracing doesn't prevent the attack from being chosen

    def test_impacts_without_condition_always_happen(self):
        impact = object_change(Injury(1, "cut"), 1)
        assert EnemyAttack("a", impacts=[impact]).impacts_on_hit(None) == (impact,)


class TestRefusedValues:
    @pytest.mark.parametrize("error, build", [
        (TypeError, lambda: EnemyAttack("a", target="sta")),
        (ValueError, lambda: EnemyAttack("a", damage=-1)),
        (ValueError, lambda: EnemyAttack("a", weight=0)),
        (ValueError, lambda: Enemy("x", 0, 0, EnemyType.HUMAN)),
        (TypeError, lambda: Enemy("x", 1, 0, "ghost")),
        (TypeError, lambda: Enemy("x", 1, 0, EnemyType.GHOST, weakness=EnemyType.GHOST)),
        (TypeError, lambda: Enemy("x", 1, 0, EnemyType.GHOST, weakness={DamageType.FIRE})),
        (ValueError, lambda: Enemy("x", 1, 0, EnemyType.HUMAN).take_damage(-1)),
    ])
    def test_refused(self, error, build):
        with pytest.raises(error):
            build()

    @pytest.mark.parametrize("target", list(DamageTarget))
    def test_every_target_accepted(self, target):
        assert EnemyAttack("a", damage=1, target=target).target is target


class TestTypes:
    @pytest.mark.parametrize("tags", [(), ("MALE",), ("??",), ("FOUND YOU", "FOUND YOU")])
    def test_primary_type_and_any_number_of_tags(self, tags):
        enemy = Enemy("x", 1, 0, EnemyType.ELDRITCH, tags=list(tags))
        assert enemy.enemy_type is EnemyType.ELDRITCH and enemy.tags == tags
        assert enemy.spawn().tags == tags


KNIFE, BETTER_KNIFE = object_change(Item("Knife"), 1), object_change(Item("Better knife"), 1)


class TestDrops:
    def test_sure_drop(self):
        enemy = Enemy("x", 1, 0, EnemyType.HUMAN, drops=[Drop([KNIFE])])
        assert enemy.roll_drops(None, random.Random(0)) == [KNIFE]

    def test_drop_chance(self):
        enemy, rng = Enemy("x", 1, 0, EnemyType.HUMAN, drops=[Drop([KNIFE], chance=0.3)]), random.Random(0)
        rate = sum(bool(enemy.roll_drops(None, rng)) for _ in range(10000)) / 10000
        assert 0.28 < rate < 0.32

    def test_drop_replaced_by_a_better_one_with_a_perk(self):
        has_perk = lambda state: state.has_perk
        enemy = Enemy("x", 1, 0, EnemyType.HUMAN, drops=[Drop([KNIFE], condition=lambda state: not has_perk(state)),
                                        Drop([BETTER_KNIFE], condition=has_perk)])
        assert enemy.roll_drops(NS(has_perk=False), random.Random(0)) == [KNIFE]
        assert enemy.roll_drops(NS(has_perk=True), random.Random(0)) == [BETTER_KNIFE]

    def test_drops_reproducible_and_never_change_the_model(self):
        enemy = Enemy("x", 1, 0, EnemyType.HUMAN, drops=[Drop([KNIFE], chance=0.5)])
        assert [enemy.spawn().roll_drops(None, random.Random(3)) for _ in range(5)] == \
               [enemy.spawn().roll_drops(None, random.Random(3)) for _ in range(5)]
        assert enemy.drops == [Drop([KNIFE], chance=0.5)]

    @pytest.mark.parametrize("chance", [-0.1, 1.5])
    def test_drop_chance_out_of_range_refused(self, chance):
        with pytest.raises(ValueError):
            Drop([KNIFE], chance=chance)

    def test_no_weakness_and_no_skill_by_default(self):
        enemy = Enemy("x", 1, 0, EnemyType.ELDRITCH)
        assert enemy.weakness is None and enemy.skill is None

    def test_weakness_and_skill_kept_by_spawn(self, ghoul):
        enemy = ghoul.spawn()
        assert (enemy.weakness, enemy.skill) == (DamageType.FIRE, "CORPSE EATER")
