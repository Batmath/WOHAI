"""The two characters of Hollowmere."""
from environment.character import Character
from environment.types import Gender, Stats
from sample_game.things import SMELLING_HERBS, STILLNESS, VIGIL_CANDLE, WALKING_STICK, PICKAXE
from sample_game.tools import copies


def courier() -> Character:
    """Quick on their feet, and well liked."""
    [stick] = copies(WALKING_STICK)
    return Character(Stats(STR=5, DEX=8, PER=6, KNW=5, CHA=7, LCK=6, STA=13, REA=13), id=1, gender=Gender.FEMALE, funds=3,
                     slots={"A": stick}, inventory=copies(VIGIL_CANDLE, SMELLING_HERBS))

def miner() -> Character:
    """Strong, and knows the old prayers of the mine."""
    [pickaxe] = copies(PICKAXE)
    return Character(Stats(STR=8, DEX=4, PER=5, KNW=7, CHA=4, LCK=6, STA=15, REA=12), id=2, gender=Gender.MALE, funds=2, bullets=0,
                     slots={"A": pickaxe}, inventory=copies(SMELLING_HERBS), spells=copies(STILLNESS))

CHARACTERS = {"courier": courier, "miner": miner}
