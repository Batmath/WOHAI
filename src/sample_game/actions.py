"""
Combat actions everybody has in Hollowmere.

A turn lasts 200. ``time_saved`` makes an action faster with a stat, and the names of the impacts ("hit bonus", "enemy miss chance",
"damage taken", "enemy power") are what an AI reads to know what an action does.
"""
from environment.battle import CombatAction
from environment.items import Weapon
from environment.modifiers import Changes, Impact, deal_damage, funds_change, object_change, stat_change
from environment.passives import ActionTimeBonus
from environment.types import ActionCategory, EnemyType, StatName
from sample_game.statuses import NO_FLEEING
from sample_game.tools import special

OFFENSIVE, DEFENSIVE, SUPPORT, SPIRITUAL = ActionCategory

RITE = ("Clap", "Bow")
"""Steps of the rite that sends the restless dead back : the right sequence of five is drawn for each run."""


def _weapon(state):
    held = state.character.slots["A"]
    return held if isinstance(held, Weapon) else None

def _armed(state) -> bool:
    return _weapon(state) is not None

def _hit_chance(state) -> int:
    return _weapon(state).hit_chance + 10 * state.character.level - state.battle.target.power

def _saved_by(stat:StatName, amount:int):
    return lambda state: amount * state.character.stat(stat)

def _saved_by_weapon(state) -> int:
    return 3 * state.character.stat(_weapon(state).melee_damage_stat)

def _can_fire(state) -> bool:
    return _armed(state) and _weapon(state).is_firearm and state.character.bullets >= 1

def _bullets(state, amount):
    state.character.bullets += amount

def _damage_taken(state, amount):
    state.battle.damage_taken_percent = 100 + amount

def _enemy_miss_chance(state, amount):
    state.battle.enemy_miss_chance = amount

def _hit_bonus(state, amount):
    state.battle.hit_bonus += amount

def _enemy_power(state, amount):
    state.battle.target.power += amount

def _rite_step(step:str):
    return special(lambda state: state.battle.add_ritual_step(state, step))

def _restless_dead(state) -> bool:
    return any(enemy.enemy_type is EnemyType.GHOST for enemy in state.battle.living_enemies)

def _the_dead(state):
    """The ghost reached by a spiritual action : the target, or the first one."""
    ghosts = [enemy for enemy in state.battle.living_enemies if enemy.enemy_type is EnemyType.GHOST]
    return state.battle.target if state.battle.target in ghosts else ghosts[0]

def _call_out(state):
    """An ally draws the attention of the enemy, and doesn't always come back."""
    if state.combat_rng.random() < 0.75:
        state.battle.passives.append(ActionTimeBonus(-10))
        state.log.append("The enemy turns its head : your actions are faster")
    else:
        state.kill_ally(state.combat_rng.choice(state.character.allies))

def _scrounge(state, amount):
    # items.py needs the statuses, and the statuses don't need the actions : it is only read when the action is played
    from sample_game.items import BROKEN_LANTERN, CHAIR_LEG
    object_change([CHAIR_LEG, BROKEN_LANTERN], amount).apply(state)

def _watch_closely(state):
    state.battle.target.assessed = True


SHOVE = CombatAction("Shove", OFFENSIVE, 50, damage=2, hit_chance=75)
STRIKE = CombatAction("Strike", OFFENSIVE, lambda state: _weapon(state).speed, damage=lambda state: _weapon(state).melee_damage,
                      hit_chance=_hit_chance, condition=_armed, time_saved=_saved_by_weapon)
HEAVY_STRIKE = CombatAction("Swing with all your weight", OFFENSIVE, lambda state: _weapon(state).speed * 8 // 5, hit_chance=_hit_chance,
                            damage=lambda state: _weapon(state).melee_damage * 8 // 5, condition=_armed, time_saved=_saved_by_weapon)
FIRE = CombatAction("Pull the trigger", OFFENSIVE, 110, Changes(Impact(_bullets, -1, "bullets")), condition=_can_fire, hit_chance=_hit_chance,
                    damage=lambda state: _weapon(state).firing_damage, time_saved=_saved_by(StatName.PER, 4), can_be_boosted=False)
SET_THEM_LOOSE = CombatAction("Send your allies forward", OFFENSIVE, 130, damage=lambda state: 2 * len(state.character.allies),
                              hit_chance=lambda state: 65 + 10 * state.character.level - state.battle.target.power,
                              condition=lambda state: bool(state.character.allies), time_saved=_saved_by(StatName.CHA, 4))

GUARD = CombatAction("Guard", DEFENSIVE, 150, Changes(Impact(_damage_taken, -50, "damage taken")), time_saved=_saved_by(StatName.STR, 5))
SIDESTEP = CombatAction("Sidestep", DEFENSIVE, 150, Changes(Impact(_enemy_miss_chance, 45, "enemy miss chance")),
                        time_saved=_saved_by(StatName.DEX, 8))
FLEE = CombatAction("Flee", DEFENSIVE, 150, Changes(stat_change(4, StatName.DOOM, "escape"), special(lambda state: state.escape_battle())),
                    condition=lambda state: not state.has_tag(NO_FLEEING))
CATCH_BREATH = CombatAction("Catch your breath", DEFENSIVE, 30, Changes(stat_change(-2, StatName.STA), stat_change(1, StatName.REA)))

FOCUS = CombatAction("Focus", SUPPORT, 15, Changes(Impact(_hit_bonus, 10, "hit bonus")))
WATCH_CLOSELY = CombatAction("Watch it closely", SUPPORT, 30, Changes(special(_watch_closely)), condition=lambda state: not state.battle.target.assessed)
SCROUNGE = CombatAction("Grab whatever is around", SUPPORT, 120, Changes(Impact(_scrounge, 1, "improvised weapon")))
CALL_OUT = CombatAction("Let an ally draw its attention", SUPPORT, 80, Changes(special(_call_out)), condition=lambda state: bool(state.character.allies))

CLAP, BOW = (CombatAction(step, SPIRITUAL, 35, Changes(_rite_step(step)), condition=_restless_dead) for step in RITE)
SPEAK_ITS_NAME = CombatAction("Speak its name", SPIRITUAL, 100, Changes(deal_damage(lambda state: 1 + state.character.stat(StatName.KNW) // 3, _the_dead)),
                              condition=_restless_dead)
COIN_FOR_THE_DEAD = CombatAction("Leave a coin", SPIRITUAL, 100, Changes(funds_change(-1), deal_damage(
    lambda state: max(1, state.character.stat(StatName.KNW)), _the_dead)), condition=lambda state: _restless_dead(state) and state.character.funds >= 1)
HUM = CombatAction("Hum a lullaby", SPIRITUAL, 25, Changes(stat_change(-2, StatName.REA), stat_change(1, StatName.STA)))

GENERAL_ACTIONS = [SHOVE, STRIKE, HEAVY_STRIKE, FIRE, SET_THEM_LOOSE, GUARD, SIDESTEP, FLEE, CATCH_BREATH, FOCUS, WATCH_CLOSELY, SCROUNGE,
                   CALL_OUT, CLAP, BOW, SPEAK_ITS_NAME, COIN_FOR_THE_DEAD, HUM]

# --- Given by an item ---

RING_HAND_BELL = CombatAction("Ring the hand bell", SUPPORT, 60, Changes(
    Impact(_enemy_power, -10, "enemy power"), Impact(_enemy_miss_chance, 40, "enemy miss chance")))
