"""Spells of Hollowmere : they cost Reason, and are kept once cast (except the one that can be forgotten)."""
from environment.battle import CombatAction
from environment.conditions import Spell
from environment.modifiers import Changes, Impact, deal_damage, object_change, stat_change
from environment.passives import GrantedAction, StatBonus
from environment.status import Status
from environment.types import ActionCategory, StatName
from sample_game.statuses import cure, minor_injuries
from sample_game.tools import change, collect, in_fight, special

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM


def _hurt_everyone(state, amount):
    for enemy in list(state.battle.living_enemies):
        state.battle.damage(state, enemy, amount)

def _blind(state, amount):
    state.battle.enemy_miss_chance = amount

SCRATCH = CombatAction("Root claws", ActionCategory.OFFENSIVE, 60, damage=4, hit_chance=85)
_ROOTS = Status("Roots under the nails", passives=[GrantedAction(SCRATCH)], until_mystery_end=True)
_WARM_IRON = Status("Warm iron", passives=[StatBonus(2, StatName.STR)], until_mystery_end=True)

EMBER = Spell("Ember", use_effect=Changes(deal_damage(5)), reason_cost=2, use_condition=in_fight, description="5 damage to your target")
STILLNESS = Spell("Stillness", use_effect=change(3, STA), reason_cost=2, description="+3 STA")
TOLL_FOR_ALL = Spell("Toll for everyone", use_effect=Changes(Impact(_hurt_everyone, 3, "damage")), reason_cost=3, use_condition=in_fight,
                     description="3 damage to each enemy")
SMOKE_VEIL = Spell("Smoke veil", use_effect=Changes(Impact(_blind, 60, "enemy miss chance")), reason_cost=1, use_condition=in_fight,
                   description="this turn, the enemy misses 60% of the time")
ROOT_CLAWS = Spell("Grow roots", use_effect=Changes(object_change(_ROOTS, 1)), reason_cost=2,
                   use_condition=lambda state: all(effect.name != _ROOTS.name for effect in state.character.effects),
                   description="gives the action Root claws until the end of the mystery")
WARM_IRON = Spell("Iron in the blood", use_effect=Changes(object_change(_WARM_IRON, 1)), reason_cost=3,
                  use_condition=lambda state: all(effect.name != _WARM_IRON.name for effect in state.character.effects),
                  description="+2 STR until the end of the mystery")
QUIET_THE_BELL = Spell("Quiet the bell", use_effect=Changes(stat_change(-4, DOOM)), reason_cost=4, consume_chance=0.5,
                       description="-4 DOOM, but you can forget it")
NAME_THE_WOUND = Spell("Name the wound", use_effect=Changes(special(lambda state: cure(minor_injuries(state)[0]).apply(state), "a minor injury healed")),
                       reason_cost=2, use_condition=lambda state: bool(minor_injuries(state)), description="heals a minor injury")
BORROWED_HOUR = Spell("Borrowed hour", use_effect=Changes(stat_change(5, REA), stat_change(3, DOOM)), description="+5 REA, +3 DOOM")

SPELLS = collect(globals(), Spell)
