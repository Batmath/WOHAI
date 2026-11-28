#TODO : Add tests for the Stats class.
#TODO : Add tests for the Character class. (Once everything has been checked)
#TODO : Remove useless setters and getters
#TODO : Setters needed for bullets (no negative)
#TODO : Setters needed for cigarettes
#TODO : Need do distinguish active traits (which are sorted by triggers) from lists of perks/spells/statuses... (Decide how to use that)
#TODO : Method to add or remove statuses, effects. Etc.
#TODO : Method to use objects
#TODO : Method to use an object
#TODO : Method to discard an ally
#TODO : Method to use an ally
#TODO : Add a sizeInventory variable

from environment.types import Stats


class NonValidStat(Exception):
    pass

class ItemError(Exception):
    pass

class Character():
    """
    This is a conceptual class representation of the player's entity inside of a run in the game World of Horror.
        It contains the informations about the player, his stats, and his items, as well as information on his status
    inside the game.

    :param currentStats: Primary and secondary stats of the character.
    :type currentStats: Instance of the class:`environment.character.Stats`

    :param brutStats: Primary and secondary brut stats of the character (given at the Character's Initalisation).
    :type brutStats: Instance of the class:`environment.character.Stats`

    :param slots: Dict representing the equipment slots of the Character. Each slot corresponds to a type of item
        (A,B,C). Each key correspond to an element of type class:`environment.misc.Item`
    :type slots: dict

    :param bullets: Integer count for the bullets possessed by the character. Bullets are consumable items used
        with firearms.
    :type bullets: int

    :param cigarettes: Integer count for the cigarettes count. Cigarettes are consumable items the character can use
        to gain temporary bonus (which then turns into malus).
    :type cigarettes: int

    :param allies: List of the allies possessed by the character. These allies can be used in combat or during
        the game for different buffs/debuffs.
    :type allies: list in Python 3.13 of instances of the class `environment.misc.Ally`

    :param curses: List of the curses affecting the character. Curses are mystic debuffs that can most of 
        the time be removed. The character can receive these in combat or during investigation phases.
    :type curses: list in Python 3.13 of instances of the class `environment.misc.Curse`

    :param injuries: List of the injuries the character is suffering from. Injuries are debuffs that the character
        can receive while in combat or during investigation phases.
    :type injuries: list in Python 3.13 of instances of the class `environment.misc.Injury`

    :param perks: List of perks possessed by the character. Perks are buffs and/or new skills that can
        be obtained while leveling up.
    :type perks: list in Python 3.13 of instances of the class `environment.misc.Perk`

    :param spells: List of the spells possessed by the character. These spells can be used in 
        combat or during the game for different buffs/debuffs.
    :type spells: list in Python 3.13 of instances of the class `environment.misc.Spell`

    :param inventory: List representing the inventory of the character. The character's inventory contains
        Items (Weapon, equipment...), some of them can be equipped.
    :type inventory: list in Python 3.13 of instances of the class:`environment.misc.Item`

    :param storage: List representing the storage of the character. The character's storage contains
        Items (Weapons, equipments...) some of them can be equiped
    :type storage: list in Python 3.13 of instances of the class:`environment.misc.Item`
    """ 

    def __init__(self,stats:Stats, bullets:int=0, cigarettes:int=0, inCombat:bool = False, isDead:bool = False, allies:list = None, curses:list = None,
                injuries:list = None, perks:list = None, slots:dict = None, spells:list = None, storage:list = None, inventory:list = None) -> None:
        """Constructor method 
        """ 
        self.currentStats = stats
        self.brutStats = Stats(**vars(stats))
        self.slots = {"A" : None, "B" : None, "C" : None}
        self.bullets = bullets
        self.cigarettes = cigarettes
        self.spells = []
        self.allies = []
        self.curses = []
        self.injuries = []
        self.perks = []
        self.spells = []
        self.inventory = []
        self.inCombat = inCombat
        self.isDead = isDead
        self.storage = []

    def setBullets(self, n:int) -> None:
        """Sets the new current number of bullets of the character.

        :param n: Number of bullets
        :type n: int
        """
        self.bullets = n

    def setCigarette(self,n:int) -> None:
        """Sets the new current number of cigarettes of the character.

        :param n: Number of cigarettes
        :type n: int
        """
        self.cigarettes = n
    
    def setDeathStatus(self, val):
        """Sets the death status of the character.

        :param val: boolean representing the current death status of the player
        :type val: bool
        """
        self.isDead = val
    
    def setCombatStatus(self, val):
        """Sets the combat status of the character.

        :param val: boolean representing the current combat status of the player
        :type val: bool
        """
        self.setCombatStatus = val
    
    def isEmptySlot(self, slot):
        """Checks if a specific slot of the character is empty.

        :param slot: char indicating the slot that has to be checked (ex : "A", "B", "C")
        :type slot: str

        :return: A boolean indicating if the character is equipped with an item at the specific slot `slot`
        :rtype: bool
        """
        return self.slot[slot] == None
    
    def equip(self, item):
        """Equip an item to the character according to the item's slot.

        :param item: Instance of the :class:`environment.misc.Item` that needs to be equipped to the character
        :type slot: :class:`environment.misc.Item`
        """
        # TODO : If inventory size is added, it needs to be modified here
        # TODO : Add a addInventory method and modify equip to add to the charcter's inventory
        if (not item.isEquippable() or item.getSlot() == None):
            raise ItemError
        item_slot = item.getSlot()
        if not self.isEmptySlot(item_slot):
            equipped_item = self.slots[item_slot]
            equipped_item.applyEffect(self)
            equipped_item.setEquipStatus = False
            inv_index = item.getPosition()
            self.inventory[inv_index] = equipped_item
            self.slots[item_slot] = item
            item.applyEffect(self)
            item.setEquipStatus(True)
        else:
            inv_index = item.getPosition()
            self.inventory.pop(inv_index)
            self.inventory[inv_index] = equipped_item
            self.slots[item_slot] = item
            item.applyEffect(self)
            item.setEquipStatus(True)

    def sendStorage(self,item):
        # TODO: Change logic default. The Item stores its position in the inventory, but it shouldn't, the inventory should manage this
        # TODO : Change or add another Error to be more explicit than "ItemError"
        """Send an item from the character's inventory to its storage

        :param item: Instance of the :class:`environment.misc.Item` that is in the inventory and has to be sent to the storage
        :type slot: :class:`environment.misc.Item`

        :raises ItemError: Raises an ItemError if the item isn't located in the inventory.
        """
        inv_index = item.getPosition()

        if inv_index == None :
            raise ItemError("L'item ne semble pas exister dans l'endroit où il est cherché. (Inventaire du joueur)")
        
        self.inventory.pop(inv_index)
        self.storage.append(item)
        item.setPosition(len(self.storage) - 1)
        return
    
    def transferToInventory(self, item):
        """Send an item from the character's storage to its inventory

        :param item: Instance of the :class:`environment.misc.Item` that is in the storage and has to be sent to the inventory
        :type slot: :class:`environment.misc.Item`

        :raises ItemError: Raises an ItemError if the item isn't located in the storage.
        """
        inv_index = item.getPosition()
        if inv_index == None :
            raise ItemError("L'item ne semble pas exister dans l'endroit où il est cherché.")
        
        self.storage.pop(inv_index)
        self.inventory.append(item)
        item.setPosition(len(self.inventory) - 1)

if __name__ == "__main__" :
    stats = Stats(7,8,5,9,6,3,4,21)
    test = Character(stats)
    Stats()
