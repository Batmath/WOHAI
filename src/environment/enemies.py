"""
Enemies met by the player, and their attacks.

The enemies of a location are models : a fight never uses them directly, but a new enemy created from one of them with
:meth:`Enemy.spawn`. What happens to it during the fight (damage, power lowered...) therefore never changes the model,
nor the other fights.
"""
import copy
import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from environment.modifiers import Impact
from environment.status import Rule, Triggerable
from environment.types import Condition, DamageTarget, DamageType, EnemyType

if TYPE_CHECKING:
    # Only read by type checkers
    from environment.battle import CombatAction


@dataclass(frozen=True)
class EnemyAttack:
    """
    One attack of an enemy. It can't be modified once created, since every fight against this enemy shares it.

    An attack has two conditions, checked at two different moments : ``condition`` when the attack is chosen (a turn in
    advance), and ``impacts_condition`` when it hits.

    Ex : a special attack announced the turn before, chosen only from the second turn, and giving an injury unless the
    player braces : ::

        EnemyAttack("Slash", damage=4, target=DamageTarget.STA, weight=1,
                    telegraph="It raises its arm...", impacts=[object_change(Injury(1, "Cut"), 1)],
                    impacts_condition=lambda state: state.battle.damage_taken_percent == 100,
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
        player isn't bracing). None if they always happen. It doesn't concern the damage : what protects the
        character from it (ex : bracing halves the damage) is in the battle. Defaults to None.
    :type impacts_condition: :data:`environment.types.Condition`, optional

    :param weight: How likely the attack is to be chosen, compared to the others : an attack of weight 3 is chosen three
        times as often as one of weight 1. Defaults to 1.
    :type weight: float, optional

    :param condition: Condition that has to be met for the attack to be chosen. None if it always can be.
        Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    :param special: Indicates if it is the special attack of the enemy, and not its normal one (see
        :attr:`Enemy.normal_attack`). The player only knows it is coming if it has a ``telegraph``. Defaults to False.
    :type special: bool, optional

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
    special: bool = False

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


@dataclass(frozen=True)
class Drop:
    """
    Something an enemy can give when it is defeated. It can't be modified once created, since every fight against this
    enemy shares it.

    Ex : an item always dropped, and a better one dropped instead when the character has a perk : ::

        Drop([object_change(steak_knife, 1)], condition=lambda state: not has_pickpocket(state))
        Drop([object_change(army_knife, 1)], condition=has_pickpocket)

    :param impacts: Changes when the drop happens (ex : an item given).
    :type impacts: list[:class:`environment.modifiers.Impact`]

    :param chance: Probability of the drop, between 0 (never) and 1 (always). Defaults to 1.
    :type chance: float, optional

    :param condition: Condition that has to be met for the drop to be possible (ex : a perk owned). None if it always
        is. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    :raises ValueError: If ``chance`` isn't between 0 and 1
    """
    impacts: tuple[Impact, ...]
    chance: float = 1
    condition: Condition|None = None

    def __post_init__(self):
        if not 0 <= self.chance <= 1:
            raise ValueError(f"Drop error : chance must be between 0 and 1, not {self.chance}")
        # The list given is copied in a tuple, so that the drop really can't be modified (frozen forbids a simple =)
        object.__setattr__(self, "impacts", tuple(self.impacts))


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

    :param enemy_type: Primary type of the enemy (ex : ``EnemyType.HUMAN``) : every enemy has exactly one, and it is
        what the mechanics of the game use.
    :type enemy_type: :class:`environment.types.EnemyType`

    :param tags: Other labels shown when the enemy is assessed, in their order : none, one or several (ex : ``("MALE",)``,
        ``("??",)``, ``("FOUND YOU", "FOUND YOU")``). No mechanic is known to use them. Defaults to none.
    :type tags: tuple[str, ...], optional

    :param weakness: Type of damage the enemy is weak to : an enemy has one at most. None if it has none (shown as
        "Nothing"). Defaults to None.
    :type weakness: :class:`environment.types.DamageType`, optional

    :param skill: Name of the special skill of the enemy, shown when it is assessed (ex : ``"VAMPIRE"`` for life steal).
        None if it has no special skill (shown as ``[??]``). Defaults to None.
    :type skill: str, optional

    :param xp: Experience given when the enemy is defeated. Defaults to 0.
    :type xp: int, optional

    :param drops: What the enemy can give when it is defeated, each with its chance and its condition (see
        :meth:`roll_drops`). Defaults to a new empty list.
    :type drops: list[:class:`Drop`], optional

    :param rules: Rules of the enemy, which react to the moments of the game during its battle (ex : healing the other enemy
        at the end of each turn). Defaults to a new empty list.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param actions: Combat actions only available against this enemy (ex : opening the way out, examining its wounds). Each
        one can have a condition (ex : a side quest completed). Defaults to a new empty list.
    :type actions: list[:class:`environment.battle.CombatAction`], optional

    :param allows: Function receiving the game state and one of the other combat actions, and returning False if it is
        disabled against this enemy : ``lambda state, action: False`` for an enemy only fought with its own ``actions``. None if they are all enabled.
        Defaults to None.
    :type allows: Callable[[:class:`environment.battle.CombatAction`], bool], optional

    :param immune_to: Function receiving the game state and the attack (:class:`environment.battle.CombatAction`) or the item thrown
        (:class:`environment.items.Item`), and returning True if it deals no damage to this enemy. Ex : immune
        as long as the other enemy lives : ``lambda state, source: not state.battle.enemies[1].is_defeated``. None if it
        isn't immune to anything. Defaults to None.
    :type immune_to: Callable, optional

    :param banishable: Indicates if the ritual of the run defeats the enemy (see
        :meth:`environment.battle.BattleState.add_ritual_step`). Defaults to False.
    :type banishable: bool, optional

    :raises TypeError: If ``enemy_type`` or ``weakness`` isn't a member of its enumeration
    :raises ValueError: If ``health`` isn't positive
    """
    # TODO : Effects of the skills (ex : life steal, no escape, power and damage growing with Doom) : some can be rules.

    def __init__(self, name:str, health:int, power:int, enemy_type:EnemyType, attacks:list[EnemyAttack]|None = None,
                 tags:tuple[str, ...] = (), weakness:DamageType|None = None, skill:str|None = None, xp:int = 0,
                 drops:list[Drop]|None = None, rules:list[Rule]|None = None,
                 actions:list["CombatAction"]|None = None, allows:Callable[["CombatAction"], bool]|None = None,
                 immune_to:Callable|None = None, banishable:bool = False):
        if health <= 0:
            raise ValueError(f"Enemy error : health must be positive, not {health}")
        for value, kind in ((enemy_type, EnemyType), (weakness, DamageType)):
            if value is not None and not isinstance(value, kind):
                raise TypeError(f"Enemy error : {value!r} isn't a {kind.__name__}")
        self.name = name
        self.max_health = health
        self.health = health
        self.power = power
        self.attacks = list(attacks or [])
        self.enemy_type = enemy_type
        self.tags = tuple(tags)
        self.weakness = weakness
        self.skill = skill
        self.xp = xp
        self.drops = list(drops or [])
        self.reactions = Triggerable(rules)
        self.actions = list(actions or [])
        self.allows = allows
        self.immune_to = immune_to
        self.banishable = banishable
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
        enemy.drops = list(self.drops)
        enemy.actions = list(self.actions)
        enemy.health = self.max_health
        enemy.next_attack = None
        # The player can ask what it is during the fight
        enemy.assessed = False
        return enemy

    def __str__(self):
        """Returns a readable representation of the enemy : its name, its stats, then one line per attack. The attack chosen
        for the next turn is marked ``[NEXT]``. Ex : ::

            Tallow man (MONSTER)
              Health : 10/10   Power : 5   Weakness : fire   Skill : [??]   EXP : 6
              - dripping hands : 2 STA
              - smother : 3 REA [NEXT]

        :return: The representation of the enemy
        :rtype: str
        """
        weakness = self.weakness.value if self.weakness is not None else "Nothing"
        lines = [f"{self.name} ({', '.join((self.enemy_type.name, *self.tags))})",
                 f"  Health : {self.health}/{self.max_health}   Power : {self.power}   Weakness : {weakness}   "
                 f"Skill : {self.skill or '[??]'}   EXP : {self.xp}"]
        for attack in self.attacks:
            effects = [f"{attack.damage} {attack.target.name}"] if attack.damage else []
            effects += [impact.describe() for impact in attack.impacts if impact.describe()]
            lines.append(f"  - {attack.name} : {', '.join(effects) or 'nothing'}"
                         + (" [NEXT]" if attack is self.next_attack else ""))
        return "\n".join(lines)

    @property
    def normal_attack(self) -> EnemyAttack|None:
        """The normal attack of the enemy : its damage and what it lowers are shown to the player during the whole fight, unlike
        those of its special attack. The first one if there are several, None if it has none.

        :rtype: :class:`EnemyAttack` | None
        """
        return next((attack for attack in self.attacks if not attack.special), None)

    @property
    def is_defeated(self) -> bool:
        """Checks if the enemy has no health left.

        :rtype: bool
        """
        return self.health <= 0

    def is_immune_to(self, state, source) -> bool:
        """Checks if an attack or an item thrown deals no damage to the enemy.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param source: The attack or the item
        :type source: :class:`environment.battle.CombatAction` | :class:`environment.items.Item`

        :rtype: bool
        """
        return self.immune_to is not None and bool(self.immune_to(state, source))

    def take_damage(self, amount:int) -> None:
        """Lowers the health of the enemy, down to 0. During a battle, use
        :meth:`environment.battle.BattleState.damage`, which also handles its defeat.

        :param amount: Damage dealt to the enemy
        :type amount: int

        :raises ValueError: If ``amount`` is negative
        """
        # TODO : The effect of a weakness isn't documented : it has to be checked in the game.
        if amount < 0:
            raise ValueError(f"Enemy error : the damage can't be negative, not {amount}")
        self.health = max(0, self.health - amount)

    def heal(self, amount:int) -> None:
        """Raises the health of the enemy, up to its maximum.

        :param amount: Health recovered
        :type amount: int

        :raises ValueError: If ``amount`` is negative
        """
        if amount < 0:
            raise ValueError(f"Enemy error : the health recovered can't be negative, not {amount}")
        self.health = min(self.max_health, self.health + amount)

    def roll_drops(self, state, rng:random.Random) -> list[Impact]:
        """Draws what the enemy gives when it is defeated : each drop whose condition is met happens with its chance.
        It doesn't apply the impacts.

        :param state: The current game state, given to the conditions of the drops
        :type state: :class:`environment.gamestate.GameState`

        :param rng: Random generator used for the chances
        :type rng: random.Random

        :return: The impacts of the drops that happen, in the order of the drops
        :rtype: list[:class:`environment.modifiers.Impact`]
        """
        # TODO : The chances of the drops aren't documented : they have to be checked in the game.
        return [impact for drop in self.drops
                if (drop.condition is None or drop.condition(state)) and rng.random() < drop.chance
                for impact in drop.impacts]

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
