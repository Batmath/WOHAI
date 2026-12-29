"""
The enemies of Hollowmere. Each one has a single normal attack, shown to the player during the whole fight. A few also have a special
one, rarer, usually announced the turn before : guarding prevents what it gives.
"""
from environment.battle import CombatAction
from environment.enemies import Drop, Enemy, EnemyAttack
from environment.modifiers import Changes, deal_damage, funds_change, object_change, stat_change
from environment.status import Rule
from environment.types import ActionCategory, DamageTarget, DamageType, EnemyType, StatName, Trigger
from sample_game.items import (BELL_CLAPPER, BLACK_BREAD, COAL_SPADE, CONTRABAND, GRAVE_SALT, GUTTING_KNIFE, HYMN_SHEET, LAMP_OIL, LEAD_SHOT, LINEN_STRIPS,
                               MINERS_BRANDY, RUSTED_SABRE, SILVER_SPOONS, SMELLING_HERBS, VIGIL_CANDLE)
from sample_game.statuses import (BELL_IN_THE_HEAD, BRUISED_RIBS, COAL_LUNG, COUNTING, CRUSHED_FINGERS, FORGOTTEN_FACE, MOTH_DREAMS, OPEN_GASH, SALT_TONGUE,
                                  SCALDED_HANDS, SLEEPLESS, SWOLLEN_THROAT, TRAPPED_LEG, TWISTED_ANKLE)
from sample_game.tools import collect

STA, REA, DOOM, ALL = DamageTarget.STA, DamageTarget.REA, DamageTarget.DOOM, DamageTarget.ALL
GHOST, HUMAN, UNDEAD, MONSTER, ELDRITCH, PLANT, VAMPIRE, CIRCLE = EnemyType


def _me(state, name:str):
    return next(enemy for enemy in state.battle.enemies if enemy.name == name)

def _unguarded(state) -> bool:
    return state.battle.damage_taken_percent == 100

def _incorporeal(state, source) -> bool:
    return isinstance(source, CombatAction) and source.category is ActionCategory.OFFENSIVE

def _special(name:str, damage:int, target, telegraph:str, *gives) -> EnemyAttack:
    """A special attack : announced, about one turn out of four, and never on the first one."""
    return EnemyAttack(name, damage, target, [object_change(obj, 1) for obj in gives], telegraph=telegraph, impacts_condition=_unguarded,
                       weight=0.35, condition=lambda state: state.battle.turn >= 2, special=True)

def _drop(what, chance:float = 0.3) -> list[Drop]:
    return [Drop([funds_change(what) if isinstance(what, int) else object_change(what, 1)], chance)]


# --- Anywhere ---

PIT_HOUND = Enemy("Pit hound", 11, 10, MONSTER, [EnemyAttack("bite", 2)], xp=7, drops=_drop(1, 0.4))
BELL_RINGER = Enemy("The Bell Ringer", 14, 0, GHOST, [EnemyAttack("toll", 2, REA)], xp=12, banishable=True, immune_to=_incorporeal,
                    drops=_drop(BELL_CLAPPER))
DEBT_COLLECTOR = Enemy("Polite debt collector", 14, 10, HUMAN, [EnemyAttack("cane", 1)], xp=9, drops=_drop(2, 0.5))
FACELESS_NEIGHBOR = Enemy("Neighbor without a face", 16, 15, MONSTER, [EnemyAttack("familiar voice", 1, REA),
    _special("your own voice", 2, REA, "It clears its throat, like you do.", FORGOTTEN_FACE)], xp=11, weakness=DamageType.BLUNT)
FOG_WALKER = Enemy("What walks in the fog", 26, 15, ELDRITCH, [EnemyAttack("long arms", 2, ALL)], xp=25, drops=_drop(HYMN_SHEET, 1))

# --- Market square ---

TALLOW_MAN = Enemy("Tallow man", 16, 5, MONSTER, [EnemyAttack("dripping hands", 2),
    _special("smother", 3, STA, "It leans over you...", SCALDED_HANDS)], xp=10, weakness=DamageType.FIRE, drops=_drop(VIGIL_CANDLE, 0.5))
CUTPURSE = Enemy("Cutpurse", 12, 20, HUMAN, [EnemyAttack("quick blade", 1)], xp=8, drops=_drop(GUTTING_KNIFE) + _drop(SILVER_SPOONS, 0.2))
TICKET_SELLER = Enemy("Ticket seller for the last show", 15, 10, CIRCLE, [EnemyAttack("doors closing", 1, DOOM)], xp=10)

# --- Old mine ---

DROWNED_MINER = Enemy("Drowned miner", 18, 15, UNDEAD, [EnemyAttack("pick swing", 2),
    _special("black water", 2, STA, "Water pours from its mouth.", COAL_LUNG)], xp=12, weakness=DamageType.SHARP)
SHAFT_CRAWLER = Enemy("Shaft crawler", 13, 25, MONSTER, [EnemyAttack("too many hands", 1)], xp=9, drops=_drop(COAL_SPADE))
SEAM_BLIND = Enemy("The blind one in the seam", 20, 10, ELDRITCH, [EnemyAttack("listening", 2, REA)], xp=14, drops=_drop(LAMP_OIL))

# --- Chapel ---

def _confess(state) -> object:
    return _me(state, "Clockwork deacon")

CONFESS = CombatAction("Confess", ActionCategory.SUPPORT, 100, Changes(stat_change(-1, StatName.REA), deal_damage(6, _confess)))

# Only what is made for it works : its own action
CLOCKWORK_DEACON = Enemy("Clockwork deacon", 24, 0, ELDRITCH, [EnemyAttack("sermon", 1, REA),
    _special("bell strike", 3, STA, "Its gears speed up.", BELL_IN_THE_HEAD)], xp=18, allows=lambda state, action: False, actions=[CONFESS],
    drops=_drop(SMELLING_HERBS, 1))
WEEPING_CHORISTER = Enemy("Weeping chorister", 12, 0, GHOST, [EnemyAttack("high note", 1, REA)], xp=10, banishable=True, immune_to=_incorporeal,
                          drops=_drop(HYMN_SHEET))
TOMB_LODGER = Enemy("Lodger of the ninth tomb", 17, 10, VAMPIRE, [EnemyAttack("cold kiss", 1)], xp=12, weakness=DamageType.FIRE,
                    rules=[Rule(Trigger.ON_DAMAGE, lambda state: _me(state, "Lodger of the ninth tomb").heal(1))], skill="THIRST")

# --- Docks ---

MOTH_SWARM = Enemy("Moth swarm", 10, 35, MONSTER, [EnemyAttack("dust", 1, ALL)], xp=9, weakness=DamageType.FIRE)
NET_BRIDE = Enemy("Bride in the net", 16, 15, UNDEAD, [EnemyAttack("salt embrace", 2),
    _special("the knot", 1, STA, "The net tightens around your feet.", TRAPPED_LEG)], xp=11)
SMUGGLER = Enemy("Smuggler", 15, 15, HUMAN, [EnemyAttack("boat hook", 2)], xp=10, drops=_drop(CONTRABAND) + _drop(LEAD_SHOT, 0.4))

# --- Archive ---

INK_CLERK = Enemy("Clerk made of ink", 14, 20, MONSTER, [EnemyAttack("correction", 1, REA),
    _special("strike out", 2, REA, "He dips his pen, and looks for your name.", COUNTING)], xp=10)
READER = Enemy("The reader in the last row", 18, 5, CIRCLE, [EnemyAttack("reading aloud", 1, DOOM)], xp=13, drops=_drop(HYMN_SHEET, 0.5))

# --- Hollow woods ---

LANTERN_WIDOW = Enemy("Lantern widow", 18, 10, HUMAN, [EnemyAttack("lantern blow", 2),
    _special("she knows you", 3, REA, "She lifts the lantern to your face.", SLEEPLESS)], xp=12, drops=_drop(2, 0.5))
FOREMAN = Enemy("The foreman", 14, 10, HUMAN, [EnemyAttack("whip", 2)], xp=9, immune_to=lambda state, source: not _me(state, "His shadow").is_defeated)
SHADOW = Enemy("His shadow", 9, 25, MONSTER, [EnemyAttack("grip", 1)], xp=6)
BRIAR_CHILD = Enemy("Child of briars", 15, 10, PLANT, [EnemyAttack("thorns", 1),
    _special("embrace", 2, STA, "It opens its arms.", OPEN_GASH)], xp=10, weakness=DamageType.SHARP)
HOLLOW_STAG = Enemy("Hollow stag", 22, 15, MONSTER, [EnemyAttack("antlers", 2), _special("charge", 4, STA, "It scrapes the ground.", BRUISED_RIBS)], xp=14)

# --- Infirmary ---

STITCHED_PATIENT = Enemy("Patient stitched twice", 18, 5, UNDEAD, [EnemyAttack("grasp", 2)], xp=11, drops=_drop(LINEN_STRIPS, 0.5))
NIGHT_NURSE = Enemy("Nurse of the closed ward", 15, 15, HUMAN, [EnemyAttack("syringe", 1),
    _special("the usual dose", 1, REA, "She counts the drops.", SWOLLEN_THROAT)], xp=10, drops=_drop(SMELLING_HERBS, 0.4))
FEVER = Enemy("The fever itself", 12, 0, GHOST, [EnemyAttack("shivers", 1, ALL)], xp=12, banishable=True, immune_to=_incorporeal, drops=_drop(GRAVE_SALT))

# --- Weaving mill ---

LOOM_SPIDER = Enemy("Loom spider", 13, 20, MONSTER, [EnemyAttack("needle legs", 1), _special("the web", 1, STA, "Threads fall from the ceiling.", TWISTED_ANKLE)], xp=9)
BOBBIN_GIRL = Enemy("Bobbin girl", 14, 10, UNDEAD, [EnemyAttack("small hands", 1, REA)], xp=10, drops=_drop(BLACK_BREAD))
OVERSEER = Enemy("Mill overseer", 17, 15, HUMAN, [EnemyAttack("iron ruler", 2), _special("the machine starts", 3, STA, "He pulls a lever.", CRUSHED_FINGERS)],
                 xp=12, drops=_drop(MINERS_BRANDY) + _drop(RUSTED_SABRE, 0.15))

# --- Those of the mysteries ---

HEAD_WEAVER = Enemy("The head weaver", 24, 15, ELDRITCH, [EnemyAttack("shuttle", 2), _special("your pattern", 2, REA, "She holds a thread, and you feel it.", MOTH_DREAMS)], xp=20)
FIRST_GUEST = Enemy("The first guest", 22, 10, VAMPIRE, [EnemyAttack("a toast", 2)], xp=18, weakness=DamageType.FIRE,
                    rules=[Rule(Trigger.ON_DAMAGE, lambda state: _me(state, "The first guest").heal(1))], skill="THIRST")
SLEEPING_CROWD = Enemy("The sleeping crowd", 18, 0, GHOST, [EnemyAttack("whispers", 2, REA)], xp=18, banishable=True, immune_to=_incorporeal)
TIDE_KEEPER = Enemy("Keeper of the tide", 28, 15, CIRCLE, [EnemyAttack("undertow", 2), _special("payment", 3, DOOM, "The keeper turns a page.", SALT_TONGUE)], xp=22)
HOLLOW_KING = Enemy("The Hollow King", 38, 20, ELDRITCH, [EnemyAttack("crown of soot", 2, ALL),
    _special("the town forgets you", 4, DOOM, "Every bell in town stops at once.")], xp=40, allows=lambda state, action: action.name != "Flee")

ENEMIES = collect(globals(), Enemy)
