
class ConditionsUnmet(Exception):
    pass

class Status():
    effectCondition : bool

    def __init__(self, name, id, effect,effectCondition):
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

class Injury(Status):
    
    def __init__(self, severityFactor, ):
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
    effects : function 
    name : str

    def __init__(self, id, name, effects, type = None, traits=[], cost = -1, tradeVal = 0):
        self.id = id
        self.name = name
        self.traits = traits
        self.effects = effects
        self.cost = cost
        self

class Weapon(Item):
    throw_damage : int
    damage_type : str
    handed : int
    hit_chance : int
    speed : int
    damage : int 

    def __init__(self):
        super().__init__()