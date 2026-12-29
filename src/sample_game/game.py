"""Puts the town of Hollowmere together : new_game(seed) creates a run (see src/cli.py)."""
import random

from environment.gamestate import GameState
from environment.modifiers import ContextChange
from environment.status import Rule
from environment.types import StatName, Timeline, Trigger
from sample_game import events
from sample_game.actions import GENERAL_ACTIONS, RITE
from sample_game.characters import BACKGROUNDS, CHARACTERS, create
from sample_game.difficulties import DIFFICULTIES, Difficulty
from sample_game.gods import GODS
from sample_game.mysteries import FINAL_MYSTERY, MYSTERIES
from sample_game.perks import PERKS, SECOND_WIND
from sample_game.places import INN_ROOM, TOWN, inn
from sample_game.statuses import TOWN_EFFECTS
from sample_game.tools import change, hit_by_enemy


def difficulty_rules(difficulty:Difficulty) -> list[Rule]:
    """What a difficulty changes during the whole run."""
    rules = [Rule(Trigger.ON_MYSTERY_END, change(difficulty.mystery_doom, StatName.DOOM))]
    if difficulty.enemy_damage:
        rules.append(Rule(Trigger.BEFORE_STAT_CHANGE, ContextChange(-difficulty.enemy_damage), hit_by_enemy))
    return rules


def new_game(seed:int, character:str = "courier", background:str|None = None, god:str|None = None, difficulty:str = "ordinary") -> GameState:
    """Creates a run of the sample game. The same seed and the same options always give the same run.

    :param seed: Seed of the run
    :param character: One of CHARACTERS (characters.py)
    :param background: One of BACKGROUNDS (characters.py), or None
    :param god: Name of one of the gods (gods.py). None to draw it
    :param difficulty: One of DIFFICULTIES (difficulties.py)
    """
    rng = random.Random(f"{seed}-setup")
    chosen = {status.name: status for status in GODS}[god] if god is not None else rng.choice(GODS)
    profile, level = CHARACTERS[character.lower()], DIFFICULTIES[difficulty.lower()]
    state = GameState(create(profile, level, BACKGROUNDS[background.lower()] if background is not None else None), seed=seed, god=chosen,
                      timeline=rng.choice(list(Timeline)), home=INN_ROOM, locations=[inn(profile.prep, level), *TOWN],
                      global_events=events.EVERYWHERE + events.GODS, mysteries=MYSTERIES, number_of_mysteries=level.mysteries,
                      final_mystery=FINAL_MYSTERY, town_effects=TOWN_EFFECTS, perks=PERKS, filler_perk=SECOND_WIND,
                      combat_actions=GENERAL_ACTIONS, ritual_choices=RITE, ritual_hint_chance=0.3, rules=difficulty_rules(level))
    for place, threat in zip(rng.sample(TOWN, len(level.threats)), level.threats):
        state.change_threat(place, threat)
    return state


# Every character with every difficulty and every background. The god changes each time : trying them all would be too long
VARIANTS = [dict(character=character, difficulty=difficulty, background=background) for background in (None, *BACKGROUNDS)
            for difficulty in DIFFICULTIES for character in CHARACTERS]
for _number, _variant in enumerate(VARIANTS):
    _variant["god"] = GODS[_number % len(GODS)].name
"""The ways to start a run, tried one after the other by the tests."""
