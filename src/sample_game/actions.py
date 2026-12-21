"""Combat actions everybody has in Hollowmere."""
from environment.battle import CombatAction
from environment.items import Weapon
from environment.types import ActionCategory, EnemyType, StatName

NO_FLEEING = "NO FLEEING"
"""Tag preventing the character from fleeing a fight (ex : a god)."""

OFFENSIVE, DEFENSIVE, SUPPORT, SPIRITUAL = ActionCategory

RITE = ("Kneel", "Chant")
"""Steps of the rite that sends the restless dead back : the right sequence of five is drawn for each run."""


def _weapon(state):
    held = state.character.slots["A"]
    return held if isinstance(held, Weapon) else None

def _hit_chance(state) -> int:
    return _weapon(state).hit_chance + 10 * state.character.level - state.battle.target.power

def _guard(state):
    state.battle.damage_taken_percent = 50

def _sidestep(state):
    state.battle.enemy_miss_chance = 40

def _flee(state):
    state.change_stat(StatName.DOOM, 4, "escape")
    state.escape_battle()

def _rite_step(step:str):
    return lambda state: state.battle.add_ritual_step(state, step)

def _restless_dead(state) -> bool:
    return any(enemy.enemy_type is EnemyType.GHOST for enemy in state.battle.living_enemies)


SHOVE = CombatAction("Shove", OFFENSIVE, 50, damage=2, hit_chance=75)
STRIKE = CombatAction("Strike", OFFENSIVE, lambda state: _weapon(state).speed, damage=lambda state: _weapon(state).melee_damage,
                      hit_chance=_hit_chance, condition=lambda state: _weapon(state) is not None,
                      time_saved=lambda state: 3 * state.character.stat(_weapon(state).melee_damage_stat))
GUARD = CombatAction("Guard", DEFENSIVE, 140, _guard, time_saved=lambda state: 5 * state.character.stat(StatName.STR))
SIDESTEP = CombatAction("Sidestep", DEFENSIVE, 120, _sidestep, time_saved=lambda state: 6 * state.character.stat(StatName.DEX))
FLEE = CombatAction("Flee", DEFENSIVE, 90, _flee, condition=lambda state: not state.has_tag(NO_FLEEING))
FOCUS = CombatAction("Focus", SUPPORT, 40, lambda state: setattr(state.battle, "hit_bonus", state.battle.hit_bonus + 15))
KNEEL, CHANT = (CombatAction(step, SPIRITUAL, 35, _rite_step(step), condition=_restless_dead) for step in RITE)

GENERAL_ACTIONS = [SHOVE, STRIKE, GUARD, SIDESTEP, FLEE, FOCUS, KNEEL, CHANT]
