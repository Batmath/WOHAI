from environment import event
from environment.enemies import Enemy
import random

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
        (see :class:`environment.event.Choice`). Defaults to a new empty list.
    :type actions: list[:class:`environment.event.Choice`] | None, optional

    :param investigable: Indicates if the location can be investigated (i.e. if events can be drawn there).
        Defaults to True.
    :type investigable: bool, optional

    :param check_modifier: Amount added to the 1d12 roll of every skill check made during an event at this location.
        Dangerous locations add +1 or +2, which makes their checks harder (see
        :func:`environment.event.skill_check_passes`). Defaults to 0.
    :type check_modifier: int, optional

    :param name: Name of the location, shown to the player (ex : ``"Hospital"``). Defaults to an empty string.
    :type name: str, optional

    :param can_rest: Indicates if the character can rest at this location. False in the special areas of some
        mysteries. Defaults to True.
    :type can_rest: bool, optional

    :param has_storage: Indicates if the storage can be reached from this location. False in the special areas of some
        mysteries. Defaults to True.
    :type has_storage: bool, optional

    :param sub_locations: Locations inside this one (ex : the library of the school, or the 9 tiles of a mansion).
        Defaults to a new empty list.
    :type sub_locations: list[:class:`Location`] | None, optional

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

    :raises TypeError: If ``events``, ``ennemies``, ``actions``, ``sub_locations`` or ``visit_cost`` is neither a list
        nor None
    :raises ValueError: If the location is enclosed but has no sub-location
    :raises ValueError: If ``check_modifier`` is negative
    """

    def __init__(self, events:list[event.Event]|None = None, ennemies:list[Enemy]|None = None,
                 actions:list[event.Choice]|None = None, investigable:bool = True, check_modifier:int = 0,
                 name:str = "", can_rest:bool = True, has_storage:bool = True, sub_locations:list|None = None,
                 enclosed:bool = False, single_visit:bool = False, visit_cost:list|None = None):
        for arg_name, value in (("events", events), ("ennemies", ennemies), ("actions", actions),
                                ("sub_locations", sub_locations), ("visit_cost", visit_cost)):
            if value is not None and not isinstance(value, list):
                raise TypeError(f"Location error : {arg_name} must be a list or None, not {type(value).__name__}")
        if check_modifier < 0:
            raise ValueError(f"Location error : check_modifier can't be negative, ( current value : {check_modifier})")
        self.events = events if events is not None else []
        self.ennemies = ennemies if ennemies is not None else []
        self.actions = actions if actions is not None else []
        self.investigable = investigable
        self.name = name
        self.can_rest = can_rest
        self.has_storage = has_storage
        self.sub_locations = list(sub_locations or [])
        if enclosed and not self.sub_locations:
            raise ValueError(f"Location error : \"{name}\" is enclosed, so it needs sub-locations")
        self.enclosed = enclosed
        self.single_visit = single_visit
        self.visit_cost = list(visit_cost or [])
        self.check_modifier = check_modifier

    def available_actions(self, state) -> list[event.Choice]:
        """Returns the actions of the location that the player can currently pick.

        :param state: The current game state, given to each action's condition
        :return: The actions whose condition is met (or that have no condition)
        :rtype: list[:class:`environment.event.Choice`]
        """
        return [action for action in self.actions if action.condition_met(state)]
        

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
    A shop : a location where the player can buy one item among those offered.

    The offer is drawn from the stock of the shop by :meth:`restock`, with the random generator given (ex : the shop
    generator of the game state), so that the same seed gives the same offers. The items of the stock are models : the
    player buys a copy of them (see :func:`environment.modifiers.object_change`), so a price or a purchase never changes
    them.

    :param stock: Items the shop can offer, each with its price in funds.
    :type stock: list[tuple[:class:`environment.items.Item`, int]]

    :param offer_size: Number of items offered at once. Defaults to 5.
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

    :raises ValueError: If a price is negative, or if ``offer_size`` isn't positive
    """
    # TODO : Buying, rerolling the offer (+3% Doom) and the difficulty raising the prices, with the game state.
    # TODO : The Yakuza Card also removes the [ILLICIT] tag of the items (they can then be sold).

    def __init__(self, stock:list, offer_size:int = 5, discount_items:list|None = None, discount_price:int = 1,
                 name:str = "", visit_cost:list|None = None):
        super().__init__(name=name, visit_cost=visit_cost)
        if offer_size <= 0:
            raise ValueError(f"ShopLocation error : offer_size must be positive, not {offer_size}")
        if any(price < 0 for _, price in stock) or discount_price < 0:
            raise ValueError("ShopLocation error : a price can't be negative")
        self.stock = list(stock)
        self.offer_size = offer_size
        self.discount_items = list(discount_items or [])
        self.discount_price = discount_price
        self.offer:list = []

    def restock(self, rng:random.Random, yakuza_card:bool = False) -> list:
        """Draws a new offer from the stock, without the same item twice. With the Yakuza Card (perk), one more item is
        offered.

        :param rng: Random generator used for the draw
        :type rng: random.Random

        :param yakuza_card: Indicates whether the player has the Yakuza Card. Defaults to False.
        :type yakuza_card: bool, optional

        :return: The new offer, also stored in ``offer`` : the items with their prices
        :rtype: list[tuple[:class:`environment.items.Item`, int]]
        """
        size = min(self.offer_size + (1 if yakuza_card else 0), len(self.stock))
        self.offer = rng.sample(self.stock, size)
        return self.offer

    def draw_discount_item(self, rng:random.Random):
        """Draws the discount item bought this time, with its price. It doesn't change the item itself.

        :param rng: Random generator used for the draw
        :type rng: random.Random

        :return: The item and its price, or None if the shop has no discount items
        :rtype: tuple[:class:`environment.items.Item`, int] | None
        """
        if not self.discount_items:
            return None
        return rng.choice(self.discount_items), self.discount_price
