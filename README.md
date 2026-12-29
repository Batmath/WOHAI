<h1 align="center">WOHAI</h1>

WOHAI is a fan project that aims to reproduce the mechanics of World of Horror (investigations, mysteries, combat...) by building a Python engine. The end goal of the project is to train AI agents (genetic algorithms, reinforcement learning...) to play the actual game and study the strategies taken by the models.

<p align="center"><img src="assets/world_of_horror_title_screen.png" alt="Title screen of World of Horror" width="700"></p>

The engine only contains the rules. The content of a game (places, events, enemies, items, mysteries) is written separately,
with the classes of the engine. **No content of the original game is or will be published here**: the repository comes with a small sample game, made up from scratch, to try the engine (the sample content was AI-generated).

## What is World of Horror, and why this project?

[World of Horror](https://store.steampowered.com/app/913740/WORLD_OF_HORROR/) is a horror RPG roguelite inspired by the work of [Junji Ito](https://myanimelist.net/people/2410/Junji_Ito) and [H.P. Lovecraft](https://en.wikipedia.org/wiki/H._P._Lovecraft), developed by [panstasz](https://x.com/panstasz). You play a student in the city of Shiokawa, exploring and fighting against entities and gods trying to take over the city (and the world). **I urge you to buy and play the game: it's a great experience.**

<p align="center"><img src="assets/world_of_horror_investigation.png" alt="An investigation in World of Horror: an event, the city map, the mystery and the character's stats" width="700"><br><em>Screenshot from one of my latest runs: the TV really adds to the charm of the game.</em></p>

I've been playing this game for years (since early access) and what I really find interesting is the plethora of ways to play (and win!): different characters with different mechanics, many items, locations and encounters. While you can build strategies for specific characters or mysteries, it is hard to approach the game with a strategy that would systematically let you win (events can turn the tide VERY quickly).

From this experience came a question: could an AI be trained to play this game?

There were two ways to achieve this goal:
- Firstly, using computer vision, collecting data directly from the screen. This raises several issues: training several AIs requires heavy hardware for parallel work (several instances of the game...).
- Secondly, building a game engine from scratch. This allows for much more flexibility and can be optimized for parallel training, but requires much more work (and debugging!). This is the path I took (this repository has been worked on for 2 years, on and off).

## Installation

To use this repository, you need Python 3.13 and git.

```bash
git clone https://github.com/Batmath/WOHAI.git
cd WOHAI
python -m venv venv
source venv/bin/activate          # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Playing in the terminal

```bash
python src/cli.py
```

Without other content, this starts the sample game by itself.

### Parameters

| Parameter | What it does | Default |
|---|---|---|
| `--seed 42` | the same seed gives the same run (same events, same fights, same shops) | random, shown at the start |
| `--character miner` | the character played. In the sample game: `courier`, `miner`, `schoolteacher`, `poacher` or `novice` | the first character of the game |
| `--god "The Ash Mother"` | the Old God of the run. In the sample game: `The Drowned Choir`, `The Ash Mother`, `The Lantern Saint`, `The Patient Root` or `The Weaver of Hours` | drawn at random |
| `--difficulty gentle` | the difficulty. In the sample game: `gentle`, `ordinary` or `merciless` | the one of the game |
| `--background "choir child"` | the background of the character. In the sample game: `in debt`, `old wound` or `choir child` | none |
| `--data sample` | the data to play with: `sample` (the sample game) or `real` (your own local `gamedata`, never published) | `real` if there is a local `gamedata`, otherwise `sample` |
| `--game my_game.game` | another game: any Python module with a function `new_game(seed)`. Not with `--data` | none |

Examples:

```bash
python src/cli.py --seed 7
python src/cli.py --data sample --character miner --seed 7
python src/cli.py --data sample --god "The Lantern Saint"
python src/cli.py --data sample
python src/cli.py --help
```

### Controls

Each screen lists the possible moves with a number: type the number and press Enter. Some lines end with `...`: they open a
menu (a place, your items, a category of combat actions), and `0` goes back.

| Key | What it does |
|---|---|
| `c` | character sheet (items, spells, perks, injuries, curses, and what each one does) |
| `l` | log of the run |
| `q` | quit |

A run goes like this:
1. **City planning**: choose which sub-locations of each place are open (2 at most), then confirm.
2. **Choosing a mystery** in your room. You can reroll the mysteries for free before the first one.
3. **Investigating** the places of the town. Each investigation costs Doom and shows an event: a choice, a stat check,
   a fight... Some places can also be visited (a shop, a doctor) without investigating them.
4. **Fights** are played in turns: queue actions while you have time left in the turn, then play the turn. Against a
   spirit, a rite of the right steps banishes it.
5. A mystery ends with one of its endings, and gives a key. Once every mystery is solved, the last one opens.

You lose when your stamina (STA) or your reason (REA) falls to 0, or when the Doom reaches 100%.

## Writing your own game

A game is a Python module with a function `new_game(seed)` that returns a `GameState`. The sample game in
[`src/sample_game`](src/sample_game) is an example, one file per kind of thing:

| File | Content |
|---|---|
| `actions.py` | combat actions everybody has |
| `gods.py` | Old Gods, one drawn per run |
| `items.py` | items and weapons |
| `statuses.py` | injuries, curses, allies, town statuses |
| `spells.py` | spells |
| `perks.py` | perks offered at each level, some for one character only |
| `enemies.py` | enemies, their attacks, their immunities and their drops |
| `events.py` | random events, with their choices and stat checks |
| `places.py` | the town, its places, sub-locations, shops |
| `mysteries.py` | mysteries, their steps, their endings and side quests |
| `characters.py` | playable characters and their backgrounds |
| `difficulties.py` | what each difficulty changes |
| `game.py` | `new_game(seed)`, which puts everything together |

Then play it with:

```bash
python src/cli.py --game my_game.game
```

The folder `src/gamedata` is reserved for a local game that is never published (it is ignored by git).

## Repository

```
src/
   environment/      the engine: game state, character, combat, places, mysteries, events, possible moves
   sample_game/      the sample game
   cli.py            the terminal version
tests/
   test_environment/ unit tests: one rule of the engine each
   integration/      whole runs and whole fights played at random
docs/                documentation (Sphinx)
```

### Tests

```bash
pytest tests/test_environment    # unit tests (fast)
pytest tests/integration         # whole runs of the sample game
pytest tests                     # everything
```

### Documentation

```bash
sphinx-apidoc -f -e -o docs/source src
make -C docs html                # then open docs/_build/html/index.html
```

### Using the engine from Python

Everything the player can do on a screen is a move, which is also what an AI will choose from:

```python
import random

from environment.moves import possible_moves
from sample_game.game import new_game

state = new_game(seed=1)
rng_move_selector = random.Random(1)
while not state.is_over:
    move = rng_move_selector.choice(possible_moves(state))
    move.play(state)
print(state.end_reason)            # "victory", "death" or "doom"
```

## License

The code of this repository (the engine, the CLI, the sample game and the tests) is distributed under the
[GNU General Public License v3](LICENSE): you can use, modify and share it, as long as what you distribute from it stays
under the same license, with its source code.

Copyright (C) 2024-2026 Batmath

## Disclaimer

WOHAI is an unofficial fan project. It is not affiliated with, endorsed by or connected to panstasz, Ysbryd Games or
Playism. World of Horror, its name, characters, art, events and other content belong to their respective owners. The
screenshots in this README come from the game and remain the property of their owners: the license above doesn't apply
to them. This repository only reproduces the mechanics of the game, and contains none of its content.
