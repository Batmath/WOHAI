"""
Moves : everything the player can do now, as a list to choose from. It is the only door to play the game, for a person in a
terminal as well as for a model : both choose in the same list, so neither can do something the rules forbid.

How the list is made :

- A run is always in exactly one situation, called a screen (ex : a battle, the choices of an event, a shop). The current
  one isn't stored anywhere : it is deduced from the game state (ex : ``state.battle`` isn't None), so it can't be wrong.
- :data:`SCREENS` gives the screens by priority, each with its condition and the function listing its moves. The first one
  whose condition is met is the current screen. Adding a screen only means adding a line there and writing its function.

A move never shows what the player can't see (ex : the hidden item of a shop, the secret ritual).
"""
from collections.abc import Callable
from dataclasses import dataclass, field

from environment.conditions import Spell
from environment.event import CheckedChoice, Choice
from environment.location import MAX_ACTIVE_SUB_LOCATIONS, ShopLocation
from environment.modifiers import with_changes
from environment.status import Usable
from environment.types import SHOWS_CHECKS, StatName


@dataclass(frozen=True)
class Move:
    """
    Something the player can do now. Ex : ``Move("Investigate Forest", lambda state: state.investigate(forest))``.

    :param text: Text shown to the player. Two moves of the same list never have the same text, except in an event.
    :type text: str

    :param play: Function that does it. It receives the game state.
    :type play: :data:`environment.types.Effect`

    :param menu: Where the move is, for a screen showing few things at once : the titles of the menus to open one after the
        other to find it. Ex : ``("Items", "Bandage")`` for using a bandage. Empty if it is shown directly. Defaults to ().
    :type menu: tuple[str, ...], optional

    :param kind: What sort of move it is, for a model : ``"queue"``, ``"take back"``, ``"play turn"``, ``"target"``, ``"use"``,
        ``"cast"``, ``"throw"``, ``"equip"``, ``"sell"``, ``"discard"``, ``"store"``, ``"take"``, ``"buy"``, ``"buy discount"``,
        ``"reroll"``, ``"choice"`` (in an event), ``"action"`` (of a location), ``"go on"``, ``"go to"``, ``"investigate"``,
        ``"leave"``, ``"start mystery"``, ``"start level up"``, ``"level up"``, ``"enable"``, ``"disable"`` or
        ``"confirm planning"``. Defaults to an empty string.
    :type kind: str, optional

    :param subject: The object the move is about (ex : the combat action queued, the item used, the place to go to), so that a
        model can read what the text doesn't tell. A tuple (perk, stat) for a level up. None if there is none, or if the player
        doesn't know it (ex : a discount item). Defaults to None.
    :type subject: object, optional
    """
    text: str
    play: Callable
    menu: tuple[str, ...] = ()
    kind: str = ""
    subject: object = field(default=None, compare=False)


# --- What several screens have in common ---

def _call(method:str, *args) -> Callable:
    """Returns a function calling a method of the game state with these arguments."""
    return lambda state: getattr(state, method)(*args)

def known_impacts(choice) -> list:
    """Returns the changes the player knows before picking a choice : its cost, and its outcome if the choice tells it.

    :param choice: The choice
    :type choice: :class:`environment.event.Choice`

    :rtype: list[:class:`environment.modifiers.Impact`]
    """
    if not choice.tells_outcome:
        return choice.cost
    # What every outcome has : a choice with two outcomes doesn't tell which one it will be
    first, *others = [outcome.impacts for outcome in choice.outcomes]
    return choice.cost + [impact for impact in first if all(impact in impacts for impacts in others)]

def known_check(choice, state) -> StatName|None:
    """Returns the stat checked by a choice if the player knows it : something of the character has to tell it (see
    :data:`environment.types.SHOWS_CHECKS`).

    :param choice: The choice
    :type choice: :class:`environment.event.Choice`

    :param state: The current game state
    :type state: :class:`environment.gamestate.GameState`

    :return: The stat, None if the choice has no check or if the player doesn't know it
    :rtype: :class:`environment.types.StatName` | None
    """
    return choice.skill_check if isinstance(choice, CheckedChoice) and state.has_tag(SHOWS_CHECKS) else None

def choice_text(choice, state) -> str:
    """Returns the text of a choice with what the player knows about it : the stat checked (see :func:`known_check`), and the
    cost. Ex : ``Force the door [STR] (-1 STA)``.

    :param choice: The choice
    :type choice: :class:`environment.event.Choice`

    :param state: The current game state
    :type state: :class:`environment.gamestate.GameState`

    :rtype: str
    """
    stat = known_check(choice, state)
    checked = f" [{stat.value}]" if stat is not None else ""
    return with_changes(choice.text + checked, known_impacts(choice))

def _menu_of(state, obj) -> tuple[str, ...]:
    """Returns the menu of an object of the character : its kind, then its name."""
    character = state.character
    for title, objects in (("Spells", character.spells), ("Allies", character.allies), ("Effects", character.effects)):
        if any(obj is other for other in objects):
            return (title, obj.name)
    return ("Items", obj.name)

def _use_text(obj) -> str:
    """Returns the text for using an object : a spell is cast, for some Reason."""
    if isinstance(obj, Spell):
        return f"Cast {obj.name}" + (f" (-{obj.reason_cost} REA)" if obj.reason_cost else "")
    return f"Use {obj.name}"

def _use_kind(obj) -> str:
    """Returns the kind of the move using an object : a spell is cast."""
    return "cast" if isinstance(obj, Spell) else "use"

def item_moves(state) -> list[Move]:
    """Lists what can be done with the items, spells, allies and effects of the character, outside of a battle.

    :rtype: list[:class:`Move`]
    """
    character = state.character
    usable = character.equipped_items() + character.inventory + character.spells + character.allies + [
        effect for effect in character.effects if isinstance(effect, Usable)]
    moves = [Move(_use_text(obj), _call("use", obj), _menu_of(state, obj), _use_kind(obj), obj) for obj in usable if state.can_use(obj)]
    moves += [Move(f"Equip {item.name}", _call("equip", item), ("Items", item.name), "equip", item)
              for item in character.inventory if state.can_equip(item)]
    items = character.equipped_items() + character.inventory
    moves += [Move(f"Sell {item.name} (+{item.sell_price} FND)", _call("sell", item), ("Items", item.name), "sell", item)
              for item in items if state.can_sell(item)]
    moves += [Move(f"Discard {obj.name}", _call("discard", obj), _menu_of(state, obj), "discard", obj)
              for obj in items + character.spells + character.allies + character.effects if state.can_discard(obj)]
    return moves

def storage_moves(state) -> list[Move]:
    """Lists the items that can be moved between the inventory and the storage, if the storage can be reached from here.

    :rtype: list[:class:`Move`]
    """
    if state.location is None or not state.location.has_storage:
        return []
    character = state.character
    moves = [Move(f"Store {item.name}", _call("store", item), ("Storage",), "store", item)
             for item in character.inventory]
    if not character.inventory_is_full:
        moves += [Move(f"Take {item.name}", _call("take", item), ("Storage",), "take", item)
                  for item in character.storage]
    return moves

def action_moves(state) -> list[Move]:
    """Lists the actions of the current location (ex : resting, healing an injury).

    :rtype: list[:class:`Move`]
    """
    if state.location is None:
        return []
    return [Move(choice_text(choice, state), _call("act", choice), getattr(choice, "menu", ()), "action", choice)
            for choice in state.location.available_actions(state)]


# --- The screens ---

def battle_moves(state) -> list[Move]:
    """Lists the moves of a battle : queueing an action, taking the last one back, choosing the target, playing the turn,
    and what takes no time (using, equipping and throwing).

    :rtype: list[:class:`Move`]
    """
    battle, character = state.battle, state.character
    moves = [Move("Play the turn", lambda state: state.battle.play_turn(state), kind="play turn")]
    moves += [Move(f"Queue {action.name} ({action.time_needed(state)})",
                   lambda state, action=action: state.battle.queue_action(state, action), (action.category.value.capitalize(),),
                   "queue", action)
              for action in battle.available_actions(state) if battle.can_queue(state, action)]
    if battle.queue:
        moves.append(Move(f"Take back {battle.queue[-1].name}",
                          lambda state: state.battle.unqueue_action(len(state.battle.queue) - 1),
                          kind="take back", subject=battle.queue[-1]))
    moves += [Move(f"Target {enemy.name} ({number})", lambda state, enemy=enemy: state.battle.choose_target(enemy),
                   ("Target",), "target", enemy)
              for number, enemy in enumerate(battle.enemies, start=1)
              if not enemy.is_defeated and enemy is not battle.target]
    items = character.equipped_items() + character.inventory
    moves += [Move(_use_text(obj), _call("use", obj), (_menu_of(state, obj)[0],), _use_kind(obj), obj)
              for obj in items + character.spells + character.allies if state.can_use(obj)]
    moves += [Move(f"Equip {item.name}", _call("equip", item), ("Items",), "equip", item)
              for item in character.inventory if state.can_equip(item)]
    moves += [Move(f"Throw {item.name} ({state.thrown_damage(item)})", _call("throw", item), ("Throw",), "throw", item)
              for item in items if state.can_throw(item)]
    moves += [Move(f"Send {ally.name} against the enemy", _call("send_ally", ally), ("Allies",), "send", ally) for ally in character.allies]
    return moves

def level_up_moves(state) -> list[Move]:
    """Lists the moves of a level up : a perk with a stat, or other perks.

    :rtype: list[:class:`Move`]
    """
    return [Move(f"{perk.name if perk is not None else 'No perk'}, +{gain} {stat.value}", _call("level_up", perk, stat),
                 (perk.name,) if perk is not None else (), "level up", (perk, stat))
            for perk in state.offered_perks or [None] for stat, gain in state.level_up_gains.items()
            ] + [Move("Other perks (+4 DOOM)", _call("reroll_perks"), kind="reroll")]

def event_moves(state) -> list[Move]:
    """Lists the choices of the scene shown that aren't locked. If they all are, the player can only go on.

    :rtype: list[:class:`Move`]
    """
    def go_on(state):
        state.scene = None
    choices = state.scene.available_choices(state)
    return [Move(choice_text(choice, state), _call("pick", choice), kind="choice", subject=choice) for choice in choices] or [
        Move("Go on", go_on, kind="go on")]

def city_planning_moves(state) -> list[Move]:
    """Lists the sub-locations that can be enabled or disabled, and the confirmation.

    :rtype: list[:class:`Move`]
    """
    moves = [Move("Confirm the city planning", _call("close_city_planning"), kind="confirm planning")]
    for location in state.planned_locations():
        active = state.active_sub_locations(location)
        moves += [Move(f"Disable {place.name}", _call("toggle_sub_location", place), (location.name,), "disable", place)
                  for place in active]
        if len(active) < MAX_ACTIVE_SUB_LOCATIONS:
            moves += [Move(f"Enable {place.name}", _call("toggle_sub_location", place), (location.name,), "enable", place)
                      for place in location.sub_locations if place not in active]
    return moves

def place_moves(state) -> list[Move]:
    """Lists the moves inside a place that isn't investigated, like a shop, a doctor or the home of the city : what it offers,
    what the character can do with what it has, and leaving (unless it has to do something there first, see
    ``single_action`` and ``action_required`` in :class:`environment.location.Location`).

    :rtype: list[:class:`Move`]
    """
    place, funds = state.location, state.character.funds
    actions = action_moves(state)
    stuck = actions and (place.single_action or (place.action_required and not state.acted_here))
    leave = [] if stuck else [Move(f"Leave {place.name}", _call("leave"), kind="leave", subject=place)]
    moves = leave + actions
    if isinstance(place, ShopLocation):
        moves += [Move(f"Buy {item.name} ({price} FND)", lambda state, item=item: state.location.buy(state, item), ("Buy",),
                       "buy", item)
                  for item, price in place.visible_offer(state) if price <= funds]
        # The player knows the price of the discount items, but not which one is sold
        prices = [state.price(item, place.discount_price, "buy") for item in place.discount_items]
        if prices and max(prices) <= funds:
            moves.append(Move("Buy a discount item", lambda state: state.location.buy_discount(state), ("Buy",),
                              "buy discount"))
        if place.reroll_doom is not None:
            moves.append(Move(f"Other items (+{place.reroll_doom} DOOM)", lambda state: state.location.reroll(state),
                              kind="reroll", subject=place))
    return moves + storage_moves(state) + item_moves(state)

def _threat_text(state, place) -> str:
    """Returns the threat level of a location to show the player, if it isn't safe, and if it is forbidden, with the Doom it adds
    to an investigation. Ex : `` [dangerous]``, `` [doomed, +1 DOOM]``, `` [forbidden, +2 DOOM]``."""
    level, extra = state.threat(place), state.investigation_doom(place)
    told = [level.name.lower()] if level else []
    if state.location_doom.get(place.name):
        told.append("forbidden")
    if extra:
        told.append(f"+{extra} DOOM")
    return f" [{', '.join(told)}]" if told else ""

def _place_menu(place) -> tuple[str, ...]:
    """Returns the menu of a place to go to : each location has its own, with its sub-locations."""
    return (place.parent.name if place.parent is not None and not place.parent.enclosed else place.name,)

def town_moves(state) -> list[Move]:
    """Lists the moves when nothing else is in progress : choosing a mystery if there is none, otherwise the places to go to,
    then the actions of the current location, leveling up, and what the character can do with what it has.

    :rtype: list[:class:`Move`]
    """
    if state.mystery is None:
        moves = [Move(f"Start {mystery.name}", _call("set_mystery", mystery), ("Choose a mystery",), "start mystery", mystery)
                 for mystery in state.remaining_mysteries()]
        if state.can_reroll_mysteries():
            moves.append(Move("Other mysteries", _call("reroll_mysteries"), ("Choose a mystery",), "reroll"))
    else:
        moves = [Move(with_changes(f"Investigate {place.name}{_threat_text(state, place)}", place.visit_cost), _call("investigate", place),
                      _place_menu(place), "investigate", place)
                 if place.investigable else
                 Move(with_changes(f"Go to {place.name}", place.visit_cost), _call("visit", place), _place_menu(place), "go to", place)
                 for place in state.reachable_locations()]
    if state.character.can_level_up():
        moves.append(Move("Level up", _call("start_level_up"), kind="start level up"))
    return moves + action_moves(state) + storage_moves(state) + item_moves(state)


SCREENS = (
    ("battle", lambda state: state.battle is not None, battle_moves),
    ("level up", lambda state: state.offered_perks is not None, level_up_moves),
    ("event", lambda state: state.scene is not None and not state.scene.is_leaf, event_moves),
    ("city planning", lambda state: state.city_planning_open and bool(state.planned_locations()), city_planning_moves),
    ("place", lambda state: state.is_inside_a_place(), place_moves),
    ("town", lambda state: True, town_moves),
)
"""The screens, from the first to check to the last : their name, their condition, and the function listing their moves."""


def current_screen(state) -> str|None:
    """Returns the name of the current screen (see :data:`SCREENS`), None once the run is over.

    :param state: The current game state
    :type state: :class:`environment.gamestate.GameState`

    :rtype: str | None
    """
    if state.is_over:
        return None
    return next(name for name, is_current, _moves in SCREENS if is_current(state))

def possible_moves(state) -> list[Move]:
    """Returns everything the player can do now. Playing one of the moves changes the game state, so the list has to be asked
    again after each move.

    :param state: The current game state
    :type state: :class:`environment.gamestate.GameState`

    :return: The moves of the current screen. Empty only once the run is over
    :rtype: list[:class:`Move`]
    """
    screen = current_screen(state)
    if screen is None:
        return []
    moves = next(list_moves for name, _is_current, list_moves in SCREENS if name == screen)(state)
    if screen == "event":
        return moves
    # Two identical objects give the same move : it is only listed once
    return list({move.text: move for move in reversed(moves)}.values())[::-1]
