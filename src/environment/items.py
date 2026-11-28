from typing import Callable

from environment.status import Status
from environment.types import WEAPON_STATS, StatName

class Item(Status):
    """
    This is a conceptual class representation of an item the character can own in the game World of Horror.
    It is stored in the character's inventory or storage, and can be equipped, used, thrown or sold
    depending on its attributes.

    For now, the logic is the following. An item stores its effect (an :class:`environment.modifiers.EffectModifier`
    if complicated, or a :class:`environment.modifiers.Modifier`), which is applied once when the item is equipped and
    unapplied when it is unequipped. If other effects are applied when the item is discarded, they are stored in
    ``discard_effect`` (in addition to the effect modifiers).

    :param name: Name of the item.
    :type name: str

    :param effect: Effect applied when the item is equipped. Defaults to None.
    :type effect: Callable, optional

    :param effect_condition: Condition that has to be met for ``effect`` to be applied. Defaults to None.
    :type effect_condition: Callable, optional

    :param discard_condition: Condition that has to be met for the item to be discarded. Defaults to None.
    :type discard_condition: Callable, optional

    :param discard_effect: Effect applied when the item is discarded. Defaults to None.
    :type discard_effect: Callable, optional

    :param use_condition: Condition that has to be met for the item to be used. Defaults to None.
    :type use_condition: Callable, optional

    :param use_effect: Effect applied when the item is used. Defaults to None.
    :type use_effect: Callable, optional

    :param sell_price: Selling price of the item. ``None`` if the item cannot be sold. It can be modified
        during the game (see :attr:`sell_price`). Defaults to None.
    :type sell_price: int, optional

    :param throw_damage: Damage dealt when the item is thrown. ``None`` if the item cannot be thrown. Defaults to None.
    :type throw_damage: int, optional

    :param traits: List of the item's traits. Defaults to an empty list.
    :type traits: list[str], optional

    :param usable: Indicates if the item can be used outside of combat. Defaults to False.
    :type usable: bool, optional

    :param usable_combat: Indicates if the item can be used during combat. Defaults to False.
    :type usable_combat: bool, optional

    :param slot: Equipment slot the item goes into (ex : "A", "B", "C"). ``None`` if the item cannot be
        equipped. Defaults to None.
    :type slot: str, optional

    :param trigger: Event that triggers the item's effect. Defaults to None.
    :type trigger: str, optional

    :raises ValueError: If ``sell_price`` is less than 0
    """

    def __init__(self, name, effect:Callable|None = None, effect_condition:Callable|None = None, discard_condition:Callable|None = None, 
                 discard_effect:Callable|None = None, use_condition:Callable|None = None, use_effect:Callable|None = None,
                 sell_price:int|None = None, throw_damage:int|None = None, traits:list[str]|None = None, usable:bool = False,
                 usable_combat:bool = False, slot:str|None = None, trigger:str = None):
        super().__init__(name, trigger, effect=effect, effect_condition=effect_condition,
                         discard_condition=discard_condition, discard_effect=discard_effect)
        self.use_condition = use_condition
        self.use_effect = use_effect
        self.sell_price = sell_price
        self.throw_damage = throw_damage
        self.traits = traits if traits is not None else []
        self.usable = usable
        self.usable_combat = usable_combat
        self.slot = slot

    @property
    def is_equippable(self):
        """Checks if the item can be equipped, i.e. if it has an equipment slot.

        :return: ``True`` if the item has a slot (ex : "A", "B", "C"), ``False`` otherwise
        :rtype: bool
        """
        return self.slot is not None

    @property
    def is_throwable(self):
        """Checks if the item can be thrown, i.e. if it has a throw damage.

        :return: ``True`` if the item has a throw damage, ``False`` otherwise
        :rtype: bool
        """
        return self.throw_damage is not None

    @property
    def sell_price(self):
        """Selling price of the item. ``None`` if the item cannot be sold.

        It can be modified during the game (ex : shop discounts, free items given by an event),
        and every new value is checked before being stored.

        :raises ValueError: If the new selling price is less than 0
        :rtype: int | None
        """
        return self._sell_price

    @sell_price.setter
    def sell_price(self, sell_price):
        """Sets the selling price of the item after checking it is not negative.

        :param sell_price: New selling price of the item, or ``None`` if the item cannot be sold
        :type sell_price: int | None

        :raises ValueError: If ``sell_price`` is less than 0
        """
        if sell_price is not None and sell_price < 0:
            raise ValueError("Selling Price error when modifying an Item : Sell Price cannot be less than 0")
        self._sell_price = sell_price

class Weapon(Item):
    """
    This is a conceptual class representation of a weapon in the game World of Horror.
    A weapon is an :class:`Item` used to deal damage during combat. It can be a melee weapon, or a firearm
    if it has a firing damage and a firing damage stat (see :attr:`is_firearm`).

    Only the parameters specific to weapons are described below. The other ones are the same as
    in :class:`Item`.

    :param melee_damage: Damage dealt by the weapon in melee.
    :type melee_damage: int

    :param damage_type: Type of the damage dealt by the weapon.
    :type damage_type: str

    :param melee_damage_stat: Stat the melee damage depends on.
    :type melee_damage_stat: :class:`environment.types.StatName`

    :param handed: Number of hands needed to hold the weapon.
    :type handed: int

    :param hit_chance: Chance for the weapon to hit its target.
    :type hit_chance: int

    :param speed: Speed of the weapon.
    :type speed: int

    :param firing_damage: Damage dealt when the weapon fires. ``None`` if the weapon is not a firearm. Defaults to None.
    :type firing_damage: int, optional

    :param firing_damage_stat: Stat the firing damage depends on, among STR, DEX, PER, KNW and CHA.
        ``None`` if the weapon is not a firearm. Defaults to None.
    :type firing_damage_stat: :class:`environment.types.StatName`, optional

    :raises ValueError: If ``firing_damage_stat`` is not one of the stats in :data:`environment.types.WEAPON_STATS`
        (STR, DEX, PER, KNW, CHA)

    :param throw_damage: Damage dealt when the weapon is thrown. Defaults to 0.
    :type throw_damage: int, optional

    :param slot: Equipment slot the weapon goes into. Defaults to "A".
    :type slot: str, optional

    :param fast_equip: Indicates if the weapon can be equipped quickly. Defaults to False.
    :type fast_equip: bool, optional
    """
    def __init__(self,  name, melee_damage:int,  damage_type:str, melee_damage_stat:StatName, handed:int, hit_chance:int, speed:int, effect:Callable|None = None,
                 effect_condition:Callable|None = None, discard_condition:Callable|None = None, discard_effect:Callable|None = None,
                 use_condition:Callable|None = None, use_effect:Callable|None = None, traits:list[str]|None = None,
                 firing_damage:int|None = None, firing_damage_stat:StatName|None = None, sell_price:int|None = None, throw_damage:int|None = 0, 
                 usable:bool = False, usable_combat:bool = False, slot:str|None = "A", trigger:str = None, fast_equip:bool = False):
        super().__init__(name, effect, effect_condition, discard_condition, discard_effect, use_condition, use_effect, sell_price, throw_damage, traits, usable, usable_combat, slot, trigger)
        if firing_damage_stat is not None and firing_damage_stat not in WEAPON_STATS:
            raise ValueError(f"Weapon error : {firing_damage_stat} cannot be a firing damage stat "
                             f"(allowed : {', '.join(sorted(s.value for s in WEAPON_STATS))})")
        self.damage_type = damage_type
        self.melee_damage_stat = melee_damage_stat
        self.melee_damage = melee_damage
        self.firing_damage = firing_damage
        self.firing_damage_stat = firing_damage_stat
        self.handed = handed
        self.hit_chance = hit_chance
        self.speed = speed
        self.fast_equip = fast_equip
    
    @property
    def is_firearm(self):
        """Checks if the weapon is a firearm, i.e. if it has both a firing damage and a firing damage stat.

        :return: ``True`` if the weapon can fire, ``False`` otherwise
        :rtype: bool
        """
        return bool(self.firing_damage and self.firing_damage_stat)

if __name__ == '__main__':
    print("a")