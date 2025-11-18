
class NonValidStat(Exception):
    pass

class ItemError(Exception):
    pass

"""
Class representing a character in a game of world of Horror
A character is initialized thanks to :
characteristics : an array of format [STR,DEX,PER,KNW,CHR]
    sta : integer representing the stamina of the character
    rea : integer representing the reaction of the character
    bullets : integer representing the number of bullets the character has
    cigaret : integer representing the number of cigarets the character has
    allies : list of allies accompanying the character
    curses : list of curses affecting the character
    injuries : list of injuries affecting the character
    perks : list of perks owned by the character
    slots : list of items equipped by the character
    spells : list of spells known by the character
"""
class Character():
    STR : int
    DEX : int
    PER : int
    KNW : int
    CHR : int
    STA : int
    REA : int
    LCK : int
    
    inventory : list # This list has to be define as a list of objects.
    storage : list

    exp : int
    level : int
    bullets : int
    cigaret : int
    inCombat : bool
    perks : list
    status : list
    curses : list
    
    allies : list
    injuries : list
    spells : list
    slots : dict # This is a dictionnary of a list of 3 instances of Objects

    def __init__(self,stats, sta, rea, bullets=0, cigaret=0, allies = [], curses = [], injuries = [], perks = [], slots=[], spells=[]):
        self.STR, self.DEX, self.PER, self.KNW, self.CHR, self.LCK = characteristics
        self.STA = sta
        self.REA = rea
        self.currentStats = {"STR" : self.STR, "DEX" : self.DEX, "PER" : self.PER, "KNW" : self.KNW, "CHR" : self.CHR, "STA" : self.STA, "REA" : self.REA, "LCK" : self.LCK}
        self.brutStats = {"STR" : self.STR, "DEX" : self.DEX, "PER" : self.PER, "KNW" : self.KNW, "CHR" : self.CHR, "STA" : self.STA, "REA" : self.REA, "LCK" : self.LCK}
        self.slots = {"A" : None, "B" : None, "C" : None}
        self.bullets = bullets
        self.cigarets = cigaret
        self.spells = spells
        self.allies = allies
        self.curses = curses
        self.injuries = injuries
        self.perks = perks
        self.slots = slots
        self.spells = spells
        self.inCombat = False
        self.isDead = False
        self.storage = []
            
    def setBullets(self, n):
        """
        Class method that sets the current number of bullets of the character to the wished amount.

        Input : 
            - n : number of bullets

        Output:
            None
        """
        self.bullets = n

    def getBullets(self):
        """
        Class method that fetches the current number of bullets of the character.

        Input :  
            - n : number of bullets

        Output:
            None
        """
        return self.bullets

    def setCigaret(self,n):
        """
        Class method that sets the current number of cigarets of the player to the wished amount.

        Input :
            - n : number of cigarets

        Output :
            None
        """
        self.cigarets = n
    
    def getCigaret(self):
        """
        Class method that fetchs the current number of cigarets held by the player.

        Input :
            None
        Output :
            cigarets : number of cigarets
        """
        return self.cigarets
    
    def getAllies(self):
        """
        Class method that fetch the list of allies of the character

        Input :
            None
        Output :
            allies : list of allies accompanying the character
        """
        return self.allies
    
    def getAlly(self, k):
        """
        Class method that fetch a specific ally in the list of allies accompanying the character

        Input :
            None
        Ouput :
            allies[k] : kth ally of the list of allies 
        """
        if k >= len(self.allies):
            raise KeyError
        return self.allies[k]
    
    def addAlly(self, ally):
        """
        Class method that add an ally in the list of allies accompanying the character (at the end)

        Input:
            ally : ally to add to the list of allies
        Output:
            None
        """
        ally.setPosition(len(self.allies))
        self.allies.append(ally)
        
    def getSpells(self):
        """
        Class method that fetch the list of spells of the character
        Input :
            None
        Output :
            spells : list of spells known by the character
        """
        return self.spells
    
    def getSpell(self,k):
        """
        Class method that fetch a specific spell in the list of spells known by the character
        Input :
            None
        Ouput :
            spells[k] : kth spell of the list of spells
        """
        if k >= len(self.spells):
            raise KeyError
        return self.spells[k]

    def addSpell(self, spell):
        """
        Class method that add a spell in the list of spells known by the character (at the end)
        Input:
            spell : spell to add to the list of spells
        Output:
            None
        """
        spell.setPositition(len(self.spells))
        self.spells.append(spell)

    def addPerk(self, perk):
        """
        Class method that add a perk in the list of perks of the character (at the end)
        Input:
            perk : perk to add to the list of perks
        Output:
            None
        """

        perk.setPositition(len(self.perks))
        self.perks.append(perk)
        
    def getPerks(self, perk):
        """
        Class method that fetch the list of perks of the character
        Input :
            None
        Output :
            perks : list of perks of the character
        """
        return self.perks
    
    def getPerk(self, k):
        """
        Class method that fetch a specific perk in the list of perks of the character
        Input :
            None
        Ouput :
            perks[k] : kth perk of the list of perks
        """
        if k >= len(self.perks):
            raise KeyError
        return self.perks[k]
    
    def getCurses(self):
        """
        Class method that fetch the list of curses of the character
        Input :
            None
        Output :
            curses : list of curses of the character
        """
        return self.curses
    
    def getCurse(self,k):
        """
        Class method that fetch a specific curse in the list of curses of the character
        Input :
            None
        Ouput :
            curses[k] : kth curse of the list of curses
        """
        if k >= len(self.curses):
            raise KeyError
        return self.curses[k]

    def addCurse(self, curse):
        """
        Class method that add a curse in the list of curses of the character (at the end)
        Input:
            curse : curse to add to the list of curses
        Output:
            None
        """
        curse.setPosition(len(self.curses))
        self.curses.append(curse)

    def getInjuries(self):
        """
        Class method that fetch the list of injuries of the character
        Input :
            None
        Output :
            injuries : list of injuries of the character
        """
        return self.injuries
    
    def getInjury(self,k):
        """
        Class method that fetch a specific injury in the list of injuries of the character
        Input :
            None
        Ouput :
            injuries[k] : kth injury of the list of injuries
        """
        if k >= len(self.injuries):
            raise KeyError
        return self.injuries[k]
    
    def addInjury(self, injury):
        """
        Class method that add an injury in the list of injuries of the character (at the end)
        Input:
            injury : injury to add to the list of injuries
        Output:
            None
        """
        injury.setPosition(len(self.injury))
        self.injury.append(injury)
    
    def setStat(self, stat, value):
        """
        Class method that sets the current value of a stat of the character to the wished amount.
        Input :
            - stat : string representing the stat to modify (ex : "STR", "DEX", "PER", "KNW", "CHR", "STA", "REA", "LCK")
            - value : new value of the stat
        Output:
            None
        """
        if stat not in self.currentStats:
            raise NonValidStat
        self.currentStats[stat] = value
    
    def getStat(self, stat, value):
        """
        Class method that fetches the current value of a stat of the character.
        Input :
            - stat : string representing the stat to fetch (ex : "STR", "DEX", "PER", "KNW", "CHR", "STA", "REA", "LCK")
        Output:
            currentStats[stat] : current value of the stat
        """
        if stat not in self.currentStats:
            raise NonValidStat
        return self.currentStats[stat]
    
    def getBrutStat(self, stat):
        """
        Class method that fetches the brut value of a stat of the character.
        Input :
            - stat : string representing the stat to fetch (ex : "STR", "DEX", "PER", "KNW", "CHR", "STA", "REA", "LCK")
        Output:
            brutStats[stat] : brut value of the stat
        """
        if stat not in self.brutStats:
            raise NonValidStat
        return self.brutStats[stat]

    def checkCombat(self):
        """
        Class method that checks if the character is in combat.
        Input :
            None
        Output:
            inCombat : boolean representing if the character is in combat or not
        """
        return self.inCombat

    def checkDead(self):
        """
        Class method that checks if the character is dead.
        Input :
            None
        Output:
            isDead : boolean representing if the character is dead or not
        """
        return self.isDead
    
    def setDeathStatus(self, val):
        """
        Class method that sets the death status of the character.
        Input :
            - val : boolean representing the death status to set
        Output:
            None
        """
        self.isDead = val
    
    def setCombatStatus(self, val):
        """
        Class method that sets the combat status of the character.
        Input :
            - val : boolean representing the combat status to set
        Output:
            None
        """
        self.setCombatStatus = val
    
    def getSlot(self, slot):
        """
        Class method that fetches the item equipped in a specific slot of the character.
        Input :
            - slot : string representing the slot to fetch (ex : "A", "B", "C")
        Output:
            self.slot[slot] : item equipped in the slot
        """
        return self.slot[slot]
    
    def isEmptySlot(self, slot):
        """
        Class method that checks if a specific slot of the character is empty.
        Input :
            - slot : string representing the slot to check (ex : "A", "B", "C")
        Output:
            boolean representing if the slot is empty or not
        """
        return self.slot[slot] == None
    
    def equip(self, item):
        """
        Class method that equips an item to the character.
        Input :
            - item : item to equip
        Output:
            None
        """
        # If inventory size is added, it needs to be modified here
        if not (item.isEquippable() or item.getSlot() == None):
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
        """
        Class method that sends an item from the inventory to the storage of the character.
        Input :
            - item : item to send to the storage
        Output:
            None
        """
        inv_index = item.getPosition()

        if inv_index == None :
            raise ItemError("L'item ne semble pas exister dans l'endroit où il est cherché. (Inventaire du joueur)")
        
        self.inventory.pop(inv_index)
        self.storage.append(item)
        item.setPosition(len(self.storage) - 1)
        return
    
    def transferToInventory(self, item):
        """
        Class method that transfers an item from the storage to the inventory of the character.
        Input :
            - item : item to transfer to the inventory
        Output:
            None
        """
        inv_index = item.getPosition()
        if inv_index == None :
            raise ItemError("L'item ne semble pas exister dans l'endroit où il est cherché.")
        
        self.storage.pop(inv_index)
        self.inventory.append(item)
        item.setPosition(len(self.inventory) - 1)

if __name__ == "__main__" :
    test = Character()
