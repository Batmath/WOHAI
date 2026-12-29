from environment import event
from environment.enemies import Enemy
from environment.status import ConditionsUnmet
from environment.types import BLACK_MARKET, StatName, ThreatLevel
from collections.abc import Callable
import copy

MAX_ACTIVE_SUB_LOCATIONS = 2
"""Number of sub-locations of a location that can be active at once, when City Planning applies to it."""


class Location():
    """
    A place of the game the player can go to.

    A location can hold both a pool of events (drawn when the location is investigated) and a list of
    fixed actions the player can pick directly (ex : resting at home, entering a special area).
    Ex : home is a location with ``investigable=False`` and only actions, a regular location has events
    and possibly some actions on top.

    :param events: Events that can happen at this location. Defaults to a new empty list.
    :type events: list[:class:`environment.event.Event`] | None, optional

    :param ennemies: Enemies that can be met at this location. Defaults to a new empty list.
    :type ennemies: list[:class:`environment.enemies.Enemy`] | None, optional

    :param actions: Actions the player can pick at this location. Each action can have a cost and a condition
        (see :class:`environment.event.Choice`). If they depend on the state of the run (ex : one action per injury at a
        doctor), a function receiving the game state and returning them can be given instead of a list. Defaults to a new
        empty list.
    :type actions: list[:class:`environment.event.Choice`] | Callable | None, optional

    :param investigable: Indicates if the location can be investigated (i.e. if events can be drawn there).
        Defaults to True.
    :type investigable: bool, optional

    :param threat: Threat level of the location at the start of a run : it makes its skill checks harder, its losses of Stamina
        and Reason bigger, and its investigations more costly (see :meth:`environment.gamestate.GameState.threat`). A run can
        change it. Defaults to ``ThreatLevel.SAFE``.
    :type threat: :class:`environment.types.ThreatLevel`, optional

    :param name: Name of the location, shown to the player (ex : ``"Hospital"``). Defaults to an empty string.
    :type name: str, optional

    :param can_rest: Indicates if the character can rest at this location. False in the special areas of some
        mysteries. Defaults to True.
    :type can_rest: bool, optional

    :param has_storage: Indicates if the storage can be reached from this location (ex : the home of the character).
        Defaults to False.
    :type has_storage: bool, optional

    :param sub_locations: Locations inside this one (ex : the library of the school, or the 9 tiles of a mansion).
        Defaults to a new empty list.
    :type sub_locations: list[:class:`Location`] | None, optional

    :param default_sub_locations: Sub-locations active at the start of a run, among ``sub_locations``, when only
        :data:`MAX_ACTIVE_SUB_LOCATIONS` of them can be active at once (City Planning). Those active now are
        in the game state (see :meth:`environment.gamestate.GameState.active_sub_locations`). None if all of them are
        always active (ex : the tiles of a mansion). Defaults to None.
    :type default_sub_locations: list[:class:`Location`] | None, optional

    :param enclosed: Indicates if, when a mystery sends the player to search this location, the player is shut inside
        it : only its sub-locations can be investigated until what is searched for is found (ex : a mansion of 3x3
        tiles). Defaults to False.
    :type enclosed: bool, optional

    :param single_visit: Indicates if this location can only be investigated once during a mystery (ex : a tile of the
        mansion). Defaults to False.
    :type single_visit: bool, optional

    :param visit_cost: What visiting the location costs, each time (ex : +4% Doom for the shop, +1% for the police
        station). It is paid by :meth:`environment.gamestate.GameState.visit`. The cost of an action picked once inside
        is the cost of its :class:`environment.event.Choice`. Defaults to a new empty list (free).
    :type visit_cost: list[:class:`environment.modifiers.Impact`] | None, optional

    :param single_action: Indicates if a visit is for one action : the character can't leave before doing one, and leaves by
        itself after it (ex : the home of the city, to rest or to prepare). Defaults to False.
    :type single_action: bool, optional

    :param action_required: Indicates if the character can't leave before doing at least one action, but can do several (ex :
        a library). Defaults to False.
    :type action_required: bool, optional

    :raises TypeError: If ``events``, ``ennemies``, ``actions``, ``sub_locations`` or ``visit_cost`` is neither a list
        nor None
    :raises ValueError: If the location is enclosed but has no sub-location
    :raises ValueError: If ``default_sub_locations`` has more than :data:`MAX_ACTIVE_SUB_LOCATIONS` locations, or one that
        isn't in ``sub_locations``
    :raises TypeError: If ``threat`` isn't a :class:`environment.types.ThreatLevel`
    """

    def __init__(self, events:list[event.Event]|None = None, ennemies:list[Enemy]|None = None,
                 actions:list[event.Choice]|Callable|None = None, investigable:bool = True, threat:ThreatLevel = ThreatLevel.SAFE,
                 name:str = "", can_rest:bool = True, has_storage:bool = False, sub_locations:list|None = None,
                 enclosed:bool = False, single_visit:bool = False, visit_cost:list|None = None,
                 default_sub_locations:list|None = None, single_action:bool = False,
                 action_required:bool = False):
        for arg_name, value in (("events", events), ("ennemies", ennemies), ("actions", actions),
                                ("sub_locations", sub_locations), ("visit_cost", visit_cost)):
            if value is not None and not isinstance(value, list) and not (arg_name == "actions" and callable(value)):
                raise TypeError(f"Location error : {arg_name} must be a list or None, not {type(value).__name__}")
        if not isinstance(threat, ThreatLevel):
            raise TypeError(f"Location error : threat must be a ThreatLevel, not {threat!r}")
        self.events = events if events is not None else []
        self.ennemies = ennemies if ennemies is not None else []
        self.actions = actions if actions is not None else []
        self.investigable = investigable
        self.name = name
        self.can_rest = can_rest
        self.has_storage = has_storage
        self.sub_locations = list(sub_locations or [])
        # The location each sub-location is in, None for a location of the city
        self.parent:Location|None = None
        for sub_location in self.sub_locations:
            sub_location.parent = self
        self.default_sub_locations = None if default_sub_locations is None else list(default_sub_locations)
        if default_sub_locations is not None:
            if len(default_sub_locations) > MAX_ACTIVE_SUB_LOCATIONS:
                raise ValueError(f"Location error : at most {MAX_ACTIVE_SUB_LOCATIONS} sub-locations of \"{name}\" can be active")
            if any(sub_location not in self.sub_locations for sub_location in default_sub_locations):
                raise ValueError(f"Location error : a default sub-location of \"{name}\" isn't one of its sub-locations")
        if enclosed and not self.sub_locations:
            raise ValueError(f"Location error : \"{name}\" is enclosed, so it needs sub-locations")
        self.enclosed = enclosed
        self.single_visit = single_visit
        self.single_action = single_action
        self.action_required = action_required
        self.visit_cost = list(visit_cost or [])
        self.threat = threat

    def on_visit(self, state) -> None:
        """What happens when the character enters the location, once the visit is paid (see
        :meth:`environment.gamestate.GameState.visit`). Nothing here : a subclass can redefine it (ex : a shop drawing its
        offer).

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`
        """

    def _check_inside(self, state) -> None:
        """:raises ConditionsUnmet: If the character isn't at this location"""
        if state.location is not self:
            raise ConditionsUnmet(f"The character isn't in \"{self.name}\"")

    def available_actions(self, state) -> list[event.Choice]:
        """Returns the actions of the location that the player can currently pick.

        :param state: The current game state, given to each action's condition
        :return: The actions whose condition is met (or that have no condition)
        :rtype: list[:class:`environment.event.Choice`]
        """
        actions = self.actions(state) if callable(self.actions) else self.actions
        return [action for action in actions if action.condition_met(state)]
        

    def available_events(self, state) -> list[event.Event]:
        """Returns the events that can currently happen at the location : its own events and the global ones (see
        :class:`environment.gamestate.GameState`), kept if :meth:`environment.event.Event.can_happen`.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: list[:class:`environment.event.Event`]
        """
        return [event for event in self.events + state.global_events if event.can_happen(state)]

    def draw_event(self, state) -> event.Event|None:
        """Draws one of the available events (see :meth:`available_events`), each with the same chance, with
        ``state.event_rng``.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :return: The event drawn, None if no event can happen
        :rtype: :class:`environment.event.Event` | None
        """
        # TODO : To check in the game : the weight of the events, and if an event can happen twice in the same run.
        available = self.available_events(state)
        return state.event_rng.choice(available) if available else None

class ShopLocation(Location):
    """
    A shop. The rules of the game are :

    - the offer is drawn again at each visit, and can be drawn again for some Doom (:meth:`reroll`) ;
    - buying an item of the offer makes the character leave the shop (:meth:`buy`), but not buying a surprise discount item
      (:meth:`buy_discount`) ;
    - one more item is drawn, but it is hidden : it only appears in :meth:`visible_offer` for a character that has a status
      with the tag :data:`environment.types.BLACK_MARKET` (ex : a perk).

    The shop itself never changes, since it is shared between the runs : the offer of a run is in its game state. The items
    of the stock are models, and the player receives a copy of them.

    The prices can be modified by the statuses (see :meth:`environment.gamestate.GameState.price`), ex : a town status
    raising all of them.

    :param stock: Items the shop can offer, each with its price in funds.
    :type stock: list[tuple[:class:`environment.items.Item`, int]]

    :param offer_size: Number of items offered at once, without the hidden one. Defaults to 5.
    :type offer_size: int, optional

    :param discount_items: Items that can be bought as "discount items", one drawn at random each time. None or empty if
        the shop has none. Defaults to none.
    :type discount_items: list[:class:`environment.items.Item`], optional

    :param discount_price: Price of a discount item. Defaults to 1.
    :type discount_price: int, optional

    :param name: Name of the shop. Defaults to an empty string.
    :type name: str, optional

    :param visit_cost: What entering the shop costs (see :class:`Location`). Defaults to none.
    :type visit_cost: list[:class:`environment.modifiers.Impact`], optional

    :param reroll_doom: Doom added when the offer is drawn again. None if it can't be (ex : a vending machine). Defaults
        to 3.
    :type reroll_doom: int, optional

    :param hidden_item: Indicates if the shop has the additional hidden item. Defaults to True.
    :type hidden_item: bool, optional

    :param actions: What can be done there besides buying (see :class:`Location`). Defaults to none.
    :type actions: list[:class:`environment.event.Choice`], optional

    :raises ValueError: If a price is negative, or if ``offer_size`` isn't positive
    """

    def __init__(self, stock:list, offer_size:int = 5, discount_items:list|None = None, discount_price:int = 1,
                 name:str = "", visit_cost:list|None = None, reroll_doom:int|None = 3, hidden_item:bool = True,
                 actions:list|None = None):
        super().__init__(name=name, visit_cost=visit_cost, investigable=False, actions=actions)
        if offer_size <= 0:
            raise ValueError(f"ShopLocation error : offer_size must be positive, not {offer_size}")
        if any(price < 0 for _, price in stock) or discount_price < 0:
            raise ValueError("ShopLocation error : a price can't be negative")
        self.stock = list(stock)
        self.offer_size = offer_size
        self.discount_items = list(discount_items or [])
        self.discount_price = discount_price
        self.reroll_doom = reroll_doom
        self.hidden_item = hidden_item

    def on_visit(self, state) -> None:
        """Draws a new offer : it changes at each visit, even if nothing was bought."""
        self._draw_offer(state)

    def _draw_offer(self, state) -> None:
        """Draws the offer in the game state, without the same item twice. The hidden item is always drawn, whether the
        character can see it or not, and is the last one.
        """
        size = self.offer_size + (1 if self.hidden_item else 0)
        state.shop_offer = state.shop_rng.sample(self.stock, min(size, len(self.stock)))

    def visible_offer(self, state) -> list:
        """Returns the items the character can see, with their current prices. It is the only offer to show, to a player or
        to a model : the hidden item isn't in it unless the character can see it.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :rtype: list[tuple[:class:`environment.items.Item`, int]]

        :raises ConditionsUnmet: If the character isn't in the shop
        """
        self._check_inside(state)
        offer = state.shop_offer if state.has_tag(BLACK_MARKET) else state.shop_offer[:self.offer_size]
        return [(item, state.price(item, price, "buy")) for item, price in offer]

    def buy(self, state, item) -> None:
        """Buys an item of the offer. The character then leaves the shop : it goes back to the location the shop is in.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :param item: The item, as given by :meth:`visible_offer`
        :type item: :class:`environment.items.Item`

        :raises ValueError: If the item isn't in the visible offer
        :raises ConditionsUnmet: If the character isn't in the shop, or hasn't enough funds
        """
        price = next((price for offered, price in self.visible_offer(state) if offered is item), None)
        if price is None:
            raise ValueError(f"\"{item.name}\" isn't offered by \"{self.name}\"")
        state.pay(price, f"Buys {item.name}")
        bought = copy.deepcopy(item)
        state.gain(bought)
        state.announce_buy(bought)
        state.location = self.parent
        state.check_stats()

    def buy_discount(self, state):
        """Buys a discount item, drawn at random : the player doesn't know it before paying. There is no limit.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :return: The item gained
        :rtype: :class:`environment.items.Item`

        :raises ConditionsUnmet: If the character isn't in the shop or hasn't enough funds, or if the shop has no discount
            items
        """
        self._check_inside(state)
        if not self.discount_items:
            raise ConditionsUnmet(f"\"{self.name}\" has no discount items")
        item = copy.deepcopy(state.shop_rng.choice(self.discount_items))
        state.pay(state.price(item, self.discount_price, "buy"), f"Buys a discount item : {item.name}")
        state.gain(item)
        state.announce_buy(item)
        return item

    def reroll(self, state) -> None:
        """Draws the offer again, for ``reroll_doom`` Doom, then checks the end of the run.

        :param state: The current game state
        :type state: :class:`environment.gamestate.GameState`

        :raises ConditionsUnmet: If the character isn't in the shop, or if its offer can't be drawn again
        """
        self._check_inside(state)
        if self.reroll_doom is None:
            raise ConditionsUnmet(f"The offer of \"{self.name}\" can't be drawn again")
        state.log.append(f"Rerolls the offer (+{self.reroll_doom} DOOM)")
        state.change_stat(StatName.DOOM, self.reroll_doom, "reroll")
        self._draw_offer(state)
        state.check_stats()
