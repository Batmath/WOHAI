from environment.status import Status

class Injury(Status):
    def __init__(self, severity:int, name:str, effect_condition, effect, discard_condition, 
                 discard_effect, trigger:str = None):
        super.__init__(name, trigger, effect_condition, effect, discard_condition, discard_effect)
        self.severity = severity
    
class Curse(Status):
    def __init__(self, name:str, effect_condition, effect, discard_condition, 
                 discard_effect, trigger:str = None):
        super.__init__(name, trigger, effect_condition, effect, discard_condition, discard_effect)    

class Spell(Status):
    def __init__(self, name:str, effect_condition, effect, discard_condition, discard_effect, 
                 use_condition, use_effect, reason_cost:int=0, trigger:str = None, removable:bool = True):
        super.__init__(name, trigger, effect_condition, effect, discard_condition, discard_effect)
        self.use_effect = use_effect
        self.use_condition = use_condition
        self.reason_cost = reason_cost

class Ally(Status):
    def __init__(self, name:str, effect_condition, effect, discard_condition, discard_effect, 
                 use_condition, use_effect, trigger:str = None, removable:bool = True):
        super.__init__(name, trigger, effect_condition, effect, discard_condition, discard_effect)
        self.use_effect = use_effect
        self.use_condition = use_condition

class God():
    def __init__(self, name, curse:Curse):
        self.name = name
        self.curse = curse
