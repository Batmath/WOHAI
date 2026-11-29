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

    :raises TypeError: If ``events``, ``ennemies`` or ``actions`` is neither a list nor None
    :raises ValueError: If ``check_modifier`` is negative
    """

    def __init__(self, events:list[event.Event]|None = None, ennemies:list[Enemy]|None = None,
                 actions:list[event.Choice]|None = None, investigable:bool = True, check_modifier:int = 0):
        for arg_name, value in (("events", events), ("ennemies", ennemies), ("actions", actions)):
            if value is not None and not isinstance(value, list):
                raise TypeError(f"Location error : {arg_name} must be a list or None, not {type(value).__name__}")
        if check_modifier < 0:
            raise ValueError(f"Location error : check_modifier can't be negative, ( current value : {check_modifier})")
        self.events = events if events is not None else []
        self.ennemies = ennemies if ennemies is not None else []
        self.actions = actions if actions is not None else []
        self.investigable = investigable
        self.check_modifier = check_modifier
        self.accessibleEvents = []

    def available_actions(self, state) -> list[event.Choice]:
        """Returns the actions of the location that the player can currently pick.

        :param state: The current game state, given to each action's condition
        :return: The actions whose condition is met (or that have no condition)
        :rtype: list[:class:`environment.event.Choice`]
        """
        return [action for action in self.actions if action.is_available(state)]
        
    def getEvents(self):
        """Returns the list of events that are attached to the location.

        :return: The events of the location
        :rtype: list[:class:`environment.event.Event`]
        """
        return self.events
    
    def getEnnemies(self):
        """Returns the list of enemies that are attached to the location.

        :return: The enemies of the location
        :rtype: list[:class:`environment.enemies.Enemy`]
        """
        return self.ennemies

    def resetAccessibleEvents(self):
        """Resets the list of accessible events (useful when changing mysteries, as there are mystery-specific events).
        """
        self.accessibleEvents = []

    def getAccessibleEvents(self, mystery, character):
        """Computes the events accessible at the location for the current mystery and character, and stores
        them in ``accessibleEvents``.

        An event is accessible if it isn't specific to a mystery or a character, or if it is specific to the
        given mystery and/or the given character.

        :param mystery: The current mystery
        :type mystery: Any object with an ``id`` attribute

        :param character: The current character
        :type character: Any object with an ``id`` attribute
        """
        self.resetAccessibleEvents()
        res = []
        for event in self.events:
            mystery_ok = event.specific_mystery is None or event.specific_mystery == mystery.id
            character_ok = event.specific_character is None or event.specific_character == character.id
            if mystery_ok and character_ok:
                res.append(event)
        self.accessibleEvents = res

class ShopLocation(Location):

    def __init__(self, availableItems, seed, discountItems, n_items):
        super().__init__()
        self.availableItems = availableItems
        self.seed = seed
        self.discountItems = discountItems
        self.n_items = n_items
        self.purchasableItems = self.pickItems(self.n_items)
        
    def pickItems(self, n, yakuzaCard = False, discount = False):
        """Picks a random list of items for the shop, taking into account the presence of discount items,
        as well as the possession of a Yakuza Card (perk that can be obtained by the player).

        :param n: Number of items to pick
        :type n: int

        :param yakuzaCard: Indicates whether the player has the Yakuza Card. Defaults to False.
        :type yakuzaCard: bool, optional

        :param discount: Indicates whether there are discount items. Defaults to False.
        :type discount: bool, optional

        :return: A random list of items
        :rtype: list[:class:`environment.items.Item`]
        """
        random.seed(self.seed)
        discount_item = []
        if discount:
            discount_item = random.choices(self.discountItems, k = 1)
            discount_item[0].setPrice(1)
        if yakuzaCard:
            return(random.choices(self.availableItems, k = n+1))
        else:
            return(random.choices(self.availableItems, k = n+1))
    
    def getPurchasableItems(self):
        """Returns the list of items that can be bought in the shop.

        :return: The purchasable items
        :rtype: list[:class:`environment.items.Item`]
        """
        return self.purchasableItems