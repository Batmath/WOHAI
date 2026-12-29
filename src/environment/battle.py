"""
Battles : what happens between the moment enemies are met and the moment the fight ends.

A battle is started by the game state (see :meth:`environment.gamestate.GameState.start_battle`), usually from an event with
:func:`environment.modifiers.start_battle`, and is stored in its ``battle`` until it ends.

When there are several enemies, only one of them attacks each turn :

- they attack one after the other, in the order they are given, and start again from the first one ;
- if the one that was about to attack is defeated, the next one attacks instead ;
- once a single one is left, it attacks every turn ;
- an enemy without any attack is skipped. It can still act with its rules (ex : healing the other one each turn).

Each turn, the player fills a queue with combat actions (see :class:`CombatAction`), then plays it : the actions happen in
order, then the turn ends. The queue is limited by the number of actions (:data:`MAX_QUEUED_ACTIONS`) and by the time they
take (:data:`TURN_TIME`). Casting a spell, using an item or throwing it isn't an action : it happens immediately and takes no
time (see :meth:`environment.gamestate.GameState.use` and :meth:`environment.gamestate.GameState.throw`).
"""
from collections.abc import Callable
from dataclasses import dataclass

from environment.modifiers import DAMAGE, Changes
from environment.passives import ActionTimeBonus, AttackDamageBonus, GrantedAction, HitChanceBonus, Passive
from environment.status import ConditionsUnmet
from environment.types import ActionCategory, Condition, DamageTarget, Effect, StatName, Trigger

# TODO : The effect of the weakness of an enemy isn't documented : it has to be checked in the game.

TURN_TIME = 200
"""Time the player can use in one turn."""

MAX_QUEUED_ACTIONS = 8
"""Number of actions the player can queue in one turn, whatever the time they take."""


RITUAL_EXP = 15
"""Experience given by a ritual that succeeds, in addition to the one of the enemies."""

DAMAGED_STATS = {DamageTarget.STA: (StatName.STA,), DamageTarget.REA: (StatName.REA,),
                 DamageTarget.ALL: (StatName.STA, StatName.REA), DamageTarget.DOOM: (StatName.DOOM,)}
"""Stats changed by an attack of an enemy, according to its target."""


def fight_passives(state, kind:type) -> list[Passive]:
    """Returns the passive effects of a kind that count now : those of the character, and those of the battle in progress.

    :param state: The current game state
    :type state: :class:`environment.gamestate.GameState`

    :param kind: Kind of passive effect (ex : :class:`environment.passives.HitChanceBonus`)
    :type kind: type

    :rtype: list[:class:`environment.passives.Passive`]
    """
    fight = [passive for passive in state.battle.passives if isinstance(passive, kind)] if state.battle is not None else []
    return list(state.character.active_passives(kind)) + fight


@dataclass(frozen=True)
class CombatAction:
    """
    An action the player can queue during a battle. It can't be modified once created, since every battle shares it.

    An action can come from three places (see :meth:`BattleState.available_actions`) :

    - the general ones, available in every battle (``combat_actions`` of the game state) ;
    - those given by what the character has, with the passive effect :class:`environment.passives.GrantedAction` : an item, a
      perk, an effect left by a spell... ;
    - those of the enemy (``actions`` in :class:`environment.enemies.Enemy`).

    Ex : an action costing 2 Reason to recover 1 Stamina, and one only available once a side quest is completed : ::

        CombatAction("Breathe", ActionCategory.SPIRITUAL, 60, recover)
        CombatAction("Examine", ActionCategory.SUPPORT, 50, reveal,
                     condition=lambda state: state.mystery.side_quest_done("Old photo", state))

    :param name: Name of the action.
    :type name: str

    :param category: Category of the action.
    :type category: :class:`environment.types.ActionCategory`

    :param time: Time the action takes, before any change (see :meth:`time_needed`). A function receiving the game
        state if it depends on it (ex : the speed of the weapon equipped).
    :type time: int | Callable[[:class:`environment.gamestate.GameState`], int]

    :param effect: What the action does when it is played. It receives the game state, so it can change the character as well
        as the battle (``state.battle``). For an attack, it happens before the roll, whether it hits or not (ex : using a
        bullet). None if the action is only an attack. Defaults to None.
    :type effect: :data:`environment.types.Effect`, optional

    :param condition: Condition that has to be met for the action to be available. It is checked again when the action is
        played (ex : an action costing 1 fund, queued twice with a single fund). None if there is none. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional

    :param damage: Damage dealt to the target if the action hits, or a function receiving the game state (ex : the damage
        of the weapon equipped). None if the action isn't an attack. Defaults to None.
    :type damage: int | Callable[[:class:`environment.gamestate.GameState`], int], optional

    :param hit_chance: Chance to hit, in percent, or a function receiving the game state (ex : depending on the weapon, the
        level and the power of the target). Only used by an attack. Defaults to 100.
    :type hit_chance: int | Callable[[:class:`environment.gamestate.GameState`], int], optional

    :param time_saved: Time saved thanks to a stat, or a function receiving the game state : ``lambda state: 5 *
        state.character.stat(StatName.STR)``. The percentages don't change it. Defaults to 0.
    :type time_saved: int | Callable[[:class:`environment.gamestate.GameState`], int], optional

    :param can_be_boosted: False for an attack whose damage isn't changed by ``damage_dealt_percent`` (ex : a shot, see
        :class:`BattleState`). Defaults to True.
    :type can_be_boosted: bool, optional

    :raises TypeError: If ``category`` isn't an :class:`environment.types.ActionCategory`
    """
    name: str
    category: ActionCategory
    time: int|Callable
    effect: Effect|None = None
    condition: Condition|None = None
    damage: int|Callable|None = None
    hit_chance: int|Callable = 100
    time_saved: int|Callable = 0
    can_be_boosted: bool = True

    def __post_init__(self):
        if not isinstance(self.category, ActionCategory):
            raise TypeError(f"CombatAction error : {self.category!r} isn't an ActionCategory")

    def condition_met(self, state) -> bool:
        """Checks if the condition of the action is met, or if it has none.

        :rtype: bool
        """
        return self.condition is None or bool(self.condition(state))

    @property
    def is_attack(self) -> bool:
        """Checks if the action deals damage to an enemy.

        :rtype: bool
        """
        return self.damage is not None

    def attack_damage(self, state) -> int:
        """Returns the damage of the attack now, if it hits : its ``damage``, multiplied by the ``damage_dealt_percent`` of the
        battle, plus the bonuses (see :class:`environment.passives.AttackDamageBonus`).

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: int
        """
        damage = self.damage(state) if callable(self.damage) else self.damage
        if state.battle is not None and self.can_be_boosted:
            damage = damage * state.battle.damage_dealt_percent // 100
        # Never below 0 : an attack doesn't heal
        return max(0, damage + sum(bonus.amount for bonus in fight_passives(state, AttackDamageBonus)
                                   if bonus.counts(state, self)))

    def expected_changes(self, state) -> dict[str, float]:
        """Returns what the action is expected to change, without playing it : its effect, if it is made of impacts (see
        :class:`environment.modifiers.Changes`), and the damage of the attack if it hits. Ex : ``{"damage": 2}``.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: dict[str, float]
        """
        changes = self.effect.expected(state) if isinstance(self.effect, Changes) else {}
        if self.is_attack:
            changes[DAMAGE] = changes.get(DAMAGE, 0) + self.attack_damage(state)
        return changes

    def time_needed(self, state) -> int:
        """Returns the time the action takes now : its ``time``, changed by what the character has (see
        :class:`environment.passives.ActionTimeBonus`).

        The rule of the game is : ``time`` x each percentage (multiplied together) - ``time_saved``. Ex : an action of 160 that
        saves 5 per point of Strength takes 160 x 0.9 - 40 = 104 with a status making it 10% faster and 8 STR.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: int
        """
        time = self.time(state) if callable(self.time) else self.time
        for bonus in fight_passives(state, ActionTimeBonus):
            time = time * (100 + bonus.percent_for(state, self)) / 100
        saved = self.time_saved(state) if callable(self.time_saved) else self.time_saved
        # Rounded first : 0.1 + 0.2 isn't exactly 0.3 for a computer
        return max(0, int(round(time - saved, 6)))


class BattleState:
    """
    State of one battle : the enemies, the turn, and the attack being prepared.

    :param enemies: Enemies met. They are models : the battle uses a new enemy created from each of them (see
        :meth:`environment.enemies.Enemy.spawn`).
    :type enemies: list[:class:`environment.enemies.Enemy`]

    :param victory: Scene that follows the battle in the event, once every enemy is defeated (ex : the choice between two
        endings after the last fight of a mystery). None if the event ends with the battle. Defaults to None.
    :type victory: :class:`environment.event.Scene`, optional

    :param escape: Scene that follows if the character runs away (ex : another ending). It is needed for the last fight of a
        mystery, unless the enemies prevent the escape. None if the event then ends. Defaults to None.
    :type escape: :class:`environment.event.Scene`, optional

    :param instant_death: True for the rare battles where reaching 0 Stamina or Reason always kills, even with the option
        Last Stand of the game state (see :meth:`environment.gamestate.GameState.is_lethal`). Defaults to False.
    :type instant_death: bool, optional

    :raises ValueError: If there is no enemy
    """

    def __init__(self, enemies:list, victory = None, instant_death:bool = False, escape = None):
        if not enemies:
            raise ValueError("BattleState error : a battle needs at least one enemy")
        self.enemies = [enemy.spawn() for enemy in enemies]
        self.victory = victory
        self.instant_death = instant_death
        self.escape = escape
        self.turn = 1
        # The actions the player has queued for this turn, in order
        self.queue:list[CombatAction] = []
        # The enemy the player attacks (see target)
        self._target = None
        # What the actions of the player can change :
        # - added to the hit chance of the next attack, then back to 0
        self.hit_bonus = 0
        # - True if the next attack was prepared
        self.attack_prepared = False
        # - damage of the attacks of this turn (see can_be_boosted in CombatAction)
        self.damage_dealt_percent = 100
        # - passive effects that count until the end of the battle (see environment.passives)
        self.passives:list[Passive] = []
        # - what has to be remembered until the end of the battle
        self.flags:set[str] = set()
        # - the attack of the enemy at the end of this turn : part of its damage received, and its chance to miss
        self.damage_taken_percent = 100
        self.enemy_miss_chance = 0
        # The steps of the ritual being tried, and the number of right ones in the last try
        self.ritual_steps:list[str] = []
        self.last_ritual_score:int|None = None
        # The items thrown by the character, which it gets back if it wins
        self.thrown_items:list = []
        # The enemy that attacks at the end of this turn. Its attack is in its next_attack
        self.attacker = None

    def __str__(self):
        """Returns a readable representation of the battle : the turn, the queue, what changes the next attacks, the ritual if
        one was tried, then every enemy (see :meth:`environment.enemies.Enemy.__str__`) with its place in the battle. Ex : ::

            FIGHT, turn 2
              Queue : Attack, Brace
              Hit bonus : +0%   Damage received : 100%   Enemy miss chance : 0%

            1. Pit hound (MONSTER) [target, attacks this turn]
              Health : 3/7   Power : 10   Weakness : Nothing   Skill : [??]   EXP : 4
              - bite : 2 STA [NEXT]

        :return: The representation of the battle
        :rtype: str
        """
        lines = [f"FIGHT, turn {self.turn}",
                 f"  Queue : {', '.join(action.name for action in self.queue) or 'empty'}",
                 f"  Hit bonus : {self.hit_bonus:+}%   Damage received : {self.damage_taken_percent}%   "
                 f"Enemy miss chance : {self.enemy_miss_chance}%"]
        if self.ritual_steps:
            lines.append(f"  Ritual steps : {', '.join(self.ritual_steps)}")
        if self.last_ritual_score is not None:
            lines.append(f"  Last ritual : {self.last_ritual_score} right")
        if self.thrown_items:
            lines.append(f"  Thrown : {', '.join(item.name for item in self.thrown_items)}")
        # There is no target anymore once the battle is won
        target = self.target if not self.is_won else None
        for number, enemy in enumerate(self.enemies, start=1):
            marks = [mark for mark, shown in (("defeated", enemy.is_defeated), ("target", enemy is target),
                                              ("attacks this turn", enemy is self.attacker and not enemy.is_defeated)) if shown]
            name, *details = str(enemy).split("\n")
            lines += ["", f"{number}. {name}" + (f" [{', '.join(marks)}]" if marks else ""), *details]
        return "\n".join(lines)

    @property
    def living_enemies(self) -> list:
        """The enemies that aren't defeated, in their order.

        :rtype: list[:class:`environment.enemies.Enemy`]
        """
        return [enemy for enemy in self.enemies if not enemy.is_defeated]

    @property
    def is_won(self) -> bool:
        """Checks if every enemy is defeated.

        :rtype: bool
        """
        return not self.living_enemies

    @property
    def target(self):
        """The enemy attacked by the player : the one chosen (see :meth:`choose_target`), or the first living one if none was
        chosen or if it is defeated. The attacks left in the queue are therefore dealt to the next enemy.

        :rtype: :class:`environment.enemies.Enemy`
        """
        if self._target is not None and not self._target.is_defeated:
            return self._target
        return self.living_enemies[0]

    def choose_target(self, enemy) -> None:
        """Chooses the enemy the player attacks.

        :param enemy: One of the living enemies
        :type enemy: :class:`environment.enemies.Enemy`

        :raises ValueError: If it isn't one of them
        """
        if not any(enemy is living for living in self.living_enemies):
            raise ValueError(f"\"{enemy.name}\" can't be attacked")
        self._target = enemy

    def hit_chance(self, state, action:CombatAction, with_bonus:bool = True) -> int:
        """Returns the chance of an attack to hit now, between 0 and 100, with the bonus for the next attack (``hit_bonus``)
        and those of the character (see :class:`environment.passives.HitChanceBonus`).

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param action: The attack
        :type action: :class:`CombatAction`

        :param with_bonus: False to leave out ``hit_bonus``. Defaults to True.
        :type with_bonus: bool, optional

        :rtype: int
        """
        chance = action.hit_chance(state) if callable(action.hit_chance) else action.hit_chance
        chance += sum(bonus.percent for bonus in fight_passives(state, HitChanceBonus))
        return min(100, max(0, chance + (self.hit_bonus if with_bonus else 0)))

    def attack(self, state, action:CombatAction) -> bool:
        """Rolls an attack of the player against the target, and deals its damage if it hits and if the target isn't immune to
        it.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param action: The attack
        :type action: :class:`CombatAction`

        :return: True if it hits and has an effect
        :rtype: bool
        """
        target, chance, damage = self.target, self.hit_chance(state, action), action.attack_damage(state)
        self.hit_bonus, self.attack_prepared = 0, False
        state.emit(Trigger.ON_ATTACK)
        if state.combat_rng.random() * 100 >= chance:
            state.log.append(f"{action.name} misses {target.name}")
            return False
        if target.is_immune_to(state, action):
            state.log.append(f"{action.name} has no effect on {target.name}")
            return False
        state.log.append(f"{action.name} hits {target.name} (-{damage})")
        state.emit(Trigger.ON_HIT)
        self.damage(state, target, damage)
        return True

    def enemy_attack(self, state) -> bool:
        """The enemy that prepared an attack hits the character : Stamina, Reason, both, or Doom (which goes up). The damage
        is changed by ``damage_taken_percent``, rounded down, and the attack can miss (``enemy_miss_chance``). If it hits,
        what it also does is applied (ex : an injury, see :meth:`environment.enemies.EnemyAttack.impacts_on_hit`).

        The changes of stats have the source ``"combat"`` : the statuses can modify them (ex : 1 less damage in combat).

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :return: True if it hits
        :rtype: bool
        """
        attack = self.attacker.next_attack if self.attacker is not None else None
        if attack is None:
            return False
        if state.combat_rng.random() * 100 < self.enemy_miss_chance:
            state.log.append(f"{self.attacker.name} misses")
            return False
        damage = attack.damage * self.damage_taken_percent // 100
        sign = "+" if attack.target is DamageTarget.DOOM else "-"
        state.log.append(f"{self.attacker.name} : {attack.name} ({sign}{damage} {attack.target.value.upper()})")
        for stat in DAMAGED_STATS[attack.target]:
            state.change_stat(stat, damage if stat is StatName.DOOM else -damage, "combat")
        for impact in attack.impacts_on_hit(state):
            impact.apply(state)
        state.emit(Trigger.ON_DAMAGE)
        return True

    def add_ritual_step(self, state, step:str) -> None:
        """Adds a step to the ritual of this turn. Once there are as many steps as in the secret ritual of the run (``ritual`` in
        the game state), or at the end of the turn if there are fewer, the player learns how many are the right ones at the
        right place (``last_ritual_score``), but not which ones. The next step starts a new try : the steps aren't kept from
        one turn to the next.

        If they are all right, the enemies that are ``banishable`` are defeated immediately : like an enemy killed, they don't
        attack.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param step: The step done, one of the ``ritual_choices`` of the game state
        :type step: str

        :raises ValueError: If it isn't one of them
        """
        if step not in state.ritual_choices:
            raise ValueError(f"\"{step}\" isn't a step of the ritual")
        self.ritual_steps.append(step)
        if len(self.ritual_steps) == len(state.ritual):
            self._check_ritual(state)

    def _check_ritual(self, state) -> None:
        """Compares the steps done with the secret ritual, and starts a new try. If it fails, the next step can be revealed
        (see :meth:`environment.gamestate.GameState.reveal_ritual`).
        """
        self.last_ritual_score = sum(done == right for done, right in zip(self.ritual_steps, state.ritual))
        self.ritual_steps = []
        state.log.append(f"Ritual : {self.last_ritual_score}/{len(state.ritual)}")
        if self.last_ritual_score == len(state.ritual):
            self._banish(state)
        elif state.combat_rng.random() < state.ritual_hint_chance:
            state.reveal_ritual(len(state.known_ritual) + 1)

    def _banish(self, state) -> None:
        """Ends a ritual that succeeded : defeats the enemies that are ``banishable``, and ends the battle if none is left."""
        banished = [enemy for enemy in self.living_enemies if enemy.banishable]
        if not banished:
            return
        for enemy in banished:
            state.log.append(f"{enemy.name} is banished")
            enemy.take_damage(enemy.health)
            state.enemies_slain += 1
        state.change_exp(RITUAL_EXP)
        if self.is_won:
            state.end_battle()
        elif any(self.attacker is enemy for enemy in banished):
            self.prepare_attack(state)

    def prepare_attack(self, state) -> None:
        """Chooses the enemy that attacks at the end of this turn (the one after the last attacker), and its attack. The
        attack can then be announced to the player.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`
        """
        start = self.enemies.index(self.attacker) + 1 if self.attacker is not None else 0
        in_order = self.enemies[start:] + self.enemies[:start]
        if self.attacker is not None:
            # Its attack is done : only the new attacker has one prepared
            self.attacker.next_attack = None
        self.attacker = next((enemy for enemy in in_order if not enemy.is_defeated and enemy.attacks), None)
        if self.attacker is not None:
            self.attacker.choose_next_attack(state, state.combat_rng)

    def available_actions(self, state) -> list[CombatAction]:
        """Returns the actions the player can queue now, wherever they come from : their condition is met, and no living enemy
        disables them. It doesn't look at the time left.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: list[:class:`CombatAction`]
        """
        enemies = self.living_enemies
        granted = [passive.action for passive in state.character.active_passives(GrantedAction)]
        actions = [action for action in state.combat_actions + granted
                   if all(enemy.allows is None or enemy.allows(state, action) for enemy in enemies)]
        actions += [action for enemy in enemies for action in enemy.actions]
        available = []
        for action in actions:
            # The same action can be given several times (ex : two identical items)
            if action not in available and action.condition_met(state):
                available.append(action)
        return available

    def time_left(self, state) -> int:
        """Returns the time the player can still use this turn : :data:`TURN_TIME`, minus the time of each queued action.
        An action that has become impossible doesn't count (ex : an attack queued, then the weapon is thrown) : it will be
        skipped.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: int
        """
        return TURN_TIME - sum(action.time_needed(state) for action in self.queue if action.condition_met(state))

    def can_queue(self, state, action:CombatAction) -> bool:
        """Checks if an action can be queued : it is available, there is a place left in the queue, and enough time.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param action: The action
        :type action: :class:`CombatAction`

        :rtype: bool
        """
        return (len(self.queue) < MAX_QUEUED_ACTIONS and action in self.available_actions(state)
                and action.time_needed(state) <= self.time_left(state))

    def queue_action(self, state, action:CombatAction) -> None:
        """Adds an action at the end of the queue. Nothing happens before the queue is played.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param action: The action
        :type action: :class:`CombatAction`

        :raises ConditionsUnmet: If it can't be queued (see :meth:`can_queue`)
        """
        if not self.can_queue(state, action):
            raise ConditionsUnmet(f"\"{action.name}\" can't be queued now")
        self.queue.append(action)

    def unqueue_action(self, index:int) -> None:
        """Takes an action out of the queue, before it is played.

        :param index: Place of the action in the queue, from 0
        :type index: int

        :raises IndexError: If there is no action at this place
        """
        if not 0 <= index < len(self.queue):
            raise IndexError(f"No action at the place {index} of the queue")
        del self.queue[index]

    def play_turn(self, state) -> None:
        """Plays the actions of the queue in order, then ends the turn (see :meth:`end_turn`). An action that isn't available
        anymore when its turn comes is skipped. The actions left are lost if the battle or the run ends.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`
        """
        actions, self.queue = self.queue, []
        for action in actions:
            if action not in self.available_actions(state):
                state.log.append(f"{action.name} : impossible")
                continue
            state.log.append(f"> {action.name}")
            if action.effect is not None:
                action.effect(state)
            if action.is_attack and state.battle is self:
                self.attack(state, action)
            if state.is_over or state.battle is not self:
                return
        self.end_turn(state)

    def damage(self, state, enemy, amount:int) -> None:
        """Deals damage to an enemy. If it is defeated, the battle ends if it was the last one ; otherwise, if it was about to
        attack, the next enemy attacks instead.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param enemy: The enemy hit, one of ``enemies``
        :type enemy: :class:`environment.enemies.Enemy`

        :param amount: Damage dealt
        :type amount: int
        """
        was_defeated = enemy.is_defeated
        enemy.take_damage(amount)
        if enemy.is_defeated and not was_defeated:
            state.log.append(f"{enemy.name} is defeated")
            state.enemies_slain += 1
        if self.is_won:
            state.end_battle()
        elif self.attacker is enemy and enemy.is_defeated:
            self.prepare_attack(state)

    def end_turn(self, state) -> None:
        """Ends the turn : the enemy attacks (see :meth:`enemy_attack`), the statuses and the enemies react (``END_TURN``), the
        end of the run is checked, then the next turn starts and its attack is prepared. What protected the character only
        lasts for this turn.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`
        """
        if self.ritual_steps:
            self._check_ritual(state)
        self.enemy_attack(state)
        state.emit(Trigger.END_TURN)
        state.check_stats()
        # A reaction can have ended the battle
        if state.is_over or state.battle is not self:
            return
        self.turn += 1
        state.log.append(f"Turn {self.turn}")
        self.damage_taken_percent = self.damage_dealt_percent = 100
        self.enemy_miss_chance = 0
        self.prepare_attack(state)
