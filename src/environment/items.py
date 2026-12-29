from environment.passives import Passive
from environment.status import Rule, Usable
from environment.types import WEAPON_STATS, Condition, DamageType, Effect, PassiveScope, StatName

class Item(Usable):
    """
    This is a conceptual class representation of an item the character can own in the game World of Horror.
    It is stored in the character's inventory or storage, and can be equipped, used, thrown or sold
    depending on its attributes.

    The ``passives`` of the item count for the character (ex : a stat bonus, more inventory places) while the item is
    equipped, or while it is carried if its ``passive_scope`` is :attr:`environment.types.PassiveScope.CARRIED`.
    They are never applied to the character : the values that count are computed when needed (see
    :meth:`environment.character.Character.stat`), so unequipping the item has nothing to undo. If other effects are applied when the item is discarded, they are
    stored in ``discard_effect``.

    The item reacts to the moments of the game (ex : on-hit, end-turn) through its rules : see
    :class:`environment.status.Triggerable` and :meth:`environment.status.Triggerable.react_to`.

    :param name: Name of the item.
    :type name: str

    :param rules: Rules of the item, each one giving a moment of the game, a condition and an effect
        (see :class:`environment.status.Rule`). Defaults to a new empty list.
    :type rules: list[:class:`environment.status.Rule`], optional

    :param discard_condition: Condition that has to be met for the item to be discarded. Defaults to None.
    :type discard_condition: :data:`environment.types.Condition`, optional

    :param discard_effect: Effect applied when the item is discarded. Defaults to None.
    :type discard_effect: :data:`environment.types.Effect`, optional

    :param use_condition: Condition that has to be met for the item to be used. Defaults to None.
    :type use_condition: :data:`environment.types.Condition`, optional

    :param use_effect: Effect applied when the item is used. Defaults to None.
    :type use_effect: :data:`environment.types.Effect`, optional

    :param sell_price: Selling price of the item. ``None`` if the item cannot be sold. It can be modified
        during the game (see :attr:`sell_price`). Defaults to None.
    :type sell_price: int, optional

    :param throw_damage: Damage dealt when the item is thrown. ``None`` if the item cannot be thrown. Defaults to None.
    :type throw_damage: int, optional

    :param tags: Labels of the item, that conditions can test (ex : ``{"ILLICIT"}`` for an item that can only be sold
        with a specific perk). Defaults to a new empty set.
    :type tags: set[str], optional

    :param usable: Indicates if the item can be used outside of combat. Defaults to False.
    :type usable: bool, optional

    :param usable_combat: Indicates if the item can be used during combat. Defaults to False.
    :type usable_combat: bool, optional

    :param slot: Equipment slot the item goes into (ex : "A", "B", "C"). ``None`` if the item cannot be
        equipped. Defaults to None.
    :type slot: str, optional

    :param discardable: Indicates if the item can be discarded at all (ex : a cursed item). Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the item (see :mod:`environment.passives`, ex : ``[StatBonus(1, StatName.STR)]``
        or ``[InventoryBonus(2)]``). Where the item has to be for them to count is given by ``passive_scope``.
        Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param passive_scope: Where the item has to be for its passive effects to count : only while equipped
        (:attr:`environment.types.PassiveScope.EQUIPPED`), or as soon as it is carried, in the inventory or equipped
        (:attr:`environment.types.PassiveScope.CARRIED`). Defaults to ``PassiveScope.EQUIPPED``.
    :type passive_scope: :class:`environment.types.PassiveScope`, optional

    :param consume_chance: Probability of being lost at each use (see :class:`environment.status.Usable`). Defaults to 0.
    :type consume_chance: float, optional

    :param consume_effect: Effect applied when the item is consumed by its use, once it is removed (ex : a bottle of water
        giving an empty bottle). None if nothing happens. Defaults to None.
    :type consume_effect: :data:`environment.types.Effect`, optional

    :param description: What the item does, in words, for the player. Defaults to an empty string.
    :type description: str, optional

    :param worn_impacts: Changes applied when the item is equipped, and undone when it isn't anymore (ex : a mask lowering the Doom).
        Unlike the passives, they change the value itself : they are for the stats that have no bonus, such as Doom. Their amount
        has to be constant. Defaults to a new empty list.
    :type worn_impacts: list[:class:`environment.modifiers.Impact`], optional

    :param unequip_effect: Effect applied when the item isn't equipped anymore, whatever the reason (ex : a curse). Defaults to None.
    :type unequip_effect: :data:`environment.types.Effect`, optional

    :raises ValueError: If ``sell_price`` is less than 0
    """

    def __init__(self, name, rules:list[Rule]|None = None, discard_condition:Condition|None = None,
                 discard_effect:Effect|None = None, use_condition:Condition|None = None, use_effect:Effect|None = None,
                 sell_price:int|None = None, throw_damage:int|None = None, usable:bool = False,
                 usable_combat:bool = False, slot:str|None = None, discardable:bool = True,
                 passives:list[Passive]|None = None, passive_scope:PassiveScope = PassiveScope.EQUIPPED, tags:set[str]|None = None,
                 consume_chance:float = 0, consume_effect:Effect|None = None,
                 description:str = "", worn_impacts:list["Impact"]|None = None, unequip_effect:Effect|None = None):

        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         discardable=discardable, use_condition=use_condition, use_effect=use_effect,
                         passives=passives, tags=tags, consume_chance=consume_chance,
                         consume_effect=consume_effect,
                         description=description)
        
        self.sell_price = sell_price
        self.throw_damage = throw_damage
        self.usable = usable
        self.usable_combat = usable_combat
        self.slot = slot
        self.passive_scope = passive_scope
        self.worn_impacts = worn_impacts if worn_impacts is not None else []
        self.unequip_effect = unequip_effect

    def details(self) -> str:
        """Returns what the item does, for the player (see :meth:`environment.status.Status.details`), with its ``worn_impacts``.

        :rtype: str
        """
        worn = [f"{impact.describe()} while equipped" for impact in self.worn_impacts]
        return ", ".join(([super().details()] if super().details() else []) + worn)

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

    :param damage_type: Type of the damage dealt by the weapon (ex : sharp, blunt, firearm).
    :type damage_type: :class:`environment.types.DamageType`

    :param melee_damage_stat: Stat the melee damage depends on.
    :type melee_damage_stat: :class:`environment.types.StatName`

    :param handed: Number of hands needed to hold the weapon.
    :type handed: int

    :param hit_chance: Base chance for the weapon to hit its target, in percent (ex : 70 means 70%). In combat, the hit
        chance of a weak or strong attack is ``hit_chance`` + 10% per level of the character - the power of the enemy.
    :type hit_chance: int

    :param speed: Cost of one attack with the weapon on the combat timeline. During a turn, the player has a timeline
        budget, and each attack uses ``speed`` from it : ex : with a timeline of 200 and a weapon of speed 60, the simple
        attack action can be used 3 times in the turn.
    :type speed: int

    :param firing_damage: Damage dealt when the weapon fires. ``None`` if the weapon is not a firearm. Defaults to None.
    :type firing_damage: int, optional

    :param firing_damage_stat: Stat the firing damage depends on, among STR, DEX, PER, KNW and CHA.
        ``None`` if the weapon is not a firearm. Defaults to None.
    :type firing_damage_stat: :class:`environment.types.StatName`, optional

    :param description: What the weapon does, in words, for the player. Defaults to an empty string.
    :type description: str, optional

    :raises ValueError: If ``firing_damage_stat`` is not one of the stats in :data:`environment.types.WEAPON_STATS`
        (STR, DEX, PER, KNW, CHA)
    :raises TypeError: If ``damage_type`` isn't a :class:`environment.types.DamageType` (ex : a raw string)

    :param throw_damage: Damage dealt when the weapon is thrown. Defaults to 0.
    :type throw_damage: int, optional

    :param slot: Equipment slot the weapon goes into. Defaults to "A".
    :type slot: str, optional

    :param fast_equip: Indicates if the weapon can be equipped quickly. Defaults to False.
    :type fast_equip: bool, optional

    :param discardable: Indicates if the weapon can be discarded at all. Defaults to True.
    :type discardable: bool, optional

    :param passives: Passive effects of the weapon. Defaults to a new empty list.
    :type passives: list[:class:`environment.passives.Passive`], optional

    :param passive_scope: Where the weapon has to be for its passive effects to count (see :class:`Item`).
        Defaults to ``PassiveScope.EQUIPPED``.
    :type passive_scope: :class:`environment.types.PassiveScope`, optional
    """
    def __init__(self,  name, melee_damage:int,  damage_type:DamageType, melee_damage_stat:StatName, handed:int, hit_chance:int, speed:int,
                 rules:list[Rule]|None = None, discard_condition:Condition|None = None, discard_effect:Effect|None = None,
                 use_condition:Condition|None = None, use_effect:Effect|None = None,
                 firing_damage:int|None = None, firing_damage_stat:StatName|None = None, sell_price:int|None = None, throw_damage:int|None = 0,
                 usable:bool = False, usable_combat:bool = False, slot:str|None = "A", fast_equip:bool = False,
                 discardable:bool = True, passives:list[Passive]|None = None,
                 passive_scope:PassiveScope = PassiveScope.EQUIPPED, tags:set[str]|None = None,
                 description:str = ""):

        super().__init__(name, rules=rules, discard_condition=discard_condition, discard_effect=discard_effect,
                         use_condition=use_condition, use_effect=use_effect, sell_price=sell_price,
                         throw_damage=throw_damage, usable=usable, usable_combat=usable_combat,
                         slot=slot, discardable=discardable, passives=passives, passive_scope=passive_scope, tags=tags,
                         description=description)

        if not isinstance(damage_type, DamageType):
            raise TypeError(f"Weapon error : damage_type must be a DamageType (ex : DamageType.SHARP), "
                            f"not {damage_type!r}")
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