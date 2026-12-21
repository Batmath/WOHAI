"""Puts the town of Hollowmere together : new_game(seed) creates a run (see src/cli.py)."""
import random

from environment.gamestate import GameState
from environment.types import Timeline
from sample_game import events
from sample_game.actions import GENERAL_ACTIONS, RITE
from sample_game.characters import CHARACTERS
from sample_game.gods import GODS
from sample_game.mysteries import FINAL_MYSTERY, MYSTERIES
from sample_game.places import INN_ROOM, TOWN
from sample_game.things import PERKS, SECOND_WIND, TOWN_EFFECTS


def new_game(seed:int, character:str = "courier", god:str|None = None) -> GameState:
    """Creates a run of the sample game.

    :param seed: Seed of the run : the same seed gives the same run
    :param character: ``"courier"`` or ``"miner"``
    :param god: Name of one of the gods (gods.py). None to draw it
    """
    rng = random.Random(f"{seed}-setup")
    chosen = {status.name: status for status in GODS}[god] if god is not None else rng.choice(GODS)
    timeline = rng.choice(list(Timeline))
    return GameState(CHARACTERS[character](), seed=seed, timeline=timeline, god=chosen, home=INN_ROOM, locations=TOWN, global_events=events.EVERYWHERE,
                     mysteries=MYSTERIES, number_of_mysteries=3, final_mystery=FINAL_MYSTERY, town_effects=TOWN_EFFECTS,
                     perks=PERKS, filler_perk=SECOND_WIND, combat_actions=GENERAL_ACTIONS, ritual_choices=RITE,
                     ritual_hint_chance=0.3)

VARIANTS = [dict(character=name, god=god.name) for name in CHARACTERS for god in GODS]
"""The ways to start a run, for the local checker."""
