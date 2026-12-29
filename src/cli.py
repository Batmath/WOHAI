"""
Plays the game in a terminal : shows the state of the run, lists the possible moves in short menus (see :mod:`environment.moves`) and plays
the one chosen.

    python src/cli.py                       a new run
    python src/cli.py --seed 7              the same run each time
    python src/cli.py --character "medical student" --background savings
    python src/cli.py --god "The Ash Mother"   the Old God of the run
    python src/cli.py --data real           the data to play with : real (the local gamedata) or sample (the sample game)
    python src/cli.py --game my.module      another game : a module with a function new_game(seed)

The game itself (events, enemies, places) isn't here : by default, it is the local module ``gamedata.game`` if there is one,
otherwise the sample game made up for the repository (``sample_game.game``).
"""
import argparse
import importlib
import importlib.util
import random
import sys

from environment.battle import TURN_TIME
from environment.items import Weapon
from environment.moves import choice_text, current_screen, possible_moves
from environment.types import StatName


DATA = {"real": "gamedata.game", "sample": "sample_game.game"}
"""The games that can be chosen with ``--data``, and their module."""

CHARACTER_LINE = "See my character (items, spells, perks, injuries, curses)"


def stats_line(state) -> str:
    """Returns the state of the character on one line."""
    character = state.character
    current = character.current_stats
    return (f"STA {current.STA}/{character.max_stat(StatName.STA)}   REA {current.REA}/{character.max_stat(StatName.REA)}   "
            f"DOOM {current.DOOM}%   EXP {character.exp}/{character.level_up_exp}   FUNDS {character.funds}   "
            f"LEVEL {character.level}" + (f"   FAITH {character.faith}" if character.faith is not None else ""))

def battle_lines(state) -> list[str]:
    """Returns what the player sees of the battle : the enemies, the attack announced, the queue, and the ritual."""
    battle = state.battle
    lines = [f"FIGHT, turn {battle.turn}"]
    for enemy in battle.living_enemies:
        marks = [mark for mark, shown in (("your target", enemy is battle.target), ("attacks this turn", enemy is battle.attacker))
                 if shown]
        lines.append(f"  {enemy.name} : {enemy.health}/{enemy.max_health} health, {enemy.power} power ({', '.join(marks) or 'waits'})")
        if enemy.assessed:
            weakness = enemy.weakness.value if enemy.weakness is not None else "nothing"
            lines.append(f"    {', '.join((enemy.enemy_type.value, *enemy.tags))}, weakness : {weakness}, skill : {enemy.skill or '[??]'}")
    if battle.attacker is not None and battle.attacker.next_attack is not None and battle.attacker.next_attack.telegraph:
        lines.append(f"  {battle.attacker.next_attack.telegraph}")
    lines.append(f"  Queue : {', '.join(action.name for action in battle.queue) or 'empty'} "
                 f"({battle.time_left(state)}/{TURN_TIME} time left)")
    if battle.last_ritual_score is not None:
        lines.append(f"  Last ritual : {battle.last_ritual_score} right")
    if state.known_ritual:
        lines.append(f"  The ritual starts with : {', '.join(state.known_ritual)}")
    return lines

def header(state) -> str:
    """Returns the state of the run shown at the top of the screen."""
    place = state.location.name if state.location is not None else "City"
    lines = ["=" * 78, f"{place.upper()}   {stats_line(state)}"]
    if state.mysteries:
        keys = f"KEYS {min(len(state.completed_mysteries), len(state.mysteries))}/{len(state.mysteries)}"
        lines.append(f"{keys}   Mystery : " + (f"{state.mystery.mystery.name} ({state.mystery.progress_text()})"
                                               if state.mystery is not None else "none"))
    for title, statuses in conditions(state):
        lines.append(f"{title:<8} : " + (", ".join(f"{status.name} ({described(status)})" for status in statuses) or "none"))
    return "\n".join(lines + ["=" * 78])

def conditions(state) -> list[tuple[str, list]]:
    """Returns what affects the character, by kind. The injuries and the curses are always there, even if there are none."""
    character = state.character
    others = [("Effects", character.effects), ("Town", state.town_statuses)]
    return [("Injuries", character.injuries), ("Curses", character.curses)] + [kind for kind in others if kind[1]]

def situation_lines(state) -> list[str]:
    """Returns what the player has to know to choose, according to the screen : the battle, the perks offered, or the choices
    that are locked."""
    if state.battle is not None:
        return battle_lines(state)
    if state.offered_perks is not None:
        perks = dict.fromkeys(perk for perk in state.offered_perks if perk is not None)
        return ["LEVEL UP : choose a perk and a stat"] + [f"  {perk.name} : {described(perk)}" for perk in perks]
    if current_screen(state) == "event":
        return [f"  [LOCKED] {choice_text(choice, state)}" for choice in state.scene.choices if not choice.condition_met(state)]
    return []

def described(status) -> str:
    """Returns what a status does, or what a perk gives once."""
    gains = [impact.describe() for impact in getattr(status, "gain_impacts", [])]
    return ", ".join(([status.details()] if status.details() else []) + gains) or "?"

def sheet(state) -> str:
    """Returns the details of the character : its stats, and everything it has with what it does."""
    character = state.character
    stats = [f"{stat.value} {character.stat(stat)}" for stat in (StatName.STR, StatName.DEX, StatName.PER, StatName.KNW, StatName.CHA)]
    lines = [stats_line(state), "   ".join(stats) + f"   BULLETS {character.bullets}"]
    god = [state.god] if state.god is not None else []
    for title, objects in (("Equipped", character.equipped_items()),
                           (f"Inventory ({len(character.inventory)}/{character.inventory_size})", character.inventory),
                           ("Storage", character.storage), ("Spells", character.spells), ("Allies", character.allies),
                           ("Perks", character.perks), *conditions(state), ("Old God", god)):
        if objects:
            lines.append(f"{title} :")
            lines += [f"    {obj.name} : {item_details(obj)}" for obj in objects]
        elif title in ("Spells", "Allies", "Perks", "Injuries", "Curses"):
            lines.append(f"{title} : none")
    return "\n".join(lines)

def item_details(obj) -> str:
    """Returns what an object does. For a weapon, its damage, its hit chance and its time."""
    if isinstance(obj, Weapon):
        fired = f", {obj.firing_damage} when shooting" if obj.is_firearm else ""
        extra = f", {obj.details()}" if obj.details() else ""
        return f"{obj.melee_damage} damage{fired}, {obj.hit_chance}% to hit, {obj.speed} time{extra}"
    return described(obj)

def menu(moves:list, depth:int = 0) -> list[tuple[str, list]]:
    """Groups moves by the next title of their menu (see ``menu`` in :class:`environment.moves.Move`), so that few lines are
    shown at once. A group is a title and its moves ; a move shown directly is a group of one.

    :param moves: The moves of the menu shown
    :param depth: Number of menus already opened
    """
    groups = {}
    for move in moves:
        title = f"{move.menu[depth]}..." if len(move.menu) > depth else move.text
        groups.setdefault(title, []).append(move)
    return list(groups.items())

def ask(title:str, options:list[str], state, back:bool) -> int|None:
    """Shows numbered options and asks for one of them. When the title is the name of something the character has, what it does
    is shown too.

    :return: The place of the option chosen, or None to go back
    :raises EOFError: If the player quits
    """
    if title:
        known = next((obj for obj in state.character.owned() if obj.name == title), None)
        print(f"[{title}]" + (f" {item_details(known)}" if known is not None else ""))
    for number, option in enumerate(options, start=1):
        print(f"{number:>3}. {option}")
    if back:
        print("  0. Back")
    while True:
        answer = input("(c character, l log, q quit) > ").strip().lower()
        if answer == "q":
            raise EOFError
        if answer == "c":
            print("\n" + sheet(state) + "\n")
        elif answer == "l":
            print("\n" + "\n".join(state.log[-30:]) + "\n")
        elif back and answer == "0":
            return None
        elif answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        else:
            print("Type one of the numbers.")

def choose(state):
    """Asks the player for a move, opening the menus one after the other.

    :rtype: :class:`environment.moves.Move`
    """
    opened = [("", possible_moves(state))]
    while True:
        title, moves = opened[-1]
        groups = menu(moves, len(opened) - 1)
        first_menu = len(opened) == 1
        # The last line of the first menu isn't a move : it only shows something
        chosen = ask(title, [name for name, _group in groups] + [CHARACTER_LINE] * first_menu, state, back=not first_menu)
        print()
        if chosen is None:
            opened.pop()
            continue
        if chosen == len(groups):
            print(sheet(state) + "\n")
            continue
        name, group = groups[chosen]
        if len(group[0].menu) < len(opened):
            return group[0]
        opened.append((name.removesuffix("..."), group))

def clear_screen() -> None:
    """Clears the terminal (nothing if the output isn't one, ex : a file)."""
    if sys.stdout.isatty():
        print("\033[2J\033[H", end="")

def play(state) -> None:
    """Plays a run until its end, or until the player quits."""
    shown = 0
    while not state.is_over:
        clear_screen()
        print(header(state))
        # What happened since the last move, right above the choices
        for lines in (state.log[shown:], situation_lines(state)):
            if lines:
                print("\n" + "\n".join(lines))
        shown = len(state.log)
        print()
        choose(state).play(state)
    clear_screen()
    print("\n".join(state.log[shown:]))
    print(f"\n{'=' * 78}\nTHE END : {state.end_reason} ({len(state.completed_mysteries)} mysteries solved)\n{sheet(state)}")

def main(arguments:list[str]|None = None) -> None:
    """Reads the options, creates the game, and plays it."""
    parser = argparse.ArgumentParser(description="Plays a run in the terminal.")
    parser.add_argument("--seed", type=int, default=None, help="the same seed gives the same run (default : random)")
    parser.add_argument("--character", default=None, help="name of the character (default : the one of the game)")
    parser.add_argument("--background", default=None, help="name of the background (default : none)")
    parser.add_argument("--difficulty", default=None, help="name of the difficulty (default : the one of the game)")
    parser.add_argument("--god", default=None, help="name of the Old God of the run (default : drawn at random)")
    games = parser.add_mutually_exclusive_group()
    games.add_argument("--data", choices=DATA, default=None, help="data to play with : real (the local gamedata) or sample (default : real "
                       "if there is a local gamedata, otherwise sample)")
    games.add_argument("--game", default=None, help="any other module with a function new_game(seed)")
    options = parser.parse_args(arguments)
    module = options.game or DATA[options.data or ("real" if importlib.util.find_spec("gamedata") else "sample")]
    try:
        game = importlib.import_module(module)
    except ModuleNotFoundError as error:
        parser.error(f"no game found : {error}")
    if not hasattr(game, "new_game"):
        parser.error(f"{module} has no function new_game (did you mean --data real, or --game {module}.game ?)")
    seed = options.seed if options.seed is not None else random.randrange(10**6)
    # Only the options given : a game doesn't have to know them
    chosen = {name: value for name, value in (("character", options.character), ("background", options.background),
                                                     ("difficulty", options.difficulty), ("god", options.god)) if value}
    try:
        state = game.new_game(seed, **chosen)
    except KeyError as error:
        parser.error(f"the game doesn't know {error}")
    except TypeError:
        parser.error(f"this game has no option {', '.join('--' + name for name in chosen)}")
    print(f"Data : {next((name for name, path in DATA.items() if path == module), module)}\nSeed : {seed}")
    try:
        play(state)
    except (EOFError, KeyboardInterrupt):
        print(f"\nRun left. To play it again : python src/cli.py --seed {seed}" + "".join(
            f' --{name} "{value}"' for name, value in (*chosen.items(), ("data", options.data), ("game", options.game)) if value))

if __name__ == "__main__":
    main()
