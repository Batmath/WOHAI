"""The 10 enemies of Hollowmere."""
from environment.battle import CombatAction
from environment.enemies import Drop, Enemy, EnemyAttack
from environment.modifiers import funds_change, object_change
from environment.status import Rule
from environment.types import ActionCategory, DamageTarget, DamageType, EnemyType, StatName, Trigger
from sample_game.things import BELL_CLAPPER, BELL_IN_THE_HEAD, BRUISED_RIBS, COAL_LUNG, SMELLING_HERBS, VIGIL_CANDLE
from sample_game.tools import collect, has

STA, REA, DOOM, ALL = DamageTarget.STA, DamageTarget.REA, DamageTarget.DOOM, DamageTarget.ALL


def _me(state, name:str):
    return next(enemy for enemy in state.battle.enemies if enemy.name == name)

def _unguarded(state) -> bool:
    return state.battle.damage_taken_percent == 100

def _incorporeal(state, source) -> bool:
    return isinstance(source, CombatAction) and source.category is ActionCategory.OFFENSIVE


PIT_HOUND = Enemy("Pit hound", 7, 10, EnemyType.MONSTER, [EnemyAttack("bite", 2)], xp=4, drops=[Drop([funds_change(1)], 0.4)])

TALLOW_MAN = Enemy("Tallow man", 10, 5, EnemyType.MONSTER, [
    EnemyAttack("dripping hands", 2), EnemyAttack("smother", 3, REA, telegraph="It leans over you...", weight=0.5)],
    xp=6, weakness=DamageType.FIRE, drops=[Drop([object_change(VIGIL_CANDLE, 1)], 0.5)])

DROWNED_MINER = Enemy("Drowned miner", 13, 15, EnemyType.UNDEAD, [
    EnemyAttack("pick swing", 3, weight=2),
    EnemyAttack("black water", 2, impacts=[object_change(COAL_LUNG, 1)], impacts_condition=_unguarded,
                telegraph="Water pours from its mouth.", condition=lambda state: state.battle.turn >= 2)], xp=9)

BELL_RINGER = Enemy("The Bell Ringer", 9, 0, EnemyType.GHOST, [EnemyAttack("toll", 2, REA)], xp=10, banishable=True,
                    immune_to=_incorporeal, drops=[Drop([object_change(BELL_CLAPPER, 1)], 0.3)])

MOTH_SWARM = Enemy("Moth swarm", 8, 30, EnemyType.MONSTER, [EnemyAttack("dust", 1, ALL)], xp=5)

LANTERN_WIDOW = Enemy("Lantern widow", 12, 10, EnemyType.HUMAN, [
    EnemyAttack("lantern blow", 3),
    EnemyAttack("she knows you", 4, REA, condition=lambda state: has(state, "Tarnished locket"))],
    xp=8, rules=[Rule(Trigger.END_TURN, lambda state: _me(state, "Lantern widow").heal(1))], drops=[Drop([funds_change(2)], 0.5)])

FOREMAN = Enemy("The foreman", 11, 10, EnemyType.HUMAN, [EnemyAttack("whip", 3)], xp=7,
                immune_to=lambda state, source: not _me(state, "His shadow").is_defeated)
SHADOW = Enemy("His shadow", 6, 25, EnemyType.MONSTER, [EnemyAttack("grip", 1, STA, impacts=[object_change(BRUISED_RIBS, 1)],
                                                                    impacts_condition=_unguarded)], xp=5)

def _confess(state):
    state.change_stat(StatName.REA, -1)
    state.battle.damage(state, _me(state, "Clockwork deacon"), 5)

CONFESS = CombatAction("Confess", ActionCategory.SUPPORT, 100, _confess)

CLOCKWORK_DEACON = Enemy("Clockwork deacon", 20, 0, EnemyType.ELDRITCH, [
    EnemyAttack("sermon", 2, REA, weight=2), EnemyAttack("bell strike", 4, telegraph="Its gears speed up.", impacts=[
        object_change(BELL_IN_THE_HEAD, 1)], impacts_condition=_unguarded)],
    xp=18, allows=lambda state, action: False, actions=[CONFESS], drops=[Drop([object_change(SMELLING_HERBS, 1)])])

HOLLOW_KING = Enemy("The Hollow King", 30, 20, EnemyType.ELDRITCH, [
    EnemyAttack("crown of soot", 3, weight=2), EnemyAttack("echo", 3, REA, weight=2), EnemyAttack("the town forgets you", 3, DOOM)],
    xp=30, allows=lambda state, action: action.name != "Flee")

ENEMIES = collect(globals(), Enemy)
