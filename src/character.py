
class NonValidStat(Exception):
    pass

class ItemError(Exception):
    pass

"""
Class representing a character in a game of world of Horror
A character is initialized thanks to :
characteristics : an array of format [STR,DEX,PER,KNW,CHR]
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
        self.init_stats(stats)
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

    def init_stats(self, characteristics):
        self.STR, self.DEX, self.PER, self.KNW, self.CHR, self.LCK = characteristics
    
    def setBullets(self, n):
        self.bullets = n

    def getBullets(self):
        return self.bullets

    def setCigaret(self,n):
        self.cigarets = n
    
    def getCigaret(self):
        return self.cigarets
    
    def getAllies(self):
        return self.allies
    
    def getAlly(self, k):
        if k >= len(self.allies):
            raise KeyError
        return self.allies[k]
    
    def addAlly(self, ally):
        ally.setPosition(len(self.allies))
        self.allies.append(ally)
        
    def getSpells(self):
        return self.spells
    
    def getSpell(self,k):
        if k >= len(self.spells):
            raise KeyError
        return self.spells[k]

    def addSpell(self, spell):
        spell.setPositition(len(self.spells))
        self.spells.append(spell)

    def addPerk(self, perk):
        perk.setPositition(len(self.perks))
        self.perks.append(perk)
        
    def getPerks(self, perk):
        return self.perks
    
    def getPerk(self, k):
        if k >= len(self.perks):
            raise KeyError
        return self.perks[k]
    
    def getCurses(self):
        return self.curses
    
    def getCurse(self,k):
        if k >= len(self.curses):
            raise KeyError
        return self.curses[k]

    def addCurse(self, curse):
        curse.setPosition(len(self.curses))
        self.curses.append(curse)

    def getInjuries(self):
        return self.injuries
    
    def getInjury(self,k):
        if k >= len(self.injuries):
            raise KeyError
        return self.injuries[k]
    
    def addInjury(self, injury):
        injury.setPosition(len(self.injury))
        self.injury.append(injury)
    
    def setStat(self, stat, value):
        self.currentStats[stat] = value
    
    def getStat(self, stat, value):
        return self.currentStats[stat]
    
    def getBrutStat(self, stat):
        return self.brutStats[stat]

    def checkCombat(self):
        return self.inCombat

    def checkDead(self):
        return self.isDead
    
    def setDeathStatus(self, val):
        self.isDead = val
    
    def setCombatStatus(self, val):
        self.setCombatStatus = val
    
    def getSlot(self, slot):
        return self.slot[slot]
    
    def isEmptySlot(self, slot):
        return self.slot[slot] == None
    
    def equip(self, item):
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
        inv_index = item.getPosition()

        if inv_index == None :
            raise ItemError("L'item ne semble pas exister dans l'endroit où il est cherché. (Inventaire du joueur)")
        
        self.inventory.pop(inv_index)
        self.storage.append(item)
        item.setPosition(len(self.storage) - 1)
        return
    
    def transferToInventory(self, item):
        inv_index = item.getPosition()
        if inv_index == None :
            raise ItemError("L'item ne semble pas exister dans l'endroit où il est cherché.")
        
        self.storage.pop(inv_index)
        self.inventory.append(item)
        item.setPosition(len(self.inventory) - 1)

if __name__ == "__main__" :
    test = Character()