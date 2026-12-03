"""
Enemies met by the player, and their attacks.

The enemies of a location are models : a fight never uses them directly, but a new enemy created from one of them with
:meth:`Enemy.spawn`. What happens to it during the fight (damage, power lowered...) therefore never changes the model,
nor the other fights.
"""
import copy
import random
from dataclasses import dataclass

from environment.modifiers import Impact
from environment.types import Condition, DamageTarget, DamageType, EnemyType


@dataclass(frozen=True)
class EnemyAttack:
    """
    One attack of an enemy. It can't be modified once created, since every fight against this enemy shares it.

    An attack has two conditions, checked at two different moments : ``condition`` when the attack is chosen (a turn in
    advance), and ``impacts_condition`` when it hits.

    Ex : a special attack announced the turn before, chosen only from the second turn, and giving an injury unless the
    player braces : ::

        EnemyAttack("Slash", damage=4, target=DamageTarget.STA, weight=1,
                    telegraph="It raises its arm...", impacts=[ObjectChange(Injury(1, "Cut"), 1)],
                    impacts_condition=lambda state: not state.battle.is_bracing,
                    condition=lambda state: state.battle.turn >= 2)

    :param name: Name of the attack.
    :type name: str

    :param damage: Damage dealt. Defaults to 0 (ex : an attack that only gives a curse).
    :type damage: int, optional

    :param target: What the damage lowers (or raises, for Doom). Defaults to ``DamageTarget.STA``.
    :type target: :class:`environment.types.DamageTarget`, optional

    :param impacts: Other changes when the attack hits (ex : an injury or a curse given). Defaults to none.
    :type impacts: list[:class:`environment.modifiers.Impact`], optional

    :param telegraph: Text shown the turn before, to announce the attack. None if it isn't announced. Defaults to None.
    :type telegraph: str, optional

    :param impacts_condition: Condition that has to be met, when the attack hits, for its ``impacts`` to happen (ex : the
        player isn't bracing). None if they always happen. It doesn't concern the damage : a rule common to every attack
        (ex : bracing halves the damage) belongs to the battle. Defaults to None.
    :type impacts_condition: :data:`environment.types.Condition`, optional

    :param weight: How likely the attack is to be chosen, compared to the others : an attack of weight 3 is chosen three
        times as often as one of weight 1. Defaults to 1.
    :type weight: float, optional

    :param condition: Condition that has to be met for the attack to be chosen. None if it always can be.
        Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    :raises TypeError: If ``target`` isn't a :class:`environment.types.DamageTarget`
    :raises ValueError: If ``damage`` is negative, or if ``weight`` isn't positive
    """
    name: str
    damage: int = 0
    target: DamageTarget = DamageTarget.STA
    impacts: tuple[Impact, ...] = ()
    telegraph: str|None = None
    impacts_condition: Condition|None = None
    weight: float = 1
    condition: Condition|None = None

    def __post_init__(self):
        if not isinstance(self.target, DamageTarget):
            raise TypeError(f"EnemyAttack error : target must be a DamageTarget, not {self.target!r}")
        if self.damage < 0:
            raise ValueError(f"EnemyAttack error : damage can't be negative, not {self.damage}")
        if self.weight <= 0:
            raise ValueError(f"EnemyAttack error : weight must be positive, not {self.weight}")
        # The list given is copied in a tuple, so that the attack really can't be modified (frozen forbids a simple =)
        object.__setattr__(self, "impacts", tuple(self.impacts))

    def condition_met(self, state) -> bool:
        """Checks if the attack can be chosen : its condition is met, or it has none.

        :param state: The current game state, given to :attr:`condition`
        :type state: :class:`environment.gamestate.GameState`

        :rtype: bool
        """
        return self.condition is None or bool(self.condition(state))

    def impacts_on_hit(self, state) -> tuple[Impact, ...]:
        """Returns the impacts that happen when the attack hits, according to ``impacts_condition``. It doesn't apply
        them.

        :param state: The game state when the attack hits
        :type state: :class:`environment.gamestate.GameState`

        :return: All the impacts of the attack, or none
        :rtype: tuple[:class:`environment.modifiers.Impact`, ...]
        """
        if self.impacts_condition is None or self.impacts_condition(state):
            return self.impacts
        return ()


class Enemy():
    """
    An enemy, with its stats and its attacks. See :meth:`spawn` to get the enemy of a fight.

    :param name: Name of the enemy.
    :type name: str

    :param health: Damage needed to defeat the enemy.
    :type health: int

    :param power: How hard the enemy is to hit, in percent : it is subtracted from the hit chance of the player.
    :type power: int

    :param attacks: Attacks of the enemy. Defaults to a new empty list (an enemy that can't attack).
    :type attacks: list[:class:`EnemyAttack`], optional

    :param types: Types of the enemy (ex : ``{EnemyType.GHOST}``). Defaults to a new empty set.
    :type types: set[:class:`environment.types.EnemyType`], optional

    :param weaknesses: Types of damage the enemy is weak to. Defaults to a new empty set.
    :type weaknesses: set[:class:`environment.types.DamageType`], optional

    :param xp: Experience given when the enemy is defeated. Defaults to 0.
    :type xp: int, optional

    :param rewards: Other rewards when the enemy is defeated (ex : an item). Defaults to a new empty list.
    :type rewards: list[:class:`environment.modifiers.Impact`], optional

    :raises TypeError: If ``types`` or ``weaknesses`` contains something else than members of their enumeration
    :raises ValueError: If ``health`` isn't positive
    """
    # TODO : Own rules of a fight : player actions added or disabled by the enemy. It needs the actions of the player.

    def __init__(self, name:str, health:int, power:int, attacks:list[EnemyAttack]|None = None,
                 types:set[EnemyType]|None = None, weaknesses:set[DamageType]|None = None, xp:int = 0,
                 rewards:list[Impact]|None = None):
        if health <= 0:
            raise ValueError(f"Enemy error : health must be positive, not {health}")
        for value, kind in ((types, EnemyType), (weaknesses, DamageType)):
            for member in value or ():
                if not isinstance(member, kind):
                    raise TypeError(f"Enemy error : {member!r} isn't a {kind.__name__}")
        self.name = name
        self.max_health = health
        self.health = health
        self.power = power
        self.attacks = list(attacks or [])
        self.types = set(types or ())
        self.weaknesses = set(weaknesses or ())
        self.xp = xp
        self.rewards = list(rewards or [])
        self.next_attack = None

    def spawn(self) -> "Enemy":
        """Creates the enemy of one fight from this model : same stats, full health, and no attack chosen yet. The model
        and the other enemies created from it are never changed by what happens to it.

        :rtype: :class:`Enemy`
        """
        # TODO : The health and damage increase with the number of cases completed and the difficulty.
        enemy = copy.copy(self)
        # copy.copy shares the containers with the model
        enemy.attacks = list(self.attacks)
        enemy.types = set(self.types)
        enemy.weaknesses = set(self.weaknesses)
        enemy.rewards = list(self.rewards)
        enemy.health = self.max_health
        enemy.next_attack = None
        return enemy

    @property
    def is_defeated(self) -> bool:
        """Checks if the enemy has no health left.

        :rtype: bool
        """
        return self.health <= 0

    def take_damage(self, amount:int) -> None:
        """Lowers the health of the enemy, down to 0.

        :param amount: Damage dealt to the enemy
        :type amount: int

        :raises ValueError: If ``amount`` is negative
        """
        # TODO : The effect of a weakness isn't documented : it has to be checked in the game.
        if amount < 0:
            raise ValueError(f"Enemy error : the damage can't be negative, not {amount}")
        self.health = max(0, self.health - amount)

    def choose_next_attack(self, state, rng:random.Random) -> EnemyAttack|None:
        """Chooses the next attack among those whose condition is met, according to their weights, and stores it in
        ``next_attack``. It is chosen a turn in advance, so that its telegraph can be shown before it hits.

        :param state: The current game state, given to the conditions of the attacks
        :type state: :class:`environment.gamestate.GameState`

        :param rng: Random generator used for the choice
        :type rng: random.Random

        :return: The attack chosen, None if the enemy can't attack
        :rtype: :class:`EnemyAttack` | None
        """
        possible = [attack for attack in self.attacks if attack.condition_met(state)]
        self.next_attack = rng.choices(possible, [attack.weight for attack in possible])[0] if possible else None
        return self.next_attack
