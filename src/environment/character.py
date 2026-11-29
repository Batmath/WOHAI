#TODO : Add tests for the Stats class.
#TODO : Need do distinguish active traits (which are sorted by triggers) from lists of perks/spells/statuses... (Decide how to use that)
#TODO : Method to add or remove statuses, effects. Etc.
#TODO : Method to use objects
#TODO : Method to use an object
#TODO : Method to discard an ally
#TODO : Method to use an ally
#TODO : Enforce inventory_size when an item is added to the inventory (overflow to the storage)

from environment.passives import InventoryBonus, MaxStatBonus, MaxStatPercentBonus, Passive, StatBonus
from environment.types import STATS_WITH_MAXIMUM, PassiveScope, StatName, Stats

BASE_INVENTORY_SIZE = 4
"""Number of places in the inventory of a character, before any bonus (ex : a backpack)."""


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

    Stamina and Reason also have a maximum (see :data:`environment.types.STATS_WITH_MAXIMUM`). ``max_stats`` holds the
    character's own maximums, which start at the stats given and can change for good (ex : a spell costing 1 max
    Stamina). The maximum that counts, passive effects included, is given by :meth:`max_stat`.

    The passive effects of the character's items and statuses (see :mod:`environment.passives`) are never applied to the
    character : the values that count in the game are computed when needed, from the character's own values and what
    it has (see :meth:`active_passives`).
    Ex : :meth:`stat` for a stat (used by skill checks), :attr:`inventory_size` for the number of inventory places.

    :param stats: Stats of the character at its creation.
    :type stats: :class:`environment.types.Stats`

    :param bullets: Number of bullets possessed by the character. Bullets are consumable items used with firearms.
        Defaults to 0.
    :type bullets: int, optional

    :param cigarettes: Number of cigarettes possessed by the character. Cigarettes are consumable items the character
        can use to gain a temporary bonus (which then turns into a malus). Defaults to 0.
    :type cigarettes: int, optional

    :param in_combat: Indicates if the character is currently in combat. Defaults to False.
    :type in_combat: bool, optional

    :param is_dead: Indicates if the character is dead. Defaults to False.
    :type is_dead: bool, optional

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
    :type perks: list, optional

    :param slots: Equipment slots of the character. Each key is a slot ("A", "B", "C") and its value the item
        equipped there, or None if the slot is empty. Defaults to three empty slots A, B and C.
    :type slots: dict[str, :class:`environment.items.Item` | None], optional

    :param spells: Spells possessed by the character. These spells can be used in combat or during the game for
        different buffs/debuffs. Defaults to a new empty list.
    :type spells: list[:class:`environment.conditions.Spell`], optional

    :param storage: Storage of the character. It contains items (weapons, equipment...) that aren't carried.
        Defaults to a new empty list.
    :type storage: list[:class:`environment.items.Item`], optional

    :param inventory: Inventory of the character. It contains the items carried (weapons, equipment...), some of
        them can be equipped. Defaults to a new empty list.
    :type inventory: list[:class:`environment.items.Item`], optional
    """

    def __init__(self,stats:Stats, bullets:int=0, cigarettes:int=0, in_combat:bool = False, is_dead:bool = False, allies:list = None, curses:list = None,
                injuries:list = None, perks:list = None, slots:dict = None, spells:list = None, storage:list = None, inventory:list = None) -> None:
        self.current_stats = Stats(**vars(stats))
        self.brut_stats = Stats(**vars(stats))
        self.max_stats = {stat: getattr(stats, stat.value) for stat in STATS_WITH_MAXIMUM}
        self.slots = slots if slots is not None else {"A" : None, "B" : None, "C" : None}
        self.bullets = bullets
        self.cigarettes = cigarettes
        self.allies = allies if allies is not None else []
        self.curses = curses if curses is not None else []
        self.injuries = injuries if injuries is not None else []
        self.perks = perks if perks is not None else []
        self.spells = spells if spells is not None else []
        self.inventory = inventory if inventory is not None else []
        self.storage = storage if storage is not None else []
        self.in_combat = in_combat
        self.is_dead = is_dead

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
        carried = [item for item in self.inventory if item.passive_scope == PassiveScope.CARRIED]
        sources = self.equipped_items() + carried + self.injuries + self.curses + self.spells + self.allies + self.perks
        return [passive for source in sources for passive in source.passives if isinstance(passive, kind)]

    def stat(self, name:StatName) -> int:
        """Returns the value of a stat that counts in the game : the character's own value (``current_stats``) plus the
        :class:`environment.passives.StatBonus` of every equipped item.

        The value is computed at each call and never stored, so equipping or unequipping an item changes it directly,
        with nothing to undo. Ex : with STR 7 and an equipped item giving +1 STR, ``stat(StatName.STR)`` returns 8.

        :param name: The stat to read
        :type name: :class:`environment.types.StatName`

        :return: The value of the stat, bonuses included
        :rtype: int
        """
        own = getattr(self.current_stats, name.value)
        return own + sum(bonus.amount for bonus in self.active_passives(StatBonus) if bonus.stat == name)

    def max_stat(self, name:StatName) -> int:
        """Returns the maximum of a stat that counts in the game, passive effects included.

        The order of calculation is :

        1. the character's own maximum (``max_stats``) ;
        2. plus the flat bonuses (:class:`environment.passives.MaxStatBonus`) ;
        3. then the sum of the percentages (:class:`environment.passives.MaxStatPercentBonus`) applied to that total,
           rounded down. The result is never below 1.

        Ex : own max STA 10, an item giving -4 max STA, two injuries giving -10% max STA each :
        (10 - 4) x (100 - 20) / 100 = 4.8, rounded down to 4.

        :param name: The stat whose maximum is read : Stamina or Reason
        :type name: :class:`environment.types.StatName`

        :return: The maximum of the stat, passive effects included
        :rtype: int

        :raises NonValidStat: If the stat has no maximum (see :data:`environment.types.STATS_WITH_MAXIMUM`)
        """
        # TODO : The order of calculation, the stacking of the percentages (summed, not multiplied), the rounding and
        #        the floor of 1 aren't documented anywhere : they have to be checked in the game.
        if name not in STATS_WITH_MAXIMUM:
            raise NonValidStat(f"{name.value} has no maximum (only {', '.join(sorted(s.value for s in STATS_WITH_MAXIMUM))} do)")
        flat = self.max_stats[name] + sum(bonus.amount for bonus in self.active_passives(MaxStatBonus) if bonus.stat == name)
        percent = sum(bonus.percent for bonus in self.active_passives(MaxStatPercentBonus) if bonus.stat == name)
        return max(1, flat * (100 + percent) // 100)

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
        :class:`environment.passives.InventoryBonus` of every equipped item (ex : a backpack).

        It is computed at each read, like :meth:`stat`.

        :rtype: int
        """
        return BASE_INVENTORY_SIZE + sum(bonus.places for bonus in self.active_passives(InventoryBonus))

    def equip(self, item):
        """Equips an item of the inventory in its slot (see :attr:`environment.items.Item.slot`).

        The item leaves the inventory. If another item was already equipped in that slot, it goes back to the
        inventory, at the place of the item equipped. The stat bonuses of the items need no change here : they are
        computed by :meth:`stat` from the items equipped. If the new item lowers a maximum below the current value,
        the current value is lowered to it (see :meth:`cap_stats_to_max`).

        :param item: Item of the inventory to equip
        :type item: :class:`environment.items.Item`

        :raises ItemError: If the item can't be equipped, if its slot isn't one of the character's slots, or if the
            item isn't in the inventory
        """
        # TODO : If inventory size is added, it needs to be modified here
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
        # The new item can lower the maximum Stamina or Reason (ex : a mask giving -4 max Stamina)
        self.cap_stats_to_max()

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

    def transfer_to_inventory(self, item):
        """Sends an item from the character's storage to its inventory.

        :param item: Item of the storage to send to the inventory
        :type item: :class:`environment.items.Item`

        :raises ItemError: If the item isn't in the storage
        """
        if item not in self.storage:
            raise ItemError(f"\"{item.name}\" isn't in the storage")
        self.storage.remove(item)
        self.inventory.append(item)

if __name__ == "__main__" :
    stats = Stats(7,8,5,9,6,3,4,21)
    test = Character(stats)
