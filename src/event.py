"""
Prototype for the Event class :

Each instance has 2 member variables :
event_id (Relevant only to check with the different wikis if the event has been registered correctly)
choices (This will be a list of lists where there can be : 
Either the choice has direct consequences, then the list will be as such : [(AMOUNT, CHARACTERISTIC IMPACTED)], 
If there are multiple characteristic impacted at one time, then there will be several tuples in the list : [(AMOUNT, CHARACTERISTIC IMPACTED), (AMOUNT_2, CHARACTERISTIC_IMPACTED_2)...] 
if there is a check (of any sort), then the AMOUNT will become a nested list containing the consequences as tuples of format [([ [SUCCESS_TUPLE(S)] , [FAIL_TUPLE(S)] ], CHARACTERISTIC USED FOR THE CHECK)]

For now, the characteristics impacted represented by strings ("STR", "LUCK", "REA") but it may be modified if it needs to be.
"""

class Event():

    def __init__(self, choices, id, number_choices, name, isCharacterSpecific = False, specific_character = None, isMysterySpecific = False, specific_mystery = None, isGodSpecific = False, specific_god = None):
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
        The choices are encoded by trees : 
            The choices format are as followed :
                ["Initial dialogue", Requirement (if applicable, else None), (Nature of skill check (if applicable, else None), Treshold), [[(Amount of X gained, X gained)] , [(Amount of Y gained, Y gained)] ] ]
                [[(Amount of X gained, X gained)] , [(Amount of Y gained, Y gained)] ] can only contain a maximum of 2 values. There are two values iif 
    
    """     
    
    def readChoices(self):
        pile = []   

if __name__ == "__main__":
    testEvent = Event([["", (1, "REA", "")], ["", (-2, "END")], ["" ("LUCK" , [(2 ,"END") , (-3 , "REA")] )]], 0, 3, "???")
    print(testEvent.getChoices())
    print(testEvent.getChoice(2))