"""The five characters of Hollowmere, and what happened to them before the run."""
from dataclasses import dataclass

from environment.character import Character
from environment.conditions import Background
from environment.modifiers import funds_change, object_change
from environment.passives import ActionTimeBonus, HitChanceBonus, MaxStatBonus, StatBonus
from environment.status import Rule, Status
from environment.types import ActionCategory, Gender, StatName, Stats, Trigger
from sample_game.items import (BLACK_BREAD, CRACKED_LENS, FOWLING_GUN, GUTTING_KNIFE, HAND_BELL, HYMN_SHEET, LEAD_SHOT, OLD_DIARY, PICKAXE, PRAYER_CORD,
                               SMELLING_HERBS, VIGIL_CANDLE, WALKING_STICK)
from sample_game.spells import SMOKE_VEIL, SPELLS, STILLNESS
from sample_game.statuses import BRUISED_RIBS
from sample_game.tools import change, collect, copies

STA, REA = StatName.STA, StatName.REA


@dataclass(frozen=True)
class Profile:
    """What a character starts with. It never changes : each run gets its own Character (see create)."""
    name: str
    gender: Gender
    stats: Stats
    prep: object
    """What they find when they get ready at the inn."""
    equipped: tuple|list = ()
    owns: tuple|list = ()
    """Items, spells and statuses. A personal status never leaves its character."""
    bullets: int = 0


def create(profile:Profile, difficulty, background:Background|None = None) -> Character:
    """Creates the character of a new run."""
    stats = Stats(**vars(profile.stats))
    stats.STA = stats.REA = difficulty.health
    character = Character(stats, id=profile.name, gender=profile.gender, funds=difficulty.funds, bullets=profile.bullets,
                          slots={item.slot: item for item in copies(*profile.equipped)}, background=background)
    for obj in copies(*profile.owns):
        character.add(obj)
    return character

def _personal(name:str, description:str = "", **what) -> Status:
    return Status(name, discardable=False, description=description, **what)


LONG_LEGS = _personal("Long legs", passives=[ActionTimeBonus(-10, ActionCategory.DEFENSIVE)])
THICK_SKIN = _personal("Thick skin", passives=[MaxStatBonus(2, STA), MaxStatBonus(-1, REA)])
BAD_SLEEPER = _personal("Bad sleeper", "-1 REA at the end of each mystery", rules=[Rule(Trigger.ON_MYSTERY_END, change(-1, REA))])
PATIENT = _personal("Patient", passives=[HitChanceBonus(5)])

COURIER = Profile("Courier", Gender.FEMALE, Stats(STR=5, DEX=8, PER=6, KNW=5, CHA=7, LCK=6), SMELLING_HERBS,
                  equipped=[WALKING_STICK], owns=[VIGIL_CANDLE, LONG_LEGS])
MINER = Profile("Miner", Gender.MALE, Stats(STR=8, DEX=4, PER=5, KNW=6, CHA=4, LCK=6), BLACK_BREAD, equipped=[PICKAXE], owns=[STILLNESS, THICK_SKIN])
SCHOOLTEACHER = Profile("Schoolteacher", Gender.FEMALE, Stats(STR=4, DEX=5, PER=6, KNW=8, CHA=7, LCK=5), OLD_DIARY,
                        equipped=[CRACKED_LENS], owns=[HAND_BELL, BAD_SLEEPER])
POACHER = Profile("Poacher", Gender.MALE, Stats(STR=6, DEX=6, PER=8, KNW=4, CHA=3, LCK=6), LEAD_SHOT, equipped=[FOWLING_GUN], owns=[PATIENT], bullets=4)
NOVICE = Profile("Novice", Gender.MALE, Stats(STR=4, DEX=6, PER=5, KNW=7, CHA=6, LCK=7), HYMN_SHEET, equipped=[GUTTING_KNIFE, PRAYER_CORD], owns=[SMOKE_VEIL])

CHARACTERS = {profile.name.lower(): profile for profile in collect(globals(), Profile)}


# --- Backgrounds ---

IN_DEBT = Background("In debt", start_impacts=[funds_change(-5)], passives=[MaxStatBonus(3, REA)], description="you start without any money")
OLD_WOUND = Background("Old wound", start_impacts=[object_change(BRUISED_RIBS, 1)], passives=[StatBonus(1, StatName.STR), StatBonus(1, StatName.DEX)])
CHOIR_CHILD = Background("Choir child", start_impacts=[object_change(SPELLS, 1)], passives=[MaxStatBonus(-2, STA)])

BACKGROUNDS = {background.name.lower(): background for background in collect(globals(), Background)}
