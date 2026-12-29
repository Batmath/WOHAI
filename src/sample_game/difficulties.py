"""The three difficulties of the sample game. Every value that depends on the difficulty is here."""
from dataclasses import dataclass

from environment.types import ThreatLevel

LOW, DANGEROUS, DOOMED = ThreatLevel.LOW, ThreatLevel.DANGEROUS, ThreatLevel.DOOMED


@dataclass(frozen=True)
class Difficulty:
    """What changes from one difficulty to another."""
    name: str
    health: int
    """Stamina and Reason at the start, which are also the maximums."""
    funds: int
    mysteries: int
    """Mysteries to solve before the last one."""
    rest: int
    """Stamina and Reason recovered at the inn."""
    mystery_doom: int
    """Doom changed by each mystery solved."""
    threats: tuple[ThreatLevel, ...] = ()
    """Threat levels given to places drawn at the start. The other places are safe."""
    enemy_damage: int = 0
    """Added to the damage of each enemy."""


GENTLE = Difficulty("Gentle", 20, 5, mysteries=3, rest=3, mystery_doom=-6, threats=(LOW,), enemy_damage=-1)
ORDINARY = Difficulty("Ordinary", 16, 3, mysteries=5, rest=2, mystery_doom=-4, threats=(DANGEROUS, LOW))
MERCILESS = Difficulty("Merciless", 13, 1, mysteries=5, rest=2, mystery_doom=-1, threats=(DOOMED, DANGEROUS, LOW), enemy_damage=1)

DIFFICULTIES = {difficulty.name.lower(): difficulty for difficulty in (GENTLE, ORDINARY, MERCILESS)}
