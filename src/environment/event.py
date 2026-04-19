"""
Prototypes for Impact class :
Each Impact instance has two member variables :
    amount (Integer corresponding to the amount of change on a stat)
    stat (String corresponding to the stat impacted)
"""
class Impact:
    def __init__(self, amount, stat):
        self.amount = amount
        self.stat = stat
    
    def getAmount(self):
        """
        Accessor that return the amount of change on the stat.
        Input :
            None
        Output :
            self.amount (Integer)
        """
        return self.amount

    def getStat(self):
        """
        Accessor that return the stat impacted.
        Input :
            None
        Output :
            self.stat (String)
        """
        return self.stat
    


"""
Prototype for Consequence class :
Each Consequence instance has two member variables :
    text (String corresponding to the text displayed when the consequence is applied)
    impacts (list of Impact objects corresponding to the impacts of the consequence)
"""
class Consequence:
    def __init__(self, text, impacts):
        self.text = text
        self.impacts = impacts # list of Impact objects
    
    def getImpacts(self):
        """
        Accessor that return the list of impacts of the consequence.
        Input :
            None
        Output :
            self.impacts (list of Impact objects)
        """
        return self.impacts
    
    def getText(self):
        """
        Accessor that return the text of the consequence.
        Input :
            None
        Output :
            self.text (String)
        """
        return self.text
    
    def __str__(self):
        """
        String representation of the Consequence object.
        Input :
            None
        Output :
            String representation of the Consequence object.
        """
        return "{}\n Impacts:\n{}".format(self.text, "\n".join(["\t{} {}".format(impact.amount, impact.stat) for impact in self.impacts]))

"""
Prototype for Choice class :
Each Choice instance has four member variables :
    text (String corresponding to the text displayed for the choice)
    skill_check (String corresponding to the skill checked, None if no skill check)
    treshold (Integer corresponding to the treshold of the skill check, None if no skill
    consequences (list of Consequence objects corresponding to the consequences of the choice)
"""
class Choice:
    def __init__(self, text, skill_check = None, treshold = None, consequences = None):
        self.text = text
        self.skill_check = skill_check
        self.treshold = treshold
        self.consequences = consequences # list of Consequence objects
    
    def hasRequirement(self):
        """
        Function that indicates if the choice has a skill check requirement.
        
        Input :
            None 
        Output :
            Boolean indicating if the choice has a skill check requirement.
        """
        return self.skill_check is not None and self.treshold is not None
    
    def getConsequences(self):
        """
        Accessor that return the list of consequences of the choice.
        Input : 
            -None
        Output :
            self.consequences (list of Consequence objects)
        """
        return self.consequences
    
    def getText(self):
        """
        Accessor that return the text of the choice.
        Input :
            -None
        Output :
            self.text (String)
        """
        return self.text
    
    def getSkillCheck(self):
        """
        Accessor that return the skill checked for the choice.
        Input :
            -None
        Output :
            self.skill_check (String)
        """
        return self.skill_check
    
    def getTreshold(self):
        """
        Accessor that return the treshold of the skill check for the choice.
        Input :
            -None
        Output :
            self.treshold (Integer)
        """
        return self.treshold
    
    def __str__(self):
        """
        String representation of the Choice object.
        Input :
            -None
        Output :
            String representation of the Choice object.
        """
        if self.hasRequirement():
            res = "Requirement : {}\nOption : {}\n(Skill Check: {} >= {})\n Consequences:".format(self.hasRequirement(), self.text, self.skill_check, self.treshold)
            for i, consequence in enumerate(self.consequences):
                res += "\n{} : {}".format("SUCCESS" if i == 0 else "FAILURE", str(consequence))
            return res
        else:
            res = self.text
            for i, consequence in enumerate(self.consequences):
                res += "\n-{}".format(str(consequence))
            return res
    


"""
Prototype for the Event class :

Each instance has 10 member variables :
event_id (Relevant only to check with the different wikis if the event has been registered correctly)
choices (This will be a list of lists where there can be : 
    intial_dialogue (string corresponding to the initial dialogue of the event)
    choices (list of Choice objects representing the choices available for the event)
    number_choices (Integer corresponding to the number of choices available for the event)
    name (String corresponding to the name of the event)
    isCharacterSpecific (Boolean indicating if the event is specific to a character)
    specific_character (Integer corresponding to the character's ID if the event is character-specific)
    isMysterySpecific (Boolean indicating if the event is specific to a mystery)
    specific_mystery (Integer corresponding to the mystery's ID if the event is mystery-specific)
    isGodSpecific (Boolean indicating if the event is specific to a god)
    specific_god (Integer corresponding to the god's ID if the event is god-specific)
"""

class Event():

    def __init__(self, id, initial_dialogue, choices, number_choices, name, isCharacterSpecific = False, specific_character = None, isMysterySpecific = False, specific_mystery = None, isGodSpecific = False, specific_god = None):
        self.id = id
        self.name = name
        self.choices = choices
        self.number_choices = number_choices
        self.isCharacterSpecific = isCharacterSpecific
        self.specific_character = specific_character # Some events are attached to specific character in the game, for now, I decided to represent this by two variables.
        self.isMysterySpecific = isMysterySpecific
        self.specific_mystery = specific_mystery # Similarly, some events are attached to specific mysteries. So I decided to represent it similarily to events attached to characters.
        self.isGodSpecific = isGodSpecific
        self.specifc_god = specific_god # Some events are also attached to certain gods. So it will be represented like mysteries and characters.
    
    def getChoices(self):
        """
        Accessor that return the list of choices
        """
        return self.choices

    def getChoice(self, i):
        """
        Function that allows to retrieve the consequence of a choice. This consequence may be a simple tuple (AMOUNT, CHARACTERISTIC IMPACTED)
        Or, in the case of a skill check, a tuple of form ([LIST OF CONSEQUENCES OF SKILL CHECK] , CHARACTERISTIC TESTED)

        Input : i -> the index of the choice
        Output: the consequence of the choice i (if i isn't higher than the list's length)
        """

        if i > len(self.choices) or i < 0:
            raise IndexError("getChoice Error : tried to select an unrecognized choice on {}".format(self.name))
        return self.choices[i]

    def getNumberChoices(self):
        """
        Acessor that return the number of choices available for a specific event.
                        
        Input : -
        Output : self.number_choices
        """
        return self.number_choices

    def isCharacterSpecific(self):
        """
        Accessor that indicates if the event is attached to a specific character.
                
        Input : 
            None
        Output : 
            is_personal : boolean indicating if the Event object is specific to a certain Character object
        """
        return self.is_personal
    
    def getSpecificCharacter(self):
        """
        Accessor return the ID of the character an event is attached to (if it's attached to a player)
        
        Input :
            None
        Output : 
            specific_character : integer corresponding to the chaaracter's Id.
        """
        if (self.isPersonal()):
            return self.specific_character
    
    def isMysterySpecific(self):
        """
        Accessor that indicates if an event is attached to a specific mystery

        Input :
            None
        Output : 
            isMysterySpecific : boolean indicating if the Event object is specific to a certain Mystery object
        """
        return self.isMysterySpecific

    def getSpecificMystery(self):
        """
        Accessor that return the id of the mystery object to which the event object is attached to

        Input :
            None
        Output : 
            specific_mystery : Id of the Mystery to which the event is attached to.
        """
        if(self.isMysterySpecific()):
            return self.specific_mystery
        
    def isGodSpecific(self):
        """
        Accessor that indicates if an event is attached to a specific god

        Input : -
        Output : self.isGodSpecific
        """
        return self.isGodSpecific

    def getSpecificGod(self):
        """
        Accessor that return the id of the god the event is attached to

        Input : -
        Output : self.specific_god
        """
        if(self.isGodSpecific()):
            return self.specific_god
    
    """
        The events are stored as such : ["Initial dialogue", [choices]]
        The choices are encoded by trees : 
            The choices format are as followed :
                ["Initial dialogue", Requirement (if applicable, else None), (Nature of skill check (if applicable, else None), Treshold), [[(Amount of X gained, X)] , [(Amount of Y gained, Y)] ] ]
                [[(Amount of X gained, X gained)] , [(Amount of Y gained, Y gained)] ] can only contain a maximum of 2 values. There are two values iif 
                For example, a choice that would be represented as such :
                    ["You ]
                event = Event(["An old god has risen from its slumber. It stares at you..", None, []])
            
        ["Initial dialogue", [ ["Option A text", Value for skillcheck, skill checked, [["Text if passed", [Values if passed]], ["Text if failed", Values if failed]]] , [] , ... ] ]
        ["Initial dialogue", [ ["Follow-up dialogue", None, None, ["Text" , [Values gained]] ]

        Example : 
        event = Event(["An old god has risen from its slumber. It stares at you..", ["Stares back", STR, 12, [["The god is pleased with your strength", [(2, REA), (2, STA)]], ["The god is angered by your weakness", [(-4, REA)]]],  ]])
    """

    def readChoices(self):
        """
        Function that prints the choices available for an event in a readable format.
        Input :
            None
        Output:
            None (prints to console)
        """
        for i,choice in enumerate(self.choices):
            print("Choice {}".format(i+1))
            print("{}\n".format(str(choice)))
        

if __name__ == "__main__":

    choice_stares_back = Choice("Stares back", "STR", 12, [
        Consequence("The god is pleased with your strength", [Impact(2, "REA"), Impact(2, "STA")]),
        Consequence("The god is angered by your weakness", [Impact(-4, "REA")])
    ])

    choice_runs_away = Choice("Runs away", None, None, [
        Consequence("The god respects your caution", [Impact(1, "LUCK")])
    ])
    event = Event(1, "An old god has risen from its slumber. It stares at you..", [choice_stares_back, choice_runs_away], 2, "Encounter with the Old God")
    event.readChoices()