class ConditionsUnmet(Exception):
    pass

class Status():
    effectCondition : bool

    def __init__(self, name, effect,effectCondition, position = None):
        self.name = name
        self.id = id
        self.effect = effect
        
    def checkCondition(self, function):
        """
        Function that checks if the conditions are met for the effect to apply.
        """
        def wrappedFunc(*args, **kwargs):
            self.effectCondition = function()
        return wrappedFunc
    
    def applyEffect(self, player):
        if self.effectCondition:
            return self.effect(player)
        
    def getName(self):
        return self.name

    def getId(self):
        return self.id

    def getPosition(self):
        if self.position:
            return self.position
        else:
            return -1
    
    def setPosition(self, n):
        self.position = n


class Injury(Status):
    
    def __init__(self, severityFactor):
        super().__init__()
        self.severity_factor = severityFactor

    def getSeverity(self):
        return self.severity_factor
    
class Curse(Status):
    def __init__(self):
        super().__init__()
    
class Spell(Status):
    def __init__(self, battleSpell = False):
        super().__init__()
        self.isBattleSpell = battleSpell

class Allies(Status):
    def __init__(self):
        super().__init__()

class God():
    def __init__(self, name, id):
        self.name = name
        self.id = id
    
    def getName(self):
        return self.name

    def getId(self):
        return self.id

class Item():
    type : int
    #effects : function 
    name : str
    equipped : bool
    slot : str

    def __init__(self, name, effects, slot, equipped = False, type = None, traits=[], cost = None, sellPrice = None, position = None):
        self.name = name
        self.traits = traits
        self.effects = effects
        self.cost = cost
        self.sellPrice = sellPrice
        self.type = type
        self.slot = slot
        self.equipped = equipped
        self.position = position
    
    def getName(self):
        return self.name
    
    def getType(self):
        return self.type
    
    def getTraits(self):
        return self.traits
    
    def getCost(self):
        return self.cost

    def sellPrice(self):
        return self.sellPrice
    
    def applyEffect(self, player):
        self.effects(player)
    
    def getSlot(self):
        return self.slot

    def isEquippable(self):
        return self.slot == None
    
    def isEquipped(self):
        return self.equipped
    
    def setEquipStatus(self, val):
        self.equipped = val
    
    def getPosition(self):
        if self.position:
            return self.position
        else:
            return -1
    
    def setPosition(self, i):
        self.position = i
        
    def setPosition(self, n):
        self.position = n
    
class Weapon(Item):
    throwDamage : int
    damageType : str
    handed : int
    hitChance : int
    speed : int
    damage : int 
    stat : str
    fastEquip : bool

    def __init__(self, damageType, handed, hitChance, speed, damage, preferredStat, throwable = False ,throwDamage = None, fastEquip = False):
        super().__init__()
        self.throwDamage = throwDamage
        self.damageType = damageType
        self.handed = handed
        self.hitChance = hitChance
        self.speed = speed
        self.damage = damage
        self.stat = preferredStat
        self.fastEquip = fastEquip
        self.slot = "A"

    def getDamageType(self):
        return self.damageType
    
    def getHanded(self):
        return self.handed
    
    def getHitChance(self):
        return self.hitChance
    
    def getSpeed(self):
        return self.speed
    
    def getDamage(self):
        return self.damage
    
    def getStat(self):
        return self.preferredStat
    
    def isThrowable(self):
        return self.throwable
    
    def getThrowDamage(self):
        if self.isThrowable():
            return self.throwDamage
    
    def IsFastEquipped(self):
        return self.fastEquip

if __name__ == '__main__':
    main()

