#TODO : Add tests for the Stats class.

from environment.conditions import Ally, Background, Curse, Injury, Perk, Spell
from environment.items import Item
from environment.passives import InventoryBonus, MaxStatBonus, MaxStatOverride, MaxStatPercentBonus, Passive, StatBonus
from environment.status import Status, Usable
from environment.types import STATS_WITH_MAXIMUM, Gender, PassiveScope, StatName, Stats, Trigger

BASE_LEVEL_UP_EXP = 100
"""Experience needed to level up for most characters."""

MAX_DOOM = 100
"""Highest value of Doom : the run is over when it is reached."""

BASE_INVENTORY_SIZE = 4
"""Number of places in the inventory of a character, before any bonus (ex : a backpack)."""

SLOTS = ("A", "B", "C")
"""Equipment slots of every character : A (weapons), B (tools, ex : a flashlight or a backpack) and C (trinkets)."""

STATUS_LISTS = {Injury: "injuries", Curse: "curses", Spell: "spells", Ally: "allies", Perk: "perks",
                Status: "effects"}
"""List of the character in which each kind of status goes. The items aren't here : they have their own rule, since they
can be equipped, in the inventory or in the storage."""


class NonValidStat(Exception):
    pass

class ItemError(Exception):
    pass

class Character():
    """
    This is a conceptual class representation of the player's entity inside of a run in the game World of Horror.
    It contains the informations about the player, his stats, and his items, as well as information on his status
    inside the game.

    The stats given are copied twice : ``current_stats`` holds the stats as they change during the run, and
    ``brut_stats`` keeps the stats given at the creation of the character. Changing the :class:`environment.types.Stats`
    object given afterwards doesn't change the character.

    Stamina and Reason also have a maximum (see :data:`environment.types.STATS_WITH_MAXIMUM`) : the value in
    ``brut_stats``, changed by the passive effects (see :meth:`max_stat`). A change for the whole run is a status that is
    never removed.

    The passive effects of the character's items and statuses (see :mod:`environment.passives`) are never applied to its
    own values. Their totals are stored apart, and rebuilt from scratch each time what the character has changes : there
    is nothing to undo, and reading a value (:meth:`stat`, :meth:`max_stat`, :attr:`inventory_size`) is immediate.
    For this reason, the lists and the slots can be read freely, but have to be changed through the methods
    (:meth:`add`, :meth:`remove`, :meth:`equip`...), never directly. The lists given at the creation are copied.

    :param stats: Stats of the character at its creation.
    :type stats: :class:`environment.types.Stats`

    :param bullets: Number of bullets possessed by the character. Bullets are consumable items used with firearms.
        Defaults to 0.
    :type bullets: int, optional

    :param cigarettes: Number of cigarettes possessed by the character. Cigarettes are consumable items the character
        can use to gain a temporary bonus (which then turns into a malus). Defaults to 0.
    :type cigarettes: int, optional

    :param allies: Allies possessed by the character. These allies can be used in combat or during the game for
        different buffs/debuffs. Defaults to a new empty list.
    :type allies: list[:class:`environment.conditions.Ally`], optional

    :param curses: Curses affecting the character. Curses are mystic debuffs that can most of the time be removed.
        The character can receive these in combat or during investigation phases. Defaults to a new empty list.
    :type curses: list[:class:`environment.conditions.Curse`], optional

    :param injuries: Injuries the character is suffering from. Injuries are debuffs that the character can receive
        while in combat or during investigation phases. Defaults to a new empty list.
    :type injuries: list[:class:`environment.conditions.Injury`], optional

    :param perks: Perks possessed by the character. Perks are buffs and/or new skills that can be obtained while
        leveling up. Defaults to a new empty list.
    :type perks: list[:class:`environment.conditions.Perk`], optional

    :param slots: Starting equipment of the character : each key is one of the slots of :data:`SLOTS` and its value
        the item equipped there. The slots not given are empty. Every character has the same slots (A, B and C).
        Defaults to no equipment.
    :type slots: dict[str, :class:`environment.items.Item`], optional

    :param spells: Spells possessed by the character. These spells can be used in combat or during the game for
        different buffs/debuffs. Defaults to a new empty list.
    :type spells: list[:class:`environment.conditions.Spell`], optional

    :param storage: Storage of the character. It contains items (weapons, equipment...) that aren't carried.
        Defaults to a new empty list.
    :type storage: list[:class:`environment.items.Item`], optional

    :param inventory: Inventory of the character. It contains the items carried (weapons, equipment...), some of
        them can be equipped. Defaults to a new empty list.
    :type inventory: list[:class:`environment.items.Item`], optional

    :param id: Identifier of the character, to which events and perks can be specific. None if it has none.
        Defaults to None.
    :type id: int | str, optional

    :raises ItemError: If ``slots`` has a key that isn't one of :data:`SLOTS`, or an item put in a slot it doesn't go in
    :param exp: Experience of the character. It is spent to level up (see :meth:`can_level_up`) and in some events.
        Defaults to 0.
    :type exp: int, optional

    :param funds: Money of the character. Defaults to 0.
    :type funds: int, optional

    :param level: Level of the character. Defaults to 1.
    :type level: int, optional

    :param level_up_exp: Experience needed to level up for this character (ex : 140 for one character instead of
        :data:`BASE_LEVEL_UP_EXP`). It can be changed directly during the run. Defaults to :data:`BASE_LEVEL_UP_EXP`.
    :type level_up_exp: int, optional

    :param background: Background of the character, chosen at the start of the run (see
        :class:`environment.conditions.Background`). None if it has none. Defaults to None.
    :type background: :class:`environment.conditions.Background`, optional

    :param effects: Other statuses of the character, that are none of the kinds above (ex : what a spell leaves for some
        time, a treatment received from a doctor). Defaults to a new empty list.
    :type effects: list[:class:`environment.status.Status`], optional

    :param gender: Gender of the character, which some enemies treat differently. None if it doesn't matter.
        Defaults to None.
    :type gender: :class:`environment.types.Gender`, optional

    :param faith: Faith of the character, a number that can be negative. What it does is written in the statuses of the
        character, whose conditions can read it. None for a character that doesn't have this stat. Defaults to None.
    :type faith: int, optional

    :raises ValueError: If ``bullets``, ``cigarettes``, ``exp`` or ``funds`` is negative, or if ``level`` or
        ``level_up_exp`` isn't positive
    """

    def __init__(self,stats:Stats, bullets:int=0, cigarettes:int=0, allies:list = None, curses:list = None,
                injuries:list = None, perks:list = None, slots:dict = None, spells:list = None, storage:list = None, inventory:list = None,
                id:int|str|None = None, exp:int = 0, funds:int = 0, level:int = 1, level_up_exp:int = BASE_LEVEL_UP_EXP,
                gender:Gender|None = None, background:Background|None = None, effects:list = None,
                faith:int|None = None) -> None:
        self.id = id
        self._faith = faith
        self.current_stats = Stats(**vars(stats))
        self.brut_stats = Stats(**vars(stats))
        self.slots = {slot: None for slot in SLOTS}
        for slot, item in (slots or {}).items():
            if slot not in SLOTS:
                raise ItemError(f"\"{slot}\" isn't an equipment slot (slots : {', '.join(SLOTS)})")
            if item is not None and item.slot != slot:
                raise ItemError(f"\"{item.name}\" goes in the slot \"{item.slot}\", not in \"{slot}\"")
            self.slots[slot] = item
        self.bullets = bullets
        self._exp = self.total_exp_gained = 0
        self.exp = exp
        self.funds = funds
        if level <= 0 or level_up_exp <= 0:
            raise ValueError(f"Character error : level and level_up_exp must be positive, not {level} and {level_up_exp}")
        self.level = level
        self.level_up_exp = level_up_exp
        self.gender = gender
        self.background = background
        self.cigarettes = cigarettes
        self.allies = list(allies or [])
        self.curses = list(curses or [])
        self.injuries = list(injuries or [])
        self.perks = list(perks or [])
        self.effects = list(effects or [])
        self.spells = list(spells or [])
        self.inventory = list(inventory or [])
        self.storage = list(storage or [])
        self._refresh()
        # What the character starts with can lower a maximum (ex : a background giving -3 max Stamina)
        self.cap_stats_to_max()

    @property
    def bullets(self) -> int:
        """Number of bullets possessed by the character. Every new value is checked before being stored.

        :raises ValueError: If the new number of bullets is negative
        :rtype: int
        """
        return self._bullets

    @bullets.setter
    def bullets(self, n:int) -> None:
        if n < 0:
            raise ValueError(f"Character error : the number of bullets can't be negative, not {n}")
        self._bullets = n

    @property
    def cigarettes(self) -> int:
        """Number of cigarettes possessed by the character. Every new value is checked before being stored.

        :raises ValueError: If the new number of cigarettes is negative
        :rtype: int
        """
        return self._cigarettes

    @cigarettes.setter
    def cigarettes(self, n:int) -> None:
        if n < 0:
            raise ValueError(f"Character error : the number of cigarettes can't be negative, not {n}")
        self._cigarettes = n

    @property
    def exp(self) -> int:
        """Experience of the character, used as a currency : spent to level up and in some events. Every new value is
        checked before being stored.

        Every change is also counted in ``total_exp_gained``, gain or loss, except what a level costs (see :meth:`level_up`).

        :raises ValueError: If the new experience is negative
        :rtype: int
        """
        return self._exp

    @exp.setter
    def exp(self, n:int) -> None:
        if n < 0:
            raise ValueError(f"Character error : the experience can't be negative, not {n}")
        self.total_exp_gained += n - self._exp
        self._exp = n

    @property
    def funds(self) -> int:
        """Money of the character. Every new value is checked before being stored.

        :raises ValueError: If the new amount of funds is negative
        :rtype: int
        """
        return self._funds

    @funds.setter
    def funds(self, n:int) -> None:
        if n < 0:
            raise ValueError(f"Character error : the funds can't be negative, not {n}")
        self._funds = n

    @property
    def faith(self) -> int|None:
        """Faith of the character, None if it doesn't have this stat. The bonuses that depend on it are read again each time
        it changes.

        :rtype: int | None
        """
        return self._faith

    @faith.setter
    def faith(self, n:int|None) -> None:
        self._faith = n
        self._on_change()

    def can_level_up(self) -> bool:
        """Checks if the character has enough experience to level up, so that the option can be offered to the player
        (leveling up is never forced, and can be done later).

        :rtype: bool
        """
        return self.exp >= self.level_up_exp

    def level_up(self) -> None:
        """Spends the experience of a level and gains this level. ``total_exp_gained`` doesn't change : the experience is spent, not
        lost.

        :raises ValueError: If the character doesn't have enough experience
        """
        if not self.can_level_up():
            raise ValueError(f"Character error : a level needs {self.level_up_exp} experience, not {self.exp}")
        self._exp -= self.level_up_exp
        self.level += 1

    def is_empty_slot(self, slot):
        """Checks if a specific slot of the character is empty.

        :param slot: char indicating the slot that has to be checked (ex : "A", "B", "C")
        :type slot: str

        :return: True if no item is equipped in the slot ``slot``, False otherwise
        :rtype: bool

        :raises ItemError: If ``slot`` isn't one of the character's slots
        """
        if slot not in self.slots:
            raise ItemError(f"The character has no slot \"{slot}\" (slots : {', '.join(self.slots)})")
        return self.slots[slot] is None

    def equipped_items(self) -> list:
        """Returns the items currently equipped, in the order of the slots (empty slots are skipped).

        :return: The equipped items
        :rtype: list[:class:`environment.items.Item`]
        """
        return [item for item in self.slots.values() if item is not None]

    def active_statuses(self) -> list:
        """Returns everything whose passive effects and rules currently count : the equipped items, the items of the
        inventory whose scope is :attr:`environment.types.PassiveScope.CARRIED`, and every injury, curse, spell, ally,
        perk and effect, and the background. The items of the storage never count.

        :return: The active items and statuses
        :rtype: list[:class:`environment.status.Status`]
        """
        carried = [item for item in self.inventory if item.passive_scope == PassiveScope.CARRIED]
        background = [self.background] if self.background is not None else []
        return (self.equipped_items() + carried + self.injuries + self.curses + self.spells + self.allies + self.perks
                + self.effects + background)

    def has_tag(self, tag:str) -> bool:
        """Checks if an active status of the character (see :meth:`active_statuses`) has a tag.

        :param tag: The tag looked for (ex : :data:`environment.types.BLACK_MARKET`)
        :type tag: str

        :rtype: bool
        """
        return any(tag in status.tags for status in self.active_statuses())

    def _refresh(self) -> None:
        """Rebuilds what is stored about the active statuses : the totals of their passive effects, and which of them
        react to each trigger. New containers are created each time, so that one being looped over never changes.
        """
        active = self.active_statuses()
        self._active_ids = {id(status) for status in active}
        self._stat_bonus, self._max_bonus, self._max_override = {}, {}, {}
        self._inventory_bonus = 0
        self._reacting = {}
        for status in active:
            for passive in status.passives:
                if isinstance(passive, (StatBonus, MaxStatBonus)) and not passive.counts(self):
                    continue
                if isinstance(passive, StatBonus):
                    self._stat_bonus[passive.stat] = self._stat_bonus.get(passive.stat, 0) + passive.amount
                elif isinstance(passive, MaxStatBonus):
                    self._max_bonus[passive.stat] = self._max_bonus.get(passive.stat, 0) + passive.amount
                elif isinstance(passive, MaxStatPercentBonus):
                    # int() drops the decimals : -10% of 17 removes 1, not 1.7
                    change = int(getattr(self.brut_stats, passive.stat.value) * passive.percent / 100)
                    self._max_bonus[passive.stat] = self._max_bonus.get(passive.stat, 0) + change
                elif isinstance(passive, MaxStatOverride):
                    self._max_override[passive.stat] = min(passive.value, self._max_override.get(passive.stat, passive.value))
                elif isinstance(passive, InventoryBonus):
                    self._inventory_bonus += passive.places
            for trigger in status.rules_by_trigger:
                self._reacting.setdefault(trigger, []).append(status)

    def __setstate__(self, attributes:dict) -> None:
        """Restores a copied character (``copy.deepcopy``). What :meth:`_refresh` stores designates the objects of the
        original, so it is rebuilt for the copy.
        """
        self.__dict__.update(attributes)
        self._refresh()

    def _on_change(self) -> None:
        """Called after an active status is gained or lost : rebuilds the totals, then sends the overflow of the
        inventory to the storage and lowers the stats to their maximum.
        """
        self._refresh()
        self.send_overflow_to_storage()
        self.cap_stats_to_max()

    def react_to(self, trigger:Trigger, state) -> None:
        """Makes every active status that has a rule for ``trigger`` react (see
        :meth:`environment.status.Triggerable.react_to`). It is meant to be called by the game state.

        A reaction can add or remove statuses. The statuses that react are those active when the trigger happens :
        one added meanwhile doesn't react this time, and one removed before its turn doesn't react.

        :param trigger: The moment of the game that is happening
        :type trigger: :class:`environment.types.Trigger`

        :param state: The current game state, given to the conditions and effects of the rules
        :type state: :class:`environment.gamestate.GameState`
        """
        for status in tuple(self._reacting.get(trigger, ())):
            if id(status) in self._active_ids:
                status.react_to(trigger, state)

    def owned(self) -> list:
        """Returns every item and status the character has, wherever it is : equipped, inventory, storage, then the
        lists of statuses.

        :rtype: list[:class:`environment.status.Status`]
        """
        lists = [self.inventory, self.storage] + [getattr(self, name) for name in STATUS_LISTS.values()]
        return self.equipped_items() + [owned for place in lists for owned in place]

    def has(self, obj) -> bool:
        """Checks if the character has an object, wherever it is (equipped, inventory, storage or status lists).

        :param obj: The item or status looked for
        :type obj: :class:`environment.status.Status`

        :rtype: bool
        """
        return any(obj is owned for owned in self.owned())

    def _status_list(self, obj) -> list:
        """Returns the list in which a status goes, according to its class (see :data:`STATUS_LISTS`).

        :raises TypeError: If the object isn't one of these kinds of status
        """
        for kind, name in STATUS_LISTS.items():
            # A plain Status is an effect (Usable if the player can use it), but a background or any other subclass isn't
            if type(obj) in (Status, Usable) if kind is Status else isinstance(obj, kind):
                return getattr(self, name)
        raise TypeError(f"Character error : a {type(obj).__name__} can't be added to or removed from a character")

    def add(self, obj) -> None:
        """Gives an item or a status to the character. Its class decides where it goes : an item (or a weapon, which is
        an item) goes through :meth:`add_item`, any other status goes to its list (see :data:`STATUS_LISTS`).

        :param obj: The object given
        :type obj: :class:`environment.status.Status`

        :raises TypeError: If the object isn't an item or one of the kinds of :data:`STATUS_LISTS`
        :raises ValueError: If the character already has this very object (two identical objects are accepted), or if it
            is an instant perk
        """
        if isinstance(obj, Item):
            self.add_item(obj)
            return
        target = self._status_list(obj)
        if isinstance(obj, Perk) and obj.instant:
            raise ValueError(f"\"{obj.name}\" is an instant perk : its gain_impacts are applied, but it isn't stored")
        if self.has(obj):
            raise ValueError(f"The character already has this object : \"{obj.name}\"")
        target.append(obj)
        self._on_change()

    def remove(self, obj) -> None:
        """Takes an item or a status away from the character, wherever it is. It is only the bookkeeping : the discard
        condition and effect are handled by the game state.

        :param obj: The object taken away
        :type obj: :class:`environment.status.Status`

        :raises TypeError: If the object isn't an item or one of the kinds of :data:`STATUS_LISTS`
        :raises ValueError: If the character doesn't have the object
        """
        places = (self.inventory, self.storage) if isinstance(obj, Item) else (self._status_list(obj),)
        if not self.has(obj):
            raise ValueError(f"The character doesn't have this object : \"{obj.name}\"")
        was_active = id(obj) in self._active_ids
        for place in places:
            place[:] = [owned for owned in place if owned is not obj]
        for slot, item in self.slots.items():
            if item is obj:
                self.slots[slot] = None
        if was_active:
            self._on_change()

    def active_passives(self, kind:type[Passive] = Passive) -> list[Passive]:
        """Returns the passive effects that currently count for the character :

        - those of every equipped item ;
        - those of the items in the inventory whose ``passive_scope`` is :attr:`environment.types.PassiveScope.CARRIED`
          (ex : a statuette giving +1 KNW just by being carried) ;
        - those of every other status of the character : injuries, curses, spells, allies and perks
          (ex : an injury lowering the maximum Stamina by 10%).

        The items in the storage aren't carried, so their passive effects never count.

        :param kind: Kind of passive effect to keep (ex : :class:`environment.passives.StatBonus`). Defaults to
            :class:`environment.passives.Passive`, which keeps every kind.
        :type kind: type[:class:`environment.passives.Passive`], optional

        :return: The passive effects of that kind : first those of the equipped items (in the order of the slots), then
            those of the carried items (in the order of the inventory), then those of the other statuses
        :rtype: list[:class:`environment.passives.Passive`]
        """
        return [passive for source in self.active_statuses() for passive in source.passives if isinstance(passive, kind)]

    def stat(self, name:StatName) -> int:
        """Returns the value of a stat that counts in the game : the character's own value (``current_stats``) plus the
        :class:`environment.passives.StatBonus` of every active item and status (see :meth:`active_statuses`).

        Ex : with STR 7 and an equipped item giving +1 STR, ``stat(StatName.STR)`` returns 8.

        :param name: The stat to read
        :type name: :class:`environment.types.StatName`

        :return: The value of the stat, bonuses included
        :rtype: int
        """
        own = getattr(self.current_stats, name.value)
        return own + self._stat_bonus.get(name, 0)

    def max_stat(self, name:StatName) -> int:
        """Returns the maximum of a stat that counts in the game, passive effects included.

        It is the value at the start of the run (``brut_stats``), plus :

        - each flat bonus (:class:`environment.passives.MaxStatBonus`) ;
        - each percentage (:class:`environment.passives.MaxStatPercentBonus`), always of the value at the start of the
          run. Each one is rounded down separately : -10% of 17 removes 1 (not 1.7), which gives 16.

        There is no floor : the maximum can go to 0 or below, which kills the character at the next check (see
        :meth:`environment.gamestate.GameState.check_stats`).

        If a status fixes the maximum (:class:`environment.passives.MaxStatOverride`), all of this is ignored and the
        fixed value is returned (the lowest one if there are several).

        Ex : 17 STA at the start, an item giving -4 max STA, two injuries giving -10% max STA each :
        17 - 4 - 1 - 1 = 11.

        :param name: The stat whose maximum is read : Stamina or Reason
        :type name: :class:`environment.types.StatName`

        :return: The maximum of the stat, passive effects included
        :rtype: int

        :raises NonValidStat: If the stat has no maximum (see :data:`environment.types.STATS_WITH_MAXIMUM`)
        """
        if name not in STATS_WITH_MAXIMUM:
            raise NonValidStat(f"{name.value} has no maximum (only {', '.join(sorted(s.value for s in STATS_WITH_MAXIMUM))} do)")
        if name in self._max_override:
            return self._max_override[name]
        return getattr(self.brut_stats, name.value) + self._max_bonus.get(name, 0)

    def change_stat(self, name:StatName, amount:int) -> None:
        """Changes the current value of a stat. Every change of a current stat should go through this method.

        Stamina and Reason can't go above their maximum (see :meth:`max_stat`). There is no floor : they can go below 0
        (ex : in Last Stand). Doom stays between 0 and :data:`MAX_DOOM`. It only changes the value : triggers and death are handled by the game state.

        :param name: The stat to change
        :type name: :class:`environment.types.StatName`

        :param amount: Amount added to the stat (negative to remove)
        :type amount: int
        """
        value = getattr(self.current_stats, name.value) + amount
        if name in STATS_WITH_MAXIMUM:
            value = min(value, self.max_stat(name))
        elif name == StatName.DOOM:
            value = min(max(value, 0), MAX_DOOM)
        setattr(self.current_stats, name.value, value)

    def cap_stats_to_max(self) -> None:
        """Lowers the current Stamina and Reason to their maximum if they are above it.

        It has to be called after anything that can lower a maximum (ex : equipping an item lowering the maximum
        Stamina) : the current value lost this way doesn't come back if the maximum goes up again.
        """
        for name in STATS_WITH_MAXIMUM:
            maximum = self.max_stat(name)
            if getattr(self.current_stats, name.value) > maximum:
                setattr(self.current_stats, name.value, maximum)

    @property
    def inventory_size(self) -> int:
        """Number of places in the inventory : :data:`BASE_INVENTORY_SIZE` plus the
        :class:`environment.passives.InventoryBonus` of every active item and status (ex : a backpack).

        :rtype: int
        """
        return BASE_INVENTORY_SIZE + self._inventory_bonus

    def equip(self, item):
        """Equips an item of the inventory in its slot (see :attr:`environment.items.Item.slot`).

        The item leaves the inventory. If another item was already equipped in that slot, it goes back to the
        inventory, at the place of the item equipped. If the new item lowers a maximum below the current value,
        the current value is lowered to it (see :meth:`cap_stats_to_max`).

        If the item that goes back to the inventory gave inventory places (ex : a backpack), the inventory can end up
        with more items than places : the last items of the inventory then go to the storage
        (see :meth:`send_overflow_to_storage`).

        :param item: Item of the inventory to equip
        :type item: :class:`environment.items.Item`

        :raises ItemError: If the item can't be equipped, if its slot isn't one of the character's slots, or if the
            item isn't in the inventory
        """
        if not item.is_equippable:
            raise ItemError(f"\"{item.name}\" can't be equipped")
        if item.slot not in self.slots:
            raise ItemError(f"\"{item.name}\" goes in the slot \"{item.slot}\", which the character doesn't have")
        if item not in self.inventory:
            raise ItemError(f"\"{item.name}\" isn't in the inventory")

        inv_index = self.inventory.index(item)
        previous_item = self.slots[item.slot]
        if previous_item is None:
            self.inventory.pop(inv_index)
        else:
            # The previous item takes the place of the equipped one in the inventory
            self.inventory[inv_index] = previous_item
        self.slots[item.slot] = item
        # The items can change a maximum (ex : a mask giving -4 max Stamina) or the inventory places (ex : a backpack)
        self._on_change()

    @property
    def inventory_is_full(self) -> bool:
        """Checks if every place of the inventory is taken (see :attr:`inventory_size`).

        :return: True if the inventory has no free place, False otherwise
        :rtype: bool
        """
        return len(self.inventory) >= self.inventory_size

    def add_item(self, item) -> bool:
        """Gives an item to the character : it goes to the inventory if there is a free place, otherwise to the
        storage (the storage has no limit).

        :param item: The item given
        :type item: :class:`environment.items.Item`

        :return: True if the item went to the inventory, False if it went to the storage
        :rtype: bool

        :raises ValueError: If the character already has this very item (two identical items are accepted)
        """
        if self.has(item):
            raise ValueError(f"The character already has this object : \"{item.name}\"")
        if self.inventory_is_full:
            self.storage.append(item)
            return False
        self.inventory.append(item)
        self._carried_changed(item)
        return True

    def _carried_changed(self, item) -> None:
        """Called after an item enters or leaves the inventory : only a ``CARRIED`` item changes what is active."""
        if item.passive_scope == PassiveScope.CARRIED:
            self._on_change()

    def send_overflow_to_storage(self) -> None:
        """Sends the last items of the inventory to the storage while the inventory holds more items than its places
        (ex : after a backpack is unequipped).
        """
        # TODO : Which items the game sends to the storage in this case isn't documented (the last ones are assumed).
        while len(self.inventory) > self.inventory_size:
            item = self.inventory.pop()
            self.storage.append(item)
            if item.passive_scope == PassiveScope.CARRIED:
                self._refresh()

    def send_storage(self,item):
        # TODO : Change or add another Error to be more explicit than "ItemError"
        """Sends an item from the character's inventory to its storage.

        :param item: Item of the inventory to send to the storage
        :type item: :class:`environment.items.Item`

        :raises ItemError: If the item isn't in the inventory
        """
        if item not in self.inventory:
            raise ItemError(f"\"{item.name}\" isn't in the inventory")
        self.inventory.remove(item)
        self.storage.append(item)
        self._carried_changed(item)

    def transfer_to_inventory(self, item):
        """Sends an item from the character's storage to its inventory.

        :param item: Item of the storage to send to the inventory
        :type item: :class:`environment.items.Item`

        :raises ItemError: If the item isn't in the storage, or if the inventory is full
        """
        if item not in self.storage:
            raise ItemError(f"\"{item.name}\" isn't in the storage")
        if self.inventory_is_full:
            raise ItemError(f"\"{item.name}\" can't go to the inventory : it is full ({self.inventory_size} places)")
        self.storage.remove(item)
        self.inventory.append(item)
        self._carried_changed(item)

if __name__ == "__main__" :
    stats = Stats(7,8,5,9,6,3,4,21)
    test = Character(stats)
