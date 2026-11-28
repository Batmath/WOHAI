from typing import Callable

class ConditionsUnmet(Exception):
    pass

# TODO : Add Docstring for automated documentation build
# TODO : Modify the classes organizations
# TODO : Specify the callables for the methods. (After establishing the gamestate method)
# TODO : Set the list of properties and setters that needs extra logic for safeguards.

"""
For now :
Triggerable -> Elements that have effects (condition or not...) on certain occasion ("on-hit", "on-damage", "end-turn", "on-investigation"...) ()
Status -> Triggerable with names (some things may be added down the line but for now, Status)
Injuries are specific Statuses with severity (can be healed)
Curses -> Statuses (For now indistinguishable from Statuses, but may change).
Spells -> Statuses that can be used (Has various effects such as damages on specific enemies, or healing properties) -> added use_effect and use_condition.


Callables aren't clearly defined to refine how to look at effects, discard etc. (To avoid circular dependancy aka Status of Player need gamestate that contain Player and status etc. AND avoid the current gamestate to be modified
+ Currently, the gamestate is still not established)
"""

class Triggerable():
    def __init__(self,trigger:str, effect_condition:Callable, effect:Callable, discard_condition:Callable = None, discard_effect:Callable = None):
        self.trigger = trigger
        self.effect_condition = effect_condition
        self.effect = effect
        self.discard_condition = discard_condition
        self.discard_effect = discard_effect
    
    @property
    def is_discardable(self):
        return ((self.discard_condition is not None) and (self.discard_effect is not None))

class Status(Triggerable):
    def __init__(self, name:str, trigger:str, effect:Callable, effect_condition:Callable = None, discard_condition:Callable = None, 
                 discard_effect:Callable = None) -> None:
        """Constructor method 
        """ 
        super.__init__(trigger, effect_condition, effect, discard_condition, discard_effect)
        self.name = name

if __name__ == '__main__':
    print("a")