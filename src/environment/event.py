from environment.modifiers import EffectModifier, Modifier
from environment.types import Condition, StatName


"""
Prototype for Consequence class :
Each Consequence instance has two member variables :
    text (String corresponding to the text displayed when the consequence is applied)
    impacts (list of Modifier / EffectModifier objects corresponding to the impacts of the consequence)
"""
class Consequence:

    def __init__(self, text:str, impacts:list[Modifier | EffectModifier]) -> None:
        self.text = text
        self.impacts = impacts

    def __str__(self):
        """
        String representation of the Consequence object.
        Input :
            None
        Output :
            String representation of the Consequence object.
        """
        return "{}\n Impacts:\n{}".format(self.text, "\n".join(["\t{} {}".format(impact.amount, impact.stat.value) for impact in self.impacts]))

"""
Prototype for Choice class :
Each Choice instance has four member variables :
    text (String corresponding to the text displayed for the choice)
    skill_check (StatName corresponding to the skill checked, None if no skill check)
    treshold (Integer corresponding to the treshold of the skill check, None if no skill check)
    consequences (list of Consequence objects corresponding to the consequences of the choice)
"""
class Choice:
    def __init__(self, text:str, skill_check:StatName|None = None, treshold:int|None = None,
                 consequences:list[Consequence]|None = None, cost:list[Modifier]|None = None,
                 condition:Condition|None = None):
        """Constructor method

        A choice is an option offered to the player, either during an event or as an action
        available at a location (see :class:`environment.location.Location`).

        :param text: Text displayed for the choice
        :type text: str

        :param skill_check: Stat checked when the choice is picked, None if there is no skill check. Defaults to None.
        :type skill_check: :class:`environment.types.StatName`, optional

        :param treshold: Treshold of the skill check, None if there is no skill check. Defaults to None.
        :type treshold: int, optional

        :param consequences: Consequences of the choice. Defaults to a new empty list.
        :type consequences: list[:class:`Consequence`], optional

        :param cost: What the player pays to pick the choice (ex : Doom, money). Defaults to a new empty list.
        :type cost: list[:class:`environment.modifiers.Modifier`], optional

        :param condition: Function taking the game state and returning True if the choice is available
            (ex : action unlocked, enough money, item owned). None if the choice is always available. Defaults to None.
        :type condition: :data:`environment.types.Condition`, optional
        """
        self.text = text
        self.skill_check = skill_check
        self.treshold = treshold
        self.consequences = consequences if consequences is not None else [] # list of Consequence objects
        self.cost = cost if cost is not None else []
        self.condition = condition

    def is_available(self, state) -> bool:
        """Checks if the choice can currently be picked by the player.

        :param state: The current game state, given to :attr:`condition`
        :return: True if the choice has no condition or if its condition is met, False otherwise
        :rtype: bool
        """
        return self.condition is None or bool(self.condition(state))

    def hasRequirement(self):
        """
        Function that indicates if the choice has a skill check requirement.

        Input :
            None
        Output :
            Boolean indicating if the choice has a skill check requirement.
        """
        return self.skill_check is not None and self.treshold is not None

    def __str__(self):
        """
        String representation of the Choice object.
        Input :
            -None
        Output :
            String representation of the Choice object.
        """
        if self.hasRequirement():
            res = "Requirement : {}\nOption : {}\n(Skill Check: {} >= {})\n Consequences:".format(self.hasRequirement(), self.text, self.skill_check.value, self.treshold)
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

Each instance has 8 member variables :
    id (Relevant only to check with the different wikis if the event has been registered correctly)
    initial_dialogue (string corresponding to the initial dialogue of the event)
    choices (list of Choice objects representing the choices available for the event)
    number_choices (Integer corresponding to the number of choices available for the event)
    name (String corresponding to the name of the event)
    specific_character (ID of the character the event is attached to, None if the event isn't character-specific)
    specific_mystery (ID of the mystery the event is attached to, None if the event isn't mystery-specific)
    specific_god (ID of the god the event is attached to, None if the event isn't god-specific)

To check if an event is specific to a character, a mystery or a god, test the matching attribute against None
(ex : ``event.specific_mystery is not None``).
"""

class Event():

    def __init__(self, id, initial_dialogue, choices, number_choices, name, specific_character = None, specific_mystery = None, specific_god = None):
        self.id = id
        self.name = name
        self.initial_dialogue = initial_dialogue
        self.choices = choices
        self.number_choices = number_choices
        self.specific_character = specific_character # Some events are attached to a specific character in the game. None if the event isn't.
        self.specific_mystery = specific_mystery # Similarly, some events are attached to specific mysteries.
        self.specific_god = specific_god # Some events are also attached to certain gods.

    def getChoice(self, i):
        """
        Function that allows to retrieve a choice of the event.

        Input : i -> the index of the choice
        Output: the Choice object at index i (if i is a valid index of the list of choices)
        """

        if i >= len(self.choices) or i < 0:
            raise IndexError("getChoice Error : tried to select an unrecognized choice on {}".format(self.name))
        return self.choices[i]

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

    choice_stares_back = Choice("Stares back", StatName.STR, 12, [
        Consequence("The god is pleased with your strength", [Modifier(2, StatName.REA), Modifier(2, StatName.STA)]),
        Consequence("The god is angered by your weakness", [Modifier(-4, StatName.REA)])
    ])

    choice_runs_away = Choice("Runs away", None, None, [
        Consequence("The god respects your caution", [Modifier(1, StatName.LCK)])
    ])
    event = Event(1, "An old god has risen from its slumber. It stares at you..", [choice_stares_back, choice_runs_away], 2, "Encounter with the Old God")
    event.readChoices()
