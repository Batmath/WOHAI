"""
Prototype for the Event class :

Each instance has 2 member variables :
event_id (Relevant only to check with the different wikis if the event has been registered correctly)
choices (This will be a list of tuples where there can be two possibilities : 
Either the choice has direct consequences, then the tuple will be as such : (AMOUNT, CHARACTERISTIC IMPACTED), 
if there is a check (of any sort), then the AMOUNT will become a nested list containing the consequences as tuples of format (AMOUNT, CHARACTERISTIC IMPACTED))

For now, the characteristics impacted represented by strings ("STR", "LUCK", "REA") but it may be modified if it needs to be.
"""

class Event():

    def __init__(self, choices, id):
        self.id = id
        self.choices = choices
    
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

        if i > len(self.choices):
            raise IndexError("Le choix effectué n'existe pas")
        return self.choices[i]

if __name__ == "__main__":
    testEvent = Event([(1, "REA"), (-2, "END"), ([(2 ,"END") , (-3 , "REA")], "LUCK")], 0)
    print(testEvent.getChoices())
    print(testEvent.getChoice(2))